from collections.abc import Iterator

from picture_types import Colour, Point, Points
from PIL import Image, ImageDraw

UNITS = 16
SIZE = 128
SUPERSAMPLE = 8
SCALE = SIZE * SUPERSAMPLE / UNITS
BLACK = (0, 0, 0, 255)
WHITE = (255, 255, 255, 255)
RED = (181, 24, 24, 255)
CURVE_STEPS = 60


def curve(
    start: Point, control_a: Point, control_b: Point, end: Point
) -> Iterator[Point]:
    for step in range(CURVE_STEPS + 1):
        t = step / CURVE_STEPS
        weights = (
            (1 - t) ** 3,
            3 * t * (1 - t) ** 2,
            3 * t * t * (1 - t),
            t**3,
        )

        controls = (start, control_a, control_b, end)
        weighted = list(zip(weights, controls, strict=True))

        yield (
            sum(w * p[0] for w, p in weighted),
            sum(w * p[1] for w, p in weighted),
        )


def mirrored(points: Points) -> Points:
    points = list(points)
    return points + [(UNITS - x, y) for x, y in reversed(points)]


def turned(points: Points, quarter_turns: int) -> Points:
    centre = UNITS / 2

    for _ in range(quarter_turns):
        points = [
            (centre - (y - centre), centre + (x - centre)) for x, y in points
        ]

    return points


class Drawing:
    def __init__(self, size: int = SIZE) -> None:
        self.scale = size * SUPERSAMPLE / UNITS
        self.image = Image.new("RGBA", (size * SUPERSAMPLE,) * 2, (0, 0, 0, 0))
        self.canvas = ImageDraw.Draw(self.image)

    def shape(self, points: Points, colour: Colour) -> None:
        self.canvas.polygon(
            [(x * self.scale, y * self.scale) for x, y in points], fill=colour
        )

    def circle(self, x: float, y: float, radius: float, colour: Colour) -> None:
        self.canvas.ellipse(
            [
                v * self.scale
                for v in (x - radius, y - radius, x + radius, y + radius)
            ],
            fill=colour,
        )

    def finish(self) -> Image.Image:
        return self.image.reduce(SUPERSAMPLE)


def teardrop(
    top: float, bottom: float, half_width: float, widest: float
) -> Points:
    side = list(
        curve(
            (8, top),
            (8 - half_width * 0.25, top + (widest - top) * 0.35),
            (8 - half_width, widest - (widest - top) * 0.4),
            (8 - half_width, widest),
        )
    )

    base = list(
        curve(
            (8 - half_width, widest),
            (8 - half_width, widest + (bottom - widest) * 0.6),
            (8 - half_width * 0.55, bottom),
            (8, bottom),
        )
    )

    return mirrored(side + base)


def player() -> Image.Image:
    drawing = Drawing()
    drawing.shape(teardrop(0.1, 15.9, 5.9, 10.2), BLACK)
    drawing.shape(teardrop(3.0, 14.1, 3.8, 9.9), WHITE)
    return drawing.finish()


def north() -> Image.Image:
    drawing = Drawing()
    drawing.circle(8, 8, 7.8, BLACK)

    drawing.shape(
        [
            (4, 4),
            (6, 4),
            (10, 9.3),
            (10, 4),
            (12, 4),
            (12, 12),
            (10, 12),
            (6, 6.7),
            (6, 12),
            (4, 12),
        ],
        WHITE,
    )

    return drawing.finish()


def waypoint() -> Image.Image:
    drawing = Drawing()
    drawing.circle(8, 8, 7.9, BLACK)

    petal = mirrored(
        list(curve((8, 0.9), (6.6, 1.1), (6.2, 2.6), (6.1, 4.0)))
        + list(curve((6.1, 4.0), (6.0, 5.2), (5.6, 5.6), (5.2, 6.0)))
        + [(5.2, 8)]
    )

    for quarter_turns in range(4):
        drawing.shape(turned(petal, quarter_turns), RED)

    drawing.circle(8, 8, 2.0, BLACK)
    return drawing.finish()


def border_quarter(size: int, outer: float, inner: float) -> Image.Image:
    drawing = Drawing(size)
    drawing.circle(UNITS, UNITS, outer, BLACK)
    drawing.circle(UNITS, UNITS, inner, (0, 0, 0, 0))
    return drawing.finish()
