import numpy as np
from line_smoothing import smooth_along_lines
from picture_types import Pixels, Points
from PIL import Image, ImageDraw, ImageFont
from sharpen_hud_icons import small_copy, steepen

SCALE = 4
SUPERSAMPLE = 4
COLUMNS = 4
CELL_WIDTH = 8
CELL_HEIGHT = 16
LETTERS = (
    "!\"&'()+,-./0123456789:;?ABCDEFGHIJKLMNOPQRSTUVWXYZ[/]"
    "abcdefghijklmnopqrstuvwxyz{|}"
)
FRACTIONS = "¼½¾"
TYPEFACE = "bahnschrift.ttf"
WEIGHT = 600
WIDTH = 75
DRAWING_SIZE = 400
FAINTEST_EDGE = 0.12
NARROW_LETTER = 3.2
SMOOTHING_EDGE = 4
ARROW = (
    (0, 0.33),
    (0.45, 0.33),
    (0.45, 0),
    (1, 0.5),
    (0.45, 1),
    (0.45, 0.67),
    (0, 0.67),
)
DIAGONAL_ARROW = (
    (0, 0),
    (0.8, 0),
    (0.55, 0.25),
    (1, 0.7),
    (0.7, 1),
    (0.25, 0.55),
    (0, 0.8),
)

type Box = tuple[float, float, float, float]


def visible_box(cell: Pixels) -> Box:
    columns, rows = cell.max(0), cell.max(1)
    x = np.flatnonzero(columns > FAINTEST_EDGE)
    y = np.flatnonzero(rows > FAINTEST_EDGE)

    return (
        x[0] + 1 - columns[x[0]],
        y[0] + 1 - rows[y[0]],
        x[-1] + columns[x[-1]],
        y[-1] + rows[y[-1]],
    )


def drawing(letter: str) -> Image.Image:
    typeface = ImageFont.truetype(TYPEFACE, DRAWING_SIZE)
    typeface.set_variation_by_axes([WEIGHT, WIDTH])
    left, top, right, bottom = map(int, typeface.getbbox(letter))

    image = Image.new("L", (right - left, bottom - top))
    ImageDraw.Draw(image).text((-left, -top), letter, fill=255, font=typeface)

    return image


def fitted(cell: Pixels, letter: str, usual_ratio: float) -> Image.Image:
    left, top, right, bottom = visible_box(cell)
    shape = drawing(letter)

    width = right - left
    if width < NARROW_LETTER:
        centre, width = (left + right) / 2, shape.width * usual_ratio
        left = max(0, centre - width / 2)

    factor = SCALE * SUPERSAMPLE
    size = (round(width * factor), round((bottom - top) * factor))

    result = Image.new("L", (CELL_WIDTH * factor, CELL_HEIGHT * factor))
    result.paste(
        shape.resize(size, Image.Resampling.LANCZOS),
        (round(left * factor), round(top * factor)),
    )
    return result.reduce(SUPERSAMPLE)


def mirrored(points: Points, across: bool, down: bool) -> Points:
    return [(1 - x if across else x, 1 - y if down else y) for x, y in points]


def arrows() -> list[Points]:
    upright = [(y, x) for x, y in ARROW]
    return [
        mirrored(ARROW, True, False),
        ARROW,
        mirrored(upright, False, True),
        upright,
        DIAGONAL_ARROW,
        mirrored(DIAGONAL_ARROW, True, False),
        mirrored(DIAGONAL_ARROW, False, True),
        mirrored(DIAGONAL_ARROW, True, True),
    ]


def arrow(cell: Pixels, points: Points) -> Image.Image:
    left, top, right, bottom = visible_box(cell)
    factor = SCALE * SUPERSAMPLE

    outline = [
        (
            (left + x * (right - left)) * factor,
            (top + y * (bottom - top)) * factor,
        )
        for x, y in points
    ]

    result = Image.new("L", (CELL_WIDTH * factor, CELL_HEIGHT * factor))
    ImageDraw.Draw(result).polygon(outline, fill=255)

    return result.reduce(SUPERSAMPLE)


def smoothed(cell: Pixels) -> Image.Image:
    padded = np.pad(cell, SMOOTHING_EDGE)
    size = (padded.shape[1] * SCALE, padded.shape[0] * SCALE)
    large = np.asarray(
        Image.fromarray(padded).resize(size, Image.Resampling.BICUBIC)
    )

    edge = SMOOTHING_EDGE * SCALE
    shape = steepen(smooth_along_lines(large, SCALE))[edge:-edge, edge:-edge]

    return Image.fromarray((shape * 255).round().astype(np.uint8))


def width_ratio(cells: list[Pixels]) -> float:
    ratios = []

    for cell, letter in zip(cells, LETTERS, strict=False):
        left, _, right, _ = visible_box(cell)
        if right - left >= NARROW_LETTER:
            ratios.append((right - left) / drawing(letter).width)

    return float(np.median(ratios))


def letter_cells(sheet: Pixels) -> list[Pixels]:
    return [
        sheet[
            row : row + CELL_HEIGHT,
            column * CELL_WIDTH : (column + 1) * CELL_WIDTH,
        ]
        for row in range(0, sheet.shape[0], CELL_HEIGHT)
        for column in range(COLUMNS)
    ]


def sharp_shapes(cells: list[Pixels]) -> list[Image.Image | None]:
    usual_ratio = width_ratio(cells)
    arrow_shapes = arrows()
    first_fraction = len(LETTERS) + len(arrow_shapes)
    shapes: list[Image.Image | None] = []

    for index, cell in enumerate(cells):
        if cell.max() == 0:
            shapes.append(None)
        elif index < len(LETTERS):
            shapes.append(fitted(cell, LETTERS[index], usual_ratio))
        elif index < first_fraction:
            shapes.append(arrow(cell, arrow_shapes[index - len(LETTERS)]))
        elif index < first_fraction + len(FRACTIONS):
            fraction = FRACTIONS[index - first_fraction]
            shapes.append(fitted(cell, fraction, usual_ratio))
        else:
            shapes.append(smoothed(cell))

    return shapes


def sharp_sign_letters(original: Image.Image) -> Image.Image:
    opacity = np.asarray(original.getchannel("A")).astype(np.float32) / 255
    shapes = sharp_shapes(letter_cells(opacity))

    size = (original.width * SCALE, original.height * SCALE)
    sheet = Image.new("L", size)

    for index, shape in enumerate(shapes):
        if shape is None:
            continue
        row, column = divmod(index, COLUMNS)
        place = (column * CELL_WIDTH * SCALE, row * CELL_HEIGHT * SCALE)
        sheet.paste(shape, place)

    result = Image.new("RGBA", size, "white")
    result.putalpha(sheet)

    return result


def sign_letter_copies(original: Image.Image) -> list[Image.Image]:
    sharp = sharp_sign_letters(original)
    middle = small_copy(sharp, (original.width * 2, original.height * 2))

    return [sharp, middle, original]
