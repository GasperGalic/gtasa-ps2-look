import os
import shutil
import struct
import sys
from collections.abc import Iterator
from enum import Enum
from pathlib import Path

PLUGINS = Path(__file__).resolve().parents[2] / "plugin-1.0"
GAME = "gta_sa.exe"
VERSION_1_0_US = 0x427101CA
REPLACED = Path("_replaced files") / "our plugins"
KEPT_FOR_SAVES = "SeparateSaves.asi"
KEPT_FOR_LETTERS = "SharpLetters.asi"
LARGER_LETTERS = ("Sharp moon", "Sharp plates")
OTHER_PLUGIN_FOLDERS = ("scripts", "plugins", "update", "modloader")


class State(Enum):
    MISSING = "not installed"
    OLD = "a different version is installed"
    SAME = "installed"


def exe_timestamp(exe: bytes) -> int | None:
    if len(exe) < 0x40 or exe[:2] != b"MZ":
        return None

    header = int(struct.unpack_from("<I", exe, 0x3C)[0])
    if exe[header : header + 4] != b"PE\0\0" or len(exe) < header + 12:
        return None

    return int(struct.unpack_from("<I", exe, header + 8)[0])


def folder_problem(game: Path) -> str | None:
    exe = game / GAME
    if not exe.is_file():
        return f"This folder has no {GAME}."

    if exe_timestamp(exe.read_bytes()) != VERSION_1_0_US:
        return "The plugins work only with version 1.0 US of the game."

    return None


def write_problem(game: Path) -> str | None:
    try:
        with (game / GAME).open("r+b"):
            return None
    except PermissionError:
        return "Close the game first. If it is closed, you need write access."


def state_of(plugin: Path, game: Path) -> State:
    installed = game / plugin.name
    if not installed.is_file():
        return State.MISSING

    is_same = installed.read_bytes() == plugin.read_bytes()
    return State.SAME if is_same else State.OLD


def replace_file(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    unfinished = target.with_name(f"{target.name}.new")

    try:
        shutil.copyfile(source, unfinished)
        os.replace(unfinished, target)
    finally:
        unfinished.unlink(missing_ok=True)


def second_copies(plugins: Path, game: Path) -> list[Path]:
    ours = {
        file.name.lower()
        for pattern in ("*.asi", "*.ini")
        for file in plugins.glob(pattern)
    }

    return [
        path
        for folder in OTHER_PLUGIN_FOLDERS
        for path in sorted((game / folder).rglob("*"))
        if path.is_file() and path.name.lower() in ours
    ]


def step_for(copy: Path, game: Path) -> str:
    if (game / copy.name).is_file():
        return f"Delete the second copy: {copy}"

    return f"Move this file next to {GAME}: {copy}"


def copies_problem(plugins: Path, game: Path) -> str | None:
    copies = second_copies(plugins, game)
    if not copies:
        return None

    places = "\n".join(step_for(copy, game) for copy in copies)
    return f"First do this:\n{places}"


def install(plugins: Path, game: Path) -> Iterator[str]:
    for plugin in sorted(plugins.glob("*.asi")):
        state = state_of(plugin, game)
        if state is State.SAME:
            continue

        installed = game / plugin.name
        if state is State.OLD:
            replace_file(installed, game / REPLACED / plugin.name)
        replace_file(plugin, installed)
        yield f"Installed: {plugin.name}"

    for settings in sorted(plugins.glob("*.ini")):
        if not (game / settings.name).exists():
            replace_file(settings, game / settings.name)
            yield f"Added the settings: {settings.name}"


def reason_to_stay(name: str, game: Path) -> str | None:
    if name == KEPT_FOR_SAVES:
        return "It protects the launcher saves."

    pictures = [f for f in LARGER_LETTERS if (game / "modloader" / f).is_dir()]
    if name == KEPT_FOR_LETTERS and pictures:
        return f"First delete in modloader: {', '.join(pictures)}."

    return None


def remove(plugins: Path, game: Path) -> Iterator[str]:
    for plugin in sorted(plugins.glob("*.asi")):
        installed = game / plugin.name
        if not installed.is_file():
            continue

        reason = reason_to_stay(plugin.name, game)
        if reason:
            yield f"{plugin.name} stays. {reason}"
            continue

        if state_of(plugin, game) is State.OLD:
            replace_file(installed, game / REPLACED / plugin.name)
        installed.unlink()
        yield f"Removed: {plugin.name}"


def check(plugins: Path, game: Path) -> Iterator[str]:
    for plugin in sorted(plugins.glob("*.asi")):
        yield f"{plugin.name}: {state_of(plugin, game).value}"

    for copy in second_copies(plugins, game):
        yield f"Second copy: {copy}"


COMMANDS = {"check": check, "install": install, "remove": remove}


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[1] not in COMMANDS:
        sys.exit("Use: plugins (check | install | remove) <game folder>")

    command, game = sys.argv[1], Path(sys.argv[2])
    problem = folder_problem(game)
    if not problem and command != "check":
        problem = write_problem(game) or copies_problem(PLUGINS, game)
    if problem:
        sys.exit(problem)

    try:
        done = 0
        for line in COMMANDS[command](PLUGINS, game):
            done += 1
            print(line)
    except OSError as error:
        sys.exit(f"Stopped. Correct this and run the command again: {error}")

    if not done:
        print("Nothing to change.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
