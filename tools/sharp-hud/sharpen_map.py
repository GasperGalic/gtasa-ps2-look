import subprocess
import sys
import tempfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
from dxt1 import compress, decoded
from false_lines import (
    WIDE_LINE_SHIFTS,
    distance_from_original,
    false_line_mask,
    long_parts,
    near,
    permitted_contrasts,
    remove_false_lines,
)
from picture_types import Pixels
from PIL import Image, ImageFilter
from repair_lines import repair_lines

SCALE = 4
SMOOTH_MODEL = "realesrgan-x4plus-anime"
FAITHFUL_MODEL = "realesrgan-x4plus"
FLAT_AREA_CONTRAST = 22
COLOUR_MATCH_RADIUS = 2.5
ERROR_RADIUS = 1.0
SMALL_ERROR = 7
SMOOTH_MODEL_ADVANTAGE = 1.15
COLOUR_RANGE_MARGIN = 5
CORRECTION_ROUNDS = 2
LINE_ROUNDS = 3
STORED_ROUNDS = 2
REAL_LINE_GAIN = 2
STEP_SIZE = 5
PERMITTED_LOSS = 8
TILE = 128
TILE_MARGIN = 24
TILES_AT_ONCE = 4
IGNORED_DIFFERENCE = 14
CORRECTION_STRENGTH = 0.8
HELIPAD_LETTERS = [(192, 166, 206, 179)]


def blur(values: Pixels, radius: float) -> Pixels:
    reach = max(1, int(radius * 3))
    weights = np.exp(
        -(np.arange(-reach, reach + 1) ** 2) / (2 * radius * radius)
    )
    weights /= weights.sum()

    for axis in (0, 1):
        length = values.shape[axis]
        edges = [
            (reach, reach) if a == axis else (0, 0) for a in range(values.ndim)
        ]

        padded = np.pad(values, edges, "edge")
        values = np.asarray(
            sum(
                w * np.take(padded, range(i, i + length), axis)
                for i, w in enumerate(weights)
            )
        )

    return values.astype(np.float32)


def neighbour_extreme(values: Pixels, extreme: Callable[..., Pixels]) -> Pixels:
    height, width = values.shape[:2]
    padded = np.pad(values, ((1, 1), (1, 1), (0, 0)), "edge")

    shifted = [
        padded[y : y + height, x : x + width]
        for y in range(3)
        for x in range(3)
    ]

    return extreme(shifted, axis=0)


def reduce(values: Pixels) -> Pixels:
    height, width, channels = values.shape
    return values.reshape(
        height // SCALE, SCALE, width // SCALE, SCALE, channels
    ).mean((1, 3))


def enlarge(
    values: Pixels, method: Image.Resampling = Image.Resampling.BILINEAR
) -> Pixels:
    size = (values.shape[1] * SCALE, values.shape[0] * SCALE)

    layers = [
        Image.fromarray(values[..., c].astype(np.float32)).resize(size, method)
        for c in range(values.shape[2])
    ]

    return np.stack([np.asarray(layer) for layer in layers], 2)


def run_model(enlarger: Path, model: str, source: str, folder: str) -> Pixels:
    target = Path(folder, model + ".png")

    command: list[str | Path] = [
        enlarger,
        "-i",
        Path(source).resolve(),
        "-o",
        target,
        "-n",
        model,
        "-s",
        str(SCALE),
    ]

    subprocess.run(command, check=True, stderr=subprocess.DEVNULL)

    return np.asarray(Image.open(target).convert("RGB")).astype(np.float32)


def match_colours(result: Pixels, original: Pixels, flat: Pixels) -> Pixels:
    difference = blur((original - reduce(result)) * flat, COLOUR_MATCH_RADIUS)

    return result + enlarge(
        difference / (blur(flat, COLOUR_MATCH_RADIUS) + 0.02),
        Image.Resampling.BICUBIC,
    )


def error(result: Pixels, original: Pixels) -> Pixels:
    return blur(
        np.abs(reduce(result) - original).max(2, keepdims=True), ERROR_RADIUS
    )


def combine(smooth: Pixels, faithful: Pixels, original: Pixels) -> Pixels:
    limit = np.maximum(
        error(faithful, original) * SMOOTH_MODEL_ADVANTAGE, SMALL_ERROR
    )

    rejected = (error(smooth, original) >= limit).astype(np.float32)
    share = 1 - np.clip(blur(rejected, 1.0) * 3, 0, 1)

    combined: Pixels = faithful + (smooth - faithful) * enlarge(share)
    return combined


def correct(
    result: Pixels, original: Pixels, darkest: Pixels, brightest: Pixels
) -> Pixels:
    for _ in range(CORRECTION_ROUNDS):
        result = np.clip(result, darkest, brightest)

        difference = original - reduce(result)
        visible = np.sign(difference) * np.maximum(
            np.abs(difference) - IGNORED_DIFFERENCE, 0
        )
        result = result + enlarge(visible) * CORRECTION_STRENGTH

    return np.clip(result, darkest, brightest)


def without_steps(result: Pixels, original: Pixels) -> Pixels:
    picture = Image.fromarray(result.round().astype(np.uint8))
    smooth = np.asarray(picture.filter(ImageFilter.MedianFilter(STEP_SIZE)))

    is_accurate = (
        distance_from_original(smooth.astype(np.float32), original)
        <= distance_from_original(result, original) + PERMITTED_LOSS
    )
    return np.where(is_accurate[..., None], smooth, result)


def correct_lines_in_tile(
    result: Pixels, original: Pixels, darkest: Pixels, brightest: Pixels
) -> Pixels:
    permitted = permitted_contrasts(original, SCALE)

    cleaned = result
    for _ in range(LINE_ROUNDS):
        cleaned = remove_false_lines(cleaned, original, permitted)
        cleaned = correct(cleaned, original, darkest, brightest)

    flagged = false_line_mask(result, permitted)
    no_real_line = false_line_mask(
        result, permitted_contrasts(original, SCALE, WIDE_LINE_SHIFTS)
    )
    is_long = long_parts(flagged & no_real_line)
    necessary_gain = np.where(no_real_line, 1, REAL_LINE_GAIN)
    is_better = distance_from_original(
        cleaned, original
    ) * necessary_gain <= distance_from_original(result, original)

    false_lines = near(flagged & (is_long | is_better))
    share = blur(false_lines, 1.0)
    smooth = without_steps(cleaned, original)
    corrected: Pixels = result + (smooth - result) * share[..., None]
    return corrected


def correct_lines(
    result: Pixels, original: Pixels, darkest: Pixels, brightest: Pixels
) -> Pixels:
    corrected = result.copy()

    def correct_tile(corner: tuple[int, int]) -> None:
        outer = [
            slice(max(c - TILE_MARGIN, 0), c + TILE + TILE_MARGIN)
            for c in corner
        ]
        large = tuple(slice(s.start * SCALE, s.stop * SCALE) for s in outer)

        tile = correct_lines_in_tile(
            result[large],
            original[tuple(outer)],
            darkest[large],
            brightest[large],
        )

        inner = tuple(slice(c * SCALE, (c + TILE) * SCALE) for c in corner)
        offset = tuple(
            slice((c - s.start) * SCALE, (c - s.start + TILE) * SCALE)
            for c, s in zip(corner, outer, strict=True)
        )
        corrected[inner] = tile[offset]

    height, width = original.shape[:2]
    corners = product(range(0, height, TILE), range(0, width, TILE))

    with ThreadPoolExecutor(TILES_AT_ONCE) as pool:
        list(pool.map(correct_tile, corners))

    return corrected


def keep_helipad_letters(result: Pixels, original: Pixels) -> Pixels:
    smooth = enlarge(original, Image.Resampling.BICUBIC)

    for box in HELIPAD_LETTERS:
        left, top, right, bottom = (side * SCALE for side in box)
        result[top:bottom, left:right] = smooth[top:bottom, left:right]

    return result


def as_stored(result: Pixels) -> Pixels:
    picture = Image.fromarray(result.clip(0, 255).round().astype(np.uint8))
    stored = decoded(picture.size, compress(picture))
    return np.asarray(stored).astype(np.float32)


def sharpen(source: str, enlarger: Path) -> Image.Image:
    original = np.asarray(Image.open(source).convert("RGB")).astype(np.float32)

    low, high = (
        neighbour_extreme(original, np.min),
        neighbour_extreme(original, np.max),
    )

    flat = ((high - low).max(2, keepdims=True) < FLAT_AREA_CONTRAST).astype(
        np.float32
    )

    with tempfile.TemporaryDirectory() as folder:
        smooth, faithful = (
            match_colours(
                run_model(enlarger, model, source, folder), original, flat
            )
            for model in (SMOOTH_MODEL, FAITHFUL_MODEL)
        )

    darkest = np.maximum(enlarge(low) - COLOUR_RANGE_MARGIN, 0)
    brightest = np.minimum(enlarge(high) + COLOUR_RANGE_MARGIN, 255)

    result = combine(smooth, faithful, original)
    result = correct(result, original, darkest, brightest)

    result = correct_lines(result, original, darkest, brightest)
    result = repair_lines(result.clip(0, 255), original)
    for _ in range(STORED_ROUNDS):
        result = repair_lines(as_stored(result), original)

    result = keep_helipad_letters(result, original)
    return Image.fromarray(result.clip(0, 255).round().astype(np.uint8))


if __name__ == "__main__":
    source, enlarger, target = sys.argv[1:4]
    sharpen(source, Path(enlarger).resolve()).save(target)
