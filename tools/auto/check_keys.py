import re
import sys
import time
from collections.abc import Callable
from pathlib import Path

from tools.auto.game_memory import STREET_PLACE, Game
from tools.shared.game_window import focus, run_steps

RANCHER, RANCHER_CHEAT = 505, "jqntdmh"
HOUSE_AREA, HOUSE_PLACE = 3, (2496.0, -1695.2, 1014.7)
HEIGHT_ABOVE_GROUND = 40.0
MISSION_PLACE = (2515.07, -1673.98, 13.7)
OFFER_SECONDS, STABLE_SECONDS = 30, 3
MODES = {"0", "1", "2"}


def press_save_key(game: Game) -> bool:
    focus()
    run_steps("k:f5", "w:1")
    opened = game.is_menu_open()

    if opened:
        run_steps("k:esc", "w:1")
    return opened


def save_on_foot(game: Game) -> bool:
    game.hold_player(*STREET_PLACE, 1)
    time.sleep(2)
    return press_save_key(game)


def enter_new_car(game: Game) -> int:
    game.hold_player(*STREET_PLACE, 3)
    time.sleep(3)

    focus()
    run_steps("w:1", f"t:{RANCHER_CHEAT}", "w:3")

    vehicle = game.nearest_vehicle(RANCHER)
    if vehicle is None:
        sys.exit("The cheat did not make a vehicle.")

    x, y, z = game.position(vehicle)
    right_x, right_y = game.floats(game.matrix(vehicle), 2)
    game.hold_player(x - 1.9 * right_x, y - 1.9 * right_y, z + 0.2, 0.4)

    run_steps("w:0.8", "k:enter:0.2", "w:5")
    if game.vehicle() != vehicle:
        sys.exit("CJ is not in the vehicle.")

    return vehicle


def save_in_vehicle(game: Game) -> bool:
    enter_new_car(game)
    opened = press_save_key(game)

    run_steps("k:enter:0.2", "w:3")
    return opened


def save_in_air(game: Game) -> bool:
    x, y, z = STREET_PLACE
    game.hold_player(x, y, z + HEIGHT_ABOVE_GROUND, 0.5)
    opened = press_save_key(game)

    game.hold_player(x, y, z, 1)
    return opened


def save_indoors(game: Game) -> bool:
    game.enter_area(HOUSE_AREA)
    game.hold_player(*HOUSE_PLACE, 3)
    opened = press_save_key(game)

    game.hold_player(*STREET_PLACE, 1)
    game.enter_area(0)
    game.hold_player(*STREET_PLACE, 3)
    return opened


def check_save_key(game: Game) -> list[str]:
    situations: dict[str, tuple[Callable[[Game], bool], bool]] = {
        "on foot": (save_on_foot, True),
        "in the air": (save_in_air, False),
        "in a vehicle": (save_in_vehicle, False),
        "indoors": (save_indoors, False),
    }

    problems = []
    for name, (test, expected) in situations.items():
        opened = test(game)
        print(f"F5 {name}: the save menu {'opens' if opened else 'is closed'}")
        if opened != expected:
            problems.append(f"F5 {name} gives the wrong result.")

    return problems


def is_stable(game: Game, running: bool) -> bool:
    active = any(script.is_mission for script in game.scripts())
    if active != running or not game.player() or game.area() != 0:
        return False

    return game.is_free() and game.has_control()


def wait_for_mission(game: Game, running: bool, seconds: float) -> bool:
    start = stable_since = time.monotonic()

    while time.monotonic() - start < seconds:
        if not is_stable(game, running):
            stable_since = time.monotonic()
        elif time.monotonic() - stable_since >= STABLE_SECONDS:
            return True

        if game.is_cutscene_playing():
            focus()
            run_steps("k:enter", "w:1.5")
        time.sleep(0.1)

    return False


def check_restart_key(game: Game, mission: int, delay: float) -> list[str]:
    original = game.change_next_mission(mission)

    try:
        focus()
        game.hold_player(*MISSION_PLACE, 1.5)
        time.sleep(3)

        if not wait_for_mission(game, True, 90):
            return ["The mission did not start."]

        game.set_health(0)
        if not wait_for_mission(game, False, 90):
            return ["The mission did not end."]

        time.sleep(delay)

        focus()
        run_steps("w:1", "k:f6", "w:3")

        started = wait_for_mission(game, True, 60)
    finally:
        game.set_missions_at_marker(original)

    print(f"F6 {delay:.0f} s after the end: mission starts: {started}")
    expected = delay < OFFER_SECONDS
    return [] if started == expected else ["F6 gives the wrong result."]


def road_guide_mode(settings: Path) -> str:
    text = settings.read_text(encoding="latin1")
    found = re.search(r"^Mode=(\d)", text, re.MULTILINE)
    return found[1] if found else ""


def check_road_key(settings: Path) -> list[str]:
    modes = [road_guide_mode(settings)]

    for _ in MODES:
        focus()
        run_steps("k:f7", "w:1")

        modes.append(road_guide_mode(settings))

    print("F7 modes:", *modes)
    complete = set(modes) == MODES and modes[0] == modes[-1]
    return [] if complete else ["F7 does not go through all modes."]


def main() -> int:
    match sys.argv[2:]:
        case ["f5"]:
            problems = check_save_key(Game(int(sys.argv[1])))
        case ["f6", mission, delay]:
            game = Game(int(sys.argv[1]))
            problems = check_restart_key(game, int(mission), float(delay))
        case ["f7", game_folder]:
            problems = check_road_key(Path(game_folder) / "RoadGuide.ini")
        case _:
            sys.exit(
                "Use: check_keys <process id> "
                "(f5 | f6 <mission> <seconds to wait> | f7 <game folder>)"
            )

    print(f"Problems: {len(problems)}", *problems, sep="\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
