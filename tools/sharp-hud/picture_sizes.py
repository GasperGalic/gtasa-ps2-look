from PIL import Image

BLOCK = 4


def sizes_down_to_one_pixel(width: int, height: int) -> list[tuple[int, int]]:
    steps = max(width, height).bit_length()
    return [(max(1, width >> n), max(1, height >> n)) for n in range(steps)]


def filled_to_blocks(image: Image.Image) -> Image.Image:
    width, height = (max(BLOCK, side) for side in image.size)
    if (width, height) == image.size:
        return image

    return image.resize((width, height), Image.Resampling.NEAREST)
