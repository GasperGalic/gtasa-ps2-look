import argparse
import contextlib
import itertools
import json
import math
import struct
import sys
import time
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

from tools.auto.check_keys import enter_new_car
from tools.auto.fixed_route import (
    PEOPLE_AMOUNT,
    TRAFFIC_AMOUNT,
    go_outdoors,
    start_problem,
    wake_game,
)
from tools.auto.game_memory import (
    GAME_CLOCK,
    MOUSE_STATE,
    MOUSE_STATE_SIZE,
    PAD_BUTTONS,
    PAD_VALUES,
    SPEED,
    TURN_SPEED,
    UPDATE_MOUSE_CALL,
    UPDATE_PADS,
    Game,
)
from tools.auto.picture_rate import is_wanted_rate, read_seconds
from tools.shared.game_window import focus, is_in_front

STEER, HANDBRAKE, BRAKE, GAS = 0, 6, 14, 16
CALL, RETURN = b"\xe8", b"\xc3"
RUNWAY = (1500.0, -2493.0, 14.3)
FACING_EAST = (0, -1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0)
SUNNY, NOON = 1, 12
SECONDS_TO_LOAD, PAIRS_TO_HOLD, STEPS_TO_SETTLE = 8, 15, 90
FORWARD, ACCEPTED_MOVE = 0x10, 2.0
LOWEST_START = 12.0
STOPPED_SPEED, STOPPED_STEPS, LONGEST_STOP = 0.001, 30, 600
STEP_WAIT, CHECK_WAIT, STEP_LIMIT = 0.018, 0.002, 2.0
FRAME_READS, LOG_READS = 5, 20
RUNS, MAXIMUM_DISTANCE, MAXIMUM_START_DISTANCE = 10, 1.0, 0.05
MAXIMUM_START_TURN = 0.002
SHORTEST_DRIVE = 50.0
STEP_MILLISECONDS, STEP_TOLERANCE = 1000 / 30, 0.5

Place = tuple[float, ...]


class Input(NamedTuple):
    steps: int
    gas: int = 0
    brake: int = 0
    handbrake: int = 0
    steer: int = 0


class Recording(NamedTuple):
    picture_rates: tuple[float, float] | None
    runs: list["Run"]


class Run(NamedTuple):
    start: Place
    start_heading: float
    stop: Place
    steps: int
    milliseconds_per_step: float


DRIVE = (
    Input(60, gas=255),
    Input(15, gas=255, steer=-64),
    Input(15, gas=255, steer=64),
    Input(45, gas=255),
    Input(40, brake=255),
)
STOP = Input(1, handbrake=255)
NOTHING = Input(1)


def pad_state(pressed: Input) -> bytes:
    values = [0] * PAD_VALUES
    values[STEER] = pressed.steer
    values[HANDBRAKE] = pressed.handbrake
    values[BRAKE] = pressed.brake
    values[GAS] = pressed.gas

    return struct.pack(f"<{PAD_VALUES}h", *values)


@contextlib.contextmanager
def own_controls(game: Game) -> Iterator[None]:
    before = game.read(UPDATE_PADS, 1)
    if game.read(UPDATE_MOUSE_CALL, 1) != CALL or before == RETURN:
        raise RuntimeError("The function for the controls is different.")

    game.write(UPDATE_PADS, RETURN)
    try:
        yield
    finally:
        press(game, NOTHING)
        game.write(UPDATE_PADS, before)


@contextlib.contextmanager
def empty_roads(game: Game) -> Iterator[None]:
    amounts = (TRAFFIC_AMOUNT, PEOPLE_AMOUNT)
    before = {address: game.read(address, 4) for address in amounts}

    for address in amounts:
        game.write_floats(address, 0)
    try:
        yield
    finally:
        for address, value in before.items():
            game.write(address, value)
        game.release_weather()


def press(game: Game, pressed: Input) -> None:
    game.write(PAD_BUTTONS, pad_state(pressed))
    game.write(MOUSE_STATE, bytes(MOUSE_STATE_SIZE))


def steady_frame(game: Game) -> int:
    frame = game.frame()

    for _ in range(FRAME_READS):
        time.sleep(CHECK_WAIT)
        again = game.frame()
        if again == frame:
            return frame
        frame = again

    raise RuntimeError("The frame counter changes too fast.")


def wait_for_step(game: Game, last: int) -> int:
    start = time.monotonic()

    while time.monotonic() - start < STEP_LIMIT:
        if not is_in_front():
            raise RuntimeError("The game is not in front.")

        if game.frame() != last:
            time.sleep(STEP_WAIT)
            frame = steady_frame(game)
            if frame == last + 1:
                return frame
            if frame != last:
                raise RuntimeError("The tool missed a step of the game.")

        time.sleep(0.0005)

    raise RuntimeError("The game stopped.")


def play(game: Game, pressed: Input, last: int) -> int:
    for _ in range(pressed.steps):
        press(game, pressed)
        if game.frame() != last and steady_frame(game) != last:
            raise RuntimeError("The controls came too late for a step.")
        last = wait_for_step(game, last)

    return last


def place_car(game: Game, vehicle: int, height: float) -> None:
    x, y, z = RUNWAY
    game.write_floats(game.matrix(vehicle), *FACING_EAST)
    game.place(vehicle, x, y, z + height)
    game.write_floats(vehicle + TURN_SPEED, 0, 0, 0)


def load_airport(game: Game, vehicle: int) -> None:
    press(game, STOP)

    start = time.monotonic()
    while time.monotonic() - start < SECONDS_TO_LOAD:
        for height in (ACCEPTED_MOVE, 0):
            place_car(game, vehicle, height)
            time.sleep(0.05)


def hold_at_start(game: Game, vehicle: int) -> int:
    game.set_clock(NOON)
    game.set_weather(SUNNY)
    press(game, STOP)

    last = steady_frame(game)
    for _ in range(PAIRS_TO_HOLD):
        for height in (ACCEPTED_MOVE, 0):
            place_car(game, vehicle, height)
            last = wait_for_step(game, last)

    return last


def heading(game: Game, vehicle: int) -> float:
    x, y = game.floats(game.matrix(vehicle) + FORWARD, 2)
    return math.atan2(y, x)


def drive_until_stop(game: Game, vehicle: int, last: int) -> int:
    still = 0

    for _ in range(LONGEST_STOP):
        last = play(game, STOP, last)
        speed = math.hypot(*game.floats(vehicle + SPEED, 3))
        still = still + 1 if speed < STOPPED_SPEED else 0
        if still == STOPPED_STEPS:
            return last

    raise RuntimeError("The car did not stop.")


class PictureLog:
    def __init__(self, game: Game) -> None:
        plugins = (Path(name) for name in game.loaded_files())
        self.path = next(
            (
                plugin.with_name(f"{plugin.stem}.telemetry.csv")
                for plugin in plugins
                if plugin.name.lower() == "renewed120.asi"
            ),
            None,
        )
        if self.path and not self.path.is_file():
            raise RuntimeError(
                "Set Telemetry=1 and FpsCap=120 in Renewed120.ini."
            )

        self.start = self.path.stat().st_size if self.path else 0

    def new_lines(self, path: Path) -> list[str]:
        for _ in range(LOG_READS):
            with contextlib.suppress(PermissionError):
                return path.read_bytes()[self.start :].decode().splitlines()
            time.sleep(CHECK_WAIT)

        raise RuntimeError("The tool cannot read the file of Renewed120.")

    def rates(self) -> tuple[float, float] | None:
        if self.path is None:
            return None

        seconds = list(read_seconds(self.new_lines(self.path)))[1:-1]
        if not seconds:
            raise RuntimeError("Renewed120 does not write its measurements.")

        rates = [second.pictures for second in seconds]
        return min(rates), max(rates)


def drive(game: Game, vehicle: int) -> Run:
    last = hold_at_start(game, vehicle)
    last = play(game, Input(STEPS_TO_SETTLE, handbrake=255), last)
    start, start_heading = game.position(vehicle), heading(game, vehicle)
    if start[2] < LOWEST_START:
        raise RuntimeError("The car fell through the ground.")

    first, clock = last, game.number(GAME_CLOCK)
    for pressed in DRIVE:
        last = play(game, pressed, last)
    last = drive_until_stop(game, vehicle, last)

    steps = last - first
    milliseconds = (game.number(GAME_CLOCK) - clock) / steps
    stop = game.position(vehicle)
    if not game.is_free() or game.stars():
        raise RuntimeError("CJ died, or the police look for him.")
    if math.dist(start, stop) < SHORTEST_DRIVE:
        raise RuntimeError("The car did not drive.")

    return Run(
        start,
        start_heading,
        stop,
        steps,
        milliseconds,
    )


def write_recording(path: Path, recording: Recording) -> None:
    content = {
        "picture_rates": recording.picture_rates,
        "runs": [run._asdict() for run in recording.runs],
    }
    path.write_text(json.dumps(content, indent=2))


def record(game: Game, target: Path, count: int) -> None:
    runs: list[Run] = []
    x, y, z = game.position(game.player())
    if not wake_game(game, (x, y, z)):
        raise RuntimeError("The game does not come to the front.")
    go_outdoors(game)

    with empty_roads(game):
        vehicle = enter_new_car(game)
        focus()

        with own_controls(game):
            load_airport(game, vehicle)
            log = PictureLog(game)
            for number in range(1, count + 1):
                runs.append(drive(game, vehicle))
                write_recording(target, Recording(log.rates(), runs))
                print(number, runs[-1], flush=True)


def start_recording(process: int, target: Path, count: int) -> None:
    game = Game(process)
    problem = start_problem(game)
    if target.exists() or not target.parent.is_dir():
        problem = "Use a new file in a folder that exists."
    if problem:
        sys.exit(problem)

    try:
        record(game, target, count)
    except RuntimeError as reason:
        sys.exit(f"The recording stopped. {reason}")


def read_recording(path: Path) -> Recording:
    content = json.loads(path.read_text())
    runs = [Run(**run) for run in content["runs"]]
    rates = content.get("picture_rates")
    return Recording(tuple(rates) if rates else None, runs)


def largest_distance(first: list[Place], second: list[Place]) -> float:
    pairs = itertools.product(first, second)
    return max(math.dist(one, other) for one, other in pairs)


def compare(normal: Recording, fast: Recording) -> bool:
    first, second = normal.runs, fast.runs
    starts = [[run.start for run in runs] for runs in (first, second)]
    stops = [[run.stop for run in runs] for runs in (first, second)]

    start_distance = largest_distance(*starts)
    headings = [run.start_heading for run in first + second]
    start_turn = max(headings) - min(headings)
    stop_distance = largest_distance(*stops)

    print(f"Start places: {start_distance:.3f} m apart at most")
    print(f"Start directions: {start_turn:.4f} radians apart at most")
    for name, places in zip(("first", "second"), stops, strict=True):
        spread = largest_distance(places, places)
        print(f"Stop places in the {name} file: {spread:.3f} m apart at most")
    for runs in (first, second):
        times = [run.milliseconds_per_step for run in runs]
        print(f"Time per step: {min(times):.2f} to {max(times):.2f} ms")
    print(f"Stop places between the files: {stop_distance:.3f} m at most")

    has_wanted_rates = (
        normal.picture_rates is None
        and fast.picture_rates is not None
        and is_wanted_rate(*fast.picture_rates)
    )
    has_same_steps = all(
        abs(run.milliseconds_per_step - STEP_MILLISECONDS) <= STEP_TOLERANCE
        for run in first + second
    )
    if not has_wanted_rates:
        print(
            "The first file must be without Renewed120, the second at 120 fps."
        )
    if not has_same_steps:
        print("The physics steps do not have the correct time.")

    is_complete = min(len(first), len(second)) >= RUNS
    has_same_start = (
        start_distance <= MAXIMUM_START_DISTANCE
        and start_turn <= MAXIMUM_START_TURN
    )
    is_valid = has_wanted_rates and has_same_steps and is_complete
    return is_valid and has_same_start and stop_distance <= MAXIMUM_DISTANCE


def main() -> int:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)

    recording = commands.add_parser("record")
    recording.add_argument("process", type=int)
    recording.add_argument("target", type=Path)
    recording.add_argument("--runs", type=int, default=RUNS)

    comparison = commands.add_parser("compare")
    comparison.add_argument("first", type=Path)
    comparison.add_argument("second", type=Path)
    arguments = parser.parse_args()

    if arguments.command == "record":
        start_recording(arguments.process, arguments.target, arguments.runs)
        return 0

    runs = read_recording(arguments.first), read_recording(arguments.second)
    passed = compare(*runs)
    print("pass" if passed else "FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
