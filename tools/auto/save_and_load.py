import math
import sys
import time
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

from tools.auto.game_memory import STREET_PLACE, Game
from tools.auto.menu_steps import follow_menu, wait_for_player
from tools.shared.game_window import focus, run_steps

SAVE_FOLDER = Path.home() / "Documents" / "GTA San Andreas 1.0 User Files"
FIRST_TEST_SLOT, LAST_SLOT = 3, 8
SAVE_QUESTION, SAVE_SLOTS, SAVE_CONFIRMATION, SAVE_DONE = 0x16, 0x10, 0x11, 0x13
PAUSE_PAGE, GAME_PAGE, LOAD_SLOTS, LOAD_CONFIRMATION = 0x29, 0x01, 0x09, 0x0B
MOVE_AWAY = 20.0
MAXIMUM_DISTANCE, MAXIMUM_MINUTES, MINUTES_IN_DAY = 3.0, 15, 24 * 60


class Moment(NamedTuple):
    place: tuple[float, ...]
    money: int
    minutes: int


def current_moment(game: Game) -> Moment:
    hour, minute = game.clock()
    place = game.position(game.player())
    return Moment(place, game.money(), 60 * hour + minute)


def differences(saved: Moment, loaded: Moment) -> Iterator[str]:
    distance = math.dist(saved.place, loaded.place)
    if distance > MAXIMUM_DISTANCE:
        yield f"The place is {distance:.1f} m away."

    if saved.money != loaded.money:
        yield f"The money is {loaded.money} and not {saved.money}."

    minutes = (loaded.minutes - saved.minutes) % MINUTES_IN_DAY
    if minutes > MAXIMUM_MINUTES:
        yield f"The clock is {minutes} minutes later."


def save(game: Game, slot: int) -> Moment | None:
    game.hold_player(*STREET_PLACE, 3)
    time.sleep(2)

    focus()
    run_steps("k:f5", "w:1.5")

    if not game.is_menu_open():
        return None

    items = {
        SAVE_QUESTION: 1,
        SAVE_SLOTS: slot,
        SAVE_CONFIRMATION: 2,
        SAVE_DONE: 1,
    }
    if not follow_menu(game, items) or not wait_for_player(game, 20):
        return None

    return current_moment(game)


def change_moment(game: Game, saved: Moment) -> None:
    x, y, z = saved.place
    game.hold_player(x + MOVE_AWAY, y, z + 1, 2)
    game.set_money(saved.money + 1)
    game.set_clock((saved.minutes // 60 + 5) % 24)


def load(game: Game, slot: int) -> Moment | None:
    focus()
    run_steps("k:esc", "w:1.5")

    items = {
        PAUSE_PAGE: 1,
        GAME_PAGE: 1,
        LOAD_SLOTS: slot,
        LOAD_CONFIRMATION: 2,
    }
    if not follow_menu(game, items) or not wait_for_player(game, 60):
        return None

    time.sleep(3)
    return current_moment(game)


def main() -> int:
    if len(sys.argv) != 3:
        sys.exit("Use: save_and_load <process id> <empty slot, 3 to 8>")

    game, slot = Game(int(sys.argv[1])), int(sys.argv[2])
    path = SAVE_FOLDER / f"GTASAsf{slot}.b"
    if not FIRST_TEST_SLOT <= slot <= LAST_SLOT or path.exists():
        sys.exit("Use an empty slot from 3 to 8.")

    saved = save(game, slot)
    if saved is None or not path.exists():
        sys.exit("The save did not work.")

    change_moment(game, saved)
    loaded = load(game, slot)
    if loaded is None:
        sys.exit("The load did not work.")

    problems = list(differences(saved, loaded))
    print(f"Saved {saved}\nLoaded {loaded}\nDifferences: {len(problems)}")
    for problem in problems:
        print(problem)

    print(f"Delete the test save after the test: slot {slot}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
