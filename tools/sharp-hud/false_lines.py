from collections.abc import Callable, Iterable

import numpy as np
from picture_types import Pixels
from PIL import Image

LINE_WINDOW = 9
SHIFTS = (1, 2, 4, 1)
ORIGINAL_BLUR = 2
VISIBLE_CONTRAST = 18
SOFT_EDGE = 3

type Extreme = Callable[[Pixels, Pixels], Pixels]
type Cleaner = Callable[[Pixels], Pixels]


def window_extreme(values: Pixels, extreme: Extreme) -> Pixels:
    reach = LINE_WINDOW // 2

    for axis in (0, 1):
        edges = [(0, 0)] * values.ndim
        edges[axis] = (reach, reach)
        values = np.moveaxis(np.pad(values, edges, "edge"), axis, 0)

        for shift in SHIFTS:
            values = extreme(values[:-shift], values[shift:])

        values = np.moveaxis(values, 0, axis)

    return values


def without_light_lines(values: Pixels) -> Pixels:
    return window_extreme(window_extreme(values, np.minimum), np.maximum)


def without_dark_lines(values: Pixels) -> Pixels:
    return window_extreme(window_extreme(values, np.maximum), np.minimum)


CLEANERS: tuple[Cleaner, ...] = (without_light_lines, without_dark_lines)


def near(mask: Pixels) -> Pixels:
    return window_extreme(mask.astype(np.float32), np.maximum)


def contrast(first: Pixels, second: Pixels) -> Pixels:
    strongest: Pixels = np.abs(first - second).max(axis=2)
    return strongest


def permitted_contrasts(original: Pixels, scale: int) -> list[Pixels]:
    large = original.repeat(scale, 0).repeat(scale, 1)
    real_lines = [contrast(clean(large), large) for clean in CLEANERS]

    return [
        window_extreme(line, np.maximum) * ORIGINAL_BLUR + VISIBLE_CONTRAST
        for line in real_lines
    ]


def box_sum(values: Pixels) -> Pixels:
    height, width = values.shape
    padded = np.pad(values.astype(np.float32), SOFT_EDGE // 2, "edge")

    shifted = [
        padded[y : y + height, x : x + width]
        for y in range(SOFT_EDGE)
        for x in range(SOFT_EDGE)
    ]
    return np.sum(shifted, axis=0, dtype=np.float32)


def soft_mask(mask: Pixels) -> Pixels:
    soft: Pixels = np.minimum(box_sum(mask) / SOFT_EDGE, 1)[..., None]
    return soft


def distance_from_original(result: Pixels, original: Pixels) -> Pixels:
    height, width, channels = original.shape
    scale = result.shape[0] // height

    small = result.reshape(height, scale, width, scale, channels).mean((1, 3))
    distance = Image.fromarray(box_sum(contrast(small, original)))
    return np.asarray(
        distance.resize(
            (width * scale, height * scale), Image.Resampling.BILINEAR
        )
    )


def clean_in_order(
    result: Pixels, steps: Iterable[tuple[Cleaner, Pixels]]
) -> Pixels:
    for clean, limit in steps:
        cleaned = clean(result)
        false_line = contrast(cleaned, result) > limit

        result = result + (cleaned - result) * soft_mask(false_line)

    return result


def remove_false_lines(
    result: Pixels, original: Pixels, permitted: list[Pixels]
) -> Pixels:
    steps = list(zip(CLEANERS, permitted, strict=True))

    light_first = clean_in_order(result, steps)
    dark_first = clean_in_order(result, reversed(steps))

    dark_is_nearer = distance_from_original(
        dark_first, original
    ) < distance_from_original(light_first, original)

    nearest = np.where(dark_is_nearer[..., None], dark_first, light_first)
    return clean_in_order(nearest, steps)


def false_line_mask(result: Pixels, permitted: list[Pixels]) -> Pixels:
    mask = np.zeros(result.shape[:2], bool)

    for clean, limit in zip(CLEANERS, permitted, strict=True):
        mask |= contrast(clean(result), result) > limit

    return mask
