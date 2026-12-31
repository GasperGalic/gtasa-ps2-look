import struct
import sys
from pathlib import Path

from dxt1 import compress
from picture_sizes import filled_to_blocks, sizes_down_to_one_pixel
from PIL import Image

TILES_PER_SIDE = 12
SIZE = 512
LIBRARY_VERSION = 0x1803FFFF
LINEAR_MIP_LINEAR = 0x1106
RGB565_WITH_MIPS = 0x8200


def chunk(kind: int, body: bytes) -> bytes:
    return struct.pack("<III", kind, len(body), LIBRARY_VERSION) + body


def texture_dictionary(name: str, image: Image.Image) -> bytes:
    sizes = sizes_down_to_one_pixel(SIZE, SIZE)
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
        len(sizes),
        4,
        8,
    )

    levels = b""
    for size in sizes:
        copy = image.resize(size, Image.Resampling.BOX)
        blocks = compress(filled_to_blocks(copy))
        levels += struct.pack("<I", len(blocks)) + blocks

    texture = chunk(0x15, chunk(1, header + levels) + chunk(3, b""))
    return chunk(
        0x16, chunk(1, struct.pack("<HH", 1, 2)) + texture + chunk(3, b"")
    )


def build_tiles(joined: Image.Image, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)

    for index in range(TILES_PER_SIDE**2):
        row, column = divmod(index, TILES_PER_SIDE)
        tile = joined.crop(
            (column * SIZE, row * SIZE, (column + 1) * SIZE, (row + 1) * SIZE)
        )

        name = f"radar{index:02d}"
        (folder / f"{name}.txd").write_bytes(texture_dictionary(name, tile))


if __name__ == "__main__":
    build_tiles(Image.open(sys.argv[1]), Path(sys.argv[2]))
