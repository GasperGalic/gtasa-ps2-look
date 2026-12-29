import time
from collections.abc import Mapping

from tools.auto.game_memory import MENU_ITEM, MENU_PAGE, Game
from tools.shared.game_window import focus, run_steps

MAXIMUM_STEPS = 60


def follow_menu(game: Game, wanted_items: Mapping[int, int]) -> bool:
    for _ in range(MAXIMUM_STEPS):
        if not game.is_menu_open():
            return True

        focus()
        page, item = game.number(MENU_PAGE, 1), game.number(MENU_ITEM)
        if page not in wanted_items:
            print(f"The menu shows an unexpected page: {page:#x}")
            return False

        if item == wanted_items[page]:
            run_steps("k:enter", "w:2")
        else:
            key = "down" if item < wanted_items[page] else "up"
            run_steps(f"k:{key}", "w:0.3")

    return False


def wait_for_player(game: Game, seconds: float) -> bool:
    end = time.monotonic() + seconds

    while time.monotonic() < end:
        if game.is_playing() and game.has_control():
            return True
        time.sleep(0.1)

    return False
