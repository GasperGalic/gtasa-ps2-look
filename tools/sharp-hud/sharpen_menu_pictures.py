import io
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from card_back import SIDE, draw_card_back
from dxt1 import compress
from picture_sizes import filled_to_blocks, sizes_down_to_one_pixel
from picture_types import Pixels
from PIL import Image, ImageFilter
from sharpen_hud_icons import (
    LINEAR_MIP_LINEAR,
    build_dictionary,
    chunk,
    native_texture,
)
from small_text import restore_small_text
from txd_read import picture, textures

SCALE = 4
EDGE = 16
LARGEST_SIDE = 2048
COLOUR_MATCH_RADIUS = 14
COLOUR_RANGE_MARGIN = 6
SMOOTH_MODEL = "realesrgan-x4plus-anime"
FAITHFUL_MODEL = "realesrgan-x4plus"
DICTIONARIES = {
    "fronten1.txd": FAITHFUL_MODEL,
    "fronten2.txd": FAITHFUL_MODEL,
    "fronten3.txd": FAITHFUL_MODEL,
    "fronten_pc.txd": SMOOTH_MODEL,
    "pcbtns.txd": SMOOTH_MODEL,
    "txd/LOADSCS.txd": SMOOTH_MODEL,
    "txd/LD_CARD.txd": SMOOTH_MODEL,
    "txd/LD_RACE.txd": SMOOTH_MODEL,
    "txd/LD_RCE1.txd": SMOOTH_MODEL,
    "txd/LD_RCE2.txd": SMOOTH_MODEL,
    "txd/LD_RCE3.txd": SMOOTH_MODEL,
    "txd/LD_RCE4.txd": SMOOTH_MODEL,
    "txd/LD_RCE5.txd": SMOOTH_MODEL,
    "txd/LD_SLOT.txd": SMOOTH_MODEL,
    "txd/LD_ROUL.txd": SMOOTH_MODEL,
    "txd/LD_BEAT.txd": SMOOTH_MODEL,
    "txd/LD_CHAT.txd": SMOOTH_MODEL,
    "txd/LD_BUM.txd": SMOOTH_MODEL,
}
PICTURES_WITH_SMALL_FACES = {"title_pc_EU", "title_pc_US"}
DRAWN_PICTURES = {"cdback": draw_card_back}
DRAWN_SIZE = (SIDE, SIDE)
SCRIPT_PICTURES = "LD_"
DDS_HEADER = 128
RGB565_WITH_MIPS = 0x8200
RGB1555_WITH_MIPS = 0x8100
DXT1_BITS = 16
SMALL_COPY = 32
TEXTURE_RASTER = 4
COMPRESSED = 8
CAN_FADE = 1


def with_edge(image: Image.Image) -> Image.Image:
    pixels = np.asarray(image.convert("RGB"))
    return Image.fromarray(
        np.pad(pixels, ((EDGE, EDGE), (EDGE, EDGE), (0, 0)), "edge")
    )


def without_edge(image: Image.Image) -> Image.Image:
    edge = EDGE * SCALE
    return image.crop((edge, edge, image.width - edge, image.height - edge))


def with_original_colours(
    enlarged: Image.Image, source: Image.Image
) -> Image.Image:
    def layer(image: Image.Image) -> Pixels:
        resized = image.resize(enlarged.size, Image.Resampling.BICUBIC)
        return np.asarray(resized).astype(np.float32)

    blur = ImageFilter.GaussianBlur(COLOUR_MATCH_RADIUS)
    original = source.resize(enlarged.size, Image.Resampling.BICUBIC)

    darkest = layer(source.filter(ImageFilter.MinFilter(3)))
    brightest = layer(source.filter(ImageFilter.MaxFilter(3)))

    difference = layer(original.filter(blur)) - layer(enlarged.filter(blur))
    result = (layer(enlarged) + difference).clip(
        darkest - COLOUR_RANGE_MARGIN, brightest + COLOUR_RANGE_MARGIN
    )

    return Image.fromarray(result.clip(0, 255).astype(np.uint8))


def enlarge(
    images: dict[str, Image.Image], enlarger: Path, model: str
) -> dict[str, Image.Image]:
    with tempfile.TemporaryDirectory() as work:
        source, target = Path(work, "source"), Path(work, "target")
        source.mkdir()
        target.mkdir()

        padded = {name: with_edge(image) for name, image in images.items()}
        for name, image in padded.items():
            image.save(source / f"{name}.png")

        command: list[str | Path] = [
            enlarger,
            "-i",
            source,
            "-o",
            target,
            "-n",
            model,
        ]
        subprocess.run(
            [*command, "-s", str(SCALE)], check=True, stderr=subprocess.DEVNULL
        )

        results = {}
        for name, image in padded.items():
            result = Image.open(target / f"{name}.png").convert("RGB")
            results[name] = without_edge(with_original_colours(result, image))

        return results


def enlarge_pictures(
    images: dict[str, Image.Image], enlarger: Path, model: str
) -> dict[str, Image.Image]:
    layers: dict[str, dict[str, Image.Image]] = {}
    for name, image in images.items():
        has_small_faces = name in PICTURES_WITH_SMALL_FACES
        chosen_model = FAITHFUL_MODEL if has_small_faces else model
        group = layers.setdefault(chosen_model, {})

        group[f"{name}.colour"] = image.convert("RGB")
        if image.getchannel("A").histogram()[255] < image.width * image.height:
            group[f"{name}.opacity"] = image.getchannel("A")

    results = {}
    for chosen_model, group in layers.items():
        results.update(enlarge(group, enlarger, chosen_model))

    return results


def limited(image: Image.Image) -> Image.Image:
    reduction = max(1, max(image.size) // LARGEST_SIDE)

    return image.resize(
        (image.width // reduction, image.height // reduction),
        Image.Resampling.LANCZOS,
    )


def compressed(image: Image.Image) -> bytes:
    stream = io.BytesIO()
    image.convert("RGBA").save(stream, "DDS", pixel_format="DXT1")
    return stream.getvalue()[DDS_HEADER:]


def compressed_picture(name: str, image: Image.Image) -> bytes:
    is_small = max(image.size) <= SMALL_COPY
    if is_small or name in PICTURES_WITH_SMALL_FACES | DRAWN_PICTURES.keys():
        return compress(image)

    return compressed(image)


def opaque_texture(name: str, image: Image.Image, can_fade: bool) -> bytes:
    width, height = image.size
    sizes = sizes_down_to_one_pixel(width, height)
    levels = b""

    for size in sizes:
        copy = image.resize(size, Image.Resampling.BOX)
        pixels = compressed_picture(name, filled_to_blocks(copy))
        levels += struct.pack("<I", len(pixels)) + pixels

    header = struct.pack(
        "<II32s32sI4sHHBBBB",
        9,
        LINEAR_MIP_LINEAR,
        name.encode(),
        b"",
        RGB1555_WITH_MIPS if can_fade else RGB565_WITH_MIPS,
        b"DXT1",
        width,
        height,
        DXT1_BITS,
        len(sizes),
        TEXTURE_RASTER,
        COMPRESSED | CAN_FADE if can_fade else COMPRESSED,
    )

    return chunk(0x15, chunk(1, header + levels) + chunk(3, b""))


def sharpen(source: Path, enlarger: Path, model: str) -> bytes:
    originals = {t["name"]: t for t in textures(source)}
    images = {name: picture(t) for name, t in originals.items()}
    drawn = {
        f"{name}.colour": DRAWN_PICTURES[name](image)
        for name, image in images.items()
        if name in DRAWN_PICTURES and image.size == DRAWN_SIZE
    }
    to_enlarge = {
        name: image
        for name, image in images.items()
        if f"{name}.colour" not in drawn
    }
    results = enlarge_pictures(to_enlarge, enlarger, model) | drawn

    body = []
    for name, image in images.items():
        restore_small_text(name, results[f"{name}.colour"], image)

        colour = limited(results[f"{name}.colour"])
        opacity = results.get(f"{name}.opacity")

        if opacity is None:
            can_fade = bool(originals[name]["flags"] & CAN_FADE)
            body.append(opaque_texture(name, colour, can_fade))
        else:
            colour.putalpha(limited(opacity).convert("L"))
            body.append(native_texture(name, colour))

    return build_dictionary(body)


def place_in_mod(dictionary: str) -> Path:
    name = Path(dictionary).name
    if name.startswith(SCRIPT_PICTURES):
        return Path("models", "txd", name)

    return Path(name)


def main() -> None:
    models, enlarger, target = map(Path, sys.argv[1:4])

    for name, model in DICTIONARIES.items():
        result = sharpen(models / name, enlarger.resolve(), model)

        path = target / place_in_mod(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(result)


if __name__ == "__main__":
    main()
