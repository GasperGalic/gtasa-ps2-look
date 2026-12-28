import configparser
import re
import subprocess
import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path

MAXIMUM_LINES = 200
MAXIMUM_BYTES = 10 * 1024
FORBIDDEN_SUFFIXES = {
    ".b",
    ".dll",
    ".dmp",
    ".exe",
    ".img",
    ".set",
    ".txd",
}
LINT_EXCEPTIONS = {"tools/launcher/*"}
TYPE_EXCEPTIONS = {"mypy-potrace"}
FORBIDDEN_NAMES = {"dis.txt", "settings.local.json", ".env"}
PERSONAL_FOLDER = re.compile(
    rb"(?:\b[a-z]:[\\/]+(?:users|documents and settings)[\\/]+"
    rb"|(?<![\w.])/(?:users|home)/)(?!public\b)[\w.-]",
    re.IGNORECASE,
)


def instruction_problems(path: Path, content: bytes) -> Iterator[str]:
    lines = len(content.splitlines())
    if lines > MAXIMUM_LINES:
        yield f"{path} has {lines} lines. The maximum is {MAXIMUM_LINES}."

    if len(content) > MAXIMUM_BYTES:
        size = len(content)
        yield f"{path} has {size} bytes. The maximum is {MAXIMUM_BYTES}."


def is_instruction_file(path: Path) -> bool:
    return path.name.startswith("CLAUDE") and path.suffix == ".md"


def is_forbidden(path: Path) -> bool:
    return (
        path.suffix.lower() in FORBIDDEN_SUFFIXES
        or path.name in FORBIDDEN_NAMES
    )


def personal_folder_problems(path: Path, content: bytes) -> Iterator[str]:
    for number, line in enumerate(content.split(b"\n"), 1):
        if PERSONAL_FOLDER.search(line):
            yield f"{path}:{number} shows the folder of a person. Remove it."


def lint_exception_problems(settings: str) -> Iterator[str]:
    lint = tomllib.loads(settings).get("lint", {})
    ignored = {*lint.get("per-file-ignores", {}), *lint.get("ignore", [])}
    for name in sorted(ignored - LINT_EXCEPTIONS):
        yield f"Correct the code. Do not add a lint exception: {name}"


def type_exception_problems(settings: str) -> Iterator[str]:
    parser = configparser.ConfigParser()
    parser.read_string(settings)
    for name in sorted({*parser.sections()} - TYPE_EXCEPTIONS - {"mypy"}):
        yield f"Correct the types. Do not add an exception: {name}"


def problems() -> Iterator[str]:
    listing = subprocess.check_output(["git", "ls-files", "-z"], text=True)

    for path in map(Path, filter(None, listing.split("\0"))):
        if is_forbidden(path):
            yield f"{path} must not be in the repository."

        content = path.read_bytes()
        yield from personal_folder_problems(path, content)
        if is_instruction_file(path):
            yield from instruction_problems(path, content)

        if path.name == "ruff.toml":
            yield from lint_exception_problems(path.read_text("utf-8"))
        if path.name == "mypy.ini":
            yield from type_exception_problems(path.read_text("utf-8"))


def main() -> int:
    found = list(problems())

    for problem in found:
        print(f"::error::{problem}")
    print(f"File problems found: {len(found)}")

    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
