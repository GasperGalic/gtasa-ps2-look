from typing import NamedTuple

import numpy as np
from detail import at_original_size
from picture_types import Pixels
from repair_lines import (
    SHORTEST_LINE,
    clear_line_mask,
    reduced_mask,
)

AREA = 128
WRONG_COLOUR = 70
BUILDING_WHITE = 200
SMALLEST_BUILDING = 4


class AreaFaults(NamedTuple):
    false_lines: int
    joined_buildings: int
    wrong_pixels: int
    column: int
    row: int


def brightness(pixels: Pixels) -> Pixels:
    return pixels.min(axis=2)


def label_parts(mask: Pixels) -> Pixels:
    labels = np.where(mask, np.arange(1, mask.size + 1).reshape(mask.shape), 0)

    while True:
        spread = labels.copy()

        for axis in (0, 1):
            for step in (1, -1):
                moved = np.roll(labels, step, axis)
                edge: list[slice | int] = [slice(None)] * 2
                edge[axis] = 0 if step == 1 else -1
                moved[tuple(edge)] = 0
                spread = np.maximum(spread, moved)

        spread = np.where(mask, spread, 0)
        if (spread == labels).all():
            return labels
        labels = spread


def joined_buildings(original: Pixels, result: Pixels) -> int:
    before, after = (
        label_parts(brightness(original) > BUILDING_WHITE),
        label_parts(brightness(result) > BUILDING_WHITE),
    )

    names, sizes = np.unique(before[before > 0], return_counts=True)
    large = set(names[sizes >= SMALLEST_BUILDING].tolist())

    pairs = {
        (int(b), int(a))
        for b, a in zip(before.ravel(), after.ravel(), strict=False)
        if b in large and a
    }

    groups: dict[int, list[int]] = {}
    for b, a in pairs:
        groups.setdefault(a, []).append(b)

    return sum(len(group) - 1 for group in groups.values())


def count_lines(places: Pixels) -> int:
    parts = label_parts(places)
    sizes = np.unique(parts[parts > 0], return_counts=True)[1]
    return int((sizes >= SHORTEST_LINE).sum())


def map_faults(original: Pixels, enlarged: Pixels) -> list[AreaFaults]:
    scale = enlarged.shape[0] // original.shape[0]
    wanted, large = (p.astype(np.float32) for p in (original, enlarged))

    lines = reduced_mask(clear_line_mask(large, wanted), scale)
    result = at_original_size(large, wanted).round()
    difference = np.abs(wanted - result).max(axis=2)

    faults = []
    for top in range(0, original.shape[0], AREA):
        for left in range(0, original.shape[1], AREA):
            view = (slice(top, top + AREA), slice(left, left + AREA))
            faults.append(
                AreaFaults(
                    count_lines(lines[view]),
                    joined_buildings(wanted[view], result[view]),
                    int((difference[view] > WRONG_COLOUR).sum()),
                    left // AREA,
                    top // AREA,
                )
            )

    return faults
