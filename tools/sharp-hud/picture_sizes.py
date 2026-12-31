import numpy as np
from PIL import Image

BLOCK = 4


def sizes_down_to_one_pixel(width: int, height: int) -> list[tuple[int, int]]:
    steps = max(width, height).bit_length()
    return [(max(1, width >> n), max(1, height >> n)) for n in range(steps)]


def filled_to_blocks(image: Image.Image) -> Image.Image:
    missing = [max(0, BLOCK - side) for side in (image.height, image.width)]
    if not any(missing):
        return image

    edges = [(0, count) for count in missing] + [(0, 0)]
    return Image.fromarray(np.pad(np.asarray(image), edges, "edge"))
