import sys

from tools.auto.game_memory import Game
from tools.shared.game_window import save_picture

PLACES = {
    "San Fierro": (-2000, 300, 90),
    "Mount Chiliad": (-2300, -1650, 500),
    "Las Venturas": (2050, 1500, 90),
    "Desert": (-300, 1500, 130),
    "Countryside": (-500, -500, 110),
    "Los Santos": (1500, -1700, 90),
}


def main() -> None:
    game = Game(int(sys.argv[1]))
    folder = sys.argv[2]
    game.set_clock(12)

    for name, place in PLACES.items():
        rate, pause = game.hold_player(*place, 6)
        save_picture(f"{folder}/{name}.png")

        memory = game.private_megabytes()
        print(f"{name:14} fps {rate:.1f}  pause {pause:.0f} ms  {memory} MB")


if __name__ == "__main__":
    main()
