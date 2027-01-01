import numpy as np
from detail import at_original_size, damaged_places
from dxt1 import compress, decoded
from line_smoothing import smooth_along_lines
from picture_types import Pixels
from PIL import Image, ImageDraw, ImageFilter

STROKE_REACH = 1.0
EDGE_CONTRAST = 1.6
BRIGHT_SHARE = 95
DARKEST_LETTER = 0.3
FAINTEST = 0.01
LOGO_BORDER_BLUR = 0.75

type Area = tuple[int, int, int, int]

SMALL_TEXT: dict[str, list[Area]] = {
    "eax": [(150, 284, 362, 306), (346, 178, 360, 190)],
    "loadsc0": [(0, 330, 512, 512)],
    "title_pc_EU": [(0, 752, 1024, 1024)],
    "title_pc_US": [(0, 752, 1024, 1024)],
}
SMALL_LOGOS: dict[str, list[Area]] = {
    "bar1_o": [(26, 18, 36, 28)],
    "bar2_o": [(26, 8, 36, 18), (26, 28, 36, 38)],
}


def sharp_letters(brightness: Pixels, scale: int) -> Pixels:
    letters = brightness[brightness > DARKEST_LETTER]
    brightest = np.percentile(letters, BRIGHT_SHARE)
    smooth = smooth_along_lines(brightness, scale, STROKE_REACH) / brightest

    steeper = (smooth - 0.5) * EDGE_CONTRAST + 0.5
    result: Pixels = np.clip(steeper, 0, 1) * brightest
    return result


def enlarge_text(text: Image.Image, scale: int) -> Image.Image:
    size = (text.width * scale, text.height * scale)
    large = text.resize(size, Image.Resampling.BICUBIC)
    colours = np.asarray(large).astype(np.float32) / 255

    brightness = colours.max(2)
    change = sharp_letters(brightness, scale) / brightness.clip(FAINTEST)

    result = (colours * change[..., None]).clip(0, 1) * 255
    return Image.fromarray(result.round().astype(np.uint8))


def smooth_original(image: Image.Image, scale: int) -> Image.Image:
    size = (image.width * scale, image.height * scale)
    large = image.convert("RGB").resize(size, Image.Resampling.BICUBIC)
    colours = np.asarray(large).astype(np.float32) / 255

    layers = [
        smooth_along_lines(colours[..., channel], scale, STROKE_REACH)
        for channel in range(3)
    ]

    result = np.stack(layers, 2).clip(0, 1) * 255
    return Image.fromarray(result.round().astype(np.uint8))


def paste_original(
    enlarged: Image.Image, original: Image.Image, mask: Image.Image
) -> None:
    scale = enlarged.width // original.width
    blur = ImageFilter.GaussianBlur(LOGO_BORDER_BLUR * scale)

    enlarged.paste(smooth_original(original, scale), mask=mask.filter(blur))


def restore_small_logos(
    name: str, enlarged: Image.Image, original: Image.Image
) -> None:
    areas = SMALL_LOGOS.get(name, [])
    if not areas:
        return

    scale = enlarged.width // original.width
    mask = Image.new("L", enlarged.size)
    canvas = ImageDraw.Draw(mask)

    for left, top, right, bottom in areas:
        inside = (right * scale - 1, bottom * scale - 1)
        canvas.rectangle((left * scale, top * scale, *inside), fill=255)

    paste_original(enlarged, original, mask)


def restore_damaged_detail(
    enlarged: Image.Image, original: Image.Image, shown: Image.Image
) -> None:
    wanted, large = (
        np.asarray(image.convert("RGB")).astype(np.float32)
        for image in (original, shown)
    )

    places = damaged_places(at_original_size(large, wanted), wanted)
    if not places.any():
        return

    small_mask = Image.fromarray(places.astype(np.uint8) * 255)
    mask = small_mask.resize(enlarged.size, Image.Resampling.NEAREST)
    paste_original(enlarged, original, mask)


def restore_compressed_detail(
    enlarged: Image.Image, original: Image.Image
) -> None:
    stored = decoded(enlarged.size, compress(enlarged))
    restore_damaged_detail(enlarged, original, stored)


def restore_small_text(
    name: str, enlarged: Image.Image, original: Image.Image
) -> None:
    scale = enlarged.width // original.width

    for area in SMALL_TEXT.get(name, []):
        text = original.convert("RGB").crop(area)
        position = (area[0] * scale, area[1] * scale)
        enlarged.paste(enlarge_text(text, scale), position)

    restore_small_logos(name, enlarged, original)
    restore_damaged_detail(enlarged, original, enlarged)
