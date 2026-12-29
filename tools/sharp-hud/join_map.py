import io
import math
import struct
import sys
from pathlib import Path

from dxt1 import dds_file
from PIL import Image

TILES_PER_SIDE = 12
PIXELS_PER_BYTE = 2
HEADER = 144


def decode(path: Path) -> Image.Image:
    data = path.read_bytes()
    length = struct.unpack_from("<I", data, HEADER - 4)[0]
    side = math.isqrt(length * PIXELS_PER_BYTE)

    blocks = data[HEADER : HEADER + length]
    file = io.BytesIO(dds_file((side, side), blocks))
    return Image.open(file).convert("RGB")


def join(folder: Path) -> Image.Image:
    tiles = [
        decode(folder / f"radar{index:02d}.txd")
        for index in range(TILES_PER_SIDE**2)
    ]

    side = tiles[0].width
    joined = Image.new("RGB", (side * TILES_PER_SIDE,) * 2)

    for index, tile in enumerate(tiles):
        row, column = divmod(index, TILES_PER_SIDE)
        joined.paste(tile, (column * side, row * side))

    return joined


if __name__ == "__main__":
    join(Path(sys.argv[1])).save(sys.argv[2])
