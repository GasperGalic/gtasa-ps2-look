import io
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import sharpen_city
import sharpen_gang_tags
import sharpen_map
import sharpen_menu_pictures
import sharpen_moon
import sharpen_plates
import sign_letters
from build_map_tiles import texture_dictionary
from check_used_pictures import names_in_archive, unused_pictures
from detail import at_original_size, detail_agreement
from dxt1 import dds_file, decoded
from extract_from_archive import extract, has_weapon_icon
from false_lines import permitted_contrasts, remove_false_lines
from join_map import decode
from picture_types import Pixels
from PIL import Image, ImageDraw
from plate_letters import LETTERS, SCALE, drawn
from sharpen_city import (
    finish_picture,
    rebuild,
    stored_copy,
    with_original_colours,
    wrapped,
)
from sharpen_hud_icons import (
    build_dictionary,
    native_texture,
    original_chunks,
    texture_with_copies,
    traced_weapon,
)
from sign_letters import COLUMNS
from small_text import SMALL_LOGOS, restore_small_text
from txd_read import picture, textures
from weapon_frame import frame
from weapon_shapes import REDRAWN_WEAPONS

UNUSED = Path("unused")
SECTOR = 2048
LARGEST_MAP_ERROR = 30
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


def map_with_a_building() -> Image.Image:
    city_map = Image.new("RGB", (32, 32), (157, 153, 157))
    canvas = ImageDraw.Draw(city_map)

    canvas.rectangle((0, 22, 31, 31), fill="black")
    canvas.rectangle((8, 8, 19, 19), fill="white")
    canvas.line((26, 0, 26, 20), fill="black")

    return city_map


def enlarge_with_a_false_line(
    _enlarger: Path, _model: str, source: str, _folder: str
) -> Pixels:
    large = np.asarray(Image.open(source)).repeat(4, 0).repeat(4, 1).copy()
    large[84:86, 32:80] = 0
    return large.astype(np.float32)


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


def plain_moon_with_a_soft_edge(brightness: int) -> Image.Image:
    centre_x, centre_y, radius = (
        value / sharpen_moon.MOON_SIDE for value in sharpen_moon.MOON_CIRCLE
    )
    coverage = sharpen_moon.circle(centre_x, centre_y, radius) * brightness
    large = Image.fromarray(coverage.astype(np.uint8))

    side = sharpen_moon.MOON_SIDE
    return large.resize((side, side), Image.Resampling.BOX).convert("RGB")


def decoded_block(block: bytes) -> Pixels:
    image = Image.open(io.BytesIO(dds_file((4, 4), block)))
    return np.asarray(image.convert("RGB")).astype(int)


class PictureToolsTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def dictionary(self, pictures: dict[str, Image.Image]) -> Path:
        path = self.folder / "pictures.txd"
        chunks = [
            native_texture(name, image) for name, image in pictures.items()
        ]
        path.write_bytes(build_dictionary(chunks))
        return path

    def archive_with(self, name: bytes) -> Path:
        content = self.dictionary({"tag": noise(8, 8)}).read_bytes()
        sectors = -(-len(content) // SECTOR)

        entry = struct.pack("<IHH24s", 1, sectors, 0, name)
        start = struct.pack("<4sI", b"VER2", 1) + entry

        archive = self.folder / "gta3.img"
        archive.write_bytes(start.ljust(SECTOR, b"\0") + content)
        return archive

    def test_an_archive_cannot_write_outside_the_target_folder(self) -> None:
        folders = [self.folder / name for name in ("radar", "tags", "icons")]
        for folder in folders:
            folder.mkdir()

        for name in ("radar/../../a.txd", "radar\\..\\a.txd", "radar:a.txd"):
            archive = self.archive_with(name.encode())
            with self.assertRaises(ValueError):
                extract(str(archive), str(folders[1]), str(folders[2]))

        other = self.archive_with(b"../car.txd")
        extract(str(other), str(folders[1]), str(folders[2]))
        self.assertFalse(list(folders[1].iterdir()))

        tags = self.archive_with(b"tags/../../outside.txd")
        arguments = ["", str(tags), str(folders[1])]
        with patch("sys.argv", arguments), self.assertRaises(ValueError):
            sharpen_gang_tags.main()

        name = "../outside.txd"
        archive = self.archive_with(name.encode())
        with self.assertRaises(ValueError):
            sharpen_city.extract(archive, [name], folders[0])

        self.assertFalse((self.folder / "outside.txd").exists())

    def test_a_picture_name_cannot_write_outside_the_folder(self) -> None:
        outside = self.folder / "outside"
        images = {str(outside): noise(8, 8)}

        with self.assertRaises(ValueError):
            sharpen_menu_pictures.enlarge(images, UNUSED, "unused")

        self.assertFalse(outside.with_suffix(".png").exists())

    def test_finds_weapon_icons_with_small_and_capital_letters(self) -> None:
        icon = small_icon_with_a_stick()

        for name in ("ak47icon", "gun_paraIcon"):
            dictionary = build_dictionary([native_texture(name, icon)])
            self.assertTrue(has_weapon_icon(dictionary), name)

        wall = build_dictionary([native_texture("Heliconcrete", icon)])
        self.assertFalse(has_weapon_icon(wall))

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

    def test_the_edge_of_the_moon_has_no_dark_marks(self) -> None:
        moon = plain_moon_with_a_soft_edge(brightness=200)
        surface = np.asarray(sharpen_moon.without_dark_rim(moon))

        self.assertLess(np.asarray(moon).min(), 10)
        self.assertGreaterEqual(surface.min(), 199)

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

    def test_the_title_screen_keeps_its_small_faces(self) -> None:
        names = ("title_pc_EU", "title_pc_US", "loadsc1")
        original = noise(16, 16)
        source = self.dictionary(dict.fromkeys(names, original))
        smooth_model = sharpen_menu_pictures.SMOOTH_MODEL
        used_models = {}

        def enlarge_and_record(
            images: dict[str, Image.Image], enlarger: Path, model: str
        ) -> dict[str, Image.Image]:
            used_models.update(dict.fromkeys(images, model))
            return enlarge_without_model(images, enlarger, model)

        with (
            patch.object(sharpen_menu_pictures, "enlarge", enlarge_and_record),
            patch.object(sharpen_menu_pictures, "restore_small_text"),
        ):
            sharpen_menu_pictures.sharpen(source, UNUSED, smooth_model)

        faithful_model = sharpen_menu_pictures.FAITHFUL_MODEL
        self.assertEqual(used_models["title_pc_EU.colour"], faithful_model)
        self.assertEqual(used_models["title_pc_US.colour"], faithful_model)
        self.assertEqual(used_models["loadsc1.colour"], smooth_model)

    def test_the_menu_can_fade_the_same_pictures_as_before(self) -> None:
        radio, table = (
            sharpen_menu_pictures.opaque_texture(name, noise(16, 16), can_fade)
            for name, can_fade in (("radio_playback", True), ("table", False))
        )
        source, target = self.folder / "old.txd", self.folder / "new.txd"
        source.write_bytes(build_dictionary([radio, table]))

        with patch.object(
            sharpen_menu_pictures, "enlarge", enlarge_without_model
        ):
            target.write_bytes(
                sharpen_menu_pictures.sharpen(source, UNUSED, "")
            )

        flags = [texture["flags"] for texture in textures(target)]
        self.assertEqual(flags, [t["flags"] for t in textures(source)])
        self.assertEqual(flags, [9, 8])

    def test_the_gold_bars_keep_only_their_original_logo(self) -> None:
        original = Image.new("RGB", (64, 64), "orange")
        for left, top, right, bottom in SMALL_LOGOS["bar2_o"]:
            original.paste("black", (left + 3, top + 3, right - 3, bottom - 3))

        enlarged = Image.new("RGB", (256, 256), "orange")
        restore_small_text("bar2_o", enlarged, original)

        pixels = np.asarray(enlarged)
        self.assertLess(pixels[52, 124].max(), 60)
        self.assertEqual(pixels[8, 8].tolist(), [255, 165, 0])

        faithful = original.resize((256, 256), Image.Resampling.NEAREST)
        unchanged = faithful.copy()
        restore_small_text("grapes", unchanged, original)
        self.assertEqual(unchanged.tobytes(), faithful.tobytes())

    def test_a_menu_picture_loses_less_than_with_the_usual_tool(self) -> None:
        image = noise(64, 64, "RGB")
        path = self.folder / "pictures.txd"

        def loss(stored: Image.Image) -> float:
            result = np.asarray(stored.convert("RGB"), float)
            return float(((result - np.asarray(image, float)) ** 2).mean())

        texture = sharpen_menu_pictures.opaque_texture(
            "loadsc1", image, can_fade=False
        )
        path.write_bytes(build_dictionary([texture]))
        in_the_game = picture(next(textures(path)))

        usual = io.BytesIO()
        image.convert("RGBA").save(usual, "DDS", pixel_format="DXT1")
        self.assertLess(loss(in_the_game), loss(Image.open(usual)))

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

    def test_a_city_picture_is_not_black_when_it_is_very_far(self) -> None:
        small, large = self.folder / "small.png", self.folder / "large.png"
        Image.new("RGB", (64, 48), "olive").save(small)
        Image.new("RGB", (256, 192), "olive").save(large)

        finish_picture((small, large, self.folder / "road"))
        data = (self.folder / "road").read_bytes()
        width, height, count = struct.unpack_from("<HHB", data)

        self.assertEqual((width, height), (64, 32))
        self.assertEqual(count, 7)

        one_pixel = decoded_block(data[-8:])
        self.assertLess(np.abs(one_pixel - (128, 128, 0)).max(), 9)

    def test_the_city_tool_keeps_small_text_and_far_colours(self) -> None:
        small, large = self.folder / "small.png", self.folder / "large.png"
        sign = Image.new("RGB", (64, 64), "white")
        canvas = ImageDraw.Draw(sign)
        canvas.rectangle((0, 0, 63, 40), "red")
        for left in range(4, 60, 4):
            canvas.line((left, 24, left, 32), "white")

        sign.save(small)
        sign.resize((8, 8)).resize((256, 256)).save(large)
        finish_picture((small, large, self.folder / "sign"))
        data = (self.folder / "sign").read_bytes()
        length = struct.unpack_from("<I", data, 5)[0]

        wanted = np.asarray(sign.crop((16, 16, 48, 48))).astype(np.float32)
        stored = decoded((64, 64), data[9 : 9 + length])
        found = at_original_size(np.asarray(stored).astype(float), wanted)
        self.assertGreater(detail_agreement(found, wanted).min(), 0.7)

        far = decoded_block(data[-8:])[0, 0]
        self.assertLess(np.abs(far - wanted.mean((0, 1))).max(), 15)

    def test_a_tiny_copy_keeps_its_mean_colour(self) -> None:
        values = np.random.default_rng(1)

        for _ in range(50):
            pixels = values.integers(0, 256, (2, 2, 3), np.uint8)
            stored = decoded_block(stored_copy(Image.fromarray(pixels)))
            found = stored[:2, :2].mean((0, 1))
            self.assertLess(np.abs(found - pixels.mean((0, 1))).max(), 15)

    def finished_wall(self, wall: Pixels) -> Pixels:
        small, large = self.folder / "small.png", self.folder / "large.png"
        original = wrapped(Image.fromarray(wall))
        original.save(small)
        original.resize((8, 8)).resize((256, 256)).save(large)

        finish_picture((small, large, self.folder / "wall"))
        data = (self.folder / "wall").read_bytes()
        length = struct.unpack_from("<I", data, 5)[0]
        stored = decoded((64, 64), data[9 : 9 + length])
        return np.asarray(stored).astype(int)

    def test_the_city_tool_makes_no_seam_where_a_picture_repeats(self) -> None:
        wall = np.zeros((32, 32, 3), np.uint8)
        wall[:, :6] = 255
        wall[::3, 16:] = 200

        edge_inside = self.finished_wall(np.roll(wall, 16, 1))[:, 28:36]
        edge = np.roll(self.finished_wall(wall), 4, 1)[:, :8]
        self.assertLess(np.abs(edge_inside - edge).max(), 10)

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

    def sharp_map(self) -> Pixels:
        source = self.folder / "map.png"
        map_with_a_building().save(source)

        with patch.object(sharpen_map, "run_model", enlarge_with_a_false_line):
            result = sharpen_map.sharpen(str(source), UNUSED)

        return np.asarray(result).astype(int)

    def test_the_map_has_no_line_that_is_not_in_the_original(self) -> None:
        beside_the_building = self.sharp_map()[82:87, 36:76]
        self.assertGreater(beside_the_building.min(), 130)

    def test_an_edge_beside_a_false_line_stays_sharp(self) -> None:
        for edge, light in ((0, 160), (255, 100)):
            original = np.full((16, 16, 3), light, np.float32)
            original[:, :8] = edge
            large = original.repeat(4, 0).repeat(4, 1)

            with_line = large.copy()
            with_line[:, 34:36] = edge
            permitted = permitted_contrasts(original, 4)

            result = remove_false_lines(with_line, original, permitted)
            self.assertTrue(np.allclose(result, large, atol=2))

    def test_the_corners_of_a_turned_building_stay_sharp(self) -> None:
        large_building = [(600, 640), (790, 720), (656, 1040), (466, 960)]
        small_building = [(360, 254), (466, 360), (360, 466), (254, 360)]

        for corners in (large_building, small_building):
            drawing = Image.new("RGB", (1536, 1536), "white")
            ImageDraw.Draw(drawing).polygon(corners, fill="black")

            small = drawing.resize((128, 128), Image.Resampling.BOX)
            large = np.asarray(small, np.float32)
            original = sharpen_map.reduce(large)

            limits = np.zeros_like(large), np.full_like(large, 255)
            result = sharpen_map.correct_lines(large, original, *limits)
            self.assertLess(np.abs(result - large).max(), 20)

    def test_a_small_step_on_a_road_edge_goes_away(self) -> None:
        straight = np.full((64, 64, 3), 160, np.float32)
        straight[32:] = 0

        with_step = straight.copy()
        with_step[31, 30:32] = 0
        original = sharpen_map.reduce(straight)

        result = sharpen_map.without_steps(with_step, original)
        self.assertTrue(np.array_equal(result, straight))

    def test_a_finished_map_tile_keeps_the_edges_of_the_map(self) -> None:
        drawing = Image.new("RGB", (512, 512), (156, 152, 156))
        draw = ImageDraw.Draw(drawing)
        draw.line([(0, 30), (512, 420)], fill=(49, 81, 41), width=40)
        draw.line([(0, 420), (512, 90)], fill=(115, 138, 173), width=30)

        small = drawing.resize((256, 256), Image.Resampling.BOX)
        tile = small.resize((512, 512))
        path = self.folder / "radar00.txd"
        path.write_bytes(texture_dictionary("radar00", tile))

        difference = np.asarray(decode(path), int) - np.asarray(tile, int)
        self.assertLess(np.abs(difference).max(), LARGEST_MAP_ERROR)

    def test_a_real_road_that_is_drawn_narrow_stays_sharp(self) -> None:
        original = np.full((32, 32, 3), 160, np.float32)
        original[:, 14:17] = np.array([40, 0, 40])[:, None]

        large = np.full((128, 128, 3), 160, np.float32)
        large[:, 57:67] = 129
        large[:, 58:66] = 0

        limits = np.zeros_like(large), np.full_like(large, 255)
        result = sharpen_map.correct_lines(large, original, *limits)
        self.assertLess(np.abs(result - large).max(), 20)

    def test_the_map_keeps_real_lines_and_sharp_corners(self) -> None:
        original = np.asarray(map_with_a_building()).astype(np.float32)
        large = original.repeat(4, 0).repeat(4, 1)

        permitted = permitted_contrasts(original, 4)
        result = remove_false_lines(large, original, permitted)
        self.assertTrue(np.array_equal(result, large))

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
