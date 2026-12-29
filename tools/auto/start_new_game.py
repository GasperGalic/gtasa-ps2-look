import sys
import time

from tools.auto.game_memory import MENU_ITEM, MENU_PAGE, Game
from tools.shared.game_window import focus, run_steps

MAIN_PAGE, GAME_PAGE, NEW_GAME_PAGE = 0x22, 0x01, 0x06


def next_steps(page: int, item: int) -> tuple[str, ...]:
    if page == NEW_GAME_PAGE:
        return ("w:2",)
    if page not in (MAIN_PAGE, GAME_PAGE):
        return "k:esc", "w:1"
    if item == 0:
        return "k:enter", "w:2"
    return "m:-3000,-3000", "k:up", "w:0.6"


def open_new_game(game: Game) -> bool:
    for _ in range(20):
        if game.is_playing():
            return True

        focus()
        page = game.number(MENU_PAGE, 1)
        run_steps(*next_steps(page, game.number(MENU_ITEM)))

    return game.is_playing()


def skip_cutscene(game: Game) -> bool:
    time.sleep(5)

    for _ in range(12):
        focus()

        if game.is_menu_open():
            run_steps("k:esc", "w:1")
        elif game.area() == 0 and game.has_control():
            return True
        else:
            run_steps("k:enter", "w:2")

    return False


def main() -> int:
    game = Game(int(sys.argv[1]))
    is_ready = open_new_game(game) and skip_cutscene(game)
    print("The game is ready." if is_ready else "The game did not start.")
    return 0 if is_ready else 1


if __name__ == "__main__":
    sys.exit(main())
