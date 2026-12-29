import sys

import numpy as np
from false_lines import false_line_mask, permitted_contrasts
from picture_types import Pixels
from PIL import Image

AREA = 128
WRONG_COLOUR = 70
BUILDING_WHITE = 200
SMALLEST_BUILDING = 4
SHORTEST_LINE = 3
CLEAR_CONTRAST = 20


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


def false_line_places(original: Pixels, enlarged: Pixels) -> Pixels:
    scale = enlarged.shape[0] // original.shape[0]
    permitted = permitted_contrasts(original.astype(np.float32), scale)
    clear = [limit + CLEAR_CONTRAST for limit in permitted]
    mask = false_line_mask(enlarged.astype(np.float32), clear)

    height, width = original.shape[:2]
    places: Pixels = mask.reshape(height, scale, width, scale).any((1, 3))
    return places


def count_lines(places: Pixels) -> int:
    parts = label_parts(places)
    sizes = np.unique(parts[parts > 0], return_counts=True)[1]
    return int((sizes >= SHORTEST_LINE).sum())


original = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
enlarged = Image.open(sys.argv[2]).convert("RGB")
result = np.asarray(
    enlarged.resize(original.shape[1::-1], Image.Resampling.BOX)
).astype(int)
difference = np.abs(original - result).max(axis=2)
lines = false_line_places(original, np.asarray(enlarged))
report = []
for top in range(0, original.shape[0], AREA):
    for left in range(0, original.shape[1], AREA):
        view = (slice(top, top + AREA), slice(left, left + AREA))
        report.append(
            (
                count_lines(lines[view]),
                joined_buildings(original[view], result[view]),
                int((difference[view] > WRONG_COLOUR).sum()),
                left // AREA,
                top // AREA,
            )
        )
print(
    "false lines",
    sum(r[0] for r in report),
    "| joined buildings",
    sum(r[1] for r in report),
    "| wrong pixels",
    sum(r[2] for r in report),
)
for false, joined, wrong, column, row in sorted(report, reverse=True)[:12]:
    print(
        f"column {column} row {row}: {false} false lines, "
        f"{joined} joined, {wrong} wrong pixels"
    )
