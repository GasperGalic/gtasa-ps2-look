import struct
import sys
import tempfile
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import NamedTuple

import numpy as np
from detail import (
    LEAST_AGREEMENT,
    WINDOW,
    at_original_size,
    detail_agreement,
    window_means,
)
from extract_from_archive import read_dictionaries
from join_map import join
from map_faults import map_faults
from picture_sizes import sizes_down_to_one_pixel
from picture_types import Pixels, Texture
from sharpen_hud_icons import KEEP_ORIGINAL, REDRAWN
from txd_read import picture, textures
from weapon_shapes import REDRAWN_WEAPONS

FOLDERS = (
    "Sharp minimap",
    "Sharp weapon icons",
    "Sharp text",
    "Sharp menus",
    "Sharp moon",
    "Sharp gang tags",
    "Sharp plates",
)
CITY_FOLDER = "Sharp Los Santos"
FOLDERS_WITH_COPIES = {
    "Sharp weapon icons",
    "Sharp moon",
    "Sharp plates",
    CITY_FOLDER,
}
WEAPON_ICON = "icon"
NUMBER_OF_FILES = 222
MAP_TILES = "radar[0-9]*.txd"
NUMBER_OF_MAP_TILES = 144
MOST_FALSE_LINES = 99
CAN_FADE = 1
SIZE_FIELD = 4
BACKGROUNDS = (0, 255)
LARGEST_COLOUR_CHANGE = 25
LARGEST_CHANGE_IN_SMALL_SIZE = 15
PIXELS_OF_A_TINY_SIZE = 4
NEW_DRAWINGS = {
    *(name.lower() for name in REDRAWN),
    *REDRAWN_WEAPONS,
    "roadsignfont",
    "platecharset",
    "lunar",
    "coronamoon",
}
DRAWING_WINDOW = 32
LEAST_DRAWING_AGREEMENT = 0.6
FOLDERS_IN_COMMAND = 2
GAME_ARCHIVE = Path("models", "gta3.img")
USE = 'Use: python check_pictures.py "<game folder>" "<modloader folder>"'


class Limits(NamedTuple):
    window: int
    least_agreement: float


PICTURE_LIMITS = Limits(WINDOW, LEAST_AGREEMENT)
DRAWING_LIMITS = Limits(DRAWING_WINDOW, LEAST_DRAWING_AGREEMENT)


def size_problems(texture: Texture) -> Iterator[str]:
    needed = len(sizes_down_to_one_pixel(texture["width"], texture["height"]))
    missing = needed - texture["levels"]

    if missing > 0:
        yield f"{missing} of its {needed} sizes are missing"


def transparency_problems(new: Texture, original: Texture) -> Iterator[str]:
    if original["flags"] & CAN_FADE and not new["flags"] & CAN_FADE:
        yield "the mark for transparency is lost"


def on_background(pixels: Pixels, background: int) -> Pixels:
    opacity = pixels[..., 3:] / 255
    shown: Pixels = pixels[..., :3] * opacity + background * (1 - opacity)
    return shown


def pictures_of_all_sizes(texture: Texture) -> Iterator[Pixels]:
    start = 0

    for level in range(texture["levels"]):
        length = struct.unpack_from("<I", texture["raw"], start)[0]
        end = start + SIZE_FIELD + length

        size = texture.copy()
        size["width"] = max(1, texture["width"] >> level)
        size["height"] = max(1, texture["height"] >> level)
        size["raw"] = texture["raw"][start:end]

        yield np.asarray(picture(size)).astype(np.float32)
        start = end


def small_size_problems(texture: Texture) -> Iterator[str]:
    first, *smaller = pictures_of_all_sizes(texture)

    for small in smaller:
        change = max(
            float(
                np.abs(
                    on_background(small, background).mean((0, 1))
                    - on_background(first, background).mean((0, 1))
                ).max()
            )
            for background in BACKGROUNDS
        )

        height, width = small.shape[:2]
        is_tiny = width * height <= PIXELS_OF_A_TINY_SIZE
        limit = (
            LARGEST_COLOUR_CHANGE if is_tiny else LARGEST_CHANGE_IN_SMALL_SIZE
        )

        if change > limit:
            yield (
                f"the size {width}x{height} has a wrong colour "
                f"(change {change:.0f}, limit {limit})"
            )


def largest_colour_change(
    small: Pixels, original: Pixels, window: int
) -> float:
    window = min(window, *original.shape[:2])

    return max(
        float(np.abs(window_means(change, window)).max())
        for change in np.moveaxis(small - original, 2, 0)
    )


def look_of(
    new: Texture, original: Texture, window: int
) -> tuple[float, float]:
    wanted = np.asarray(picture(original)).astype(np.float32)
    large = np.asarray(picture(new)).astype(np.float32)
    agreements, changes = [], []

    for background in BACKGROUNDS:
        first = on_background(wanted, background)
        second = at_original_size(on_background(large, background), first)

        agreements.append(float(detail_agreement(second, first, window).min()))
        changes.append(largest_colour_change(second, first, window))

    return min(agreements), max(changes)


def look_problems(new: Texture, original: Texture) -> Iterator[str]:
    is_drawing = original["name"].lower() in NEW_DRAWINGS
    limits = DRAWING_LIMITS if is_drawing else PICTURE_LIMITS
    agreement, change = look_of(new, original, limits.window)

    if agreement < limits.least_agreement:
        yield (
            "small text or detail is damaged "
            f"(agreement {agreement:.2f}, limit {limits.least_agreement})"
        )

    if change > LARGEST_COLOUR_CHANGE:
        yield (
            "a colour is wrong "
            f"(change {change:.0f}, limit {LARGEST_COLOUR_CHANGE})"
        )


def is_whole_enlargement(new: Texture, original: Texture) -> bool:
    across, right_rest = divmod(new["width"], original["width"])
    down, lower_rest = divmod(new["height"], original["height"])

    return across == down > 1 and right_rest == lower_rest == 0


def texture_problems(new: Texture, original: Texture) -> Iterator[str]:
    yield from size_problems(new)
    yield from small_size_problems(new)
    yield from transparency_problems(new, original)

    if is_whole_enlargement(new, original):
        yield from look_problems(new, original)
    else:
        yield "it is not a larger copy of the original"


def is_unchanged(new: Texture, original: Texture) -> bool:
    length = struct.unpack_from("<I", original["raw"])[0]
    end = SIZE_FIELD + length

    return (
        new["levels"] == original["levels"]
        and new["flags"] == original["flags"]
        and new["raw"][:end] == original["raw"][:end]
    )


def is_copy(folder: str, new: Texture, original: Texture) -> bool:
    name = original["name"].lower()
    is_ours = name in NEW_DRAWINGS or name.endswith(WEAPON_ICON)

    may_be_copy = original["name"] in KEEP_ORIGINAL or (
        folder in FOLDERS_WITH_COPIES and not is_ours
    )
    return may_be_copy and is_unchanged(new, original)


def dictionary_problems(paths: tuple[Path, Path]) -> list[str]:
    new_path, original_path = paths
    new = {texture["name"]: texture for texture in textures(new_path)}
    problems = []

    for original in textures(original_path):
        name = original["name"]
        texture = new.get(name)

        if texture is None:
            problems.append(f"{new_path.name}: {name} is missing")
        elif not is_copy(new_path.parent.name, texture, original):
            problems += [
                f"{new_path.name}: {name}: {problem}"
                for problem in texture_problems(texture, original)
            ]

    return problems


def map_problems(original: Path, new: Path) -> Iterator[str]:
    for folder in (original, new):
        if len(list(folder.glob(MAP_TILES))) != NUMBER_OF_MAP_TILES:
            yield "The map is not complete, so its lines were not checked"
            return

    before, after = (np.asarray(join(folder)) for folder in (original, new))
    faults = map_faults(before, after)

    lines = sum(area.false_lines for area in faults)
    wrong = sum(area.wrong_pixels for area in faults)
    print(f"Minimap: {lines} false lines, {wrong} wrong pixels")

    if lines > MOST_FALSE_LINES:
        yield f"The map has {lines} false lines. Limit: {MOST_FALSE_LINES}"
    if wrong:
        yield f"The map has {wrong} wrong pixels. Limit: 0"


def original_files(game: Path, names: set[str], work: Path) -> dict[str, Path]:
    models = game / "models"
    found = {path.name.lower(): path for path in models.rglob("*.[tT][xX][dD]")}

    for name, data in read_dictionaries(str(models / "gta3.img")):
        if name in names:
            path = work / name
            path.write_bytes(data)
            found[name] = path

    return found


def new_files(mods: Path) -> list[Path]:
    return [
        path
        for folder in FOLDERS
        for path in sorted((mods / folder).rglob("*.txd"))
    ]


def problems_in(game: Path, mods: Path) -> Iterator[str]:
    files = new_files(mods)
    if len(files) != NUMBER_OF_FILES:
        yield f"Found {len(files)} picture files. Needed: {NUMBER_OF_FILES}"

    city_files = sorted((mods / CITY_FOLDER).rglob("*.txd"))
    print(f"Files of {CITY_FOLDER}: {len(city_files)}")
    files += city_files

    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        names = {path.name.lower() for path in files}
        originals = original_files(game, names, work)

        for path in files:
            if path.name.lower() not in originals:
                yield f"{path.name}: the game has no original"

        pairs = [
            (path, originals[path.name.lower()])
            for path in files
            if path.name.lower() in originals
        ]
        with ProcessPoolExecutor() as pool:
            for problems in pool.map(dictionary_problems, pairs):
                yield from problems

        yield from map_problems(work, mods / FOLDERS[0])


def main() -> int:
    if len(sys.argv) != FOLDERS_IN_COMMAND + 1:
        print(USE)
        return 1

    game, mods = map(Path, sys.argv[1:])
    if not (game / GAME_ARCHIVE).is_file():
        print(f"This is not the folder of the game: {game}")
        return 1

    count = 0

    for problem in problems_in(game, mods):
        print(problem)
        count += 1

    print(f"Problems: {count}")
    return 1 if count else 0


if __name__ == "__main__":
    sys.exit(main())
