import io
import struct
import sys
from pathlib import Path

from PIL import Image

TILES_PER_SIDE = 12
SIZE = 512
MIP_LEVELS = 8
DDS_HEADER = 128
LIBRARY_VERSION = 0x1803FFFF
LINEAR_MIP_LINEAR = 0x1106
RGB565_WITH_MIPS = 0x8200


def dxt1(image: Image.Image) -> bytes:
    stream = io.BytesIO()
    image.save(stream, "DDS", pixel_format="DXT1")
    return stream.getvalue()[DDS_HEADER:]


def chunk(kind: int, body: bytes) -> bytes:
    return struct.pack("<III", kind, len(body), LIBRARY_VERSION) + body


def texture_dictionary(name: str, image: Image.Image) -> bytes:
    header = struct.pack(
        "<II32s32sI4sHHBBBB",
        9,
        LINEAR_MIP_LINEAR,
        name.encode(),
        b"",
        RGB565_WITH_MIPS,
        b"DXT1",
        SIZE,
        SIZE,
        16,
        MIP_LEVELS,
        4,
        8,
    )

    levels = b""
    for level in range(MIP_LEVELS):
        blocks = dxt1(image.resize((SIZE >> level,) * 2, Image.Resampling.BOX))
        levels += struct.pack("<I", len(blocks)) + blocks

    texture = chunk(0x15, chunk(1, header + levels) + chunk(3, b""))
    return chunk(
        0x16, chunk(1, struct.pack("<HH", 1, 2)) + texture + chunk(3, b"")
    )


joined = Image.open(sys.argv[1])
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
for index in range(TILES_PER_SIDE**2):
    row, column = divmod(index, TILES_PER_SIDE)
    tile = joined.crop(
        (column * SIZE, row * SIZE, (column + 1) * SIZE, (row + 1) * SIZE)
    )
    (out / f"radar{index:02d}.txd").write_bytes(
        texture_dictionary(f"radar{index:02d}", tile)
    )
