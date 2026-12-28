import numpy as np
from picture_types import Colour, Pixels
from PIL import Image, ImageDraw, ImageFilter

UNITS = 64
ORIGINAL_ICON_SIZE = (UNITS, UNITS)
SIZE = 256
SUPERSAMPLE = 6
SCALE = SIZE * SUPERSAMPLE / UNITS
OUTER = (2, 5, 61, 59)
INNER = (6, 9, 57, 55)
OUTER_RADIUS = 11
INNER_RADIUS = 6.5
BLACK = (0, 0, 0, 255)
CLEAR = (0, 0, 0, 0)
LIGHT = 60
FRAME_MARGIN = 1
WEAPON_REACH = 2


def draw_box(
    canvas: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    radius: float,
    colour: Colour,
) -> None:
    left, top, right, bottom = (int(v * SCALE) for v in box)

    canvas.rounded_rectangle(
        (left, top, right - 1, bottom - 1), radius * SCALE, fill=colour
    )


def large_frame() -> Image.Image:
    image = Image.new("RGBA", (SIZE * SUPERSAMPLE,) * 2, CLEAR)
    canvas = ImageDraw.Draw(image)

    draw_box(canvas, OUTER, OUTER_RADIUS, BLACK)
    draw_box(canvas, INNER, INNER_RADIUS, CLEAR)

    return image


def frame() -> Image.Image:
    return large_frame().reduce(SUPERSAMPLE)


def grown(area: Pixels, distance: int) -> Pixels:
    image = Image.fromarray(area).convert("L")
    return np.asarray(image.filter(ImageFilter.MaxFilter(2 * distance + 1))) > 0


def weapon_pixels(pixels: Pixels) -> Pixels:
    small_frame = np.asarray(frame().reduce(SIZE // UNITS))
    frame_area = grown(small_frame[..., 3] > 0, FRAME_MARGIN)

    visible = pixels[..., 3] >= 128
    light = pixels[..., :3].max(2) > LIGHT

    return visible & (light | ~frame_area)


def without_frame(image: Image.Image) -> Image.Image:
    pixels = np.array(image)
    near_weapon = grown(weapon_pixels(pixels), WEAPON_REACH)

    pixels[~near_weapon, 3] = 0
    return Image.fromarray(pixels)


def with_frame(weapon: Image.Image) -> Image.Image:
    pixels = np.array(weapon)

    pixels[..., 3] = np.maximum(pixels[..., 3], np.asarray(frame())[..., 3])
    return Image.fromarray(pixels)
