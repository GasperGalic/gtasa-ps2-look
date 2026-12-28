import sys
import time

from tools.auto.game_memory import Game
from tools.shared.game_window import focus, run_steps, save_picture

RUNWAY = (1900, -2490, 14.5)
SUNNY, RAINY = 0, 8
SCENES = {
    "noon": (12, SUNNY),
    "evening": (19, SUNNY),
    "night": (23, SUNNY),
    "rain": (14, RAINY),
}
SECONDS = 9


def main() -> None:
    game = Game(int(sys.argv[1]))
    game.hold_player(*RUNWAY, 3)
    focus()
    run_steps("w:1", "t:oldspeeddemon", "w:2", "k:enter:0.2", "w:6")
    print("in a car:", game.vehicle() != 0)

    for name, (hour, weather) in SCENES.items():
        game.set_clock(hour)

        end = time.monotonic() + SECONDS
        while time.monotonic() < end:
            game.set_weather(weather)
            time.sleep(0.01)
        save_picture(f"{sys.argv[2]}/{name}.png")

    game.release_weather()
    run_steps("down:w")
    rate = game.frames_per_second()
    run_steps("up:w")
    print(f"fps {rate:.1f}  memory {game.private_megabytes()} MB")


if __name__ == "__main__":
    main()
