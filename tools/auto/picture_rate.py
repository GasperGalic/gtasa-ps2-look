import argparse
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

WANTED_RATE, WANTED_STEPS = 120, 30
RATE_TOLERANCE, STEP_TOLERANCE = 1.0, 0.5
STEPS = re.compile(r"T,([\d.]+),ticks=(\d+),")


class Second(NamedTuple):
    time: float
    pictures: float
    longest_ms: float
    steps: int


def read_seconds(lines: list[str]) -> Iterator[Second]:
    pictures: list[str] = []

    for line in lines:
        if line.startswith("S,"):
            pictures = line.split(",")
        elif pictures and (found := STEPS.match(line)):
            rate, longest = float(pictures[3]), float(pictures[5])
            yield Second(float(found[1]), rate, longest, int(found[2]))
            pictures = []


def is_wanted_rate(slowest: float, fastest: float) -> bool:
    lowest, highest = WANTED_RATE - RATE_TOLERANCE, WANTED_RATE + RATE_TOLERANCE
    return lowest <= slowest and fastest <= highest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("telemetry", type=Path)
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--end", type=float, default=float("inf"))
    arguments = parser.parse_args()

    lines = arguments.telemetry.read_text().splitlines()
    seconds = [
        second
        for second in read_seconds(lines)
        if arguments.start <= second.time <= arguments.end
    ]
    if len(seconds) < 2:
        sys.exit("The file has no measurements for this time.")

    duration = seconds[-1].time - seconds[0].time
    rate = sum(second.pictures for second in seconds) / len(seconds)
    steps = sum(second.steps for second in seconds[1:]) / duration
    slowest = min(second.pictures for second in seconds)
    fastest = max(second.pictures for second in seconds)
    longest = max(second.longest_ms for second in seconds)

    print(f"{len(seconds)} seconds, {rate:.1f} pictures per second")
    print(f"slowest second {slowest:.1f}, fastest second {fastest:.1f}")
    print(f"longest pause {longest:.0f} ms")
    print(f"{steps:.2f} physics steps per second")

    has_steps = abs(steps - WANTED_STEPS) <= STEP_TOLERANCE
    return 0 if is_wanted_rate(slowest, fastest) and has_steps else 1


if __name__ == "__main__":
    sys.exit(main())
