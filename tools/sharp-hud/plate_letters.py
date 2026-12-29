import numpy as np
from picture_types import Pixels, Points
from PIL import Image, ImageDraw, ImageFilter
from sign_letters import CELL_HEIGHT, CELL_WIDTH, COLUMNS, letter_cells

SCALE = 4
SUPERSAMPLE = 8
ROUNDING = 0.3
LARGEST_DIFFERENCE = 0.2
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

UP, DOWN = 0.55, 15.45
LEFT = (1.27, 3.28)
RIGHT = (5, 7)
CUT = 0.9


def box(x: tuple[float, float], top: float, bottom: float) -> Points:
    left, right = x
    return [(left, top), (right, top), (right, bottom), (left, bottom)]


def slant(top_left: float, bottom_left: float, top: float = UP) -> Points:
    return [
        (top_left, top),
        (top_left + 2, top),
        (bottom_left + 2, DOWN),
        (bottom_left, DOWN),
    ]


def corner(x: float, y: float, across: int, down: int) -> Points:
    return [(x, y), (x + across * CUT, y), (x, y + down * CUT)]


WHOLE = (LEFT[0], RIGHT[1])
LEFT_SIDE, RIGHT_SIDE = box(LEFT, UP, DOWN), box(RIGHT, UP, DOWN)
TOP, MIDDLE, BOTTOM = (
    box(WHOLE, UP, 1.5),
    box(WHOLE, 7.5, 8.45),
    box(WHOLE, 14.5, DOWN),
)
UPPER_LEFT, UPPER_RIGHT = box(LEFT, UP, 5.45), box(RIGHT, UP, 5.45)
LOWER_LEFT, LOWER_RIGHT = box(LEFT, 10.55, DOWN), box(RIGHT, 7.5, DOWN)

TOP_LEFT_CUT = corner(LEFT[0], UP, 1, 1)
TOP_RIGHT_CUT = corner(RIGHT[1], UP, -1, 1)
BOTTOM_LEFT_CUT = corner(LEFT[0], DOWN, 1, -1)
BOTTOM_RIGHT_CUT = corner(RIGHT[1], DOWN, -1, -1)
ALL_CUTS = [TOP_LEFT_CUT, TOP_RIGHT_CUT, BOTTOM_LEFT_CUT, BOTTOM_RIGHT_CUT]
RIGHT_NOTCH = [(7, 7.1), (6.4, 8), (7, 8.9)]
LEFT_NOTCH = [(1.27, 7.1), (1.8, 8), (1.27, 8.9)]

SHAPES: dict[str, tuple[list[Points], list[Points]]] = {
    "A": ([LEFT_SIDE, RIGHT_SIDE, TOP, MIDDLE], [TOP_LEFT_CUT, TOP_RIGHT_CUT]),
    "B": (
        [LEFT_SIDE, RIGHT_SIDE, TOP, MIDDLE, BOTTOM],
        [TOP_RIGHT_CUT, BOTTOM_RIGHT_CUT, RIGHT_NOTCH],
    ),
    "C": (
        [LEFT_SIDE, TOP, BOTTOM, box(RIGHT, UP, 5), box(RIGHT, 11, DOWN)],
        ALL_CUTS,
    ),
    "D": (
        [LEFT_SIDE, RIGHT_SIDE, TOP, BOTTOM],
        [TOP_RIGHT_CUT, BOTTOM_RIGHT_CUT],
    ),
    "E": ([LEFT_SIDE, TOP, MIDDLE, BOTTOM], []),
    "F": ([LEFT_SIDE, TOP, MIDDLE], []),
    "G": (
        [
            LEFT_SIDE,
            TOP,
            BOTTOM,
            box(RIGHT, UP, 5),
            LOWER_RIGHT,
            box((4, 7), 7.5, 8.45),
        ],
        ALL_CUTS,
    ),
    "H": ([LEFT_SIDE, RIGHT_SIDE, MIDDLE], []),
    "I": ([box((2.27, 4.28), UP, DOWN)], []),
    "J": (
        [RIGHT_SIDE, BOTTOM, box(LEFT, 11, DOWN)],
        [BOTTOM_LEFT_CUT, BOTTOM_RIGHT_CUT],
    ),
    "K": (
        [
            LEFT_SIDE,
            [(5.2, UP), (7.2, UP), (5.3, 8.2), (3.2, 8.2)],
            slant(3.2, 5.2, 7.2),
        ],
        [],
    ),
    "L": ([LEFT_SIDE, BOTTOM], []),
    "M": (
        [
            box((0.27, 2), UP, DOWN),
            box((6.55, 8), UP, DOWN),
            [
                (1, UP),
                (2.3, UP),
                (4.15, 6.4),
                (5.9, UP),
                (7, UP),
                (6.6, 6.3),
                (4.9, 10.5),
                (3.4, 10.5),
                (2, 5.2),
            ],
        ],
        [],
    ),
    "N": (
        [
            box((0.27, 2.27), UP, DOWN),
            box((5.8, 7.75), UP, DOWN),
            slant(0.8, 5.25),
        ],
        [],
    ),
    "O": ([LEFT_SIDE, RIGHT_SIDE, TOP, BOTTOM], ALL_CUTS),
    "P": (
        [
            box((1.27, 3), UP, DOWN),
            box((4.8, 6.45), UP, 8.45),
            box((1.27, 6.45), UP, 1.5),
            box((1.27, 6.45), 7.5, 8.45),
        ],
        [corner(6.45, UP, -1, 1), corner(6.45, 8.45, -1, -1)],
    ),
    "Q": (
        [
            box(LEFT, 0.25, 13.6),
            box(RIGHT, 0.25, 13.6),
            box(WHOLE, 0.25, 1.3),
            [
                (1.27, 13.45),
                (7, 13.45),
                (5.3, 14.8),
                (5, 15.45),
                (3.2, 15.45),
                (2.9, 14.8),
            ],
        ],
        [],
    ),
    "R": (
        [LEFT_SIDE, TOP, MIDDLE, box(RIGHT, UP, 8.45), slant(3, 5.2, 8)],
        [TOP_RIGHT_CUT, corner(7, 8.45, -1, -1)],
    ),
    "S": (
        [
            TOP,
            MIDDLE,
            BOTTOM,
            UPPER_RIGHT,
            LOWER_RIGHT,
            LOWER_LEFT,
            box(LEFT, UP, 8.45),
        ],
        [*ALL_CUTS, corner(1.27, 8.45, 1, -1), corner(7, 7.5, -1, 1)],
    ),
    "T": ([box((1.1, 7.1), UP, 1.5), box((3.27, 5.28), UP, DOWN)], []),
    "U": (
        [LEFT_SIDE, RIGHT_SIDE, BOTTOM],
        [BOTTOM_LEFT_CUT, BOTTOM_RIGHT_CUT],
    ),
    "V": (
        [
            [
                (1.2, UP),
                (3.2, UP),
                (4.3, 8.8),
                (5.2, UP),
                (7.6, UP),
                (5.4, DOWN),
                (3, DOWN),
            ]
        ],
        [],
    ),
    "W": (
        [
            [
                (0, UP),
                (1.05, UP),
                (2, 8.8),
                (2.9, UP),
                (4.7, UP),
                (5.7, 8.8),
                (6.35, UP),
                (8, UP),
                (6.6, DOWN),
                (4.5, DOWN),
                (3.6, 9.3),
                (3.1, DOWN),
                (0.9, DOWN),
                (0, 6),
            ]
        ],
        [],
    ),
    "X": ([slant(0.3, 4.8), slant(4.8, 0.2)], []),
    "Y": (
        [
            [
                (0.2, UP),
                (2.2, UP),
                (3.5, 6),
                (4.8, UP),
                (6.8, UP),
                (4.45, 9),
                (4.45, DOWN),
                (2.55, DOWN),
                (2.55, 9),
            ]
        ],
        [],
    ),
    "Z": ([TOP, BOTTOM, slant(5, 1.27)], []),
    "0": ([LEFT_SIDE, RIGHT_SIDE, TOP, BOTTOM], ALL_CUTS),
    "1": (
        [
            box((3, 5), UP, DOWN),
            [(1, 3.45), (1, 2.5), (2, 2.4), (3.2, 1.6), (3.2, 3.45)],
        ],
        [],
    ),
    "2": (
        [TOP, MIDDLE, BOTTOM, box(RIGHT, UP, 8.45), box(LEFT, 7.5, DOWN)],
        [TOP_RIGHT_CUT, corner(1.27, 7.5, 1, 1), corner(7, 8.45, -1, -1)],
    ),
    "3": (
        [
            UPPER_LEFT,
            LOWER_LEFT,
            RIGHT_SIDE,
            TOP,
            BOTTOM,
            box((3, 7), 7.5, 8.45),
        ],
        [*ALL_CUTS, RIGHT_NOTCH],
    ),
    "4": (
        [
            box((4, 6), UP, DOWN),
            box((0.5, 6.5), 7.5, 8.45),
            [(2.2, UP), (4.2, UP), (2.4, 8.45), (0.5, 8.45)],
        ],
        [],
    ),
    "5": (
        [
            TOP,
            BOTTOM,
            UPPER_LEFT,
            LOWER_LEFT,
            box(RIGHT, 4.5, DOWN),
            box(WHOLE, 4.5, 5.45),
        ],
        [BOTTOM_LEFT_CUT, BOTTOM_RIGHT_CUT, corner(7, 4.5, -1, 1)],
    ),
    "6": (
        [LEFT_SIDE, TOP, MIDDLE, BOTTOM, UPPER_RIGHT, LOWER_RIGHT],
        [*ALL_CUTS, corner(7, 7.5, -1, 1)],
    ),
    "7": ([box((0.8, 6.3), UP, 1.5), slant(4.3, 2.35)], []),
    "8": (
        [LEFT_SIDE, RIGHT_SIDE, TOP, MIDDLE, BOTTOM],
        [*ALL_CUTS, LEFT_NOTCH, RIGHT_NOTCH],
    ),
    "9": (
        [
            box(LEFT, UP, 10.45),
            RIGHT_SIDE,
            TOP,
            box(WHOLE, 9.5, 10.45),
            box((3, 7), 14.5, DOWN),
        ],
        [
            TOP_LEFT_CUT,
            TOP_RIGHT_CUT,
            BOTTOM_RIGHT_CUT,
            corner(1.27, 10.45, 1, -1),
        ],
    ),
}


def drawn(letter: str) -> Image.Image:
    factor = SCALE * SUPERSAMPLE
    image = Image.new("L", (CELL_WIDTH * factor, CELL_HEIGHT * factor))
    pen = ImageDraw.Draw(image)

    for shapes, colour in zip(SHAPES[letter], (255, 0), strict=True):
        for points in shapes:
            pen.polygon([(x * factor, y * factor) for x, y in points], colour)

    soft = image.filter(ImageFilter.GaussianBlur(ROUNDING * factor))
    rounded = soft.point(lambda value: 255 if value > 127 else 0)

    return rounded.reduce(SUPERSAMPLE)


def difference(cell: Pixels, shape: Image.Image) -> float:
    small = np.asarray(shape.reduce(SCALE)).astype(np.float32) / 255
    return float(np.sqrt(np.mean((small - cell) ** 2)))


def sharp_plate_letters(original: Image.Image) -> Image.Image:
    colours = np.asarray(original.convert("RGB")).astype(np.float32)
    background = colours[-1, -1]
    ink = colours.reshape(-1, 3)[colours.sum(2).argmin()]

    contrast = ink - background
    coverage = (colours - background) @ contrast / (contrast @ contrast)
    cells = letter_cells(coverage.clip(0, 1))

    size = (original.width * SCALE, original.height * SCALE)
    sheet = Image.new("L", size)

    for index, letter in enumerate(LETTERS):
        shape = drawn(letter)
        if difference(cells[index], shape) > LARGEST_DIFFERENCE:
            raise ValueError(f"The plate letter {letter} has another shape.")

        row, column = divmod(index, COLUMNS)
        place = (column * CELL_WIDTH * SCALE, row * CELL_HEIGHT * SCALE)
        sheet.paste(shape, place)

    paper, letters = (
        Image.new("RGBA", size, (*colour.astype(int).tolist(), 255))
        for colour in (background, ink)
    )
    return Image.composite(letters, paper, sheet)
