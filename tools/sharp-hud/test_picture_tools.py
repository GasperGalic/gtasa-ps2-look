import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import sharpen_menu_pictures
import sharpen_moon
import sharpen_plates
import sign_letters
from check_used_pictures import names_in_archive, unused_pictures
from PIL import Image, ImageDraw
from plate_letters import LETTERS, SCALE, drawn
from sharpen_city import rebuild, with_original_colours
from sharpen_hud_icons import (
    build_dictionary,
    native_texture,
    original_chunks,
    texture_with_copies,
    traced_weapon,
)
from sign_letters import COLUMNS
from txd_read import picture, textures
from weapon_frame import frame
from weapon_shapes import REDRAWN_WEAPONS

UNUSED = Path("unused")
GAME_LEVELS = 1
FOUND = 'Found file [0x1] "{}" with handler "gta3.std.{}"\n'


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


def small_icon_with_a_stick() -> Image.Image:
    icon = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    canvas = ImageDraw.Draw(icon)

    canvas.rounded_rectangle((2, 5, 60, 58), 11, outline="black", width=4)
    canvas.line((40, 0, 24, 63), fill="black", width=9)
    canvas.line((39, 3, 25, 60), fill="white", width=3)

    return icon


def frame_away_from_the_weapon(icon: Image.Image) -> bytes:
    left_side = icon.crop((0, 0, 60, 256))
    return left_side.getchannel("A").tobytes()


def small_plate_letters() -> Image.Image:
    coverage = Image.new("L", (32, 256))

    for index, letter in enumerate(LETTERS):
        row, column = divmod(index, COLUMNS)
        coverage.paste(drawn(letter).reduce(SCALE), (column * 8, row * 16))

    paper, ink = (
        Image.new("RGBA", coverage.size, colour)
        for colour in ("silver", "navy")
    )
    return Image.composite(ink, paper, coverage)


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

    def test_far_signs_use_the_original_letters(self) -> None:
        original = noise(32, 512)
        sharp = noise(128, 2048)

        with patch.object(sign_letters, "sharp_sign_letters") as draw:
            draw.return_value = sharp
            copies = sign_letters.sign_letter_copies(original)

        texture = texture_with_copies("sign", copies)
        self.assertEqual([copy.width for copy in copies], [128, 64, 32])
        self.assertIn(original.tobytes("raw", "BGRA"), texture)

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

    def test_sharp_plates_keep_the_shapes_and_colours(self) -> None:
        letters = small_plate_letters()
        source = self.dictionary(
            {"tyre": noise(64, 64), "platecharset": letters}
        )
        target = self.folder / "result.txd"
        target.write_bytes(sharpen_plates.sharpen(source))

        _, sharp = textures(target)
        smaller = picture(sharp).reduce(SCALE)
        change = np.asarray(smaller).astype(int) - np.asarray(letters)

        self.assertEqual(sharp["width"], letters.width * SCALE)
        self.assertLess(abs(change).max(), 5)
        self.assertEqual(original_chunks(target)[0], original_chunks(source)[0])

    def test_the_plate_tool_rejects_other_letters(self) -> None:
        letters = small_plate_letters().transpose(Image.Transpose.ROTATE_180)
        source = self.dictionary({"platecharset": letters})

        with self.assertRaisesRegex(ValueError, "another shape"):
            sharpen_plates.sharpen(source)

    def test_the_game_uses_the_sharp_cards_and_race_maps(self) -> None:
        with patch.object(sharpen_menu_pictures, "sharpen", return_value=b""):
            arguments = ["tool", "models", "enlarger", str(self.folder)]
            with patch("sys.argv", arguments):
                sharpen_menu_pictures.main()

        script_pictures = set(self.folder.rglob("LD_*.txd"))
        self.assertEqual(
            script_pictures, set(self.folder.glob("models/txd/LD_*.txd"))
        )
        self.assertIn("LD_RACE.txd", {path.name for path in script_pictures})

    def test_the_check_finds_a_picture_that_the_game_does_not_use(self) -> None:
        archive = self.folder / "gta3.img"
        entry = struct.pack("<IHH24s", 1, 1, 0, b"ak47.txd")
        archive.write_bytes(struct.pack("<4sI", b"VER2", 1) + entry)

        log = (
            FOUND.format("AK47.txd", "stream")
            + FOUND.format("LD_CARD.txd", "stream")
            + FOUND.format("models\\txd\\LD_RACE.txd", "sprites")
        )
        unused = list(unused_pictures(log, names_in_archive(archive)))
        self.assertEqual(unused, ["LD_CARD.txd"])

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

    def test_a_weapon_does_not_bend_its_frame(self) -> None:
        icon = traced_weapon(small_icon_with_a_stick())

        self.assertEqual(
            frame_away_from_the_weapon(icon),
            frame_away_from_the_weapon(frame()),
        )

    def test_an_icon_with_a_different_size_is_still_made(self) -> None:
        icon = small_icon_with_a_stick().resize((128, 128))
        self.assertEqual(traced_weapon(icon).size, (512, 512))

    def test_redrawn_weapons_have_the_shared_frame(self) -> None:
        shared = np.asarray(frame().getchannel("A"))

        for name, redraw in REDRAWN_WEAPONS.items():
            with self.subTest(name):
                opacity = np.asarray(redraw().getchannel("A"))
                self.assertTrue((opacity >= shared).all())
                self.assertEqual(
                    opacity[:40, 40:120].tobytes(),
                    shared[:40, 40:120].tobytes(),
                )


if __name__ == "__main__":
    unittest.main()
