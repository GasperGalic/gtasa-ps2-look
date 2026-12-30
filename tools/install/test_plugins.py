import struct
import tempfile
import unittest
from collections.abc import Callable, Iterator
from pathlib import Path

from plugins import (
    GAME,
    KEPT_FOR_LETTERS,
    KEPT_FOR_SAVES,
    REPLACED,
    VERSION_1_0_US,
    State,
    check,
    copies_problem,
    folder_problem,
    install,
    remove,
    replace_file,
    second_copies,
    state_of,
)


def exe_with(timestamp: int) -> bytes:
    start = b"MZ".ljust(0x3C, b"\0") + struct.pack("<I", 0x40)
    return start + b"PE\0\0" + struct.pack("<HHI", 0x14C, 1, timestamp)


class PluginsTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)

        self.plugins = Path(folder.name) / "plugins"
        self.game = Path(folder.name) / "game"
        self.plugins.mkdir()
        self.game.mkdir()

        (self.game / GAME).write_bytes(exe_with(VERSION_1_0_US))
        (self.plugins / "RoadGuide.asi").write_bytes(b"new")
        (self.plugins / "RoadGuide.ini").write_text("Mode=0")
        (self.plugins / KEPT_FOR_SAVES).write_bytes(b"saves")

    def run_command(
        self, command: Callable[[Path, Path], Iterator[str]]
    ) -> list[str]:
        return list(command(self.plugins, self.game))

    def test_other_games_are_refused(self) -> None:
        self.assertIsNone(folder_problem(self.game))

        for exe in (exe_with(VERSION_1_0_US + 1), b"", b"MZ", b"MZ" * 40):
            (self.game / GAME).write_bytes(exe)
            self.assertIsNotNone(folder_problem(self.game))

        (self.game / GAME).unlink()
        self.assertIsNotNone(folder_problem(self.game))

    def test_install_keeps_the_settings_of_the_player(self) -> None:
        (self.game / "RoadGuide.ini").write_text("Mode=2")

        self.run_command(install)

        settings = (self.game / "RoadGuide.ini").read_text()
        self.assertEqual(settings, "Mode=2")

    def test_install_keeps_a_copy_of_the_old_plugin(self) -> None:
        (self.game / "RoadGuide.asi").write_bytes(b"old")

        self.run_command(install)

        copy = self.game / REPLACED / "RoadGuide.asi"
        self.assertEqual(copy.read_bytes(), b"old")
        self.assertEqual((self.game / "RoadGuide.asi").read_bytes(), b"new")

    def test_second_install_keeps_the_copy_of_the_old_plugin(self) -> None:
        (self.game / "RoadGuide.asi").write_bytes(b"old")

        self.run_command(install)
        self.assertEqual(self.run_command(install), [])

        copy = self.game / REPLACED / "RoadGuide.asi"
        self.assertEqual(copy.read_bytes(), b"old")

    def test_install_adds_the_missing_settings(self) -> None:
        self.run_command(install)
        self.assertTrue((self.game / "RoadGuide.ini").is_file())

    def test_remove_keeps_the_launcher_saves_safe(self) -> None:
        self.run_command(install)
        self.run_command(remove)

        self.assertFalse((self.game / "RoadGuide.asi").exists())
        self.assertTrue((self.game / KEPT_FOR_SAVES).is_file())

    def test_remove_does_not_touch_other_mods(self) -> None:
        (self.game / "SkyGfx.asi").write_bytes(b"other")
        self.run_command(install)
        self.run_command(remove)

        self.assertTrue((self.game / "SkyGfx.asi").is_file())

    def test_remove_keeps_the_signs_readable(self) -> None:
        (self.plugins / KEPT_FOR_LETTERS).write_bytes(b"letters")
        pictures = self.game / "modloader" / "Sharp plates"
        pictures.mkdir(parents=True)

        self.run_command(install)
        self.run_command(remove)
        self.assertTrue((self.game / KEPT_FOR_LETTERS).is_file())

        pictures.rmdir()
        self.run_command(remove)
        self.assertFalse((self.game / KEPT_FOR_LETTERS).exists())

    def test_second_copies_are_found(self) -> None:
        self.run_command(install)
        self.assertEqual(second_copies(self.plugins, self.game), [])

        copies = [
            self.game / folder / "roadguide.asi"
            for folder in ("scripts", "plugins", "update", "modloader")
        ]
        for copy in copies:
            copy.parent.mkdir()
            copy.write_bytes(b"old")

        self.assertEqual(second_copies(self.plugins, self.game), copies)

    def test_the_only_copy_moves_and_is_not_deleted(self) -> None:
        copy = self.game / "scripts" / KEPT_FOR_SAVES
        copy.parent.mkdir()
        copy.write_bytes(b"saves")

        problem = copies_problem(self.plugins, self.game) or ""
        self.assertIn(f"Move this file next to {GAME}: {copy}", problem)

        self.run_command(install)
        problem = copies_problem(self.plugins, self.game) or ""
        self.assertIn(f"Delete the second copy: {copy}", problem)

    def test_the_settings_move_with_their_plugin(self) -> None:
        settings = self.game / "scripts" / "RoadGuide.ini"
        settings.parent.mkdir()
        settings.write_text("Key=120")

        problem = copies_problem(self.plugins, self.game) or ""
        self.assertIn(f"Move this file next to {GAME}: {settings}", problem)

        settings.replace(self.game / settings.name)
        self.assertIsNone(copies_problem(self.plugins, self.game))

        self.run_command(install)
        text = (self.game / settings.name).read_text()
        self.assertEqual(text, "Key=120")

    def test_check_shows_states_and_second_copies(self) -> None:
        copy = self.game / "scripts" / "RoadGuide.asi"
        copy.parent.mkdir()
        copy.write_bytes(b"old")

        lines = self.run_command(check)

        self.assertIn("RoadGuide.asi: not installed", lines)
        self.assertIn(f"Second copy: {copy}", lines)

    def test_remove_keeps_the_copy_from_before_the_update(self) -> None:
        (self.game / "RoadGuide.asi").write_bytes(b"old")
        self.run_command(install)
        self.run_command(remove)

        copy = self.game / REPLACED / "RoadGuide.asi"
        self.assertEqual(copy.read_bytes(), b"old")

    def test_a_failed_copy_leaves_no_unfinished_file(self) -> None:
        target = self.game / "RoadGuide.asi"
        target.mkdir()

        with self.assertRaises(OSError):
            replace_file(self.plugins / "RoadGuide.asi", target)

        self.assertEqual(list(self.game.glob("*.new")), [])

    def test_check_finds_an_old_plugin(self) -> None:
        plugin = self.plugins / "RoadGuide.asi"
        self.assertIs(state_of(plugin, self.game), State.MISSING)

        (self.game / plugin.name).write_bytes(b"old")
        self.assertIs(state_of(plugin, self.game), State.OLD)

        self.run_command(install)
        self.assertIs(state_of(plugin, self.game), State.SAME)


if __name__ == "__main__":
    unittest.main()
