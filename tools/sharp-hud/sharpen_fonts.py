import sys
from pathlib import Path

import numpy as np
from line_smoothing import smooth_along_lines
from PIL import Image
from sharpen_hud_icons import build_dictionary, native_texture, steepen
from txd_read import picture, textures

FONT_SCALE = 4
FONT_MIP_LEVELS = 3
SOLID_SHARE = 0.95


def enlarge_lettering(image: Image.Image) -> Image.Image:
    pixels = np.asarray(image).astype(np.float32)
    strongest = pixels[..., 3].max()
    fill = np.median(
        pixels[pixels[..., 3] >= SOLID_SHARE * strongest][:, :3], axis=0
    )

    size = (image.width * FONT_SCALE, image.height * FONT_SCALE)
    opacity = np.asarray(
        Image.fromarray(pixels[..., 3] / strongest).resize(
            size, Image.Resampling.BICUBIC
        )
    )

    opacity = steepen(smooth_along_lines(opacity, FONT_SCALE)) * strongest
    colour = np.broadcast_to(fill, (*opacity.shape, 3))

    return Image.fromarray(
        np.dstack([colour, opacity]).round().astype(np.uint8)
    )


source, target = sys.argv[1:3]
sheets = [
    native_texture(
        font["name"], enlarge_lettering(picture(font)), FONT_MIP_LEVELS
    )
    for font in textures(source)
]
Path(target).write_bytes(build_dictionary(sheets))
