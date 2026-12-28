import ast
import io
import re
import subprocess
import sys
import tokenize
from pathlib import Path

C_STYLE = {".c", ".cpp", ".h", ".hpp", ".cs"}
HASH_STYLE = {".ps1", ".sh", ".yml", ".yaml", ".toml"}
HASH_LINES = {".gitignore", ".gitattributes", "requirements.txt"}
SETTINGS = {".ini", ".cfg"}
BATCH = {".bat", ".cmd"}
STRING = r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\''
C_COMMENT = r"//[^\n]*|/\*[\s\S]*?(?:\*/|\Z)"
C_TOKENS = re.compile(rf"{STRING}|(?P<comment>{C_COMMENT})")
POWERSHELL_TEXT = r"@'.*?\n'@|@\".*?\n\"@|\"(?:`.|[^\"`])*\"|'[^']*'"
POWERSHELL_TOKENS = re.compile(
    rf"{POWERSHELL_TEXT}|(?P<comment><#|(?<![^\s;(){{}}])#)", re.DOTALL
)
HASH_TOKENS = re.compile(rf"{STRING}|(?P<comment>(?<!\S)#)")
WEB_ADDRESS = re.compile(r"(?://|/\*|#|;|::|rem\b)\s*https?://\S+(?:\s*\*/)?")
WARNING_SWITCH = re.compile(r"#\s*pragma\s+warning|__pragma\s*\(")
HASH_LINE = re.compile(r"^\s*(?P<comment>#)", re.MULTILINE)
SETTINGS_LINE = re.compile(r"^\s*(?P<comment>[;#])", re.MULTILINE)
BATCH_LINE = re.compile(
    r"(?:^|&)[ \t]*@?(?P<comment>::|rem\b)", re.MULTILINE | re.IGNORECASE
)


def is_web_address(comment: str) -> bool:
    return WEB_ADDRESS.fullmatch(comment.strip()) is not None


def python_comments(text: str) -> list[int]:
    lines = set()
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        is_comment = token.type == tokenize.COMMENT
        if is_comment and not is_web_address(token.string):
            lines.add(token.start[0])

    documented = (
        ast.Module,
        ast.ClassDef,
        ast.FunctionDef,
        ast.AsyncFunctionDef,
    )
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, documented) and ast.get_docstring(node) is not None:
            lines.add(node.body[0].lineno)

    return sorted(lines)


def pattern_for(path: Path) -> re.Pattern[str] | None:
    suffixes = [s for s in path.suffixes if s != ".txt"]
    suffix = suffixes[-1].lower() if suffixes else ""

    if suffix in C_STYLE:
        return C_TOKENS
    if suffix == ".ps1":
        return POWERSHELL_TOKENS
    if suffix in HASH_STYLE or path.parent.name == ".githooks":
        return HASH_TOKENS

    if path.name in HASH_LINES:
        return HASH_LINE
    if suffix in SETTINGS:
        return SETTINGS_LINE
    if suffix in BATCH:
        return BATCH_LINE

    return None


def comment_lines(path: Path, text: str) -> list[int]:
    if text.startswith("#!"):
        text = "\n" + text.partition("\n")[2]

    if path.suffix == ".py":
        return python_comments(text)

    pattern = pattern_for(path)
    if pattern is None:
        return []

    starts = [
        match.start("comment")
        for match in pattern.finditer(text)
        if match.group("comment")
    ]

    rejected = [
        start
        for start in starts
        if not is_web_address(text[start:].partition("\n")[0])
    ]

    if pattern is C_TOKENS:
        rejected += [m.start() for m in WARNING_SWITCH.finditer(text)]

    return sorted({text.count("\n", 0, start) + 1 for start in rejected})


def tracked_files() -> list[Path]:
    listing = subprocess.check_output(["git", "ls-files", "-z"], text=True)
    return [Path(name) for name in listing.split("\0") if name]


def main() -> int:
    found = 0
    for path in tracked_files():
        if path.suffix != ".py" and pattern_for(path) is None:
            continue

        text = path.read_text(encoding="utf-8-sig")
        for line in comment_lines(path, text):
            message = "Remove this comment or warning switch."
            print(f"::error file={path.as_posix()},line={line}::{message}")
            found += 1

    print(f"Comments found: {found}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
