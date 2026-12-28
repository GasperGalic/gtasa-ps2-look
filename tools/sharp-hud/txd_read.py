import io
import struct
from collections.abc import Iterator
from pathlib import Path

from picture_types import Texture
from PIL import Image


def chunks(data: bytes, start: int, end: int) -> Iterator[tuple[int, int, int]]:
    while start + 12 <= end:
        kind, size, _ = struct.unpack_from("<III", data, start)
        yield kind, start + 12, start + 12 + size
        start += 12 + size


def textures(path: str | Path) -> Iterator[Texture]:
    data = Path(path).read_bytes()
    _, begin, end = next(chunks(data, 0, len(data)))

    for kind, start, stop in chunks(data, begin, end):
        if kind == 0x15:
            _, body, _ = next(chunks(data, start, stop))
            name = data[body + 8 : body + 40].split(b"\0")[0].decode()
            fmt, d3d, width, height, depth, levels, _, flags = (
                struct.unpack_from("<I4sHHBBBB", data, body + 72)
            )

            yield dict(
                name=name,
                format=fmt,
                d3d=d3d,
                width=width,
                height=height,
                depth=depth,
                levels=levels,
                flags=flags,
                filter=struct.unpack_from("<I", data, body + 4)[0],
                raw=data[body + 88 :],
            )


def picture(texture: Texture) -> Image.Image:
    raw, size = texture["raw"], (texture["width"], texture["height"])
    count = struct.unpack_from("<I", raw)[0]
    pixels = raw[4 : 4 + count]

    if texture["d3d"][:3] == b"DXT":
        head = struct.pack(
            "<4s7I44x", b"DDS ", 124, 0x81007, size[1], size[0], count, 0, 1
        )
        head += struct.pack(
            "<II4s5I", 32, 4, texture["d3d"], 0, 0, 0, 0, 0
        ) + struct.pack("<5I", 0x1000, 0, 0, 0, 0)
        return Image.open(io.BytesIO(head + pixels)).convert("RGBA")

    if texture["depth"] == 32:
        return Image.frombytes("RGBA", size, pixels, "raw", "BGRA")

    raise ValueError(texture["d3d"], texture["depth"])
