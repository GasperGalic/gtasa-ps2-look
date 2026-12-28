from collections.abc import Sequence

from picture_types import Colour, Point, Points
from PIL import Image, ImageDraw

UNITS = 64
SIZE = 256
SUPERSAMPLE = 6
SCALE = SIZE * SUPERSAMPLE / UNITS
OUTLINE_WIDTH = 3.0
CURVE_STEPS = 30
BLACK = (0, 0, 0, 255)
LIGHT = (228, 228, 228, 255)
FRAME_OUTER = (2, 5, 61, 59)
FRAME_INNER = (6, 9, 57, 55)
FRAME_OUTER_RADIUS = 9
FRAME_INNER_RADIUS = 5


def bend(start: Point, control: Point, end: Point) -> list[Point]:
    def between(axis: int, t: float) -> float:
        a, b, c = start[axis], control[axis], end[axis]
        return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c

    steps = [i / CURVE_STEPS for i in range(CURVE_STEPS + 1)]
    return [(between(0, t), between(1, t)) for t in steps]


class WeaponDrawing:
    def __init__(self) -> None:
        self.image = Image.new("RGBA", (SIZE * SUPERSAMPLE,) * 2, (0, 0, 0, 0))
        self.canvas = ImageDraw.Draw(self.image)
        self.canvas.rounded_rectangle(
            [v * SCALE for v in FRAME_OUTER],
            FRAME_OUTER_RADIUS * SCALE,
            fill=BLACK,
        )
        self.canvas.rounded_rectangle(
            [v * SCALE for v in FRAME_INNER],
            FRAME_INNER_RADIUS * SCALE,
            fill=(0, 0, 0, 0),
        )

    def polygon(self, points: Points, colour: Colour) -> None:
        self.canvas.polygon(
            [(x * SCALE, y * SCALE) for x, y in points], fill=colour
        )

    def disc(self, x: float, y: float, radius: float, colour: Colour) -> None:
        self.canvas.ellipse(
            [
                v * SCALE
                for v in (x - radius, y - radius, x + radius, y + radius)
            ],
            fill=colour,
        )

    def outline(self, points: Points) -> None:
        self.polygon(points, BLACK)

        closed = [(x * SCALE, y * SCALE) for x, y in [*points, points[0]]]
        self.canvas.line(
            closed, fill=BLACK, width=int(2 * OUTLINE_WIDTH * SCALE)
        )

        for x, y in points:
            self.disc(x, y, OUTLINE_WIDTH, BLACK)

    def finish(self) -> Image.Image:
        return self.image.reduce(SUPERSAMPLE)


def draw(
    light_parts: Sequence[Points],
    dark_areas: Sequence[Points] = (),
    dark_details: Sequence[Points] = (),
    holes: Sequence[tuple[float, float, float]] = (),
) -> Image.Image:
    drawing = WeaponDrawing()

    for area in dark_areas:
        drawing.polygon(area, BLACK)

    for part in light_parts:
        drawing.outline(part)

    for part in light_parts:
        drawing.polygon(part, LIGHT)

    for detail in dark_details:
        drawing.polygon(detail, BLACK)

    for x, y, radius in holes:
        drawing.disc(x, y, radius, BLACK)

    return drawing.finish()


def pistol() -> Image.Image:
    rear_top_edge = [(5.2, 23.4), (5.2, 21.9), (26.8, 16.9), (26.8, 18.4)]
    front_top_edge = [(35, 15.6), (59, 9.8), (59, 11.5), (35, 17.3)]
    slide_rear = [
        (5.2, 25.3),
        (12.3, 23.6),
        (10.4, 29.4),
        (6.2, 30.4),
        (5.2, 28.6),
    ]

    first_ridge = [(14.6, 23.1), (16.3, 22.7), (14.3, 28.4), (12.6, 28.8)]
    second_ridge = [(18.2, 22.2), (19.9, 21.8), (17.9, 27.5), (16.2, 27.9)]
    slide = [
        (21.9, 21.4),
        (26.2, 20.5),
        (27.4, 22),
        (36.6, 19.7),
        (37.2, 18),
        (55, 13.7),
        (60, 13.7),
        (60.6, 17.2),
        (20, 27.4),
    ]

    body = [(8, 31.2), (61, 18.6), (61, 20.9), (27, 29.2)]
    grip = [
        *body[:1],
        (27, 26.8),
        (26.4, 33),
        *bend((26.4, 33), (27.1, 37), (27, 43)),
        *bend((26.8, 50.5), (26.6, 55), (22, 56)),
        (11, 58.3),
        *bend((9.5, 58.3), (7.9, 58.3), (7.9, 56)),
        *bend((7.9, 50), (8.4, 47), (11.2, 38)),
        *bend((11.2, 38), (12, 33.5), (8, 32.4)),
    ]

    grip_panel = [
        (14.4, 32.3),
        (24.8, 32.3),
        *bend((24.8, 32.3), (25, 38), (24.6, 46)),
        *bend((24.4, 49), (24.2, 51.8), (21.5, 52.4)),
        (12.6, 54.4),
        *bend((12.2, 54.4), (11.1, 54.4), (11.1, 53)),
        *bend((11.1, 49), (11.6, 46.5), (13.4, 39)),
        (13.9, 36),
    ]

    trigger = [
        (29.6, 31),
        (32.2, 30.6),
        *bend((32.2, 30.6), (32, 32.4), (33.2, 33.6)),
        (30.4, 33.2),
    ]
    trigger_guard = [
        (38.1, 28.9),
        (40.3, 28.4),
        *bend((40.3, 30), (40.2, 36), (31, 36.2)),
        (29, 36.2),
        (29, 34.4),
        (31, 34.4),
        *bend((31, 34.4), (38.1, 34.4), (38.1, 30)),
    ]

    trigger_shadow = [(26, 29), (42, 26), (41, 37), (30, 40), (26, 42)]
    ejection_port = [(22, 14.9), (40, 11.4), (40, 18), (26, 22)]

    return draw(
        [
            rear_top_edge,
            front_top_edge,
            slide_rear,
            first_ridge,
            second_ridge,
            slide,
            grip,
            body,
            trigger,
            trigger_guard,
        ],
        [trigger_shadow, ejection_port],
        [grip_panel],
    )


def assault_rifle() -> Image.Image:
    stock_top = [
        (22, 22.8),
        (24.1, 24.2),
        (22.6, 26.5),
        (18, 27.6),
        (8.8, 33.5),
        (5, 35.9),
        (2, 37.1),
        (2, 35.5),
        (4.4, 33.2),
    ]
    receiver = [
        (25, 26.8),
        (26.7, 28.2),
        (25.4, 30.2),
        (9, 39.8),
        (5.6, 41.1),
        (3, 41.1),
        (2, 39.7),
        (21.2, 28.2),
    ]

    handle = [
        (8.2, 42.3),
        (11, 41),
        (11.1, 45.6),
        (12, 47.4),
        (12, 52),
        (11.2, 53),
        (7.2, 53),
        (7.1, 48.2),
        (5.6, 45.6),
        (5.6, 43.6),
    ]

    front_body = [
        (27, 25.4),
        (32.4, 21.4),
        (36.4, 20.6),
        (37.2, 18.9),
        (43.2, 15.9),
        (44.8, 16.1),
        (45.8, 19.2),
        (34.6, 25.4),
        (32.4, 29.6),
        (29.4, 30),
        (27, 27.2),
    ]

    gas_tube = [
        (33, 17.2),
        (40.2, 12.3),
        (42.2, 12.3),
        (42.9, 14.6),
        (35.2, 19),
        (33, 19),
    ]

    barrel_top = [
        (44.3, 12.9),
        (47.6, 10.1),
        (51.2, 10.1),
        (52.6, 11.3),
        (56.9, 10.9),
        (56.9, 12.6),
        (52.8, 15),
        (51, 13.4),
        (49.7, 11.7),
        (47.9, 11.7),
        (45.3, 13.6),
    ]

    barrel_clip = [
        (46.2, 15.2),
        (49.3, 13.6),
        (50.4, 15.8),
        (49.2, 17.5),
        (47.3, 18),
    ]

    muzzle = [(57.2, 9.5), (62, 7.6), (62, 9.8), (58.2, 11.2)]
    front_sight = [(58, 2.1), (59.1, 2.1), (60.4, 6.7), (59.2, 7)]

    magazine = [
        (23, 36.4),
        (26, 33.8),
        *bend((26, 33.8), (32.4, 40.6), (40, 42)),
        (40, 46),
        *bend((40, 46), (29.6, 43.8), (23, 36.4)),
    ]

    magazine_upper_rib = bend((27, 31.9), (33, 37.6), (40, 38.7)) + bend(
        (40, 40.1), (32.4, 38.8), (27, 33.6)
    )
    magazine_lower_rib = bend((20, 36.8), (28, 45.2), (40, 47.4)) + bend(
        (40, 48.9), (27.2, 46.6), (20, 38.4)
    )

    shadows: list[Points] = [
        [(20, 37), (27, 32), (40, 39), (40, 49), (30, 46)],
        [(13, 37), (28, 28), (33, 31), (38, 38), (24, 40), (12, 44)],
        [
            (21, 23),
            (28, 16.5),
            (34, 16),
            (41, 12),
            (46, 12),
            (46, 17),
            (28, 28),
        ],
        [(44, 12), (57, 9), (59, 12), (50, 17)],
    ]

    return draw(
        [
            stock_top,
            receiver,
            handle,
            front_body,
            gas_tube,
            barrel_top,
            barrel_clip,
            muzzle,
            front_sight,
            magazine,
            magazine_upper_rib,
            magazine_lower_rib,
        ],
        shadows,
    )


def machine_pistol() -> Image.Image:
    top_cover = [
        (10, 28.3),
        (14, 25.9),
        (28.4, 21.9),
        (30, 21.9),
        (30, 23.3),
        (19.8, 26.6),
        (19.8, 28.9),
        (16, 30),
        (12.4, 29.8),
    ]
    bolt_strip = [(20.6, 28.1), (33, 24), (35, 24), (35, 25), (20.6, 29.6)]

    rear_knob = [
        (6.1, 30.6),
        (7.6, 28.9),
        (9.2, 28.3),
        (10.8, 30.2),
        (13.2, 31.4),
        (11, 33.3),
        (8.4, 34.4),
        (6.1, 33),
    ]

    grip = [
        (8, 35.3),
        (13, 33.2),
        (40, 24),
        (42, 24),
        (42.2, 25.8),
        (48.3, 32.4),
        (48.3, 34.2),
        (47, 35),
        (42.8, 35),
        (37, 28.2),
        (34.8, 28.2),
        (24.7, 32),
        *bend((24.7, 32), (24.6, 35.8), (26.4, 38)),
        *bend((26.4, 38), (27.8, 46), (31, 51.8)),
        (29.4, 53.2),
        (33, 53),
        (33.9, 54.2),
        *bend((33.9, 54.2), (32, 58), (24, 58)),
        *bend((21, 58), (18, 58), (18, 55)),
        *bend((18, 52), (17.6, 42), (12.6, 39.4)),
        (8.2, 38),
    ]

    rear_sight = [(31, 18.2), (33, 18.2), (34, 20.4), (34, 23.1), (31, 23.1)]

    barrel = [
        (36, 20.4),
        (53.4, 14.3),
        (55.2, 14.3),
        (57.7, 20.6),
        (56.8, 22),
        (47.4, 25.7),
        (45.4, 25.2),
        (43.4, 22.2),
        (36, 24),
    ]

    muzzle = [(58, 14.7), (59.2, 14.3), (60.4, 17.3), (59.4, 18.2)]

    trigger = [(28.2, 33), (29.3, 33), (30.2, 35.2), (28.8, 35.8)]
    trigger_guard = [
        (28, 38),
        (34.4, 35),
        (35.8, 35.2),
        (35.5, 36.6),
        (31, 39),
        (28.2, 39),
    ]

    magazine = [
        (45.2, 37.4),
        (49.4, 36),
        (59, 48.4),
        (59, 51),
        (56.6, 52),
        (46, 39.6),
    ]

    shadows = [
        [(24, 31), (37, 28), (45, 37), (46, 41), (30, 41), (26, 38)],
        [(28, 21), (36, 19), (40, 26), (28, 27)],
    ]

    return draw(
        [
            top_cover,
            bolt_strip,
            rear_knob,
            grip,
            rear_sight,
            barrel,
            muzzle,
            trigger,
            trigger_guard,
            magazine,
        ],
        shadows,
        holes=[(45, 21.2, 1.1), (49, 19.8, 1.1), (53, 18.4, 1.1)],
    )


REDRAWN_WEAPONS = {
    "colt45icon": pistol,
    "ak47icon": assault_rifle,
    "tec9icon": machine_pistol,
}
