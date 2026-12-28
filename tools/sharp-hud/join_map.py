import io
import struct
import sys
from pathlib import Path

from PIL import Image

TILES_PER_SIDE = 12
TILE = 128
HEADER = 144


def dds(width: int, height: int, blocks: bytes) -> bytes:
    pixel_format = struct.pack("<II4s5I", 32, 4, b"DXT1", 0, 0, 0, 0, 0)
    head = struct.pack(
        "<4s7I44x", b"DDS ", 124, 0x81007, height, width, len(blocks), 0, 1
    )

    return head + pixel_format + struct.pack("<5I", 0x1000, 0, 0, 0, 0) + blocks


def decode(path: Path) -> Image.Image:
    data = path.read_bytes()
    size = struct.unpack_from("<I", data, HEADER - 4)[0]

    return Image.open(
        io.BytesIO(dds(TILE, TILE, data[HEADER : HEADER + size]))
    ).convert("RGB")


joined = Image.new("RGB", (TILE * TILES_PER_SIDE,) * 2)
for index in range(TILES_PER_SIDE**2):
    row, column = divmod(index, TILES_PER_SIDE)
    joined.paste(
        decode(Path(sys.argv[1]) / f"radar{index:02d}.txd"),
        (column * TILE, row * TILE),
    )
joined.save(sys.argv[2])
