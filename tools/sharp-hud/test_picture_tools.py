import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import sharpen_moon
from PIL import Image
from sharpen_city import rebuild, with_original_colours
from sharpen_hud_icons import (
    build_dictionary,
    native_texture,
    original_chunks,
)
from txd_read import picture, textures

UNUSED = Path("unused")
GAME_LEVELS = 1


def noise(width: int, height: int, mode: str = "RGBA") -> Image.Image:
    shape = (height, width, len(mode))
    values = np.random.default_rng(1).integers(90, 130, shape, np.uint8)
    return Image.fromarray(values)


def enlarge_without_model(
    images: dict[str, Image.Image], _enlarger: Path, _model: str
) -> dict[str, Image.Image]:
    return {
        name: image.resize((image.width * 4, image.height * 4))
        for name, image in images.items()
    }


class PictureToolsTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def dictionary(self, pictures: dict[str, Image.Image]) -> Path:
        path = self.folder / "pictures.txd"
        chunks = [
            native_texture(name, image, GAME_LEVELS)
            for name, image in pictures.items()
        ]
        path.write_bytes(build_dictionary(chunks))
        return path

    def test_a_written_picture_reads_back_the_same(self) -> None:
        original = noise(32, 16)
        [texture] = textures(self.dictionary({"sign": original}))

        self.assertEqual(texture["name"], "sign")
        self.assertEqual(picture(texture).tobytes(), original.tobytes())

    def test_small_copies_keep_the_colour_around_a_letter(self) -> None:
        letter = np.full((64, 64, 4), (225, 200, 150, 0), np.uint8)
        letter[16:48, 16:48, 3] = 255

        texture = native_texture("letter", Image.fromarray(letter))
        half_size = Image.fromarray(letter[::2, ::2]).tobytes("raw", "BGRA")
        self.assertIn(half_size, texture)

    def test_the_moon_tool_changes_only_the_moon(self) -> None:
        names = ["smoke", "coronamoon", "lunar", "headlight"]
        source = self.dictionary({name: noise(64, 64) for name in names})
        target = self.folder / "result.txd"

        with patch.object(sharpen_moon, "enlarge", enlarge_without_model):
            target.write_bytes(sharpen_moon.sharpen(source, UNUSED))

        before, after = original_chunks(source), original_chunks(target)
        same = [a == b for a, b in zip(before, after, strict=True)]
        self.assertEqual([t["name"] for t in textures(target)], names)
        self.assertEqual(same, [True, False, False, True])

    def test_the_city_tool_keeps_see_through_pictures(self) -> None:
        source = self.dictionary({"fence": noise(64, 64)})
        self.assertEqual(rebuild(source, UNUSED), source.read_bytes())

    def test_the_city_tool_keeps_the_colours(self) -> None:
        original = noise(64, 64, "RGB")
        too_bright = original.resize((256, 256)).point(lambda v: v + 60)
        result = with_original_colours(too_bright, original)

        difference = np.mean(np.asarray(result)) - np.mean(np.asarray(original))
        self.assertLess(abs(difference), 2)

    def test_the_city_tool_rejects_an_invented_pattern(self) -> None:
        original = Image.new("RGB", (64, 64), (100, 110, 120))
        weave = np.zeros((256, 256, 3), np.uint8)
        weave[::4] = 255

        result = with_original_colours(Image.fromarray(weave), original)
        self.assertLess(np.asarray(result).std(axis=(0, 1)).max(), 1)


if __name__ == "__main__":
    unittest.main()
