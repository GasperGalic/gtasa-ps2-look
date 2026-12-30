import os
import shutil
import struct
import sys
from enum import Enum
from pathlib import Path

PLUGINS = Path(__file__).resolve().parents[2] / "plugin-1.0"
GAME = "gta_sa.exe"
VERSION_1_0_US = 0x427101CA
REPLACED = Path("_replaced files") / "our plugins"
KEPT_FOR_SAVES = "SeparateSaves.asi"
COMMANDS = ("check", "install", "remove")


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

    shutil.copyfile(source, unfinished)
    os.replace(unfinished, target)


def install(plugins: Path, game: Path) -> list[str]:
    done = []

    for plugin in sorted(plugins.glob("*.asi")):
        state = state_of(plugin, game)
        if state is State.SAME:
            continue

        installed = game / plugin.name
        if state is State.OLD:
            replace_file(installed, game / REPLACED / plugin.name)
        replace_file(plugin, installed)
        done.append(f"Installed: {plugin.name}")

    for settings in sorted(plugins.glob("*.ini")):
        if not (game / settings.name).exists():
            replace_file(settings, game / settings.name)
            done.append(f"Added the settings: {settings.name}")

    return done


def remove(plugins: Path, game: Path) -> list[str]:
    done = []

    for plugin in sorted(plugins.glob("*.asi")):
        installed = game / plugin.name
        if plugin.name == KEPT_FOR_SAVES or not installed.is_file():
            continue

        replace_file(installed, game / REPLACED / plugin.name)
        installed.unlink()
        done.append(f"Removed: {plugin.name}")

    return done


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[1] not in COMMANDS:
        sys.exit("Use: plugins (check | install | remove) <game folder>")

    command, game = sys.argv[1], Path(sys.argv[2])
    problem = folder_problem(game)
    if not problem and command != "check":
        problem = write_problem(game)
    if problem:
        sys.exit(problem)

    if command == "check":
        for plugin in sorted(PLUGINS.glob("*.asi")):
            print(f"{plugin.name}: {state_of(plugin, game).value}")
        return 0

    done = (install if command == "install" else remove)(PLUGINS, game)
    print("\n".join(done) or "Nothing to change.")

    if command == "remove" and (game / KEPT_FOR_SAVES).is_file():
        print(f"{KEPT_FOR_SAVES} stays. It protects the launcher saves.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
