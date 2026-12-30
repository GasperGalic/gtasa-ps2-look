import math
import sys
import time
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageGrab
from tools.auto.game_memory import Game
from tools.auto.hold_weapon import CURRENT_SLOT, WEAPON_SLOTS

Point = tuple[float, float, float]

GAME_SPEED = 0xB7CB64
CLOUDY, RAINY = 4, 8
PICTURES_PER_SECOND = 10
SLOW_SPEED = 0.25
SECONDS_TO_LOAD = 8
SECONDS_TO_SETTLE = 0.05
HUD_PARTS = {"weapon": (0.72, 0.0, 1.0, 0.3), "minimap": (0.0, 0.7, 0.28, 1.0)}


class Scene(NamedTuple):
    start: Point
    end: Point
    speed: float
    hour: int
    weather: int
    camera_height: float


SCENES = {
    "1 Grove Street at dusk": Scene(
        (2450, -1660, 13.4), (2370, -1660, 13.4), 5, 20, CLOUDY, -0.1
    ),
    "2 Freeway by day": Scene(
        (1600, -1160, 25), (1200, -1160, 25), 25, 12, CLOUDY, -0.1
    ),
    "3 City at night in the rain": Scene(
        (1529, -1720, 13.6), (1529, -1600, 13.6), 10, 23, RAINY, -0.1
    ),
}
ICON_PLACE = Scene(
    (1529, -1668, 14.6), (1529, -1600, 14.6), 10, 12, CLOUDY, -0.1
)


def camera_angle(scene: Scene) -> float:
    dx, dy = scene.end[0] - scene.start[0], scene.end[1] - scene.start[1]
    return math.atan2(-dy, -dx)


def path_points(scene: Scene) -> Iterator[Point]:
    seconds = math.dist(scene.start, scene.end) / scene.speed
    count = round(seconds * PICTURES_PER_SECOND)

    for index in range(count + 1):
        part = index / count
        x, y, z = (
            first + (last - first) * part
            for first, last in zip(scene.start, scene.end, strict=True)
        )
        yield x, y, z


def hold_view(game: Game, scene: Scene, point: Point, seconds: float) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        game.set_clock(scene.hour)
        game.set_weather(scene.weather)
        game.place(game.player(), *point)
        game.turn_camera(camera_angle(scene), scene.camera_height)
        time.sleep(0.003)


def record_scene(game: Game, scene: Scene, folder: Path) -> int:
    folder.mkdir(parents=True)
    hold_view(game, scene, scene.start, SECONDS_TO_LOAD)

    count = 0
    game.write_floats(GAME_SPEED, SLOW_SPEED)
    try:
        for point in path_points(scene):
            hold_view(game, scene, point, SECONDS_TO_SETTLE)
            ImageGrab.grab().save(folder / f"{count:04}.jpg", quality=95)
            count += 1
    finally:
        game.write_floats(GAME_SPEED, 1)

    return count


def cut_part(
    picture: Image.Image, part: tuple[float, float, float, float]
) -> Image.Image:
    left, top, right, bottom = part
    width, height = picture.size
    return picture.crop(
        (
            round(left * width),
            round(top * height),
            round(right * width),
            round(bottom * height),
        )
    )


def record_icons(game: Game, folder: Path) -> None:
    folder.mkdir(parents=True)

    for slot in range(WEAPON_SLOTS):
        game.write(game.player() + CURRENT_SLOT, bytes([slot]))
        hold_view(game, ICON_PLACE, ICON_PLACE.start, 1)

        picture = ImageGrab.grab()
        for name, part in HUD_PARTS.items():
            cut_part(picture, part).save(folder / f"{name}-{slot:02}.png")


def main() -> None:
    game, folder = Game(int(sys.argv[1])), Path(sys.argv[2])

    for name, scene in SCENES.items():
        count = record_scene(game, scene, folder / name)
        print(f"{name}: {count} pictures")

    record_icons(game, folder / "4 Minimap and weapon icons")
    game.release_weather()


if __name__ == "__main__":
    main()
