import math
import sys
from pathlib import Path

from parked_cars import RefusedError, write_folder
from plugins import folder_problem, write_problem

FOLDER = "PS2 short haze"
MAP_FILE, LOADER_FILE = "ps2haze.ipl", "readme.txt"

CITY = "LA"
CORNERS = slice(2, 8)
TOP = 5

VIEW_METRES = 450
HIGHEST_HAZE_METRES = 150
NO_COLOUR_SET, NO_COLOUR_STRENGTH = 0, 0
FADE_METRES = 300
SAME_OBJECT_DISTANCE = 1


def read_corners(zones: str) -> tuple[float, ...]:
    for line in zones.splitlines():
        values = [value.strip() for value in line.split(",")]
        if values[0] == CITY:
            return corners_of(values)

    raise RefusedError(f"The zone {CITY} is not in data\\info.zon.")


def corners_of(values: list[str]) -> tuple[float, ...]:
    try:
        corners = tuple(float(value) for value in values[CORNERS])
    except ValueError as error:
        raise RefusedError(f"The zone {CITY} is damaged: {error}") from error

    if len(corners) != 6 or not all(map(math.isfinite, corners)):
        raise RefusedError(f"The zone {CITY} does not have six numbers.")

    return corners


def haze_zone(corners: tuple[float, ...]) -> str:
    values = (
        *corners[:TOP],
        HIGHEST_HAZE_METRES,
        VIEW_METRES,
        NO_COLOUR_SET,
        NO_COLOUR_STRENGTH,
        FADE_METRES,
        SAME_OBJECT_DISTANCE,
    )
    return ", ".join(f"{value:.10g}" for value in values)


def read_zones(game: Path) -> str:
    try:
        return (game / "data" / "info.zon").read_text(encoding="latin1")
    except FileNotFoundError as error:
        raise RefusedError("The file data\\info.zon is missing.") from error


def new_files(game: Path) -> dict[str, bytes]:
    zone = haze_zone(read_corners(read_zones(game)))

    return {
        MAP_FILE: f"tcyc\r\n{zone}\r\nend\r\n".encode(),
        LOADER_FILE: f"IPL DATA\\MAPS\\{MAP_FILE.upper()}\r\n".encode(),
    }


def add_short_haze(game: Path) -> str:
    problem = folder_problem(game) or write_problem(game)
    if problem:
        raise RefusedError(problem)

    mods = game / "modloader"
    if not mods.is_dir():
        raise RefusedError("Install Mod Loader first.")

    return write_folder(mods / FOLDER, new_files(game))


def main() -> int:
    if len(sys.argv) != 2:
        sys.exit("Use: short_haze.py <game folder>")

    try:
        print(add_short_haze(Path(sys.argv[1])))
    except (RefusedError, OSError) as error:
        sys.exit(f"Stopped. {error}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
