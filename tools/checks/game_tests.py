import ast
import hashlib
import json
import sys
from collections.abc import Iterable, Iterator, Mapping
from enum import Enum
from pathlib import Path
from typing import NamedTuple, NotRequired, TypedDict

ROOT = Path(__file__).resolve().parents[2]
LISTS = "game-tests"
WHOLE_GAME = "whole-game"
SECTION_MARK = "#"
RELEASED_PLUGIN_FILES = ("plugin-1.0/*.asi", "plugin-1.0/*.ini")
RELEASED_TOOLS = (
    "tools/sharp-hud/*.py",
    "tools/install/parked_cars.py",
    "tools/install/car_decals.py",
    "tools/install/short_haze.py",
)
DEVELOPMENT_TOOLS = {
    "tools/sharp-hud/check_map.py",
    "tools/sharp-hud/check_pictures.py",
    "tools/sharp-hud/compare_map.py",
    "tools/sharp-hud/map_faults.py",
    "tools/sharp-hud/test_check_pictures.py",
    "tools/sharp-hud/test_picture_tools.py",
}
USAGE = """Use one of these commands:
  game_tests.py
  game_tests.py passed <area> "<situation>" <PR or issue with the test>
  game_tests.py untested <area> <number of the open issue>"""


class Result(TypedDict):
    passed_version: NotRequired[str]
    proof: NotRequired[int]
    untested_issue: NotRequired[int]


class Area(TypedDict):
    files: list[str]
    situations: dict[str, Result]


class State(Enum):
    PASSED = "passed"
    UNTESTED = "not tested"
    OUTDATED = "no result for this version"


class Situation(NamedTuple):
    area: str
    name: str
    state: State
    issue: int | None


type Areas = dict[str, Area]


def is_number(value: object) -> bool:
    return type(value) is int and value > 0


def state_of(result: Result, version: str) -> State:
    if set(result) == {"untested_issue"}:
        known = is_number(result["untested_issue"])
        return State.UNTESTED if known else State.OUTDATED

    if set(result) == {"passed_version", "proof"}:
        same = result["passed_version"] == version
        has_proof = is_number(result["proof"])
        return State.PASSED if same and has_proof else State.OUTDATED

    return State.OUTDATED


def situations_in(
    areas: Areas, versions: Mapping[str, str]
) -> Iterator[Situation]:
    for area, details in areas.items():
        for name, result in details["situations"].items():
            state = state_of(result, versions[area])
            issue = result.get("untested_issue")
            yield Situation(area, name, state, issue)


def change_problems(situations: Iterable[Situation]) -> Iterator[str]:
    for situation in situations:
        if situation.state is State.OUTDATED and situation.area != WHOLE_GAME:
            yield (
                f"{LISTS}/{situation.area}.json has no result for this "
                f"version: {situation.name}"
            )


def release_problems(situations: Iterable[Situation]) -> Iterator[str]:
    for area, name, state, issue in situations:
        if state is not State.PASSED:
            link = f" (#{issue})" if issue else ""
            yield f"{area}: {name}: {state.value}{link}"


def removed_parts(before: Areas, after: Areas) -> Iterator[str]:
    for area, details in before.items():
        remaining = after.get(area, Area(files=[], situations={}))
        kept = {*remaining["files"], *remaining["situations"]}
        for name in (*details["files"], *details["situations"]):
            if name not in kept:
                yield f"{area}: {name}"


def list_problems(
    areas: Areas, released: set[str], covered: set[str]
) -> Iterator[str]:
    if WHOLE_GAME not in areas:
        yield f"{LISTS}/{WHOLE_GAME}.json is missing."

    for area, details in areas.items():
        if not details["situations"]:
            yield f"{LISTS}/{area}.json has no situations."

    for name in sorted(released - covered):
        yield f"Add {name} to a list in {LISTS}/."


def imported_tools(path: Path) -> Iterator[Path]:
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        names: list[str] = []
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module]

        for name in names:
            tool = path.with_name(f"{name}.py")
            if tool.is_file():
                yield tool


def with_imports(path: Path) -> set[Path]:
    found: set[Path] = set()
    waiting = [path]

    while waiting:
        current = waiting.pop()
        if current in found:
            continue

        found.add(current)
        if current.suffix == ".py":
            waiting.extend(imported_tools(current))

    return found


def section_of(text: str, title: str) -> str:
    lines = text.splitlines()
    start = lines.index(f"## {title}")
    end = next(
        (
            number
            for number, line in enumerate(lines)
            if number > start and line.startswith("## ")
        ),
        len(lines),
    )
    return "\n".join(lines[start:end]).strip()


def contents_of(root: Path, files: Iterable[str]) -> dict[str, bytes]:
    contents: dict[str, bytes] = {}

    for file in files:
        name, _, title = file.partition(SECTION_MARK)
        if title:
            text = (root / name).read_text(encoding="utf-8")
            contents[file] = section_of(text, title).encode()
            continue

        for path in with_imports(root / name):
            content = path.read_bytes()
            if path.suffix != ".asi":
                content = content.replace(b"\r\n", b"\n")
            contents[path.relative_to(root).as_posix()] = content

    return contents


def version_of(contents: Mapping[str, bytes]) -> str:
    version = hashlib.sha256()
    for name, content in sorted(contents.items()):
        version.update(name.encode())
        version.update(hashlib.sha256(content).digest())
    return version.hexdigest()[:16]


def area_contents(areas: Areas) -> dict[str, dict[str, bytes]]:
    contents = {
        area: contents_of(ROOT, details["files"])
        for area, details in areas.items()
    }

    if WHOLE_GAME in contents:
        contents[WHOLE_GAME] = {
            name: content
            for area in contents.values()
            for name, content in area.items()
        }

    return contents


def versions_of(areas: Areas) -> dict[str, str]:
    contents = area_contents(areas)
    return {area: version_of(files) for area, files in contents.items()}


def released_files() -> set[str]:
    patterns = (*RELEASED_PLUGIN_FILES, *RELEASED_TOOLS)
    found = {
        path.relative_to(ROOT).as_posix()
        for pattern in patterns
        for path in ROOT.glob(pattern)
    }
    return found - DEVELOPMENT_TOOLS


def list_path(area: str) -> Path:
    return ROOT / LISTS / f"{area}.json"


def read_areas() -> Areas:
    return {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in sorted((ROOT / LISTS).glob("*.json"))
    }


def write_area(area: str, details: Area) -> None:
    text = json.dumps(details, indent=2, ensure_ascii=False) + "\n"
    list_path(area).write_text(text, encoding="utf-8", newline="\n")


def current_situations() -> list[Situation]:
    areas = read_areas()
    return list(situations_in(areas, versions_of(areas)))


def problems() -> Iterator[str]:
    areas = read_areas()
    contents = area_contents(areas)
    covered = {name for files in contents.values() for name in files}

    yield from list_problems(areas, released_files(), covered)
    yield from change_problems(situations_in(areas, versions_of(areas)))


def record_passed(area: str, situation: str, proof: int) -> None:
    areas = read_areas()
    details = areas[area]
    if situation not in details["situations"]:
        sys.exit(f"{LISTS}/{area}.json does not have: {situation}")

    version = versions_of(areas)[area]
    details["situations"][situation] = {
        "passed_version": version,
        "proof": proof,
    }

    write_area(area, details)


def record_untested(area: str, issue: int) -> None:
    areas = read_areas()
    details = areas[area]
    version = versions_of(areas)[area]

    for name, result in details["situations"].items():
        if state_of(result, version) is State.OUTDATED:
            details["situations"][name] = {"untested_issue": issue}

    write_area(area, details)


def main(arguments: list[str]) -> int:
    match arguments:
        case ["passed", area, situation, proof]:
            record_passed(area, situation, int(proof))
            return 0
        case ["untested", area, issue]:
            record_untested(area, int(issue))
            return 0
        case []:
            found = list(problems())
        case _:
            sys.exit(USAGE)

    for problem in found:
        print(f"::error::{problem}")
    print(f"Game test problems found: {len(found)}")

    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
