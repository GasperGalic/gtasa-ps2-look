import hashlib
import struct
import subprocess
import sys
import tempfile
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from dxt1 import compress, decoded
from picture_sizes import filled_to_blocks, sizes_down_to_one_pixel
from picture_types import Pixels, Texture
from PIL import Image, ImageFilter
from sharpen_hud_icons import build_dictionary, chunk, original_chunks
from small_text import restore_compressed_detail
from txd_read import picture, textures

MODEL = "realesrgan-x4plus"
MODEL_SCALE = 4
FINAL_SCALE = 2
WRAP = 16
COLOUR_MATCH_RADIUS = 6
NEW_DETAIL_SHARE = 0.75
COLOUR_RANGE_MARGIN = 3
INVENTED_PATTERN_RATIO = 2.0
FAINTEST_PATTERN = 0.5
LARGEST_COLOUR_CHANGE = 12
DXT1_OPAQUE_WITH_MIPS = 0x8200
RASTER_FORMAT_MASK = 0x0F00
OPAQUE_RASTER = 0x0200
DXT1_BITS = 16
TEXTURE_RASTER = 4
COMPRESSED = 8
SECTOR = 2048
OBJECT_SECTIONS = {"objs", "tobj", "anim"}


def texture_file_names(map_folder: Path) -> list[str]:
    names = set()

    for path in map_folder.glob("*.ide"):
        section = None

        for line in path.read_text("latin1").splitlines():
            line = line.strip().lower()
            if line in OBJECT_SECTIONS:
                section = line
            elif line == "end":
                section = None
            elif section and line and not line.startswith("#"):
                names.add(line.split(",")[2].strip() + ".txd")

    return sorted(name for name in names if "lod" not in name)


def extract(archive: Path, names: Iterable[str], folder: Path) -> None:
    data = {}

    with open(archive, "rb") as source:
        _, count = struct.unpack("<4sI", source.read(8))
        for _ in range(count):
            start, size, _, name = struct.unpack("<IHH24s", source.read(32))
            name = name.split(b"\0")[0].decode("latin1").lower()
            data[name] = (start * SECTOR, size * SECTOR)

        for name in filter(data.__contains__, names):
            start, size = data[name]
            source.seek(start)
            (folder / name).write_bytes(source.read(size))


def is_opaque(texture: Texture) -> bool:
    raster = texture["format"] & RASTER_FORMAT_MASK
    return texture["d3d"] == b"DXT1" and raster == OPAQUE_RASTER


def identity(texture: Texture) -> str:
    size = struct.pack("<HH", texture["width"], texture["height"])
    count = struct.unpack_from("<I", texture["raw"])[0]
    return hashlib.sha1(size + texture["raw"][4 : 4 + count]).hexdigest()


def wrapped(image: Image.Image) -> Image.Image:
    pixels = np.asarray(image.convert("RGB"))
    return Image.fromarray(
        np.pad(pixels, ((WRAP, WRAP), (WRAP, WRAP), (0, 0)), "wrap")
    )


def export_pictures(dictionaries: Iterable[Path], folder: Path) -> None:
    done = set()

    for path in dictionaries:
        for texture in filter(is_opaque, textures(path)):
            name = identity(texture)
            if name not in done:
                wrapped(picture(texture)).save(folder / f"{name}.png")
                done.add(name)


def run_model(enlarger: Path, source: Path, target: Path) -> None:
    command: list[str | Path] = [
        enlarger,
        "-i",
        source,
        "-o",
        target,
        "-n",
        MODEL,
    ]

    subprocess.run(
        [*command, "-s", str(MODEL_SCALE)],
        check=True,
        stderr=subprocess.DEVNULL,
    )


def layer(image: Image.Image, size: tuple[int, int]) -> Pixels:
    resized = image.resize(size, Image.Resampling.BICUBIC)
    return np.asarray(resized).astype(np.float32)


def is_invented(new_detail: Pixels, old_detail: Pixels) -> bool:
    limit = INVENTED_PATTERN_RATIO * (old_detail.std() + FAINTEST_PATTERN)
    return bool(new_detail.std() > limit)


def with_original_colours(
    enlarged: Image.Image, original: Image.Image
) -> Image.Image:
    size = enlarged.size
    blur = ImageFilter.GaussianBlur(COLOUR_MATCH_RADIUS)

    soft = layer(original, size)
    wanted = layer(
        original.resize(size, Image.Resampling.BICUBIC).filter(blur), size
    )
    found = layer(enlarged.filter(blur), size)

    new_detail = layer(enlarged, size) - found
    if is_invented(new_detail, soft - wanted):
        return Image.fromarray(soft.astype(np.uint8))

    detailed = new_detail + wanted
    mixed = detailed * NEW_DETAIL_SHARE + soft * (1 - NEW_DETAIL_SHARE)

    darkest = layer(original.filter(ImageFilter.MinFilter(3)), size)
    brightest = layer(original.filter(ImageFilter.MaxFilter(3)), size)
    limited = mixed.clip(
        darkest - COLOUR_RANGE_MARGIN, brightest + COLOUR_RANGE_MARGIN
    )

    return Image.fromarray(limited.clip(0, 255).astype(np.uint8))


def mean_colour(image: Image.Image) -> Pixels:
    colour: Pixels = np.asarray(image.convert("RGB")).mean((0, 1))
    return colour


def stored_copy(copy: Image.Image) -> bytes:
    filled = filled_to_blocks(copy)
    pixels = compress(filled)

    stored = decoded(filled.size, pixels).crop((0, 0, *copy.size))
    change = np.abs(mean_colour(stored) - mean_colour(copy)).max()
    if change <= LARGEST_COLOUR_CHANGE:
        return pixels

    colour = copy.resize((1, 1), Image.Resampling.BOX)
    return compress(colour.resize(filled.size))


def finish_picture(paths: tuple[Path, Path, Path]) -> None:
    original_path, enlarged_path, target = paths
    original = Image.open(original_path)
    enlarged = Image.open(enlarged_path).convert("RGB")
    result = with_original_colours(enlarged, original)

    size = (original.width * FINAL_SCALE, original.height * FINAL_SCALE)
    result = result.resize(size, Image.Resampling.LANCZOS)
    restore_compressed_detail(result, original)

    edge = WRAP * FINAL_SCALE
    result = result.crop(
        (edge, edge, result.width - edge, result.height - edge)
    )
    width, height = result.size

    sizes = sizes_down_to_one_pixel(width, height)
    levels = b""
    for size in sizes:
        copy = result.resize(size, Image.Resampling.BOX)
        pixels = stored_copy(copy)
        levels += struct.pack("<I", len(pixels)) + pixels

    target.write_bytes(struct.pack("<HHB", width, height, len(sizes)) + levels)


def finish_pictures(originals: Path, enlarged: Path, finished: Path) -> None:
    jobs = [
        (path, enlarged / path.name, finished / path.stem)
        for path in originals.glob("*.png")
    ]

    with ProcessPoolExecutor() as pool:
        list(pool.map(finish_picture, jobs, chunksize=8))


def native_texture(texture: Texture, finished: Path) -> bytes:
    data = (finished / identity(texture)).read_bytes()
    width, height, count = struct.unpack_from("<HHB", data)

    header = struct.pack(
        "<II32s32sI4sHHBBBB",
        9,
        texture["filter"],
        texture["name"].encode(),
        b"",
        DXT1_OPAQUE_WITH_MIPS,
        b"DXT1",
        width,
        height,
        DXT1_BITS,
        count,
        TEXTURE_RASTER,
        COMPRESSED,
    )

    return chunk(0x15, chunk(1, header + data[5:]) + chunk(3, b""))


def rebuild(path: Path, finished: Path) -> bytes:
    pairs = zip(textures(path), original_chunks(path), strict=True)

    return build_dictionary(
        [
            native_texture(texture, finished)
            if is_opaque(texture)
            else original
            for texture, original in pairs
        ]
    )


def main() -> None:
    game, area, enlarger, target = map(Path, sys.argv[1:5])
    target.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as work:
        folders = [Path(work, n) for n in ("txd", "small", "large", "done")]
        for folder in folders:
            folder.mkdir()

        source, originals, enlarged, finished = folders
        names = texture_file_names(game / "data" / "maps" / area)
        extract(game / "models" / "gta3.img", names, source)
        dictionaries = sorted(source.glob("*.txd"))

        export_pictures(dictionaries, originals)
        run_model(enlarger.resolve(), originals, enlarged)
        finish_pictures(originals, enlarged, finished)

        for path in dictionaries:
            (target / path.name).write_bytes(rebuild(path, finished))

    print(f"Texture files: {len(dictionaries)}")


if __name__ == "__main__":
    main()
