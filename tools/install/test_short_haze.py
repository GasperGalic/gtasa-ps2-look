import tempfile
import unittest
from pathlib import Path

from parked_cars import RefusedError
from plugins import GAME, VERSION_1_0_US
from short_haze import FOLDER, LOADER_FILE, MAP_FILE, add_short_haze
from test_plugins import exe_with

ZONES = """zone
LA01, 3, 1, 2, 3, 4, 5, 6, 1, LA01
LA, 3, 10.5, -200, -30, 1000, -50, 900, 1, LA
end
"""


class ShortHazeTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)

        self.game = Path(folder.name)
        self.result = self.game / "modloader" / FOLDER

        (self.game / GAME).write_bytes(exe_with(VERSION_1_0_US))
        (self.game / "modloader").mkdir()
        (self.game / "data").mkdir()
        self.write_zones(ZONES)

    def write_zones(self, zones: str) -> None:
        (self.game / "data" / "info.zon").write_text(zones)

    def test_the_view_in_los_santos_ends_at_450_metres(self) -> None:
        add_short_haze(self.game)

        section, zone, end = (
            (self.result / MAP_FILE).read_text().split("\n")[:3]
        )
        values = [float(value) for value in zone.split(",")]

        self.assertEqual((section, end), ("tcyc", "end"))
        self.assertEqual(values[:5], [10.5, -200, -30, 1000, -50])
        self.assertEqual(values[6:], [450, 0, 0, 300, 1])

    def test_the_view_is_clear_when_the_player_flies_high(self) -> None:
        add_short_haze(self.game)

        zone = (self.result / MAP_FILE).read_text().split("\n")[1]
        self.assertEqual(float(zone.split(",")[5]), 150)

    def test_mod_loader_finds_the_new_map_file(self) -> None:
        add_short_haze(self.game)

        line = (self.result / LOADER_FILE).read_text().strip()
        self.assertEqual(line.split("\\")[-1].lower(), MAP_FILE)
        self.assertTrue(line.startswith("IPL DATA\\MAPS\\"))

    def test_a_second_run_changes_nothing(self) -> None:
        add_short_haze(self.game)
        self.assertEqual(add_short_haze(self.game), "Nothing to change.")

    def test_a_missing_or_damaged_zone_stops_the_tool(self) -> None:
        for zones in ("", "LA, 3, 1, 2\n", "LA, 3, 1, 2, x, 4, 5, 6, 1, LA\n"):
            with self.subTest(zones=zones):
                self.write_zones(zones)

                with self.assertRaises(RefusedError):
                    add_short_haze(self.game)

                self.assertFalse(self.result.exists())

    def test_a_missing_zone_file_gives_a_clear_message(self) -> None:
        (self.game / "data" / "info.zon").unlink()

        with self.assertRaisesRegex(RefusedError, "info.zon is missing"):
            add_short_haze(self.game)

    def test_another_game_version_stays_unchanged(self) -> None:
        (self.game / GAME).write_bytes(exe_with(VERSION_1_0_US + 1))

        with self.assertRaises(RefusedError):
            add_short_haze(self.game)

        self.assertFalse(self.result.exists())


if __name__ == "__main__":
    unittest.main()
