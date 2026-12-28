import numpy as np
from picture_types import Pixels

GRADIENT_BLUR = 0.35
DIRECTION_BLUR = 1.3
STROKE_REACH = 2.2
LONG_STROKE_REACH = 3.6
ROUNDS = 2


def gaussian(layer: Pixels, sigma: float) -> Pixels:
    reach = max(1, int(sigma * 3))
    offsets = np.arange(-reach, reach + 1)
    weights = np.exp(-(offsets**2) / (2 * sigma**2))
    weights /= weights.sum()

    for axis in (0, 1):
        width = [(reach, reach) if a == axis else (0, 0) for a in (0, 1)]

        padded = np.pad(layer, width, "edge")
        length = layer.shape[axis]
        layer = np.asarray(
            sum(
                w * np.take(padded, np.arange(i, i + length), axis)
                for i, w in enumerate(weights)
            )
        )

    return layer


def sample(layer: Pixels, rows: Pixels, columns: Pixels) -> Pixels:
    rows = np.clip(rows, 0, layer.shape[0] - 1.001)
    columns = np.clip(columns, 0, layer.shape[1] - 1.001)

    top, left = rows.astype(int), columns.astype(int)
    down, right = rows - top, columns - left

    upper = layer[top, left] * (1 - right) + layer[top, left + 1] * right
    lower = (
        layer[top + 1, left] * (1 - right) + layer[top + 1, left + 1] * right
    )

    blended: Pixels = upper * (1 - down) + lower * down
    return blended


def line_direction(layer: Pixels, scale: int) -> tuple[Pixels, Pixels, Pixels]:
    vertical, horizontal = np.gradient(gaussian(layer, GRADIENT_BLUR * scale))

    xx, yy, xy = (
        gaussian(v, DIRECTION_BLUR * scale)
        for v in (horizontal**2, vertical**2, horizontal * vertical)
    )

    angle = 0.5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2
    straightness = np.sqrt((xx - yy) ** 2 + 4 * xy**2) / (xx + yy + 1e-6)
    return np.sin(angle), np.cos(angle), straightness**2


def smooth_along_lines(
    layer: Pixels, scale: int, stroke_reach: float = STROKE_REACH
) -> Pixels:
    rows, columns = np.mgrid[0 : layer.shape[0], 0 : layer.shape[1]].astype(
        np.float32
    )

    for _ in range(ROUNDS):
        down, right, straightness = line_direction(layer, scale)
        reach = stroke_reach * scale * straightness

        steps = np.linspace(-1, 1, 4 * scale + 1)
        weights = np.exp(-2 * steps**2)

        layer = (
            sum(
                w
                * sample(
                    layer, rows + s * reach * down, columns + s * reach * right
                )
                for s, w in zip(steps, weights, strict=False)
            )
            / weights.sum()
        )

    return layer
