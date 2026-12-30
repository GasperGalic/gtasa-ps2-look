import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import car_decals
from car_decals import (
    DECALS,
    FOLDER,
    SECTION,
    SOURCE,
    TARGET,
    TEXTURE_KIND,
    add_car_decals,
    read_dictionaries,
    sections,
)
from parked_cars import RefusedError, digest
from plugins import GAME, VERSION_1_0_US
from test_parked_cars import archive_of
from test_plugins import exe_with

SMOOTH, ROUGH = 0x1106, 0x1101
VERSION = 0x1803FFFF


def section(kind: int, body: bytes) -> bytes:
    return SECTION.pack(kind, len(body), VERSION) + body


def texture(name: bytes, filtering: int, pixels: bytes) -> bytes:
    head = struct.pack("<II32s32s", 9, filtering, name, b"")
    return section(TEXTURE_KIND, section(1, head + pixels) + section(3, b""))


def dictionary(*textures: bytes) -> bytes:
    start = section(1, struct.pack("<HH", len(textures), 2))
    return section(0x16, start + b"".join(textures) + section(3, b""))


OTHER = texture(b"sandking92stickers128", SMOOTH, b"other picture")
WHITE = texture(DECALS, SMOOTH, b"white")
CORRECT = texture(DECALS, ROUGH, b"names with transparency")
CORRECT_AND_SMOOTH = texture(DECALS, SMOOTH, b"names with transparency")


class CarDecalsTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)

        self.game = Path(folder.name)
        self.archive = self.game / "models" / "gta3.img"
        self.result = self.game / "modloader" / FOLDER / TARGET
        for name in ("models", "modloader"):
            (self.game / name).mkdir()

        (self.game / GAME).write_bytes(exe_with(VERSION_1_0_US))
        self.write_archive(dictionary(OTHER, WHITE))

        files = read_dictionaries(self.archive)
        change = patch.object(car_decals, "GAME_DIGEST", digest(files))
        change.start()
        self.addCleanup(change.stop)

    def write_archive(self, sandking: bytes) -> None:
        files = {
            "other.txd": b"other",
            SOURCE: dictionary(CORRECT, OTHER),
            TARGET: sandking,
        }
        self.archive.write_bytes(archive_of(files))

    def assert_refused(self) -> None:
        with self.assertRaises(RefusedError):
            add_car_decals(self.game)

        self.assertFalse(self.result.exists())

    def test_only_the_white_picture_changes(self) -> None:
        add_car_decals(self.game)

        self.assertEqual(
            self.result.read_bytes(), dictionary(OTHER, CORRECT_AND_SMOOTH)
        )

    def test_the_new_file_has_no_bytes_after_its_end(self) -> None:
        add_car_decals(self.game)
        content = self.result.read_bytes()

        self.assertEqual(next(sections(content)), content)

    def test_changed_game_files_are_refused(self) -> None:
        self.write_archive(dictionary(OTHER, CORRECT))
        self.assert_refused()

    def test_a_running_game_or_another_version_is_refused(self) -> None:
        with patch.object(car_decals, "write_problem", return_value="Close"):
            self.assert_refused()

        (self.game / GAME).write_bytes(exe_with(VERSION_1_0_US + 1))
        self.assert_refused()

    def test_the_folder_needs_mod_loader(self) -> None:
        (self.game / "modloader").rmdir()
        self.assert_refused()


if __name__ == "__main__":
    unittest.main()
