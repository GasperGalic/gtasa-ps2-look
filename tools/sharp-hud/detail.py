import numpy as np
from picture_types import Pixels

WINDOW = 12
CLEAR_DETAIL = 30
FAINT_DETAIL = 5.5
LEAST_AGREEMENT = 0.7


def window_means(layer: Pixels, window: int) -> Pixels:
    sums = np.pad(layer.astype(np.float64).cumsum(0).cumsum(1), ((1, 0),) * 2)

    totals: Pixels = (
        sums[window:, window:]
        - sums[:-window, window:]
        - sums[window:, :-window]
        + sums[:-window, :-window]
    )
    return totals / window**2


def at_original_size(large: Pixels, original: Pixels) -> Pixels:
    height, width = original.shape[:2]
    down, across = large.shape[0] // height, large.shape[1] // width

    small: Pixels = large.reshape(
        height, down, width, across, *large.shape[2:]
    ).mean((1, 3))
    return small


def detail_agreement(
    small: Pixels, original: Pixels, window: int = WINDOW
) -> Pixels:
    window = min(window, *original.shape[:2])
    first, second = small.mean(2), original.mean(2)
    first_mean, second_mean = (
        window_means(layer, window) for layer in (first, second)
    )

    first_change = window_means(first**2, window) - first_mean**2
    second_change = window_means(second**2, window) - second_mean**2
    shared = window_means(first * second, window) - first_mean * second_mean

    faint = FAINT_DETAIL**2
    strength = np.sqrt((first_change + faint) * (second_change + faint))
    is_clear = np.maximum(first_change, second_change) > CLEAR_DETAIL**2

    agreement: Pixels = np.where(is_clear, shared / strength, 1)
    return agreement


def damaged_places(
    small: Pixels, original: Pixels, least_agreement: float = LEAST_AGREEMENT
) -> Pixels:
    agreement = detail_agreement(small, original)
    height, width = original.shape[:2]
    window = height - agreement.shape[0] + 1

    places = np.zeros((height, width), bool)
    for row, column in np.argwhere(agreement < least_agreement):
        places[row : row + window, column : column + window] = True

    return places
