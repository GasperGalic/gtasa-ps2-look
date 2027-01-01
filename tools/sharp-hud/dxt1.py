import io
import os
import struct
from concurrent.futures import ThreadPoolExecutor
from typing import NamedTuple

import numpy as np
from picture_types import Pixels
from PIL import Image

BLOCK = 4
BLOCKS_AT_ONCE = 2048
FIT_ROUNDS = 4
CHANNEL_LIMITS = np.array([31, 63, 31], np.float32)
SHARES = np.array([0, 1 / 3, 2 / 3, 1], np.float32)
STORED_CODES = np.array([1, 3, 2, 0], np.uint32)
CODES_WHEN_EQUAL = 0
SMALLEST_DETERMINANT = 1e-4


class Fit(NamedTuple):
    dark: Pixels
    light: Pixels
    places: Pixels
    error: Pixels


def split_into_blocks(image: Image.Image) -> Pixels:
    pixels = np.asarray(image.convert("RGB"))
    height, width, channels = pixels.shape

    grid = pixels.reshape(
        height // BLOCK, BLOCK, width // BLOCK, BLOCK, channels
    )
    return grid.swapaxes(1, 2).reshape(-1, BLOCK * BLOCK, channels)


def to_565(colours: Pixels) -> Pixels:
    levels: Pixels = np.round(colours * CHANNEL_LIMITS / 255)
    return np.clip(levels, 0, CHANNEL_LIMITS)


def from_565(levels: Pixels) -> Pixels:
    red, green, blue = np.moveaxis(levels.astype(np.int32), -1, 0)

    return np.stack(
        [
            red << 3 | red >> 2,
            green << 2 | green >> 4,
            blue << 3 | blue >> 2,
        ],
        -1,
    ).astype(np.float32)


def choose_places(blocks: Pixels, dark: Pixels, light: Pixels) -> Fit:
    first, last = from_565(dark), from_565(light)
    palette = first[:, None] + (last - first)[:, None] * SHARES[:, None]

    distances = ((blocks[:, :, None] - palette[:, None]) ** 2).sum(3)
    return Fit(dark, light, distances.argmin(2), distances.min(2).sum(1))


def ends_for_places(blocks: Pixels, fit: Fit) -> tuple[Pixels, Pixels]:
    light_share = SHARES[fit.places]
    dark_share = 1 - light_share

    dark_square = (dark_share**2).sum(1)[:, None]
    light_square = (light_share**2).sum(1)[:, None]
    mixed = (dark_share * light_share).sum(1)[:, None]
    dark_sum = (dark_share[..., None] * blocks).sum(1)
    light_sum = (light_share[..., None] * blocks).sum(1)

    determinant = dark_square * light_square - mixed**2
    has_answer = determinant > SMALLEST_DETERMINANT
    divisor = np.where(has_answer, determinant, 1)

    dark = (light_square * dark_sum - mixed * light_sum) / divisor
    light = (dark_square * light_sum - mixed * dark_sum) / divisor
    return (
        np.where(has_answer, dark, from_565(fit.dark)),
        np.where(has_answer, light, from_565(fit.light)),
    )


def ends_on_main_axis(blocks: Pixels) -> tuple[Pixels, Pixels]:
    middle = blocks.mean(1)
    offsets = blocks - middle[:, None]

    spread = np.einsum("nij,nik->njk", offsets, offsets)
    axis = np.linalg.eigh(spread)[1][:, :, -1]
    positions = np.einsum("nij,nj->ni", offsets, axis)

    return (
        middle + axis * positions.min(1, keepdims=True),
        middle + axis * positions.max(1, keepdims=True),
    )


def darkest_and_lightest(blocks: Pixels) -> tuple[Pixels, Pixels]:
    brightness = blocks.sum(2)
    rows = np.arange(len(blocks))

    return (
        blocks[rows, brightness.argmin(1)],
        blocks[rows, brightness.argmax(1)],
    )


def better_fit(first: Fit, second: Fit) -> Fit:
    is_better = second.error < first.error

    return Fit(
        *(
            np.where(is_better.reshape(-1, *[1] * (old.ndim - 1)), new, old)
            for old, new in zip(first, second, strict=True)
        )
    )


def best_fit(blocks: Pixels) -> Fit:
    fits = []

    for dark, light in (
        ends_on_main_axis(blocks),
        darkest_and_lightest(blocks),
    ):
        fit = best = choose_places(blocks, to_565(dark), to_565(light))

        for _ in range(FIT_ROUNDS - 1):
            dark, light = ends_for_places(blocks, fit)
            fit = choose_places(blocks, to_565(dark), to_565(light))
            best = better_fit(best, fit)

        fits.append(best)

    return better_fit(*fits)


def packed_colour(levels: Pixels) -> Pixels:
    red, green, blue = np.moveaxis(levels.astype(np.uint32), -1, 0)
    packed: Pixels = red << 11 | green << 5 | blue
    return packed


def store(fit: Fit) -> Pixels:
    dark, light = packed_colour(fit.dark), packed_colour(fit.light)
    is_reversed = dark > light
    places = np.where(is_reversed[:, None], 3 - fit.places, fit.places)

    codes = STORED_CODES[places]
    codes[dark == light] = CODES_WHEN_EQUAL
    shifts = np.arange(BLOCK * BLOCK, dtype=np.uint32) * 2

    stored = np.empty(len(dark), [("ends", "<u2", 2), ("codes", "<u4")])
    stored["ends"][:, 0] = np.maximum(dark, light)
    stored["ends"][:, 1] = np.minimum(dark, light)
    stored["codes"] = np.bitwise_or.reduce(codes << shifts, axis=1)
    return stored


def compress(image: Image.Image) -> bytes:
    blocks, order = np.unique(
        split_into_blocks(image), axis=0, return_inverse=True
    )
    parts = [
        blocks[start : start + BLOCKS_AT_ONCE].astype(np.float32)
        for start in range(0, len(blocks), BLOCKS_AT_ONCE)
    ]

    with ThreadPoolExecutor(os.cpu_count()) as pool:
        stored = list(pool.map(lambda part: store(best_fit(part)), parts))

    return np.concatenate(stored)[order.ravel()].tobytes()


def dds_file(size: tuple[int, int], blocks: bytes) -> bytes:
    width, height = size
    pixel_format = struct.pack("<II4s5I", 32, 4, b"DXT1", 0, 0, 0, 0, 0)
    head = struct.pack(
        "<4s7I44x", b"DDS ", 124, 0x81007, height, width, len(blocks), 0, 1
    )

    return head + pixel_format + struct.pack("<5I", 0x1000, 0, 0, 0, 0) + blocks


def decoded(size: tuple[int, int], blocks: bytes) -> Image.Image:
    return Image.open(io.BytesIO(dds_file(size, blocks))).convert("RGB")
