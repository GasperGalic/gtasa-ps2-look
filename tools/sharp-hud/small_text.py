import numpy as np
from line_smoothing import smooth_along_lines
from picture_types import Pixels
from PIL import Image

STROKE_REACH = 1.0
EDGE_CONTRAST = 1.6
BRIGHT_SHARE = 95
DARKEST_LETTER = 0.3
FAINTEST = 0.01

type Area = tuple[int, int, int, int]

SMALL_TEXT: dict[str, list[Area]] = {
    "eax": [(150, 284, 362, 306), (346, 178, 360, 190)],
    "loadsc0": [(0, 330, 512, 512)],
    "title_pc_EU": [(0, 752, 1024, 1024)],
    "title_pc_US": [(0, 752, 1024, 1024)],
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


def restore_small_text(
    name: str, enlarged: Image.Image, original: Image.Image
) -> None:
    scale = enlarged.width // original.width

    for area in SMALL_TEXT.get(name, []):
        text = original.convert("RGB").crop(area)
        position = (area[0] * scale, area[1] * scale)
        enlarged.paste(enlarge_text(text, scale), position)
