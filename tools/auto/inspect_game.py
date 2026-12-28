import argparse

from tools.auto.game_memory import Game


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("process", type=int)
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("fps")
    commands.add_parser("scripts")

    clock = commands.add_parser("clock")
    clock.add_argument("hour", type=int, nargs="?")

    move = commands.add_parser("move")
    move.add_argument("place", type=float, nargs=3)
    move.add_argument("--seconds", type=float, default=3)

    peek = commands.add_parser("peek")
    peek.add_argument("address", type=lambda text: int(text, 16))
    peek.add_argument("size", type=int, nargs="?", default=4)

    poke = commands.add_parser("poke")
    poke.add_argument("address", type=lambda text: int(text, 16))
    poke.add_argument("data", type=bytes.fromhex)

    return parser.parse_args()


def print_scripts(game: Game) -> None:
    x, y, z = game.position(game.player())
    print(f"position {x:.1f} {y:.1f} {z:.1f}  area {game.area()}")
    print("control", game.has_control(), " mission flag", game.mission_flag())

    for script in game.scripts():
        print(script.name, "mission" if script.is_mission else "", sep="\t")


def main() -> None:
    arguments = parse_arguments()
    game = Game(arguments.process)

    match arguments.command:
        case "fps":
            print(f"fps {game.frames_per_second():.1f}")
        case "scripts":
            print_scripts(game)
        case "clock":
            if arguments.hour is not None:
                game.set_clock(arguments.hour)
            print("{:02d}:{:02d}".format(*game.clock()))
        case "move":
            x, y, z = arguments.place
            game.hold_player(x, y, z, arguments.seconds)
            print(game.position(game.player()))
        case "peek":
            print(game.read(arguments.address, arguments.size).hex())
        case "poke":
            game.write(arguments.address, arguments.data)


if __name__ == "__main__":
    main()
