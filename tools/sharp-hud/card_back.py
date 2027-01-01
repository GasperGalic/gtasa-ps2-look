import numpy as np
from detail import at_original_size, damaged_places
from icon_shapes import curve
from line_smoothing import gaussian
from picture_types import Pixels, Points
from PIL import Image, ImageDraw

type Ink = tuple[int, int, int]
type Area = tuple[int, int, int, int]

SIDE = 128
CENTRE = SIDE / 2
SCALE = 4
STEPS = 16
WHITE: Ink = (222, 220, 225)
RED: Ink = (202, 4, 4)
PINK: Ink = (222, 170, 173)
DARK_RED: Ink = (189, 8, 0)

RINGS = (
    (6.33, 4.65, 6.2, 5.0, RED),
    (8.63, 7.0, 4.2, 3.4, WHITE),
    (10.37, 7.46, 3.0, 3.0, RED),
)
NET_EDGE = (11.2, 8.33, 2.2, 2.2)
NET_PITCH = 8
NET_HALF_WIDTH = 0.5
RISING_LINES = 3
FALLING_LINES = 2
FRAMES = ((24.4, 19.5, RED), (26.25, 21.1, WHITE), (28.0, 22.2, RED))
OVALS = ((41.6, 30.0, RED), (40.6, 29.0, WHITE))

SHIELD_TOP = 51.1
SHIELD_LEFT = 45.7
SHIELD_SIDE_END = 68.0
SHIELD_TIP = 82.0
SHIELD_MIDDLE = 65.3
SHIELD_LINE = 0.9
LION: Area = (22, 50, 46, 79)
FIGURE: Area = (49, 53, 63, 65)
WHITE_EMBLEMS: tuple[Area, ...] = ((66, 55, 81, 61), (47, 67, 63, 73))
STAR_CENTRE = (72.4, 70.4)
STAR_SIZE = (5.6, 3.9)
STAR_VALLEY = 0.38
STAR_RING = ((6.75, 4.35, RED), (4.9, 3.7, WHITE))

FULL_INK_GREEN = 6
NO_INK_GREEN = 219
FAINTEST_INK = 0.06
TRACE_ROUNDS = 12
TRACE_BLUR = 6.5
TRACE_CONTRAST = 15
TRACE_CORRECTION = 0.6
LARGEST_MEAN_CHANGE = 15


def distances_from_centre() -> tuple[Pixels, Pixels]:
    positions = (np.arange(SIDE * STEPS) + 0.5) / STEPS
    distances = abs(positions - CENTRE)
    return distances[None, :], distances[:, None]


def rounded_box(
    left: float, top: float, corner_width: float, corner_height: float
) -> Pixels:
    across, down = distances_from_centre()
    corner_x = CENTRE - left - corner_width
    corner_y = CENTRE - top - corner_height

    beyond_x = np.maximum(across - corner_x, 0) / corner_width
    beyond_y = np.maximum(down - corner_y, 0) / corner_height

    box: Pixels = beyond_x**2 + beyond_y**2 < 1
    return box


def net() -> Pixels:
    positions = (np.arange(SIDE * STEPS) + 0.5) / STEPS
    sums = positions[:, None] + positions[None, :] - RISING_LINES
    differences = positions[None, :] - positions[:, None] - FALLING_LINES

    def near_line(places: Pixels) -> Pixels:
        half = NET_PITCH / 2
        near: Pixels = abs((places + half) % NET_PITCH - half) < NET_HALF_WIDTH
        return near

    return near_line(sums) | near_line(differences)


def paint(card: Image.Image, places: Pixels, ink: Ink) -> None:
    card.paste(ink, mask=Image.fromarray(places.astype(np.uint8) * 255))


def paint_border(card: Image.Image) -> None:
    for *ring, ink in RINGS:
        paint(card, rounded_box(*ring), ink)

    inside = rounded_box(*NET_EDGE)
    paint(card, inside, PINK)
    paint(card, inside & net(), DARK_RED)


def paint_middle(card: Image.Image) -> None:
    canvas = ImageDraw.Draw(card)

    for left, top, ink in FRAMES:
        edges = (left, top, SIDE - left, SIDE - top)
        canvas.rectangle([edge * STEPS for edge in edges], fill=ink)

    across, down = distances_from_centre()
    for half_width, half_height, ink in OVALS:
        oval = (across / half_width) ** 2 + (down / half_height) ** 2 < 1
        paint(card, oval, ink)


def shield_half(line: float) -> Points:
    left, tip = SHIELD_LEFT + line, SHIELD_TIP - line
    side = curve(
        (left, SHIELD_SIDE_END),
        (left, 76.5 - line),
        (CENTRE - 7, 78.8 - line),
        (CENTRE, tip),
    )
    return [(CENTRE, SHIELD_TOP + line), (left, SHIELD_TOP + line), *side]


def paint_shield(card: Image.Image) -> None:
    canvas = ImageDraw.Draw(card)

    def fill(points: Points, ink: Ink) -> None:
        canvas.polygon([(x * STEPS, y * STEPS) for x, y in points], fill=ink)

    def on_the_right(points: Points) -> Points:
        return [(SIDE - x, y) for x, y in points]

    fill(shield_half(0), RED)
    fill(on_the_right(shield_half(0)), RED)
    fill(
        [
            (SHIELD_LEFT + SHIELD_LINE, SHIELD_TOP + SHIELD_LINE),
            (CENTRE, SHIELD_TOP + SHIELD_LINE),
            (CENTRE, SHIELD_MIDDLE),
            (SHIELD_LEFT + SHIELD_LINE, SHIELD_MIDDLE),
        ],
        WHITE,
    )

    lower = [
        (x, max(y, SHIELD_MIDDLE + SHIELD_LINE / 2))
        for x, y in on_the_right(shield_half(SHIELD_LINE))
    ]
    fill(lower, WHITE)


def ink_amount(original: Image.Image) -> Pixels:
    green = np.asarray(original.convert("RGB"))[..., 1].astype(np.float32)
    amount = (NO_INK_GREEN - green) / (NO_INK_GREEN - FULL_INK_GREEN)

    amount = amount.clip(0, 1)
    amount[amount < FAINTEST_INK] = 0
    return amount


def enlarged(layer: Pixels) -> Pixels:
    height, width = layer.shape
    large = Image.fromarray(layer.astype(np.float32)).resize(
        (width * STEPS, height * STEPS), Image.Resampling.BICUBIC
    )
    return np.asarray(large)


def traced(amount: Pixels) -> Pixels:
    height, width = amount.shape
    field = enlarged(amount)

    for _ in range(TRACE_ROUNDS):
        smooth = gaussian(field, TRACE_BLUR)
        shape: Pixels = 1 / (1 + np.exp((0.5 - smooth) * TRACE_CONTRAST))

        small = shape.reshape(height, STEPS, width, STEPS).mean((1, 3))
        correction = enlarged(amount - small) * TRACE_CORRECTION
        field = (field + correction).clip(-1, 2).astype(np.float32)

    return shape


def paint_shape(card: Image.Image, shape: Pixels, area: Area, ink: Ink) -> None:
    left, top, right, bottom = (edge * STEPS for edge in area)
    mask = Image.fromarray((shape * 255).round().astype(np.uint8))
    card.paste(ink, (left, top, right, bottom), mask)


def part(layer: Pixels, area: Area) -> Pixels:
    left, top, right, bottom = area
    return layer[top:bottom, left:right]


def inside_oval() -> Pixels:
    distances = abs(np.arange(SIDE) + 0.5 - CENTRE)
    half_width, half_height, _ = OVALS[-1]

    across = (distances[None, :] + 0.5) / half_width
    down = (distances[:, None] + 0.5) / half_height

    inside: Pixels = across**2 + down**2 < 1
    return inside


def paint_lions(card: Image.Image, amount: Pixels) -> None:
    left, top, right, bottom = LION
    other_lion = (SIDE - right, top, SIDE - left, bottom)

    amount = np.where(inside_oval(), amount, 0)
    both = (part(amount, LION) + part(amount[:, ::-1], LION)) / 2
    shape = traced(both)

    paint_shape(card, shape, LION, RED)
    paint_shape(card, shape[:, ::-1], other_lion, RED)


def paint_emblem(
    card: Image.Image, amount: Pixels, area: Area, ink: Ink
) -> None:
    left, top, right, bottom = area
    surroundings = 0 if ink == RED else 1
    small = np.pad(part(amount, area), 1, constant_values=surroundings)

    shape = traced(small)
    if ink == WHITE:
        shape = 1 - shape

    larger_area = (left - 1, top - 1, right + 1, bottom + 1)
    paint_shape(card, shape, larger_area, ink)


def paint_star(card: Image.Image) -> None:
    canvas = ImageDraw.Draw(card)
    x, y = STAR_CENTRE

    for width, height, ink in STAR_RING:
        edges = (x - width, y - height, x + width, y + height)
        canvas.ellipse([edge * STEPS for edge in edges], fill=ink)

    corners = []
    for corner in range(10):
        angle = corner * np.pi / 5
        reach = STAR_VALLEY if corner % 2 else 1
        across = x + reach * STAR_SIZE[0] * np.sin(angle)
        down = y - reach * STAR_SIZE[1] * np.cos(angle)
        corners.append((across * STEPS, down * STEPS))

    canvas.polygon(corners, fill=RED)


def draw_card_back(original: Image.Image) -> Image.Image:
    card = Image.new("RGB", (SIDE * STEPS,) * 2, WHITE)
    amount = ink_amount(original)

    paint_border(card)
    paint_middle(card)
    paint_lions(card, amount)
    paint_shield(card)

    paint_emblem(card, amount, FIGURE, RED)
    for area in WHITE_EMBLEMS:
        paint_emblem(card, amount, area, WHITE)

    paint_star(card)

    return card.reduce(STEPS // SCALE)


def is_standard_card_back(original: Image.Image) -> bool:
    if original.size != (SIDE, SIDE):
        return False

    colours = np.asarray(original.convert("RGB")).astype(np.float32)
    drawing = at_original_size(np.asarray(draw_card_back(original)), colours)

    has_same_colours = abs(drawing - colours).mean() < LARGEST_MEAN_CHANGE
    return bool(has_same_colours and not damaged_places(drawing, colours).any())
