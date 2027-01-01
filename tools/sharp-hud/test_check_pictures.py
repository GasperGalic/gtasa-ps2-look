import io
import struct
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import check_pictures
import numpy as np
from card_back import checksum, draw_card_back, is_standard_card_back
from map_faults import AreaFaults, map_faults
from picture_types import Pixels
from PIL import Image, ImageDraw
from repair_lines import repair_lines
from sharpen_hud_icons import (
    build_dictionary,
    native_texture,
    texture_with_copies,
    traced_drawing,
)
from sharpen_map import as_stored
from sharpen_menu_pictures import opaque_texture
from small_text import restore_compressed_detail, restore_small_text
from txd_read import textures

SCALE = 4
OLD_LEVELS = 5
EMPTY_CHUNK = 12
DXT1_BLOCK = 8
LEVEL_FIELD = 24 + 85


def lettering() -> Image.Image:
    sign = Image.new("RGB", (64, 64), "navy")
    ImageDraw.Draw(sign).text((4, 10), "SAN\nFIERRO", "white", font_size=16)

    return sign


def four_times_larger(image: Image.Image) -> Image.Image:
    size = (image.width * SCALE, image.height * SCALE)
    return image.resize(size, Image.Resampling.BICUBIC)


def with_smaller_field(texture: bytes, place: int, value: int) -> bytes:
    changed = bytearray(texture)
    changed[place] = value

    return bytes(changed)


def grey_map() -> Pixels:
    return np.full((128, 128, 3), 160, np.float32)


def total(faults: list[AreaFaults], name: str) -> int:
    return sum(getattr(area, name) for area in faults)


class PictureCheckTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def problems(self, new: bytes, original: bytes) -> list[str]:
        paths = self.folder / "new.txd", self.folder / "original.txd"
        for path, texture in zip(paths, (new, original), strict=True):
            path.write_bytes(build_dictionary([texture]))

        return check_pictures.dictionary_problems(paths)

    def test_a_faithful_picture_has_no_problem(self) -> None:
        original = opaque_texture("sign", lettering(), True)
        new = opaque_texture("sign", four_times_larger(lettering()), True)

        self.assertEqual(self.problems(new, original), [])

    def test_the_check_finds_a_missing_small_size(self) -> None:
        original = opaque_texture("sign", lettering(), False)
        new = opaque_texture("sign", four_times_larger(lettering()), False)
        self.assertEqual(struct.unpack_from("<B", new, LEVEL_FIELD)[0], 9)

        incomplete = with_smaller_field(new, LEVEL_FIELD, OLD_LEVELS)
        [problem] = self.problems(incomplete, original)
        self.assertIn("4 of its 9 sizes are missing", problem)

    def test_the_check_finds_a_small_size_that_is_black(self) -> None:
        original = opaque_texture("sign", lettering(), False)
        new = opaque_texture("sign", four_times_larger(lettering()), False)

        one_pixel = len(new) - EMPTY_CHUNK - DXT1_BLOCK
        black = new[:one_pixel] + bytes(DXT1_BLOCK) + new[-EMPTY_CHUNK:]
        [problem] = self.problems(black, original)
        self.assertIn("the size 1x1 has a wrong colour", problem)

    def test_each_small_size_shows_the_colours_of_the_picture(self) -> None:
        halves = Image.new("RGB", (64, 64), "red")
        halves.paste("blue", (32, 0, 64, 64))

        texture = opaque_texture("sign", halves, False)
        original = opaque_texture("sign", halves.resize((16, 16)), False)
        self.assertEqual(self.problems(texture, original), [])

        path = self.folder / "halves.txd"
        path.write_bytes(build_dictionary([texture]))
        [stored] = textures(path)
        *_, two_pixels, _ = check_pictures.pictures_of_all_sizes(stored)
        self.assertGreater(two_pixels[0, 0, 0], 200)
        self.assertGreater(two_pixels[0, 1, 2], 200)

    def test_the_check_finds_a_picture_with_a_wrong_size(self) -> None:
        original = opaque_texture("sign", lettering(), False)

        for size in ((32, 32), (256, 128), (96, 96)):
            new = opaque_texture("sign", lettering().resize(size), False)
            [problem] = self.problems(new, original)
            self.assertIn("not a larger copy", problem)

    def test_the_check_finds_a_picture_that_is_still_original(self) -> None:
        radio = opaque_texture("radio", lettering(), False)
        [problem] = self.problems(radio, radio)
        self.assertIn("not a larger copy", problem)

        kept = opaque_texture("skipicon", lettering(), False)
        self.assertEqual(self.problems(kept, kept), [])

    def test_other_textures_in_a_weapon_file_stay_original(self) -> None:
        self.folder = self.folder / "Sharp weapon icons"
        self.folder.mkdir()

        for name, count in (("ak47", 0), ("ak47icon", 1)):
            texture = opaque_texture(name, lettering(), False)
            self.assertEqual(len(self.problems(texture, texture)), count)

    def test_the_check_finds_false_detail_in_a_flat_area(self) -> None:
        flat = Image.new("RGB", (64, 64), "grey")
        invented = four_times_larger(flat)
        ImageDraw.Draw(invented).line((0, 128, 255, 128), "white", 6)

        original = opaque_texture("wall", flat, False)
        new = opaque_texture("wall", invented, False)
        problems = self.problems(new, original)
        self.assertTrue(any("detail is damaged" in p for p in problems))

    def test_the_check_finds_a_lost_mark_for_transparency(self) -> None:
        original = opaque_texture("radio", lettering(), True)
        new = opaque_texture("radio", four_times_larger(lettering()), False)

        [problem] = self.problems(new, original)
        self.assertIn("transparency", problem)

    def test_the_check_finds_damaged_small_text(self) -> None:
        damaged = lettering()
        pixels = np.asarray(damaged).copy()
        pixels[12:24, 6:30] = pixels[12:24, 6:30][:, ::-1]
        large = four_times_larger(Image.fromarray(pixels))

        original = opaque_texture("sign", lettering(), False)
        problems = self.problems(opaque_texture("sign", large, False), original)
        self.assertTrue(any("detail is damaged" in p for p in problems))

    def test_the_check_finds_a_wrong_colour(self) -> None:
        grey, green = (
            Image.new("RGB", (64, 64), colour)
            for colour in ((90, 90, 90), (90, 130, 90))
        )
        original = opaque_texture("wall", grey, False)
        new = opaque_texture("wall", four_times_larger(green), False)

        [problem] = self.problems(new, original)
        self.assertIn("a colour is wrong", problem)

    def test_the_check_finds_a_picture_that_is_not_in_the_file(self) -> None:
        original = opaque_texture("sign", lettering(), False)
        new = opaque_texture("other", four_times_larger(lettering()), False)

        self.assertEqual(
            self.problems(new, original), ["new.txd: sign is missing"]
        )

    def test_the_check_finds_a_false_line_and_a_wrong_pixel(self) -> None:
        original = grey_map()
        large = original.repeat(SCALE, 0).repeat(SCALE, 1)
        self.assertEqual(total(map_faults(original, large), "false_lines"), 0)

        large[200:202, 100:160] = 0
        faults = map_faults(original, large)
        self.assertEqual(total(faults, "false_lines"), 1)
        self.assertEqual(total(faults, "wrong_pixels"), 15)

    def test_a_map_with_too_many_false_lines_is_a_problem(self) -> None:
        for index in range(check_pictures.NUMBER_OF_MAP_TILES):
            (self.folder / f"radar{index:02d}.txd").touch()

        for lines, wrong, expected in ((99, 0, 0), (100, 0, 1), (0, 1, 1)):
            faults = [AreaFaults(lines, 0, wrong, 0, 0)]
            with (
                patch.object(check_pictures, "join"),
                patch.object(check_pictures, "map_faults", return_value=faults),
            ):
                problems = list(
                    check_pictures.map_problems(self.folder, self.folder)
                )
            self.assertEqual(len(problems), expected)

    def test_the_check_reports_a_map_that_is_not_complete(self) -> None:
        (self.folder / "radar00.txd").touch()

        [problem] = check_pictures.map_problems(self.folder, self.folder)
        self.assertIn("not complete", problem)


class RepairTest(unittest.TestCase):
    def test_a_clear_false_line_goes_away(self) -> None:
        original = grey_map()
        clean = original.repeat(SCALE, 0).repeat(SCALE, 1)
        with_line = clean.copy()
        with_line[200:202, 100:160] = 0

        result = repair_lines(with_line, original)
        self.assertLess(np.abs(result - clean).max(), 20)
        self.assertEqual(result[:180].tobytes(), clean[:180].tobytes())

    def test_a_road_on_the_map_stays(self) -> None:
        original = grey_map()
        original[60:63] = 0
        large = original.repeat(SCALE, 0).repeat(SCALE, 1)

        result = repair_lines(large, original)
        self.assertEqual(result.tobytes(), large.tobytes())

    def test_a_broken_line_in_a_menu_picture_is_complete_again(self) -> None:
        original = Image.new("RGB", (64, 64), "white")
        ImageDraw.Draw(original).line((0, 30, 63, 30), "red", 2)
        enlarged = four_times_larger(original)
        enlarged.paste("white", (100, 100, 180, 140))

        restore_small_text("cdback", enlarged, original)
        middle_of_the_gap = enlarged.getpixel((140, 122))
        assert isinstance(middle_of_the_gap, tuple)
        self.assertLess(middle_of_the_gap[1], 90)

    def test_detail_that_the_compression_damages_is_complete_again(
        self,
    ) -> None:
        original = lettering()
        enlarged = four_times_larger(original)
        damaged = Image.new("RGB", enlarged.size, "navy")

        with patch("small_text.decoded", lambda *_: damaged):
            repaired = enlarged.copy()
            restore_compressed_detail(repaired, original)

        self.assertNotEqual(repaired.tobytes(), enlarged.tobytes())

    def test_the_last_repair_of_the_map_sees_the_stored_colours(self) -> None:
        colours = np.zeros((8, 8, 3), np.float32)
        colours[:, ::3] = (250, 30, 10)
        colours[:, 1::3] = (10, 200, 90)

        once = as_stored(colours)
        self.assertGreater(abs(once - colours).max(), 30)
        self.assertLess(abs(as_stored(once) - once).max(), 9)

    def test_the_back_of_the_cards_keeps_the_lions_of_the_original(
        self,
    ) -> None:
        empty = Image.new("RGB", (128, 128), "white")
        original = draw_card_back(empty).reduce(4)
        canvas = ImageDraw.Draw(original)
        canvas.rectangle((30, 60, 37, 69), "red")
        canvas.rectangle((90, 60, 97, 69), "red")

        card = np.asarray(draw_card_back(original))[..., 1]
        self.assertLess(card[242:278, 122:150].max(), 60)
        self.assertLess(card[242:278, 362:390].max(), 60)
        self.assertGreater(card[242:278, 170:180].min(), 200)

    def test_a_card_back_from_another_mod_is_not_replaced(self) -> None:
        card = draw_card_back(Image.new("RGB", (128, 128), "white")).reduce(4)
        other_card = card.copy()
        other_card.putpixel((64, 20), (0, 0, 255))

        transparent_card = card.convert("RGBA")
        transparent_card.putpixel((0, 0), (222, 220, 225, 0))

        with patch("card_back.STANDARD_CARD_BACK", checksum(card)):
            self.assertTrue(is_standard_card_back(card))
            self.assertFalse(is_standard_card_back(other_card))
            self.assertFalse(is_standard_card_back(transparent_card))

    def test_an_icon_keeps_its_faint_line_and_the_line_is_sharp(self) -> None:
        icon = Image.new("RGBA", (64, 64), "black")
        canvas = ImageDraw.Draw(icon)
        canvas.rectangle((40, 40, 58, 58), "white")
        canvas.line((6, 20, 40, 20), (110, 110, 110), 2)

        column = np.asarray(traced_drawing(icon))[68:100, 90, 0]
        strongest = column.max()
        self.assertGreater(strongest, 60)

        soft = (column > strongest * 0.1) & (column < strongest * 0.8)
        self.assertLessEqual(soft.sum(), 2)

    def test_an_icon_keeps_a_dark_line_in_a_bright_shape(self) -> None:
        icon = Image.new("RGBA", (64, 64), "black")
        canvas = ImageDraw.Draw(icon)
        canvas.rectangle((8, 12, 56, 50), "white")
        canvas.line((8, 30, 56, 30), (140, 140, 140), 2)

        line_end = np.asarray(traced_drawing(icon))[108:132, 46:66, 0]
        darkness = (255.0 - line_end).sum(axis=0)
        self.assertGreater(darkness.min(), 500)

    def test_a_faint_line_adds_no_dots_to_a_shape_near_it(self) -> None:
        icon = Image.new("RGBA", (64, 64), "black")
        canvas = ImageDraw.Draw(icon)
        canvas.ellipse((20, 24, 40, 44), "white")
        canvas.line((6, 21, 58, 21), (110, 110, 110), 2)

        ellipse = np.asarray(traced_drawing(icon))[99:130, 60:180, 0]
        grey = (ellipse > 30) & (ellipse < 225)
        self.assertLess(grey.sum(axis=1).max(), 5)

    def test_letters_have_all_sizes_after_the_original_one(self) -> None:
        copies = [Image.new("RGBA", (32 >> n, 512 >> n)) for n in range(3)]
        texture = texture_with_copies("roadsignfont", copies)
        self.assertEqual(texture[LEVEL_FIELD], 10)

        single = native_texture("roadsignfont", copies[0])
        self.assertEqual(single[LEVEL_FIELD], 10)


class CommandTest(unittest.TestCase):
    def output(self, *arguments: str) -> str:
        text = io.StringIO()
        command = ["check_pictures.py", *arguments]

        with patch("sys.argv", command), redirect_stdout(text):
            self.assertEqual(check_pictures.main(), 1)

        return text.getvalue()

    def test_a_wrong_command_shows_what_to_do(self) -> None:
        self.assertIn("Use: python", self.output())

    def test_a_wrong_game_folder_gives_a_clear_message(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self.assertIn("not the folder", self.output(folder, folder))


if __name__ == "__main__":
    unittest.main()
