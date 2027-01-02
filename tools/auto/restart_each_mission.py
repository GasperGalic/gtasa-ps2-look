import argparse
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from tools.auto.check_keys import MISSION_PLACE
from tools.auto.game_memory import STREET_PLACE, Game
from tools.auto.menu_steps import follow_menu, wait_for_player
from tools.auto.mission_results import (
    FIRST_MISSION,
    LAST_MISSION,
    PASSED,
    Result,
    Start,
    add_result,
    compare_starts,
    missions_to_test,
    read_results,
    summary,
)
from tools.auto.save_and_load import (
    GAME_PAGE,
    LOAD_CONFIRMATION,
    LOAD_SLOTS,
    load,
)
from tools.auto.start_new_game import MAIN_PAGE
from tools.shared.game_window import focus, run_steps

LAUNCHER = Path(__file__).with_name("launch_game.ps1")
START_SECONDS, END_SECONDS, RESTART_SECONDS = 180, 90, 180
APPEAR_SECONDS, STABLE_SECONDS = 20, 3
OFFER_DELAY = 4
LOAD_DELAY = 5
CLOSE_SECONDS = 10
MARKER_SECONDS = 10
MAXIMUM_LAUNCHES = 10
MONEY_BEFORE_LOAD = 123456789


def mission_scripts(game: Game) -> tuple[str, ...]:
    return tuple(
        sorted(script.name for script in game.scripts() if script.is_mission)
    )


def is_mission_ready(game: Game) -> bool:
    return bool(
        mission_scripts(game)
        and game.is_screen_visible()
        and game.player()
        and game.is_free()
        and game.has_control()
    )


def is_back_on_street(game: Game) -> bool:
    return bool(
        not mission_scripts(game)
        and not game.mission_flag()
        and game.player()
        and game.area() == 0
        and game.is_free()
        and game.has_control()
    )


def wait_until(
    game: Game,
    condition: Callable[[Game], bool],
    seconds: float,
    stable_seconds: float = STABLE_SECONDS,
) -> bool:
    start = stable_since = time.monotonic()

    while time.monotonic() - start < seconds:
        game.remove_stars()

        if not condition(game):
            stable_since = time.monotonic()
        elif time.monotonic() - stable_since >= stable_seconds:
            return True

        if game.is_cutscene_playing():
            focus()
            run_steps("k:enter", "w:1.5")

        time.sleep(0.1)

    return False


def wait_for_start(game: Game, seconds: float) -> Start | None:
    def has_mission(game: Game) -> bool:
        return bool(mission_scripts(game))

    if not wait_until(game, has_mission, APPEAR_SECONDS, stable_seconds=0):
        return None

    has_control = wait_until(game, is_mission_ready, seconds)
    scripts = mission_scripts(game)
    if not scripts:
        return None

    return Start(scripts, game.position(game.player()), has_control)


def leave_house(game: Game) -> None:
    game.enter_area(0)
    game.hold_player(*STREET_PLACE, 3)


def stand_at_marker(game: Game) -> None:
    end = time.monotonic() + MARKER_SECONDS

    while not game.mission_flag() and time.monotonic() < end:
        game.place(game.player(), *MISSION_PLACE)
        time.sleep(0.003)


def start_at_marker(game: Game, mission: int) -> Start | None:
    leave_house(game)
    original = game.change_next_mission(mission)

    try:
        focus()
        stand_at_marker(game)
        return wait_for_start(game, START_SECONDS)
    finally:
        game.set_missions_at_marker(original)


def test_restart(game: Game, mission: int) -> Result:
    first = start_at_marker(game, mission)
    if first is None:
        return Result(mission, "", "the mission did not start")

    script = " ".join(first.scripts)
    game.set_health(0)
    if not wait_until(game, is_back_on_street, END_SECONDS):
        return Result(mission, script, "the mission did not end")

    time.sleep(OFFER_DELAY)
    focus()
    run_steps("w:0.5", "k:f6")

    second = wait_for_start(game, RESTART_SECONDS)
    if second is None:
        return Result(mission, script, "F6 did nothing")

    detail = compare_starts(first, second)
    return Result(mission, script, "fault" if detail else PASSED, detail)


def stop_game(process: int) -> None:
    subprocess.run(
        ["taskkill", "/F", "/PID", str(process)], capture_output=True
    )


def is_running(program: Path) -> bool:
    command = ["tasklist", "/FI", f"IMAGENAME eq {program.name}", "/NH"]
    output = subprocess.run(command, capture_output=True, text=True).stdout
    return program.name.lower() in output.lower()


def wait_until_closed(program: Path) -> None:
    end = time.monotonic() + CLOSE_SECONDS

    while is_running(program):
        if time.monotonic() > end:
            sys.exit("A game runs already. Possibly the user plays.")

        time.sleep(1)


def launch_game(program: Path) -> int:
    with tempfile.TemporaryDirectory() as folder:
        command = [
            "powershell",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(LAUNCHER),
            "-Exe",
            str(program),
            "-Shot",
            str(Path(folder) / "start.png"),
            "-Keys",
            "m:-3000,-3000 w:1",
        ]
        output = subprocess.run(command, capture_output=True, text=True).stdout

    found = re.search(r"started pid (\d+)", output)
    if not found:
        sys.exit(f"The game did not start.\n{output}")

    return int(found[1])


def load_from_main_menu(game: Game, slot: int) -> bool:
    items = {
        MAIN_PAGE: 0,
        GAME_PAGE: 1,
        LOAD_SLOTS: slot,
        LOAD_CONFIRMATION: 2,
    }
    if not follow_menu(game, items) or not wait_for_player(game, 60):
        return False

    time.sleep(LOAD_DELAY)
    return True


def load_again(game: Game, slot: int) -> bool:
    game.set_money(MONEY_BEFORE_LOAD)
    return load(game, slot) is not None and game.money() != MONEY_BEFORE_LOAD


class Session:
    def __init__(self, program: Path, slot: int) -> None:
        self.program, self.slot = program, slot
        self.process = 0
        self.game: Game | None = None
        self.launches = 0

    def load_save(self) -> Game:
        if self.game:
            try:
                if load_again(self.game, self.slot):
                    return self.game
            except OSError:
                pass

        return self.start()

    def start(self) -> Game:
        while self.launches < MAXIMUM_LAUNCHES:
            self.close()
            wait_until_closed(self.program)
            self.launches += 1

            try:
                self.process = launch_game(self.program)
                self.game = Game(self.process)
                if load_from_main_menu(self.game, self.slot):
                    return self.game
            except OSError:
                pass

        sys.exit("The game stopped too many times.")

    def close(self) -> None:
        if self.game:
            stop_game(self.process)
            self.game = None


def test_missions(session: Session, missions: list[int], path: Path) -> None:
    for mission in missions:
        game = session.load_save()

        try:
            result = test_restart(game, mission)
        except OSError as error:
            result = Result(mission, "", "the game closed", str(error))

        add_result(path, result)
        print(*result, sep="  ", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("program", type=Path)
    parser.add_argument("slot", type=int)
    parser.add_argument("results", type=Path)
    parser.add_argument("--first", type=int, default=FIRST_MISSION)
    parser.add_argument("--last", type=int, default=LAST_MISSION)
    arguments = parser.parse_args()

    wanted = range(arguments.first, arguments.last + 1)
    missions = missions_to_test(wanted, read_results(arguments.results))
    if missions:
        session = Session(arguments.program, arguments.slot)
        try:
            test_missions(session, missions, arguments.results)
        finally:
            session.close()

    results = read_results(arguments.results)
    print(summary(results))
    return 0 if all(result.outcome == PASSED for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())
