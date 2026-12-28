import hashlib
import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path

type Record = dict[str, str | dict[str, str]]

ROOT = Path(__file__).resolve().parents[2]
PLUGINS = ROOT / "plugin-1.0"
RECORD = PLUGINS / "build-record.json"
GAME_ACCESS = "plugin-1.0/game/"
DIRECT_ACCESS = re.compile(r"\b0[xX][0-9a-fA-F]{6,8}\b|\bAt\s*<")


def address_problems(name: str, text: str) -> Iterator[str]:
    if name.startswith(GAME_ACCESS):
        return

    for number, line in enumerate(text.splitlines(), 1):
        if DIRECT_ACCESS.search(line):
            message = f"Move this game address to {GAME_ACCESS}."
            yield f"::error file={name},line={number}::{message}"


def source_files() -> list[Path]:
    code = [p for p in PLUGINS.rglob("*") if p.suffix in {".cpp", ".h"}]
    return sorted([*code, PLUGINS / "build.bat"], key=Path.as_posix)


def current_record() -> Record:
    sources = hashlib.sha256()
    for path in source_files():
        text = path.read_bytes().replace(b"\r\n", b"\n")
        sources.update(path.relative_to(PLUGINS).as_posix().encode())
        sources.update(hashlib.sha256(text).digest())

    plugins = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(PLUGINS.glob("*.asi"))
    }

    return {"sources": sources.hexdigest(), "plugins": plugins}


def record_problems(recorded: Record, current: Record) -> Iterator[str]:
    if recorded != current:
        yield "::error::Run plugin-1.0/build.bat and commit its results."


def problems() -> Iterator[str]:
    for path in source_files():
        name = path.relative_to(ROOT).as_posix()
        yield from address_problems(name, path.read_text(encoding="utf-8"))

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
