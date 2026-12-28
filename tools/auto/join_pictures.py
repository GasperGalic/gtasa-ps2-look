import sys

from PIL import Image

WIDTH, HEIGHT = 960, 540


def main() -> None:
    target, *paths = sys.argv[1:]
    columns = min(len(paths), 2)
    rows = -(-len(paths) // columns)
    sheet = Image.new("RGB", (WIDTH * columns, HEIGHT * rows))

    for index, path in enumerate(paths):
        row, column = divmod(index, columns)
        picture = Image.open(path).resize((WIDTH, HEIGHT))
        sheet.paste(picture, (column * WIDTH, row * HEIGHT))

    sheet.save(target)


if __name__ == "__main__":
    main()
