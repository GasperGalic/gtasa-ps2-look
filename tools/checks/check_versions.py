import re
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDERS = {
    "version 1.0": ("plugin-1.0", "tools/auto"),
    "launcher version": ("plugin-launcher", "tools/launcher"),
}
CODE = {".cpp", ".h", ".py"}
IMAGE_BASE = 0x400000
ADDRESS = re.compile(r"\b0[xX]([0-9a-fA-F]{6,8})\b")
OUTSIDE_INCLUDE = re.compile(r'#include\s+"\.\./')
GAME_INCLUDE = re.compile(r'#include\s+(<windows\.h>|"game/)')


def addresses(texts: Iterable[str]) -> set[int]:
    found = {int(a, 16) for text in texts for a in ADDRESS.findall(text)}
    return found - {IMAGE_BASE}


def shared_address_problems(
    first: Iterable[str], second: Iterable[str]
) -> Iterator[str]:
    for address in sorted(addresses(first) & addresses(second)):
        yield f"::error::Both game versions use the address {address:#x}."


def include_problems(name: str, text: str) -> Iterator[str]:
    if OUTSIDE_INCLUDE.search(text):
        yield f"::error file={name}::Do not include a file of another folder."
    if name.endswith(".logic.h") and GAME_INCLUDE.search(text):
        yield f"::error file={name}::Keep Windows and game code out of logic."


def code_in(folders: Iterable[str]) -> dict[str, str]:
    return {
        path.relative_to(ROOT).as_posix(): path.read_text(encoding="utf-8")
        for folder in folders
        for path in sorted((ROOT / folder).rglob("*"))
        if path.suffix in CODE
    }


def main() -> int:
    first, second = (code_in(folders) for folders in FOLDERS.values())
    found = list(shared_address_problems(first.values(), second.values()))

    for name, text in (first | second).items():
        found += include_problems(name, text)

    for problem in found:
        print(problem)
    print(f"Version problems found: {len(found)}")

    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
