from collections.abc import Iterator

import numpy as np
from false_lines import (
    Place,
    distance_from_original,
    false_line_mask,
    permitted_contrasts,
    take_part,
    window_extreme,
    without_dark_lines,
    without_light_lines,
)
from picture_types import Pixels
from PIL import Image, ImageFilter

SHORTEST_LINE = 3
CLEAR_CONTRAST = 20
SURROUNDINGS = 10
REPAIR_ROUNDS = 3
REPAIR_REACHES = (1, 3)
SOFT_BORDER = 0.8
LARGEST_COLOUR_CHANGE = 55
COST_OF_A_LINE = 1000
COST_OF_A_WRONG_COLOUR = 500
COST_OF_A_BLUR = 200

type View = tuple[slice, slice]


def clear_line_mask(enlarged: Pixels, original: Pixels) -> Pixels:
    scale = enlarged.shape[0] // original.shape[0]
    permitted = permitted_contrasts(original, scale)
    return false_line_mask(
        enlarged, [limit + CLEAR_CONTRAST for limit in permitted]
    )


def reduced_mask(mask: Pixels, scale: int) -> Pixels:
    height, width = (side // scale for side in mask.shape)
    places: Pixels = mask.reshape(height, scale, width, scale).any((1, 3))
    return places


def clear_lines(mask: Pixels, scale: int) -> list[list[Place]]:
    rows, columns = np.nonzero(reduced_mask(mask, scale))
    waiting = set(zip(rows.tolist(), columns.tolist(), strict=True))

    parts = []
    while waiting:
        parts.append(take_part(waiting))

    return [part for part in parts if len(part) >= SHORTEST_LINE]


def view_around(line: list[Place], shape: tuple[int, ...]) -> View:
    places = np.array(line)
    first = np.maximum(places.min(0) - SURROUNDINGS, 0)
    last = np.minimum(places.max(0) + SURROUNDINGS + 1, shape[:2])

    return slice(first[0], last[0]), slice(first[1], last[1])


def larger(view: View, scale: int) -> View:
    rows, columns = (slice(s.start * scale, s.stop * scale) for s in view)
    return rows, columns


def soft_share(mask: Pixels, reach: int) -> Pixels:
    wide = window_extreme(
        mask.astype(np.float32), np.maximum, (1,) * (2 * reach)
    )
    image = Image.fromarray((wide * 255).astype(np.uint8))
    soft = image.filter(ImageFilter.GaussianBlur(SOFT_BORDER))

    share: Pixels = np.asarray(soft).astype(np.float32)[..., None] / 255
    return share


def possible_repairs(
    picture: Pixels, smooth: Pixels, mask: Pixels
) -> Iterator[tuple[float, Pixels]]:
    replacements = (
        (0, without_dark_lines(without_light_lines(picture))),
        (0, without_light_lines(without_dark_lines(picture))),
        (COST_OF_A_BLUR, smooth),
    )

    for reach in REPAIR_REACHES:
        share = soft_share(mask, reach)
        for cost, replacement in replacements:
            repaired = picture + (replacement - picture) * share
            yield cost + reach, repaired


def remaining_cost(repaired: Pixels, original: Pixels, scale: int) -> float:
    lines = clear_lines(clear_line_mask(repaired, original), scale)

    height, width, channels = original.shape
    small = repaired.reshape(height, scale, width, scale, channels).mean((1, 3))
    change = np.abs(small - original).max(2)
    wrong = int((change > LARGEST_COLOUR_CHANGE).sum())

    distance = float(distance_from_original(repaired, original).mean())
    return (
        len(lines) * COST_OF_A_LINE + wrong * COST_OF_A_WRONG_COLOUR + distance
    )


def repair_line(
    result: Pixels, smooth: Pixels, original: Pixels, line: list[Place]
) -> None:
    scale = result.shape[0] // original.shape[0]
    view = view_around(line, original.shape)
    large = larger(view, scale)

    picture, wanted = result[large], original[view]
    places = np.zeros(wanted.shape[:2], bool)
    rows, columns = np.array(line).T
    places[rows - view[0].start, columns - view[1].start] = True

    mask = clear_line_mask(picture, wanted)
    mask &= places.repeat(scale, 0).repeat(scale, 1)

    repairs = [
        (cost + remaining_cost(repaired, wanted, scale), repaired)
        for cost, repaired in possible_repairs(picture, smooth[large], mask)
    ]
    best_cost, best = min(repairs, key=lambda repair: repair[0])

    if best_cost < remaining_cost(picture, wanted, scale):
        result[large] = best


def repair_lines(result: Pixels, smooth: Pixels, original: Pixels) -> Pixels:
    scale = result.shape[0] // original.shape[0]
    repaired = result.copy()

    for _ in range(REPAIR_ROUNDS):
        lines = clear_lines(clear_line_mask(repaired, original), scale)
        if not lines:
            break

        for line in lines:
            repair_line(repaired, smooth, original, line)

    return repaired
