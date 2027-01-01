import hashlib
import json
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path

from tools.shared.process_memory import ProcessMemory

RECORD = Path(__file__).parents[2] / "plugin-1.0" / "build-record.json"
PLUGIN_FOLDERS = (".", "scripts", "modloader")


def installed_plugins(game_folder: Path) -> list[Path]:
    direct = [
        path
        for name in PLUGIN_FOLDERS
        for path in (game_folder / name).glob("*.asi")
    ]
    nested = (game_folder / "modloader").glob("*/**/*.asi")
    return sorted({*direct, *nested})


def load_problems(plugins: Iterable[Path], loaded: set[str]) -> Iterator[str]:
    for plugin in plugins:
        if plugin.name.lower() not in loaded:
            yield f"Not loaded: {plugin.name}"


def version_problems(
    game_folder: Path, record: dict[str, str]
) -> Iterator[str]:
    for name, expected in record.items():
        plugin = game_folder / name
        if not plugin.is_file():
            yield f"Not installed: {name}"
            continue

        if hashlib.sha256(plugin.read_bytes()).hexdigest() != expected:
            yield f"Not the committed version: {name}"


def trial_problems(
    plugins: Iterable[Path], record: dict[str, str]
) -> Iterator[str]:
    expected_hashes = {name.lower(): record[name] for name in record}

    for plugin in plugins:
        expected = expected_hashes.get(plugin.name.lower())
        if expected is None:
            continue

        if hashlib.sha256(plugin.read_bytes()).hexdigest() != expected:
            yield f"Not the committed version: {plugin.name}"


def main() -> int:
    if len(sys.argv) != 3:
        sys.exit("Use: check_plugins_loaded <process id> <game folder>")

    process, game_folder = ProcessMemory(int(sys.argv[1])), Path(sys.argv[2])
    loaded = {Path(name).name.lower() for name in process.loaded_files()}
    plugins = installed_plugins(game_folder)
    record = json.loads(RECORD.read_text(encoding="utf-8"))

    problems = [
        *load_problems(plugins, loaded),
        *version_problems(game_folder, record["plugins"]),
        *trial_problems(plugins, record["trial_plugins"]),
    ]

    print(f"Installed plugins: {len(plugins)}, problems: {len(problems)}")
    for problem in problems:
        print(problem)

    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
