import argparse
import math
import struct
import sys
import time
from pathlib import Path

from tools.auto.game_memory import (
    MAP_CACHE_LIMIT,
    MAP_CACHE_USED,
    MENU_PAGE,
    PED_POOL,
    VEHICLE_POOL,
    Game,
)

ROUTE = (
    (1900, -2400),
    (2400, -1200),
    (1400, -900),
    (600, -1500),
    (-400, -600),
    (-1600, -500),
    (-2300, -1600),
    (-2000, 300),
    (-2500, 1200),
    (-1500, 2300),
    (-300, 1500),
    (1000, 2500),
    (2100, 1600),
    (2000, 700),
    (1300, 300),
    (200, -200),
)
SPEED = 60
NORMAL_HEIGHT, MOUNTAIN_HEIGHT = 190, 560
REPORT_SECONDS, FROZEN_SECONDS = 60, 15
SMALL_ADDRESS_LIMIT, LARGE_ADDRESS_LIMIT = 0x7FFE0000, 0xFFFE0000
LARGE_ADDRESS_FLAG = 0x20
JET_ENGINE, FULL_ENGINE_SPEED = 0x4C0, 1000.0


def address_limit(program: Path) -> int:
    with program.open("rb") as file:
        header = file.read(1024)

    signature = struct.unpack_from("<I", header, 60)[0]
    flags = struct.unpack_from("<H", header, signature + 22)[0]

    is_large = flags & LARGE_ADDRESS_FLAG
    return LARGE_ADDRESS_LIMIT if is_large else SMALL_ADDRESS_LIMIT


class Traveller:
    def __init__(self) -> None:
        self.next_stop = 1
        self.x, self.y = map(float, ROUTE[0])

    def advance(self, seconds: float) -> tuple[float, float, float]:
        target_x, target_y = ROUTE[self.next_stop]
        distance = math.hypot(target_x - self.x, target_y - self.y)
        step = SPEED * seconds

        if distance <= step:
            self.x, self.y = float(target_x), float(target_y)
            self.next_stop = (self.next_stop + 1) % len(ROUTE)
        else:
            self.x += (target_x - self.x) / distance * step
            self.y += (target_y - self.y) / distance * step

        is_near_mountain = -2700 < self.x < -1900 and self.y <= -1000
        height = MOUNTAIN_HEIGHT if is_near_mountain else NORMAL_HEIGHT
        return self.x, self.y, height


def report(game: Game, limit: int, rate: float, longest: float) -> str:
    free, largest = game.free_megabytes(limit)
    used = game.number(MAP_CACHE_USED) >> 20
    allowed = game.number(MAP_CACHE_LIMIT) >> 20

    return (
        f"fps {rate:.1f}  longest pause {longest * 1000:.0f} ms"
        f"  memory {game.private_megabytes()} MB"
        f"  map cache {used} of {allowed} MB"
        f"  free {free} MB, largest block {largest} MB"
        f"  people {game.pool_count(PED_POOL)}"
        f"  vehicles {game.pool_count(VEHICLE_POOL)}"
    )


def reason_for_stop(game: Game) -> str:
    if game.is_menu_open():
        return f"Menu page {game.number(MENU_PAGE, 1):#04x} is open."
    if not game.is_free():
        return "CJ died or the police arrested him."
    return "There is no player."


def fly(game: Game, limit: int, seconds: float) -> bool:
    traveller = Traveller()
    vehicle = game.vehicle()
    start = previous = frame_time = report_time = time.monotonic()
    frame = report_frame = game.frame()
    longest = 0.0

    while previous - start < seconds:
        now = time.monotonic()

        if not (game.is_playing() and game.is_free()):
            print(f"{now - start:4.0f} s  {reason_for_stop(game)}")
            return False

        place = traveller.advance(min(now - previous, 0.1))
        previous = now
        game.place(vehicle or game.player(), *place)
        if vehicle:
            game.write_floats(vehicle + JET_ENGINE, FULL_ENGINE_SPEED)

        if game.frame() != frame:
            longest = max(longest, now - frame_time)
            frame, frame_time = game.frame(), now
        elif now - frame_time > FROZEN_SECONDS:
            print("The game stopped at", place)
            return False

        if now - report_time >= REPORT_SECONDS:
            rate = (frame - report_frame) / (now - report_time)
            text = report(game, limit, rate, longest)
            print(f"{now - start:4.0f} s  {text}", flush=True)
            report_time, report_frame, longest = now, frame, 0.0

        time.sleep(0.004)

    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("process", type=int)
    parser.add_argument("program", type=Path)
    parser.add_argument("--minutes", type=float, default=16)
    arguments = parser.parse_args()

    game = Game(arguments.process)
    limit = address_limit(arguments.program)
    passed = fly(game, limit, arguments.minutes * 60 + 5)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
