import sys
import time

import numpy as np
from PIL import Image, ImageChops, ImageGrab
from tools.auto.game_memory import Game

CAMERA = (3.1416, -0.03)
PICTURES = 6
VISIBLE_CHANGE = 12


def hold_view(game: Game, weather: int, hour: int) -> None:
    end = time.monotonic() + 4
    while time.monotonic() < end:
        game.turn_camera(*CAMERA)
        game.set_clock(hour)
        game.set_weather(weather)
        time.sleep(0.003)


def capture_centre() -> Image.Image:
    picture = ImageGrab.grab().convert("RGB")
    x, y = picture.width // 2, picture.height // 2
    return picture.crop((x - 620, y - 120, x - 140, y + 75))


def changed_percent(first: Image.Image, second: Image.Image) -> float:
    change = np.asarray(ImageChops.difference(first, second)).max(axis=2)
    return float((change > VISIBLE_CHANGE).mean() * 100)


def main() -> None:
    process, path, weather, hour = sys.argv[1:5]
    hold_view(Game(int(process)), int(weather), int(hour))

    pictures = []
    for _ in range(PICTURES):
        pictures.append(capture_centre())
        time.sleep(0.3)

    first, *others = pictures
    print("changed %:", [round(changed_percent(first, p), 1) for p in others])
    first.save(path)


if __name__ == "__main__":
    main()
