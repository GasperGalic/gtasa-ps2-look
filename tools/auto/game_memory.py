import math
import time
from collections.abc import Iterable, Iterator
from typing import NamedTuple

from tools.shared.process_memory import ProcessMemory

FRAME_COUNTER, GAME_CLOCK = 0xB7CB4C, 0xB7CB84
UPDATE_PADS, UPDATE_MOUSE_CALL = 0x541DD0, 0x541DD7
PAD_BUTTONS, PAD_VALUES = 0xB73458, 24
MOUSE_STATE, MOUSE_STATE_SIZE = 0xB73418, 20
PLAYER = 0xB7CD98
CURRENT_VEHICLE = 0xBA18FC
PED_POOL, VEHICLE_POOL = 0xB74490, 0xB74494
VEHICLE_SIZE = 0xA18
FIRST_SCRIPT = 0xA8B42C
MISSION_CHECK, MISSION_FLAG_OFFSET = 0x464D50, 0xA476AC
JUMP, JUMP_SIZE, SCRIPT_SPACE_OPERAND = 0xE9, 5, 11
AREA, CUTSCENE_PLAYING, CONTROL_LOCK = 0xB72914, 0xB5F851, 0xB73566
CLOCK_HOUR, CLOCK_MINUTE = 0xB70153, 0xB70152
WEATHERS = (0xC81318, 0xC8131C, 0xC81320)
CAMERA_ANGLE, CAMERA_HEIGHT = 0xB6F258, 0xB6F248
MAP_CACHE_USED, MAP_CACHE_LIMIT = 0x8E4CB4, 0x8A5A80
MENU_OPEN, MENU_PAGE, MENU_ITEM = 0xBA67A4, 0xBA68A5, 0xBA679C
MATRIX, POSITION, SPEED, MODEL = 0x14, 0x30, 0x44, 0x22
TURN_SPEED = 0x50
PLAYER_STATE = 0xB7CE74
PLAYER_WANTED, WANTED_STARS = 0xB7CD9C, 0x2C
MONEY, HEALTH, ENTITY_AREA = 0xB7CE50, 0x540, 0x2F
MISSION_START_OFFSETS = range(0xF33A, 0xF473, 0x34)
MISSION_START_CODE = b"\x17\x04\x04"
SCREEN_DARKNESS = 0xB6FC24
SCRIPT_LIMIT = 200
STREET_PLACE = (1529.0, -1668.0, 14.6)


class Script(NamedTuple):
    name: str
    is_mission: bool
    is_active: bool


class Movement(NamedTuple):
    frames_per_second: float
    longest_pause_ms: float


class Game(ProcessMemory):
    def frame(self) -> int:
        return self.number(FRAME_COUNTER)

    def player(self) -> int:
        return self.number(PLAYER)

    def vehicle(self) -> int:
        return self.number(CURRENT_VEHICLE)

    def matrix(self, entity: int) -> int:
        return self.number(entity + MATRIX)

    def position(self, entity: int) -> tuple[float, ...]:
        return self.floats(self.matrix(entity) + POSITION, 3)

    def place(self, entity: int, x: float, y: float, z: float) -> None:
        self.write_floats(self.matrix(entity) + POSITION, x, y, z)
        self.write_floats(entity + SPEED, 0, 0, 0)

    def set_clock(self, hour: int, minute: int = 0) -> None:
        self.write(CLOCK_MINUTE, bytes([minute]))
        self.write(CLOCK_HOUR, bytes([hour]))

    def clock(self) -> tuple[int, int]:
        return self.number(CLOCK_HOUR, 1), self.number(CLOCK_MINUTE, 1)

    def set_weather(self, weather: int) -> None:
        for address in WEATHERS:
            self.write(address, weather.to_bytes(2, "little", signed=True))

    def release_weather(self) -> None:
        self.write(WEATHERS[0], b"\xff\xff")

    def turn_camera(self, angle: float, height: float | None = None) -> None:
        self.write_floats(CAMERA_ANGLE, angle)
        if height is not None:
            self.write_floats(CAMERA_HEIGHT, height)

    def area(self) -> int:
        return self.number(AREA)

    def enter_area(self, area: int) -> None:
        self.write(AREA, area.to_bytes(4, "little"))
        self.write(self.player() + ENTITY_AREA, bytes([area]))

    def money(self) -> int:
        return self.number(MONEY)

    def set_money(self, money: int) -> None:
        self.write(MONEY, (money % 2**32).to_bytes(4, "little"))

    def set_health(self, health: float) -> None:
        self.write_floats(self.player() + HEALTH, health)

    def stars(self) -> int:
        return self.number(self.number(PLAYER_WANTED) + WANTED_STARS)

    def remove_stars(self) -> None:
        wanted = self.number(PLAYER_WANTED)
        for address in (wanted, wanted + WANTED_STARS):
            self.write(address, bytes(4))

    def is_free(self) -> bool:
        return self.number(PLAYER_STATE, 1) == 0

    def is_cutscene_playing(self) -> bool:
        return self.number(CUTSCENE_PLAYING, 1) != 0

    def is_screen_visible(self) -> bool:
        return self.floats(SCREEN_DARKNESS, 1) == (0.0,)

    def is_menu_open(self) -> bool:
        return self.number(MENU_OPEN, 1) != 0

    def is_playing(self) -> bool:
        return self.player() != 0 and not self.is_menu_open()

    def has_control(self) -> bool:
        locked = self.number(CONTROL_LOCK, 2)
        return not locked and not self.is_cutscene_playing()

    def script_space(self) -> int:
        code = MISSION_CHECK
        if self.number(code, 1) == JUMP:
            distance = self.number(code + 1)
            code = (code + JUMP_SIZE + distance) % 2**32

        return self.number(code + SCRIPT_SPACE_OPERAND)

    def mission_flag(self) -> int:
        offset = self.number(MISSION_FLAG_OFFSET)
        return self.number(self.script_space() + offset) if offset else 0

    def missions_at_marker(self) -> list[int]:
        size = len(MISSION_START_CODE)
        missions = []

        for offset in MISSION_START_OFFSETS:
            start = self.script_space() + offset
            if self.read(start, size) != MISSION_START_CODE:
                raise OSError("The script does not start a mission here.")

            missions.append(self.number(start + size, 1))

        return missions

    def set_missions_at_marker(self, missions: Iterable[int]) -> None:
        starts = zip(MISSION_START_OFFSETS, missions, strict=True)

        for offset, mission in starts:
            address = self.script_space() + offset + len(MISSION_START_CODE)
            self.write(address, bytes([mission]))

    def change_next_mission(self, mission: int) -> list[int]:
        previous = self.missions_at_marker()
        self.set_missions_at_marker([mission] * len(previous))
        return previous

    def scripts(self) -> Iterator[Script]:
        script = self.number(FIRST_SCRIPT)
        for _ in range(SCRIPT_LIMIT):
            if not script:
                return

            name = self.read(script + 0x8, 8).split(b"\0")[0].decode("latin1")
            is_mission = self.number(script + 0xDC, 1) != 0
            yield Script(name, is_mission, self.number(script + 0xC4, 1) != 0)

            script = self.number(script)

    def pool(self, address: int) -> tuple[int, list[int]]:
        pool = self.number(address)
        objects, flags, size = (self.number(pool + 4 * i) for i in range(3))
        states = self.read(flags, size)
        return objects, [i for i, state in enumerate(states) if state < 0x80]

    def pool_count(self, address: int) -> int:
        return len(self.pool(address)[1])

    def nearest_vehicle(self, model: int) -> int | None:
        objects, used = self.pool(VEHICLE_POOL)
        vehicles = [objects + index * VEHICLE_SIZE for index in used]
        here = self.position(self.player())

        return min(
            (v for v in vehicles if self.number(v + MODEL, 2) == model),
            key=lambda v: math.dist(here, self.position(v)),
            default=None,
        )

    def hold_player(
        self, x: float, y: float, z: float, seconds: float
    ) -> Movement:
        start = pause_start = time.monotonic()
        first = last = self.frame()
        longest = 0.0

        while time.monotonic() - start < seconds:
            if self.player():
                self.place(self.player(), x, y, z)

            frame, now = self.frame(), time.monotonic()
            if frame != last:
                longest = max(longest, now - pause_start)
                last, pause_start = frame, now

            time.sleep(0.003)

        rate = (self.frame() - first) / (time.monotonic() - start)
        return Movement(rate, longest * 1000)

    def frames_per_second(self, seconds: float = 8) -> float:
        first, start = self.frame(), time.monotonic()
        time.sleep(seconds)
        return (self.frame() - first) / (time.monotonic() - start)
