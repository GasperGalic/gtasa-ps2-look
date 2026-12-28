import sys
from pathlib import Path

from plate_letters import sharp_plate_letters
from sharpen_hud_icons import (
    build_dictionary,
    native_texture,
    original_chunks,
)
from txd_read import picture, textures

PLATE_LETTERS = "platecharset"


def sharpen(source: Path) -> bytes:
    body = []

    for texture, original in zip(
        textures(source), original_chunks(source), strict=True
    ):
        name = texture["name"]
        if name == PLATE_LETTERS:
            letters = sharp_plate_letters(picture(texture))
            body.append(native_texture(name, letters))
        else:
            body.append(original)

    return build_dictionary(body)


def main() -> None:
    source, target = map(Path, sys.argv[1:3])
    target.write_bytes(sharpen(source))


if __name__ == "__main__":
    main()
