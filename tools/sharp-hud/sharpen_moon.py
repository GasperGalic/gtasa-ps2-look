import sys
from pathlib import Path

import numpy as np
from picture_types import Pixels
from PIL import Image, ImageFilter
from sharpen_hud_icons import (
    build_dictionary,
    native_texture,
    original_chunks,
    texture_with_copies,
)
from sharpen_menu_pictures import FAITHFUL_MODEL, enlarge
from sign_letters import sign_letter_copies
from txd_read import picture, textures

SIDE = 512
SUPERSAMPLE = 4
MOON = "coronamoon"
MOON_SIDE = 64
MOON_CIRCLE = (32.3, 31.9, 31.7)
MOON_RIM = 1.5
RIM_SHARPNESS = 2
NEW_DETAIL_SHARE = 0.5
PHASE_SHADOW = "lunar"
SIGN_LETTERS = "roadsignfont"
SHADOW_SIDE = 32
SHADOW_CIRCLE = (15.9, 16.4, 14.7)
SHADOW_EDGE_BLUR = 0.6


def circle(centre_x: float, centre_y: float, radius: float) -> Pixels:
    side = SIDE * SUPERSAMPLE
    y, x = (np.mgrid[:side, :side] + 0.5) / side
    inside = np.hypot(x - centre_x, y - centre_y) <= radius

    shape = Image.fromarray(inside.astype(np.uint8) * 255)
    return np.asarray(shape.reduce(SUPERSAMPLE)).astype(np.float32) / 255


def without_dark_rim(moon: Image.Image) -> Image.Image:
    centre_x, centre_y, radius = MOON_CIRCLE
    colours = np.asarray(moon).copy()

    y, x = np.mgrid[:MOON_SIDE, :MOON_SIDE] + 0.5
    clean = np.hypot(x - centre_x, y - centre_y) <= radius - MOON_RIM

    gaps = np.argwhere(~clean)[:, None] - np.argwhere(clean)[None]
    closeness = 1.0 / np.square(gaps).sum(axis=-1) ** RIM_SHARPNESS
    shares = closeness / closeness.sum(axis=1, keepdims=True)

    colours[~clean] = (shares @ colours[clean]).round()
    return Image.fromarray(colours)


def sharp_moon(moon: Image.Image, enlarger: Path) -> Image.Image:
    surface = without_dark_rim(moon.convert("RGB"))

    detailed, soft = (
        image.resize((SIDE, SIDE), Image.Resampling.BICUBIC)
        for image in (
            enlarge({MOON: surface}, enlarger, FAITHFUL_MODEL)[MOON],
            surface,
        )
    )

    large = Image.blend(soft, detailed, NEW_DETAIL_SHARE)

    centre_x, centre_y, radius = (value / MOON_SIDE for value in MOON_CIRCLE)
    inside = circle(centre_x, centre_y, radius)

    colours = np.asarray(large) * inside[..., None]
    result = Image.fromarray(colours.round().astype(np.uint8))
    result.putalpha(255)

    return result


def sharp_shadow() -> Image.Image:
    centre_x, centre_y, radius = (
        value / SHADOW_SIDE for value in SHADOW_CIRCLE
    )

    inside = circle(centre_x, centre_y, radius) * 255
    blur = ImageFilter.GaussianBlur(SHADOW_EDGE_BLUR * SIDE / SHADOW_SIDE)
    soft = Image.fromarray(inside.round().astype(np.uint8)).filter(blur)

    pixels = np.zeros((SIDE, SIDE, 4), np.uint8)
    pixels[..., 3] = 255 - np.asarray(soft)

    return Image.fromarray(pixels)


def sharpen(source: Path, enlarger: Path) -> bytes:
    body = []

    for texture, original in zip(
        textures(source), original_chunks(source), strict=True
    ):
        name = texture["name"]
        if name == MOON:
            moon = sharp_moon(picture(texture), enlarger)
            body.append(native_texture(name, moon))
        elif name == PHASE_SHADOW:
            body.append(native_texture(name, sharp_shadow()))
        elif name == SIGN_LETTERS:
            copies = sign_letter_copies(picture(texture))
            body.append(texture_with_copies(name, copies))
        else:
            body.append(original)

    return build_dictionary(body)


def main() -> None:
    source, enlarger, target = map(Path, sys.argv[1:4])
    target.write_bytes(sharpen(source, enlarger.resolve()))


if __name__ == "__main__":
    main()
