import sys
import tempfile
from pathlib import Path

import numpy as np
from extract_from_archive import read_dictionaries
from file_names import checked_file_name
from line_smoothing import smooth_along_lines
from picture_types import Pixels
from PIL import Image
from sharpen_hud_icons import build_dictionary, native_texture
from txd_read import picture, textures

SCALE = 4
EDGE_CONTRAST = 1.3
FAINTEST_PAINT = 0.001


def enlarge(layer: Pixels) -> Pixels:
    size = (layer.shape[1] * SCALE, layer.shape[0] * SCALE)
    image = Image.fromarray(layer.astype(np.float32))
    return np.asarray(image.resize(size, Image.Resampling.BICUBIC))


def sharp_paint(opacity: Pixels) -> Pixels:
    strongest = opacity.max()
    smooth = smooth_along_lines(enlarge(opacity), SCALE) / strongest

    steeper = (smooth - 0.5) * EDGE_CONTRAST + 0.5
    paint: Pixels = np.clip(steeper, 0, 1) * strongest
    return paint


def paint_colours(colours: Pixels, opacity: Pixels) -> Pixels:
    weight = np.maximum(opacity, FAINTEST_PAINT)
    total = enlarge(weight).clip(FAINTEST_PAINT)

    channels = [enlarge(colours[..., i] * weight) / total for i in range(3)]
    return np.dstack(channels)


def sharp_tag(tag: Image.Image) -> Image.Image:
    pixels = np.asarray(tag).astype(np.float32)
    colours, opacity = pixels[..., :3], pixels[..., 3] / 255

    result = np.dstack(
        [paint_colours(colours, opacity), sharp_paint(opacity) * 255]
    )
    return Image.fromarray(result.round().clip(0, 255).astype(np.uint8))


def sharpen(dictionary: Path) -> bytes:
    return build_dictionary(
        [
            native_texture(texture["name"], sharp_tag(picture(texture)))
            for texture in textures(dictionary)
        ]
    )


def main() -> None:
    archive, target = map(Path, sys.argv[1:3])
    target.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as folder:
        for name, data in read_dictionaries(str(archive)):
            if name.startswith("tags"):
                source = Path(folder, checked_file_name(name))
                source.write_bytes(data)
                (target / name).write_bytes(sharpen(source))


if __name__ == "__main__":
    main()
