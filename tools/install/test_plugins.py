import struct
import tempfile
import unittest
from pathlib import Path

from plugins import (
    GAME,
    KEPT_FOR_SAVES,
    REPLACED,
    VERSION_1_0_US,
    State,
    folder_problem,
    install,
    remove,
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

    def test_other_games_are_refused(self) -> None:
        self.assertIsNone(folder_problem(self.game))

        for exe in (exe_with(VERSION_1_0_US + 1), b"", b"MZ", b"MZ" * 40):
            (self.game / GAME).write_bytes(exe)
            self.assertIsNotNone(folder_problem(self.game))

        (self.game / GAME).unlink()
        self.assertIsNotNone(folder_problem(self.game))

    def test_install_keeps_the_settings_of_the_player(self) -> None:
        (self.game / "RoadGuide.ini").write_text("Mode=2")

        install(self.plugins, self.game)

        settings = (self.game / "RoadGuide.ini").read_text()
        self.assertEqual(settings, "Mode=2")

    def test_install_keeps_a_copy_of_the_old_plugin(self) -> None:
        (self.game / "RoadGuide.asi").write_bytes(b"old")

        install(self.plugins, self.game)

        copy = self.game / REPLACED / "RoadGuide.asi"
        self.assertEqual(copy.read_bytes(), b"old")
        self.assertEqual((self.game / "RoadGuide.asi").read_bytes(), b"new")

    def test_second_install_keeps_the_copy_of_the_old_plugin(self) -> None:
        (self.game / "RoadGuide.asi").write_bytes(b"old")

        install(self.plugins, self.game)
        self.assertEqual(install(self.plugins, self.game), [])

        copy = self.game / REPLACED / "RoadGuide.asi"
        self.assertEqual(copy.read_bytes(), b"old")

    def test_install_adds_the_missing_settings(self) -> None:
        install(self.plugins, self.game)
        self.assertTrue((self.game / "RoadGuide.ini").is_file())

    def test_remove_keeps_the_launcher_saves_safe(self) -> None:
        install(self.plugins, self.game)
        remove(self.plugins, self.game)

        self.assertFalse((self.game / "RoadGuide.asi").exists())
        self.assertTrue((self.game / KEPT_FOR_SAVES).is_file())

    def test_remove_does_not_touch_other_mods(self) -> None:
        (self.game / "SkyGfx.asi").write_bytes(b"other")
        install(self.plugins, self.game)
        remove(self.plugins, self.game)

        self.assertTrue((self.game / "SkyGfx.asi").is_file())

    def test_check_finds_an_old_plugin(self) -> None:
        plugin = self.plugins / "RoadGuide.asi"
        self.assertIs(state_of(plugin, self.game), State.MISSING)

        (self.game / plugin.name).write_bytes(b"old")
        self.assertIs(state_of(plugin, self.game), State.OLD)

        install(self.plugins, self.game)
        self.assertIs(state_of(plugin, self.game), State.SAME)


if __name__ == "__main__":
    unittest.main()
