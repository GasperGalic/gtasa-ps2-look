import json
from collections.abc import Iterable
from pathlib import Path
from typing import NamedTuple

FIRST_MISSION, LAST_MISSION = 11, 112
MAXIMUM_DISTANCE = 30.0
PASSED = "passed"


class Result(NamedTuple):
    mission: int
    script: str
    outcome: str
    detail: str = ""


class Start(NamedTuple):
    scripts: tuple[str, ...]
    place: tuple[float, ...]
    has_control: bool


def horizontal_distance(first: Start, second: Start) -> float:
    (x, y), (other_x, other_y) = first.place[:2], second.place[:2]
    return float(((x - other_x) ** 2 + (y - other_y) ** 2) ** 0.5)


def compare_starts(first: Start, second: Start) -> str:
    if len(second.scripts) > len(first.scripts):
        return f"{len(second.scripts)} mission scripts run at the same time"
    if second.scripts != first.scripts:
        return f"a different mission started: {' '.join(second.scripts)}"
    if first.has_control and not second.has_control:
        return "CJ has no control or the screen stays dark"

    distance = horizontal_distance(first, second)
    if distance > MAXIMUM_DISTANCE:
        return f"CJ is {distance:.0f} m from the place of the first start"

    return ""


def read_results(path: Path) -> list[Result]:
    if not path.exists():
        return []

    lines = path.read_text(encoding="utf-8").splitlines()
    return [Result(**json.loads(line)) for line in lines]


def add_result(path: Path, result: Result) -> None:
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(result._asdict()) + "\n")


def missions_to_test(
    wanted: Iterable[int], results: Iterable[Result]
) -> list[int]:
    tested = {result.mission for result in results}
    return [mission for mission in wanted if mission not in tested]


def summary(results: Iterable[Result]) -> str:
    groups: dict[str, list[int]] = {}
    for result in results:
        groups.setdefault(result.outcome, []).append(result.mission)

    return "\n".join(
        f"{outcome}: {len(missions)} ({', '.join(map(str, missions))})"
        for outcome, missions in groups.items()
    )
