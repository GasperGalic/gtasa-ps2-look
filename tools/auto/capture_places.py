import sys
import time
from typing import NamedTuple

from tools.auto.game_memory import Game
from tools.shared.game_window import save_picture


class View(NamedTuple):
    place: tuple[float, float, float]
    hour: int
    angle: float
    height: float


VIEWS = {
    "Grove Street": View((2495, -1687, 14.5), 12, -1.5708, -0.1),
    "City Hall": View((1480, -1720, 40), 18, 3.0, -0.05),
    "The Strip": View((2030, 1545, 20), 22, -1.5708, -0.02),
    "San Fierro": View((-2000, 300, 60), 8, -1.5708, -0.1),
}
SECONDS = 5


def capture(game: Game, view: View, path: str) -> None:
    game.set_clock(view.hour)
    game.set_weather(0)

    end = time.monotonic() + SECONDS
    while time.monotonic() < end:
        game.place(game.player(), *view.place)
        game.turn_camera(view.angle, view.height)
        time.sleep(0.003)

    save_picture(path)


def main() -> None:
    game = Game(int(sys.argv[1]))

    for name, view in VIEWS.items():
        capture(game, view, f"{sys.argv[2]}/{name}.png")

    rate, memory = game.frames_per_second(), game.private_megabytes()
    print(f"fps {rate:.1f}  memory {memory} MB")


if __name__ == "__main__":
    main()
