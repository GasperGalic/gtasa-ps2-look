from collections.abc import Sequence
from typing import Any, TypedDict

from numpy.typing import NDArray

type Pixels = NDArray[Any]
type Point = tuple[float, float]
type Points = Sequence[Point]
type Colour = tuple[int, int, int, int]


class Texture(TypedDict):
    name: str
    format: int
    d3d: bytes
    width: int
    height: int
    depth: int
    levels: int
    flags: int
    filter: int
    raw: bytes
