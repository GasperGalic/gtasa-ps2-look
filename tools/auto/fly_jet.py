import sys

from tools.auto.game_memory import MATRIX, Game
from tools.shared.game_window import focus, run_steps, save_picture

RUNWAY = (1900, -2490, 14.5)
JET_MODEL = 520
RIGHT, FORWARD = 0x0, 0x10
DOOR_LEFT, DOOR_FORWARD = 2.6, 3.2


def stand_at_door(game: Game, jet: int) -> None:
    matrix = game.number(jet + MATRIX)
    right = game.floats(matrix + RIGHT, 2)
    forward = game.floats(matrix + FORWARD, 2)

    x, y = (
        place - DOOR_LEFT * r + DOOR_FORWARD * f
        for place, r, f in zip(
            game.position(jet)[:2], right, forward, strict=True
        )
    )

    height = game.position(game.player())[2]
    game.hold_player(x, y, height + 0.1, 0.4)


def main() -> int:
    game = Game(int(sys.argv[1]))
    game.set_clock(12)
    game.hold_player(*RUNWAY, 3)

    focus()
    run_steps("w:1", "t:jumpjet", "w:2")

    jet = game.nearest_vehicle(JET_MODEL)
    if jet is None:
        print("There is no jet.")
        return 1

    stand_at_door(game, jet)
    run_steps("w:0.8", "k:enter:0.2", "w:7")

    if game.vehicle() != jet:
        print("CJ is not in the jet.")
        return 1

    run_steps("down:w", "w:8")
    rate = game.frames_per_second()
    run_steps("up:w")

    save_picture(f"{sys.argv[2]}/jet.png")
    height, memory = game.position(jet)[2], game.private_megabytes()
    print(f"fps {rate:.1f}  height {height:.0f} m  memory {memory} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
