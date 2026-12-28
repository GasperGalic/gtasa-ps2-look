from typing import Any

import numpy as np
import potrace
from picture_types import Pixels
from PIL import Image, ImageDraw

CORNER_THRESHOLD = 1.15
CURVE_TOLERANCE = 3
SMALLEST_SPOT = 40
CURVE_STEPS = 24
SUPERSAMPLE = 4


def bezier(start: Pixels, a: Pixels, b: Pixels, end: Pixels) -> Pixels:
    t = np.linspace(0, 1, CURVE_STEPS)[1:, None]

    return (
        (1 - t) ** 3 * start
        + 3 * t * (1 - t) ** 2 * a
        + 3 * t * t * (1 - t) * b
        + t**3 * end
    )


def point(p: Any) -> Pixels:
    return np.array([p.x, p.y])


def outline_points(curve: Any) -> Pixels:
    points = [point(curve.start_point)[None]]

    for segment in curve.segments:
        start = points[-1][-1]
        if segment.is_corner:
            points.append(
                np.array([point(segment.c), point(segment.end_point)])
            )
        else:
            points.append(
                bezier(
                    start,
                    point(segment.c1),
                    point(segment.c2),
                    point(segment.end_point),
                )
            )

    return np.concatenate(points)


def trace(layer: Pixels) -> Pixels:
    size = (layer.shape[1] * SUPERSAMPLE, layer.shape[0] * SUPERSAMPLE)
    filled = np.zeros(size[::-1], bool)

    curves = potrace.Bitmap(layer <= 0.5).trace(
        turdsize=SMALLEST_SPOT,
        alphamax=CORNER_THRESHOLD,
        opticurve=True,
        opttolerance=CURVE_TOLERANCE,
    )

    for curve in curves:
        mask = Image.new("1", size)
        ImageDraw.Draw(mask).polygon(
            [tuple(p) for p in outline_points(curve) * SUPERSAMPLE], fill=1
        )
        filled ^= np.asarray(mask)

    return (
        np.asarray(
            Image.fromarray(filled.astype(np.uint8) * 255).reduce(SUPERSAMPLE)
        ).astype(np.float32)
        / 255
    )
