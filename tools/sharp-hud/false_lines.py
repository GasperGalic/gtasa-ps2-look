from collections.abc import Callable, Iterable
from itertools import product

import numpy as np
from picture_types import Pixels
from PIL import Image

LINE_SHIFTS = (1, 2, 4, 1)
WIDE_LINE_SHIFTS = (1, 2, 4, 5)
ORIGINAL_BLUR = 2
VISIBLE_CONTRAST = 18
SOFT_EDGE = 3
LONG_LINE = 16

type Extreme = Callable[[Pixels, Pixels], Pixels]
type Place = tuple[int, int]
type Shifts = tuple[int, ...]
type Cleaner = Callable[..., Pixels]


def window_extreme(
    values: Pixels, extreme: Extreme, shifts: Shifts = LINE_SHIFTS
) -> Pixels:
    reach = sum(shifts) // 2

    for axis in (0, 1):
        edges = [(0, 0)] * values.ndim
        edges[axis] = (reach, reach)
        values = np.moveaxis(np.pad(values, edges, "edge"), axis, 0)

        for shift in shifts:
            values = extreme(values[:-shift], values[shift:])

        values = np.moveaxis(values, 0, axis)

    return values


def without_light_lines(values: Pixels, shifts: Shifts = LINE_SHIFTS) -> Pixels:
    inner = window_extreme(values, np.minimum, shifts)
    return window_extreme(inner, np.maximum, shifts)


def without_dark_lines(values: Pixels, shifts: Shifts = LINE_SHIFTS) -> Pixels:
    inner = window_extreme(values, np.maximum, shifts)
    return window_extreme(inner, np.minimum, shifts)


CLEANERS: tuple[Cleaner, ...] = (without_light_lines, without_dark_lines)


def near(mask: Pixels) -> Pixels:
    return window_extreme(mask.astype(np.float32), np.maximum)


def contrast(first: Pixels, second: Pixels) -> Pixels:
    strongest: Pixels = np.abs(first - second).max(axis=2)
    return strongest


def permitted_contrasts(
    original: Pixels, scale: int, shifts: Shifts = LINE_SHIFTS
) -> list[Pixels]:
    large = original.repeat(scale, 0).repeat(scale, 1)
    real_lines = [contrast(clean(large, shifts), large) for clean in CLEANERS]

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


def take_part(waiting: set[Place]) -> list[Place]:
    part = [waiting.pop()]

    for row, column in part:
        for place in product(
            range(row - 1, row + 2), range(column - 1, column + 2)
        ):
            if place in waiting:
                waiting.remove(place)
                part.append(place)

    return part


def long_parts(mask: Pixels) -> Pixels:
    long = np.zeros_like(mask)
    rows, columns = np.nonzero(mask)
    waiting = set(zip(rows.tolist(), columns.tolist(), strict=True))

    while waiting:
        part = np.array(take_part(waiting))
        if np.ptp(part, axis=0).max() >= LONG_LINE:
            long[part[:, 0], part[:, 1]] = True

    return long
