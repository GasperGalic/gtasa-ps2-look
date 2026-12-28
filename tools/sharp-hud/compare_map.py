import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

GRID = 12
TILE = 128
CONTEXT = 8
VIEW = 478
GAP = 6
PAIRS_PER_ROW = 2
PAIRS_PER_PAGE = 8
SINGLE_COLOUR_VARIATION = 4
BACKGROUND = (255, 0, 255)


def tile_box(column: int, row: int) -> tuple[int, int, int, int]:
    size, last = TILE + 2 * CONTEXT, GRID * TILE - TILE - 2 * CONTEXT

    left, top = (
        max(0, min(last, place * TILE - CONTEXT)) for place in (column, row)
    )

    return left, top, left + size, top + size


def compare_tile(
    original: Image.Image, result: Image.Image, column: int, row: int
) -> Image.Image | None:
    box = tile_box(column, row)
    before = original.crop(box)
    if np.asarray(before).std(axis=(0, 1)).max() < SINGLE_COLOUR_VARIATION:
        return None

    scale = result.width // original.width
    after = result.crop(
        (box[0] * scale, box[1] * scale, box[2] * scale, box[3] * scale)
    )

    pair = Image.new("RGB", (2 * VIEW + 2, VIEW), BACKGROUND)
    pair.paste(before.resize((VIEW, VIEW), Image.Resampling.BICUBIC), (0, 0))
    pair.paste(
        after.resize((VIEW, VIEW), Image.Resampling.LANCZOS), (VIEW + 2, 0)
    )

    ImageDraw.Draw(pair).text(
        (4, 1),
        f"{'ABCDEFGHIJKL'[column]}{row + 1}",
        fill=BACKGROUND,
        font_size=22,
    )

    return pair


def save_pages(pairs: list[Image.Image], folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    width, height = 2 * VIEW + 2 + GAP, VIEW + GAP

    for start in range(0, len(pairs), PAIRS_PER_PAGE):
        page = Image.new(
            "RGB",
            (PAIRS_PER_ROW * width, PAIRS_PER_PAGE // PAIRS_PER_ROW * height),
            BACKGROUND,
        )

        for index, pair in enumerate(pairs[start : start + PAIRS_PER_PAGE]):
            page.paste(
                pair,
                (
                    index % PAIRS_PER_ROW * width,
                    index // PAIRS_PER_ROW * height,
                ),
            )

        page.save(folder / f"{start // PAIRS_PER_PAGE:02d}.png")


original, result = (Image.open(path).convert("RGB") for path in sys.argv[1:3])
pairs = [
    compare_tile(original, result, column, row)
    for row in range(GRID)
    for column in range(GRID)
]
save_pages([pair for pair in pairs if pair], Path(sys.argv[3]))
