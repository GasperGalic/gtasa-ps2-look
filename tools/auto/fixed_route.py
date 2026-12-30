import math
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageGrab
from tools.auto.game_memory import WEATHERS, Game
from tools.auto.hold_weapon import (
    CURRENT_SLOT,
    FIRST_WEAPON,
    WEAPON_SIZE,
    WEAPON_SLOTS,
)
from tools.shared.game_window import fills_main_screen, focus, is_in_front

Point = tuple[float, float, float]

GAME_SPEED = 0xB7CB64
CHOSEN_SLOT = 0xB7CDBC
INDOOR_COLOURS = 0xB7C484
CURRENT_HEADING, WANTED_HEADING = 0x558, 0x55C
TRAFFIC_AMOUNT, PEOPLE_AMOUNT = 0x8A5B20, 0x8D2530
CLOUDY, RAINY = 4, 8
OUTDOORS, FIST_SLOT = 0, 0
PICTURES_PER_SECOND = 10
SLOW_SPEED = 0.25
FRAMES_TO_LOAD, FRAMES_TO_SHOW_ICON, NEW_FRAMES = 240, 30, 3
SECONDS_TO_LOAD = 8
FRAME_WAIT_LIMIT = 5
WAKE_ATTEMPTS, FRAMES_WHEN_AWAKE = 10, 20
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
        (2450, -1658.9, 13.3), (2350, -1658.9, 13.4), 5, 20, CLOUDY, -0.1
    ),
    "2 Freeway by day": Scene(
        (1610.1, -1370, 28.6), (1610.1, -1640, 28.6), 25, 12, CLOUDY, -0.1
    ),
    "3 City at night in the rain": Scene(
        (1529.5, -1725, 13.4), (1529.5, -1600, 13.4), 10, 23, RAINY, -0.1
    ),
}
EMPTY_PLACE = Scene(
    (2900, -2300, 600), (2900, -2250, 600), 10, 12, CLOUDY, -0.1
)
ICON_PLACE = Scene(
    (1529.5, -1668, 13.4), (1529.5, -1600, 13.4), 10, 12, CLOUDY, -0.1
)


def camera_angle(scene: Scene) -> float:
    dx, dy = scene.end[0] - scene.start[0], scene.end[1] - scene.start[1]
    return math.atan2(-dy, -dx)


def heading(scene: Scene) -> float:
    dx, dy = scene.end[0] - scene.start[0], scene.end[1] - scene.start[1]
    return math.atan2(-dx, dy)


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


def set_view(game: Game, scene: Scene, point: Point) -> None:
    game.set_clock(scene.hour)
    game.set_weather(scene.weather)
    game.place(game.player(), *point)
    for offset in (CURRENT_HEADING, WANTED_HEADING):
        game.write_floats(game.player() + offset, heading(scene))
    game.turn_camera(camera_angle(scene), scene.camera_height)


def hold_view(game: Game, scene: Scene, point: Point, frames: int) -> None:
    first = last = game.frame()
    last_change = time.monotonic()

    while last - first < frames:
        is_stuck = time.monotonic() - last_change > FRAME_WAIT_LIMIT
        if is_stuck or not is_in_front():
            raise RuntimeError("The game stopped or is not in front.")

        set_view(game, scene, point)
        time.sleep(0.003)

        if game.frame() != last:
            last, last_change = game.frame(), time.monotonic()


def can_record(game: Game) -> bool:
    return game.is_playing() and game.has_control() and game.is_free()


def start_problem(game: Game) -> str | None:
    if not game.is_playing():
        return "Load a save and close the menu first."
    if game.vehicle():
        return "Leave the vehicle first."
    if game.stars():
        return "Lose the police stars first."

    has_mission_script = any(script.is_mission for script in game.scripts())
    if has_mission_script or game.mission_flag() or not can_record(game):
        return "Finish the mission or the cutscene first."

    return None


def take_picture(game: Game) -> Image.Image:
    if not is_in_front() or not fills_main_screen():
        raise RuntimeError("The game must fill the main screen.")
    if not game.is_free():
        raise RuntimeError("CJ died, or the police arrested him.")
    if game.stars() or not can_record(game):
        raise RuntimeError("The menu, a scene or a police chase started.")

    return ImageGrab.grab()


def wake_game(game: Game, place: Point) -> bool:
    for _ in range(WAKE_ATTEMPTS):
        focus()

        before = game.frame()
        game.hold_player(*place, 1)
        if is_in_front() and game.frame() - before >= FRAMES_WHEN_AWAKE:
            return game.is_playing()

    return False


def return_to_street(game: Game) -> None:
    if wake_game(game, ICON_PLACE.start):
        game.hold_player(*ICON_PLACE.start, SECONDS_TO_LOAD)
    else:
        print("The game did not continue. Load your save again.")


@contextmanager
def recording_state(game: Game) -> Iterator[None]:
    values = (GAME_SPEED, TRAFFIC_AMOUNT, PEOPLE_AMOUNT)

    slot, clock = game.read(CHOSEN_SLOT, 1), game.clock()
    before = {address: game.read(address, 4) for address in values}
    weathers = {address: game.read(address, 2) for address in WEATHERS}

    try:
        game.write_floats(TRAFFIC_AMOUNT, 0)
        game.write_floats(PEOPLE_AMOUNT, 0)
        yield
    finally:
        for address, value in (before | weathers).items():
            game.write(address, value)
        game.write(CHOSEN_SLOT, slot)
        game.set_clock(*clock)
        return_to_street(game)


def record_scene(game: Game, scene: Scene, folder: Path) -> int:
    folder.mkdir(parents=True)
    game.write_floats(GAME_SPEED, 1)
    hold_view(game, scene, scene.start, FRAMES_TO_LOAD)
    game.write_floats(GAME_SPEED, SLOW_SPEED)

    count = 0
    for point in path_points(scene):
        hold_view(game, scene, point, NEW_FRAMES)
        take_picture(game).save(folder / f"{count:04}.jpg", quality=95)
        count += 1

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


def shown_slots(game: Game) -> list[int]:
    first = game.player() + FIRST_WEAPON
    return [
        slot
        for slot in range(WEAPON_SLOTS)
        if slot == FIST_SLOT or game.number(first + WEAPON_SIZE * slot)
    ]


def record_icons(game: Game, folder: Path) -> int:
    folder.mkdir(parents=True)
    game.write_floats(GAME_SPEED, 1)

    count = 0
    for slot in shown_slots(game):
        game.write(CHOSEN_SLOT, bytes([slot]))
        hold_view(game, ICON_PLACE, ICON_PLACE.start, FRAMES_TO_SHOW_ICON)
        if game.number(game.player() + CURRENT_SLOT, 1) != slot:
            print(f"The game does not show weapon slot {slot}.")
            continue

        picture = take_picture(game)
        for name, part in HUD_PARTS.items():
            cut_part(picture, part).save(folder / f"{name}-{slot:02}.png")
        count += 1

    return count


def go_outdoors(game: Game) -> None:
    game.enter_area(OUTDOORS)
    game.write(INDOOR_COLOURS, bytes(4))


def record_route(game: Game, folder: Path) -> None:
    with recording_state(game):
        hold_view(game, EMPTY_PLACE, EMPTY_PLACE.start, FRAMES_TO_LOAD)

        for name, scene in SCENES.items():
            count = record_scene(game, scene, folder / name)
            print(f"{name}: {count} pictures")

        count = record_icons(game, folder / "4 Minimap and weapon icons")
        print(f"4 Weapon icons: {count} of {WEAPON_SLOTS} slots")


def main() -> None:
    game, folder = Game(int(sys.argv[1])), Path(sys.argv[2])
    problem = start_problem(game)
    if folder.exists():
        problem = "Use a new folder for the recording."
    if problem:
        sys.exit(problem)

    x, y, z = game.position(game.player())
    if not wake_game(game, (x, y, z)):
        sys.exit("The game does not come to the front.")
    go_outdoors(game)

    try:
        record_route(game, folder)
    except RuntimeError as reason:
        sys.exit(f"The recording stopped. {reason}")
    except OSError as error:
        sys.exit(f"The game closed, or a picture was not saved. {error}")


if __name__ == "__main__":
    main()
