from collections.abc import Callable

import numpy as np
from picture_types import Pixels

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


def soft_mask(mask: Pixels) -> Pixels:
    height, width = mask.shape
    padded = np.pad(mask.astype(np.float32), SOFT_EDGE // 2, "edge")

    shifted = [
        padded[y : y + height, x : x + width]
        for y in range(SOFT_EDGE)
        for x in range(SOFT_EDGE)
    ]

    soft: Pixels = np.minimum(sum(shifted) / SOFT_EDGE, 1)[..., None]
    return soft


def remove_false_lines(result: Pixels, permitted: list[Pixels]) -> Pixels:
    for clean, limit in zip(CLEANERS, permitted, strict=True):
        cleaned = clean(result)
        false_line = contrast(cleaned, result) > limit

        result = result + (cleaned - result) * soft_mask(false_line)

    return result


def false_line_mask(result: Pixels, permitted: list[Pixels]) -> Pixels:
    mask = np.zeros(result.shape[:2], bool)

    for clean, limit in zip(CLEANERS, permitted, strict=True):
        mask |= contrast(clean(result), result) > limit

    return mask
