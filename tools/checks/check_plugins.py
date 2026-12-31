import hashlib
import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path, PureWindowsPath

type Record = dict[str, str | dict[str, str]]

ROOT = Path(__file__).resolve().parents[2]
PLUGINS = ROOT / "plugin-1.0"
RECORD = PLUGINS / "build-record.json"
GAME_ACCESS = "plugin-1.0/game/"
BUILD_LIST = re.compile(r"\bin \(([^)]*)\) do cl\b")
OTHER_GAME_TEST = "OtherGameTest"
OTHER_GAME_LIST = re.compile(rf"{OTHER_GAME_TEST}\.exe ([\w\\ ]+?) *\|\|")
DIRECT_ACCESS = re.compile(r"\b0[xX][0-9a-fA-F]{6,8}\b|\bAt\s*<")


def address_problems(name: str, text: str) -> Iterator[str]:
    if name.startswith(GAME_ACCESS):
        return

    for number, line in enumerate(text.splitlines(), 1):
        if DIRECT_ACCESS.search(line):
            message = f"Move this game address to {GAME_ACCESS}."
            yield f"::error file={name},line={number}::{message}"


def names_in(pattern: re.Pattern[str], build: str) -> set[str]:
    entries = [
        name for found in pattern.findall(build) for name in found.split()
    ]
    return {PureWindowsPath(entry).name for entry in entries}


def build_list_problems(
    plugins: set[str], tests: set[str], build: str
) -> Iterator[str]:
    built = names_in(BUILD_LIST, build)
    for name in sorted((plugins | tests) - {OTHER_GAME_TEST} - built):
        yield f"::error::Add {name} to plugin-1.0/build.bat."

    for name in sorted(plugins - names_in(OTHER_GAME_LIST, build)):
        yield f"::error::Add {name} to {OTHER_GAME_TEST} in build.bat."


def source_files() -> list[Path]:
    code = [p for p in PLUGINS.rglob("*") if p.suffix in {".cpp", ".h"}]
    return sorted([*code, PLUGINS / "build.bat"], key=Path.as_posix)


def file_hashes(folder: Path) -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(folder.glob("*.asi"))
    }


def current_record() -> Record:
    sources = hashlib.sha256()
    for path in source_files():
        text = path.read_bytes().replace(b"\r\n", b"\n")
        sources.update(path.relative_to(PLUGINS).as_posix().encode())
        sources.update(hashlib.sha256(text).digest())

    return {
        "sources": sources.hexdigest(),
        "plugins": file_hashes(PLUGINS),
        "trial_plugins": file_hashes(PLUGINS / "trial"),
    }


def record_problems(recorded: Record, current: Record) -> Iterator[str]:
    if recorded != current:
        yield "::error::Run plugin-1.0/build.bat and commit its results."


def problems() -> Iterator[str]:
    for path in source_files():
        name = path.relative_to(ROOT).as_posix()
        yield from address_problems(name, path.read_text(encoding="utf-8"))

    plugins = {path.stem for path in PLUGINS.glob("*.cpp")}
    tests = {path.stem for path in PLUGINS.glob("tests/*.cpp")}
    build = (PLUGINS / "build.bat").read_text(encoding="utf-8")
    yield from build_list_problems(plugins, tests, build)

    recorded = json.loads(RECORD.read_text(encoding="utf-8"))
    yield from record_problems(recorded, current_record())


def main() -> int:
    if "--record" in sys.argv[1:]:
        text = json.dumps(current_record(), indent=2) + "\n"
        RECORD.write_text(text, encoding="utf-8", newline="\n")
        return 0

    found = list(problems())
    for problem in found:
        print(problem)
    print(f"Plugin problems found: {len(found)}")

    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
