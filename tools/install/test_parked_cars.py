import struct
import tempfile
import tracemalloc
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import parked_cars
from parked_cars import (
    ARCHIVE_ENTRY,
    ARCHIVE_START,
    FOLDER,
    MAP_FILES,
    PACK_PARTS,
    SECTOR,
    RefusedError,
    add_parked_cars,
    digest,
    places_in,
    with_places,
)
from plugins import GAME, VERSION_1_0_US
from test_plugins import exe_with

OBJECTS = bytes(range(80))


def place(x: float, car: int) -> bytes:
    return struct.pack("<4f8i", x, 0, 0, 0, car, *[0] * 7)


OURS = place(10, 400)
OURS_IN_THE_PACK = place(10.01, 400)
MISSING = place(50, 531)


def map_file(places: list[bytes]) -> bytes:
    header = [b"bnry", 2, *[0] * 17]
    return with_places(struct.pack("<4s18I", *header) + OBJECTS, places)


def archive_of(files: dict[str, bytes]) -> bytes:
    entries, contents = b"", b""

    for number, (name, content) in enumerate(files.items(), start=1):
        entries += ARCHIVE_ENTRY.pack(number, 1, 0, name.encode())
        contents += content.ljust(SECTOR, b"\0")

    start = ARCHIVE_START.pack(b"VER2", len(files)) + entries
    return start.ljust(SECTOR, b"\0") + contents


class ParkedCarsTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)

        self.game = Path(folder.name) / "game"
        self.pack = Path(folder.name) / "pack.zip"
        self.result = self.game / "modloader" / FOLDER
        for name in ("models", "modloader"):
            (self.game / name).mkdir(parents=True)

        (self.game / GAME).write_bytes(exe_with(VERSION_1_0_US))
        self.game_map = map_file([OURS])
        self.write_archive(self.game_map)
        self.write_pack(map_file([OURS_IN_THE_PACK, MISSING]))
        self.accept_these_files()

    def write_archive(self, content: bytes) -> None:
        files = {"other.ipl": b"other", **dict.fromkeys(MAP_FILES, content)}
        archive = self.game / "models" / "gta3.img"
        archive.write_bytes(archive_of(files))

    def write_pack(self, content: bytes) -> None:
        with zipfile.ZipFile(self.pack, "w") as archive:
            archive.writestr("gta-sa.exe", b"never read")
            for folder, names in PACK_PARTS.items():
                for name in names:
                    archive.writestr(f"{folder}/{name}", content)

    def accept_these_files(self) -> None:
        files = {
            "PACK_DIGEST": parked_cars.read_pack(self.pack),
            "GAME_DIGEST": parked_cars.read_game(
                self.game / "models" / "gta3.img"
            ),
        }
        for name, content in files.items():
            change = patch.object(parked_cars, name, digest(content))
            change.start()
            self.addCleanup(change.stop)

    def assert_refused(self) -> None:
        with self.assertRaises(RefusedError):
            add_parked_cars(self.game, self.pack)

    def test_only_the_missing_cars_are_added(self) -> None:
        add_parked_cars(self.game, self.pack)

        written = {p.name: p.read_bytes() for p in self.result.iterdir()}
        self.assertEqual(set(written), set(MAP_FILES))

        for content in written.values():
            self.assertEqual(places_in(content), [OURS, MISSING])

    def test_the_objects_of_the_map_stay_the_same(self) -> None:
        add_parked_cars(self.game, self.pack)
        content = (self.result / MAP_FILES[0]).read_bytes()

        start = len(content) - len(OBJECTS + OURS + MISSING)
        self.assertEqual(content[start:], OBJECTS + OURS + MISSING)

    def test_no_other_file_of_the_pack_is_read(self) -> None:
        with patch.object(
            zipfile.ZipFile,
            "open",
            autospec=True,
            side_effect=zipfile.ZipFile.open,
        ) as read:
            add_parked_cars(self.game, self.pack)

        names = {Path(call.args[1]).name for call in read.call_args_list}
        self.assertEqual(names, set(MAP_FILES))

    def test_unknown_files_are_refused(self) -> None:
        self.write_pack(map_file([MISSING]))
        self.assert_refused()

        self.pack.write_bytes(b"not a zip file")
        self.assert_refused()

        self.write_pack(map_file([OURS_IN_THE_PACK, MISSING]))
        self.write_archive(map_file([]))
        self.assert_refused()

        self.assertFalse(self.result.exists())

    def write_large_file(self, size: int, compression: int) -> None:
        folder, names = next(iter(PACK_PARTS.items()))
        with zipfile.ZipFile(self.pack, "w", compression) as archive:
            archive.writestr(f"{folder}/{names[0]}", bytes(size))

    def memory_for_a_refused_pack(self) -> int:
        tracemalloc.start()
        self.assert_refused()
        _, most = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        return most

    def test_a_large_file_in_the_pack_cannot_fill_the_memory(self) -> None:
        size = 32 * parked_cars.LARGEST_MAP_FILE
        limit = 8 * parked_cars.LARGEST_MAP_FILE

        for compression in (zipfile.ZIP_DEFLATED, zipfile.ZIP_BZIP2):
            self.write_large_file(size, compression)
            self.assertLess(self.memory_for_a_refused_pack(), limit)

            false_size = self.pack.read_bytes().replace(
                struct.pack("<I", size), struct.pack("<I", 1000)
            )
            self.pack.write_bytes(false_size)
            self.assertLess(self.memory_for_a_refused_pack(), limit)

    def test_a_running_game_or_another_version_is_refused(self) -> None:
        with patch.object(parked_cars, "write_problem", return_value="Close"):
            self.assert_refused()

        (self.game / GAME).write_bytes(exe_with(VERSION_1_0_US + 1))
        self.assert_refused()

        self.assertFalse(self.result.exists())

    def test_a_changed_folder_is_never_overwritten(self) -> None:
        add_parked_cars(self.game, self.pack)
        self.assertEqual(
            add_parked_cars(self.game, self.pack), "Nothing to change."
        )

        changed = self.result / MAP_FILES[0]
        changed.write_bytes(b"changed by the player")
        self.assert_refused()
        self.assertEqual(changed.read_bytes(), b"changed by the player")

    def test_the_folder_needs_mod_loader(self) -> None:
        (self.game / "modloader").rmdir()
        self.assert_refused()


if __name__ == "__main__":
    unittest.main()
