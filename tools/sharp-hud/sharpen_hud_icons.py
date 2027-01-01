import struct
import sys
from collections.abc import Callable
from pathlib import Path

import numpy as np
from detail import at_original_size, damaged_places
from icon_shapes import border_quarter, north, player, waypoint
from line_smoothing import LONG_STROKE_REACH, smooth_along_lines
from outline_tracing import trace
from picture_sizes import sizes_down_to_one_pixel
from picture_types import Pixels
from PIL import Image, ImageFilter
from txd_read import chunks, picture, textures
from weapon_frame import ORIGINAL_ICON_SIZE, with_frame, without_frame

LIBRARY_VERSION = 0x1803FFFF
LINEAR_MIP_LINEAR = 0x1106
BGRA_WITH_MIPS = 0x8500
D3D_A8R8G8B8 = 21
SUPERSAMPLE = 4
SAME_COLOUR = 28
PADDING = 2
ICON_SMOOTHING = 0.10
REDRAWN: dict[str, Callable[[], Image.Image]] = {
    "radar_centre": player,
    "radar_north": north,
    "radar_waypoint": waypoint,
    "radardisc": lambda: border_quarter(256, 15.75, 14.0),
}
TRACE_SCALE = 8
FAINT_LINE_REACH = 2
FAINTEST_LINE = 0.1
SHORTEST_LINE = 6
EDGE_CONTRAST = 2.5
KEEP_ORIGINAL = {"skipicon", "siterocket", "siteM16", "radarRingPlane"}

type Place = tuple[int, int]


def smooth(layer: Pixels, strength: float, passes: int) -> Pixels:
    for _ in range(passes):
        for axis in (0, 1):
            before = np.take(
                layer, np.maximum(np.arange(layer.shape[axis]) - 1, 0), axis
            )
            after = np.take(
                layer,
                np.minimum(
                    np.arange(layer.shape[axis]) + 1, layer.shape[axis] - 1
                ),
                axis,
            )

            layer = layer * (1 - 2 * strength) + (before + after) * strength

    return layer


def group_colours(colours: Pixels, visible: Pixels) -> Pixels:
    groups: list[Pixels] = []

    values, counts = np.unique(colours[visible], axis=0, return_counts=True)

    for colour in values[np.argsort(-counts)].astype(float):
        if all(
            np.linalg.norm(colour - known) > SAME_COLOUR for known in groups
        ):
            groups.append(colour)

    return np.array(groups)


def sharpen(image: Image.Image, scale: int) -> Image.Image:
    pixels = np.asarray(image).astype(float)
    pixels = np.pad(pixels, ((PADDING,) * 2, (PADDING,) * 2, (0, 0)))

    visible = pixels[..., 3] >= 128
    groups = group_colours(pixels[..., :3], visible)
    distance = np.stack(
        [np.linalg.norm(pixels[..., :3] - g, axis=2) for g in groups], 2
    )

    group = np.where(visible, distance.argmin(2), len(groups))
    factor = scale * SUPERSAMPLE
    size = (pixels.shape[1] * factor, pixels.shape[0] * factor)

    layers = [
        smooth((group == i).astype(np.float32), ICON_SMOOTHING, 1)
        for i in range(len(groups) + 1)
    ]

    chosen = np.argmax(
        [
            np.asarray(
                Image.fromarray(layer.astype(np.float32)).resize(
                    size, Image.Resampling.BICUBIC
                )
            )
            for layer in layers
        ],
        0,
    )

    colours = np.vstack(
        [np.c_[groups, np.full(len(groups), 255)], [0, 0, 0, 0]]
    ).astype(np.uint8)

    edge = PADDING * factor
    return Image.fromarray(colours[chosen][edge:-edge, edge:-edge]).reduce(
        SUPERSAMPLE
    )


def steepen(layer: Pixels) -> Pixels:
    return np.clip((layer - 0.5) * EDGE_CONTRAST + 0.5, 0, 1)


def enlarge(layer: Pixels) -> Pixels:
    size = (layer.shape[1] * TRACE_SCALE, layer.shape[0] * TRACE_SCALE)
    shape = Image.fromarray(layer.astype(np.float32))
    return np.asarray(shape.resize(size, Image.Resampling.BICUBIC))


def brightest_near(layer: Pixels) -> Pixels:
    reach = FAINT_LINE_REACH * TRACE_SCALE
    shape = Image.fromarray((layer.clip(0, 1) * 255).astype(np.uint8))

    wide = shape.filter(ImageFilter.MaxFilter(2 * reach + 1))
    even = wide.filter(ImageFilter.GaussianBlur(reach))
    return np.asarray(even).astype(np.float32) / 255


def connected_part(places: Pixels, start: Place) -> list[Place]:
    waiting, part = [start], [start]
    places[start] = False

    while waiting:
        row, column = waiting.pop()
        top, left = max(row - 1, 0), max(column - 1, 0)
        near = np.argwhere(places[top : row + 2, left : column + 2])
        found = [(top + int(y), left + int(x)) for y, x in near]

        places[top : row + 2, left : column + 2] = False
        waiting.extend(found)
        part.extend(found)

    return part


def only_long_lines(missing: Pixels) -> Pixels:
    places = missing > FAINTEST_LINE
    result = np.zeros_like(missing)

    for row, column in np.argwhere(places):
        if not places[row, column]:
            continue

        rows, columns = np.array(
            connected_part(places, (int(row), int(column)))
        ).T
        if max(np.ptp(rows), np.ptp(columns)) + 1 >= SHORTEST_LINE:
            result[rows, columns] = missing[rows, columns]

    return result


def sharp_lines(missing: Pixels) -> Pixels:
    lines = enlarge(only_long_lines(missing))
    lost = smooth_along_lines(lines, TRACE_SCALE, LONG_STROKE_REACH)
    strength = brightest_near(lost)

    shape = steepen(lost / strength.clip(FAINTEST_LINE))
    return shape * strength


def with_lost_lines(traced: Pixels, amount: Pixels) -> Pixels:
    wanted = amount[..., None] * 255
    small = at_original_size(traced[..., None] * 255, wanted)
    places = damaged_places(small, wanted)
    if not places.any():
        return traced

    missing = np.where(places, amount - small[..., 0] / 255, 0)
    with_light_lines = np.maximum(traced, sharp_lines(missing))

    result: Pixels = np.minimum(with_light_lines, 1 - sharp_lines(-missing))
    return result


def traced_drawing(image: Image.Image) -> Image.Image:
    pixels = np.asarray(image).astype(np.float32) / 255
    pixels = np.pad(pixels, ((PADDING,) * 2, (PADDING,) * 2, (0, 0)))

    opacity = pixels[..., 3]
    brightest = pixels[opacity > 0.5][:, :3]
    fill = brightest[brightest.sum(1).argmax()]
    amount = pixels[..., :3].max(2) / fill.max() * opacity

    smooth_inside, smooth_visible = (
        smooth_along_lines(enlarge(layer), TRACE_SCALE, LONG_STROKE_REACH)
        for layer in (amount, opacity)
    )
    inside = with_lost_lines(trace(smooth_inside), amount)
    visible = trace(smooth_visible)

    result = (
        np.dstack([inside[..., None] * fill, np.maximum(visible, inside)]) * 255
    )

    edge = PADDING * TRACE_SCALE
    return Image.fromarray(
        result.round().astype(np.uint8)[edge:-edge, edge:-edge]
    ).reduce(2)


def traced_weapon(image: Image.Image) -> Image.Image:
    if image.size != ORIGINAL_ICON_SIZE:
        return traced_drawing(image)

    return with_frame(traced_drawing(without_frame(image)))


def chunk(kind: int, body: bytes) -> bytes:
    return struct.pack("<III", kind, len(body), LIBRARY_VERSION) + body


def small_copy(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    pixels = np.array(image.resize(size, Image.Resampling.BOX))
    colours = image.convert("RGB").resize(size, Image.Resampling.BOX)

    invisible = pixels[..., 3] == 0
    pixels[invisible, :3] = np.asarray(colours)[invisible]
    return Image.fromarray(pixels)


def native_texture(name: str, image: Image.Image) -> bytes:
    return texture_with_copies(name, [image])


def with_all_sizes(copies: list[Image.Image]) -> list[Image.Image]:
    last = copies[-1]
    sizes = sizes_down_to_one_pixel(*last.size)[1:]
    return copies + [small_copy(last, size) for size in sizes]


def texture_with_copies(name: str, copies: list[Image.Image]) -> bytes:
    width, height = copies[0].size
    all_copies = with_all_sizes(copies)
    levels = b""

    for copy in all_copies:
        pixels = copy.tobytes("raw", "BGRA")
        levels += struct.pack("<I", len(pixels)) + pixels

    header = struct.pack(
        "<II32s32sIIHHBBBB",
        9,
        LINEAR_MIP_LINEAR,
        name.encode(),
        b"",
        BGRA_WITH_MIPS,
        D3D_A8R8G8B8,
        width,
        height,
        32,
        len(all_copies),
        4,
        1,
    )

    return chunk(0x15, chunk(1, header + levels) + chunk(3, b""))


def original_chunks(path: str | Path) -> list[bytes]:
    data = Path(path).read_bytes()
    _, begin, end = next(chunks(data, 0, len(data)))

    return [
        data[start - 12 : stop]
        for kind, start, stop in chunks(data, begin, end)
        if kind == 0x15
    ]


def build_dictionary(texture_chunks: list[bytes]) -> bytes:
    count = len(texture_chunks)

    return chunk(
        0x16,
        chunk(1, struct.pack("<HH", count, 2))
        + b"".join(texture_chunks)
        + chunk(3, b""),
    )


def main() -> None:
    source, target, preview = sys.argv[1:4]
    body, sheet = [], []

    for texture, original in zip(
        textures(source), original_chunks(source), strict=False
    ):
        name, image = texture["name"], picture(texture)
        if name in KEEP_ORIGINAL:
            body.append(original)
            continue

        if name in REDRAWN:
            result = REDRAWN[name]()
        elif name == "arrow":
            result = traced_drawing(image)
        elif name == "fist":
            result = traced_weapon(image)
        else:
            result = sharpen(image, 4)

        body.append(native_texture(name, result))
        sheet.append((image, result))

    Path(target).write_bytes(build_dictionary(body))

    canvas = Image.new("RGB", (13 * 140, 5 * 280), (90, 120, 90))

    for index, pair in enumerate(sheet):
        for part, image in enumerate(pair):
            shown = image.resize(
                (128, 128),
                Image.Resampling.NEAREST
                if part == 0
                else Image.Resampling.BICUBIC,
            )
            canvas.paste(
                shown, (index % 13 * 140, index // 13 * 280 + part * 134), shown
            )

    canvas.save(preview)


if __name__ == "__main__":
    main()
