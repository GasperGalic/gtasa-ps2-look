import io
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tracked_files import tracked_files

ROOT = Path(__file__).resolve().parents[2]
CHECKS = "tools/checks"
TYPED_FOLDERS = (
    CHECKS,
    "tools/auto",
    "tools/install",
    "tools/shared",
    "tools/sharp-hud",
)
INSTALL = f"pip install -r {CHECKS}/requirements.txt"


def git_folder() -> Path:
    command = ["git", "rev-parse", "--git-common-dir"]
    output = subprocess.check_output(command, cwd=ROOT)

    return ROOT / os.fsdecode(output).strip()


def tool_folders() -> list[Path]:
    main_folder = git_folder().parent
    environments = (main_folder / ".venv", Path(sys.prefix))
    return [e / name for e in environments for name in ("Scripts", "bin")]


def find_tool(name: str) -> str | None:
    folders = os.pathsep.join(map(str, tool_folders()))
    return shutil.which(name, path=folders) or shutil.which(name)


def tracked(*patterns: str) -> list[str]:
    return [str(path) for path in tracked_files(ROOT, *patterns)]


def quick_checks() -> dict[str, list[str]]:
    python = sys.executable
    hooks = tracked(".githooks")

    return {
        "Tests": [python, "-m", "unittest", "discover", "-s", CHECKS],
        "Picture tools": [
            "python",
            "-m",
            "unittest",
            "discover",
            "-s",
            "tools/sharp-hud",
        ],
        "Install tool": [
            python,
            "-m",
            "unittest",
            "discover",
            "-s",
            "tools/install",
        ],
        "Game drivers": [
            python,
            "-m",
            "unittest",
            "tools.auto.test_mission_results",
        ],
        "Comments": [python, f"{CHECKS}/find_comments.py"],
        "File limits": [python, f"{CHECKS}/check_files.py"],
        "Plugins": [python, f"{CHECKS}/check_plugins.py"],
        "Game tests": [python, f"{CHECKS}/game_tests.py"],
        "Game versions": [python, f"{CHECKS}/check_versions.py"],
        "Python layout": ["ruff", "format", "--check", "."],
        "Python lint": ["ruff", "check", "."],
        "Python types": ["mypy", *TYPED_FOLDERS],
        "C++ layout": [
            "clang-format",
            "--dry-run",
            "--Werror",
            *tracked("*.cpp", "*.h"),
        ],
        "Workflow lint": ["actionlint"],
        "Workflow safety": ["zizmor", "--offline", "--quiet", "."],
        "Shell lint": ["shellcheck", *hooks],
        "Shell layout": ["shfmt", "-i", "2", "-ci", "-bn", "-d", *hooks],
    }


def run(command: list[str]) -> tuple[bool, str]:
    program = find_tool(command[0])
    if program is None:
        return False, f"{command[0]} is not installed. Run: {INSTALL}"

    result = subprocess.run(
        [program, *command[1:]],
        cwd=ROOT,
        env={**os.environ, "PYTHONUTF8": "1"},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )

    return result.returncode == 0, result.stdout.strip()


def plugin_contents() -> dict[str, bytes]:
    return {
        path.name: path.read_bytes()
        for path in (ROOT / "plugin-1.0").rglob("*.asi")
    }


def check_build() -> tuple[bool, str]:
    if os.name != "nt":
        return False, "The plugins need Windows and Visual Studio 2022."

    before = plugin_contents()

    for folder in ("plugin-1.0", "plugin-launcher"):
        script = str(ROOT / folder / "build.bat")
        passed, output = run(["cmd", "/c", script])
        if not passed:
            return False, output

    after = plugin_contents()
    changed = [name for name in after if after[name] != before.get(name)]
    if changed:
        return False, f"Old plugins were replaced: {', '.join(changed)}"

    return True, ""


def show_all_letters() -> None:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(errors="backslashreplace")


def main() -> int:
    show_all_letters()
    checks = quick_checks()

    with ThreadPoolExecutor() as pool:
        results = dict(zip(checks, pool.map(run, checks.values()), strict=True))

    if "--build" in sys.argv[1:]:
        results["Plugin build"] = check_build()

    for name, (passed, output) in results.items():
        print(f"{'pass' if passed else 'FAIL'}  {name}")
        if not passed:
            print(output)

    return 0 if all(passed for passed, _ in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
