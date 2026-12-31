import hashlib
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import car_decals
from car_decals import (
    BANGER,
    FOLDER,
    NAMES,
    NUMBERS,
    SANDKING,
    SECTION,
    SULTAN,
    TEXTURE_KIND,
    add_car_decals,
    read_dictionaries,
    sections,
)
from parked_cars import RefusedError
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


def digest_of(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def dictionary(*textures: bytes) -> bytes:
    start = section(1, struct.pack("<HH", len(textures), 2))
    return section(0x16, start + b"".join(textures) + section(3, b""))


OTHER = texture(b"sandking92stickers128", SMOOTH, b"other picture")
WHITE = texture(NAMES, SMOOTH, b"white")
CORRECT = texture(NAMES, ROUGH, b"names with transparency")
CORRECT_AND_SMOOTH = texture(NAMES, SMOOTH, b"names with transparency")

PLATES = texture(NUMBERS, SMOOTH, b"numbers on plates")
FREE = texture(NUMBERS, ROUGH, b"numbers without plates")
FREE_AND_SMOOTH = texture(NUMBERS, SMOOTH, b"numbers without plates")


class CarDecalsTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)

        self.game = Path(folder.name)
        self.archive = self.game / "models" / "gta3.img"
        self.result = self.game / "modloader" / FOLDER
        for name in ("models", "modloader"):
            (self.game / name).mkdir()

        (self.game / GAME).write_bytes(exe_with(VERSION_1_0_US))
        self.write_archive(dictionary(OTHER, WHITE))

        self.mod_file = self.game / "file of the mod"
        self.mod_file.write_bytes(dictionary(FREE, OTHER))
        self.accept_these_files()

    def accept_these_files(self) -> None:
        files = read_dictionaries(self.archive)
        known = {
            "MOD_DIGEST": digest_of(self.mod_file.read_bytes()),
            "ORIGINAL_FILES": {n: digest_of(c) for n, c in files.items()},
        }

        for name, value in known.items():
            change = patch.object(car_decals, name, value)
            change.start()
            self.addCleanup(change.stop)

    def write_archive(self, sandking: bytes, numbers: bytes = PLATES) -> None:
        files = {
            "other.txd": b"other",
            SULTAN: dictionary(CORRECT, OTHER),
            SANDKING: sandking,
            BANGER: dictionary(numbers, OTHER),
        }
        self.archive.write_bytes(archive_of(files))

    def written(self) -> dict[str, bytes]:
        return {path.name: path.read_bytes() for path in self.result.iterdir()}

    def assert_refused(self) -> None:
        with self.assertRaises(RefusedError):
            add_car_decals(self.game, self.mod_file)

        self.assertFalse(self.result.exists())

    def test_the_sandking_needs_no_mod(self) -> None:
        add_car_decals(self.game)

        self.assertEqual(
            self.written(), {SANDKING: dictionary(OTHER, CORRECT_AND_SMOOTH)}
        )

    def test_a_changed_banger_does_not_stop_the_sandking(self) -> None:
        self.write_archive(dictionary(OTHER, WHITE), FREE)
        self.assert_refused()

        add_car_decals(self.game)
        self.assertEqual(set(self.written()), {SANDKING})

    def test_only_the_wrong_pictures_change(self) -> None:
        add_car_decals(self.game, self.mod_file)

        self.assertEqual(
            self.written(),
            {
                SANDKING: dictionary(OTHER, CORRECT_AND_SMOOTH),
                BANGER: dictionary(FREE_AND_SMOOTH, OTHER),
            },
        )

    def test_the_new_files_have_no_bytes_after_their_end(self) -> None:
        add_car_decals(self.game, self.mod_file)

        for content in self.written().values():
            self.assertEqual(next(sections(content)), content)

    def test_another_file_of_a_mod_is_refused(self) -> None:
        self.mod_file.write_bytes(dictionary(PLATES, OTHER))
        self.assert_refused()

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
