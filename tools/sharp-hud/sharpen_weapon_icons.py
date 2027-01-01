import sys
from pathlib import Path

from picture_types import Texture
from PIL import Image
from sharpen_hud_icons import (
    build_dictionary,
    native_texture,
    original_chunks,
    traced_weapon,
)
from txd_read import picture, textures
from weapon_shapes import REDRAWN_WEAPONS

ICON_WITH_LOST_LINE = "flameicon"


def is_weapon_icon(texture: Texture) -> bool:
    return texture["name"].lower().endswith("icon")


def sharp_icon(texture: Texture) -> Image.Image:
    name = texture["name"].lower()
    redraw = REDRAWN_WEAPONS.get(name)
    if redraw:
        return redraw()

    return traced_weapon(picture(texture), name == ICON_WITH_LOST_LINE)


def sharpen_dictionary(path: Path) -> bytes:
    result = []

    for texture, original in zip(
        textures(path), original_chunks(path), strict=False
    ):
        if is_weapon_icon(texture):
            result.append(native_texture(texture["name"], sharp_icon(texture)))
        else:
            result.append(original)

    return build_dictionary(result)


def main() -> None:
    source, target = map(Path, sys.argv[1:3])
    target.mkdir(parents=True, exist_ok=True)

    for path in source.glob("*.txd"):
        if any(is_weapon_icon(texture) for texture in textures(path)):
            (target / path.name).write_bytes(sharpen_dictionary(path))


if __name__ == "__main__":
    main()
