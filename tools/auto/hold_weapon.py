import sys

from tools.auto.game_memory import Game

FIRST_WEAPON, WEAPON_SIZE, WEAPON_SLOTS = 0x5A0, 0x1C, 13
CURRENT_SLOT = 0x718


def main() -> None:
    game, slot = Game(int(sys.argv[1])), int(sys.argv[2])
    first = game.player() + FIRST_WEAPON
    slots = range(WEAPON_SLOTS)

    print("weapons", [game.number(first + WEAPON_SIZE * n) for n in slots])
    game.write(game.player() + CURRENT_SLOT, bytes([slot]))


if __name__ == "__main__":
    main()
