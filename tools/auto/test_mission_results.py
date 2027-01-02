import tempfile
import unittest
from pathlib import Path

from tools.auto.mission_results import (
    PASSED,
    Result,
    Start,
    add_result,
    compare_starts,
    missions_to_test,
    read_results,
    summary,
)

FIRST_START = Start(("hoods5",), (100.0, 200.0, 13.0), has_control=True)


class CompareStartsTest(unittest.TestCase):
    def test_accepts_the_same_mission_near_the_same_place(self) -> None:
        second = FIRST_START._replace(place=(110.0, 200.0, 13.0))
        self.assertEqual(compare_starts(FIRST_START, second), "")

    def test_finds_two_copies_of_a_mission(self) -> None:
        second = FIRST_START._replace(scripts=("hoods5", "hoods5"))
        self.assertIn("2 mission scripts", compare_starts(FIRST_START, second))

    def test_finds_a_different_mission(self) -> None:
        second = FIRST_START._replace(scripts=("casino1",))
        self.assertIn("casino1", compare_starts(FIRST_START, second))

    def test_finds_a_lost_control(self) -> None:
        second = FIRST_START._replace(has_control=False)
        self.assertIn("no control", compare_starts(FIRST_START, second))

    def test_accepts_no_control_if_the_first_start_had_none(self) -> None:
        first = FIRST_START._replace(has_control=False)
        self.assertEqual(compare_starts(first, first), "")

    def test_finds_a_different_place(self) -> None:
        second = FIRST_START._replace(place=(150.0, 200.0, 13.0))
        self.assertIn("50 m", compare_starts(FIRST_START, second))


class ResultsTest(unittest.TestCase):
    def test_keeps_results_and_continues_after_them(self) -> None:
        results = [Result(11, "intro1", PASSED), Result(13, "", "no start")]

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "results.jsonl"
            self.assertEqual(read_results(path), [])

            for result in results:
                add_result(path, result)

            self.assertEqual(read_results(path), results)

        self.assertEqual(missions_to_test(range(11, 15), results), [12, 14])

    def test_counts_the_missions_of_each_outcome(self) -> None:
        results = [Result(11, "a", PASSED), Result(12, "b", PASSED)]
        self.assertEqual(summary(results), "passed: 2 (11, 12)")


if __name__ == "__main__":
    unittest.main()
