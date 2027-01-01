import os
import re
import sys
from collections.abc import Iterable
from enum import IntEnum
from pathlib import Path
from typing import NamedTuple

from check_merge_readiness import github

NUMBERS = re.compile(r"(\d+)\.(\d+)(?:\.(\d+))?")
TAG = re.compile(r"v(\d+\.\d+(?:\.\d+)?)(?:-(alpha|beta|rc)\.(\d+))?")
TEST_NOTES = (
    "This version is for tests. Make a copy of your saves before you use it."
)


class Stage(IntEnum):
    ALPHA = 1
    BETA = 2
    RC = 3
    STABLE = 4


STAGE_TITLES = {
    Stage.ALPHA: "alpha",
    Stage.BETA: "beta",
    Stage.RC: "release candidate",
}


class Version(NamedTuple):
    numbers: tuple[int, int, int]
    stage: Stage
    attempt: int
    text: str

    @property
    def tag(self) -> str:
        if self.stage is Stage.STABLE:
            return f"v{self.text}"
        return f"v{self.text}-{self.stage.name.lower()}.{self.attempt}"

    @property
    def title(self) -> str:
        if self.stage is Stage.STABLE:
            return f"Version {self.text}"
        return f"Version {self.text} {STAGE_TITLES[self.stage]} {self.attempt}"


def numbers_in(text: str) -> tuple[int, int, int]:
    found = NUMBERS.fullmatch(text)
    if not found:
        raise ValueError("Use a version number such as 1.1 or 1.0.1.")

    major, minor, correction = found.groups(default="0")
    return int(major), int(minor), int(correction)


def version_from(tag: str) -> Version | None:
    found = TAG.fullmatch(tag)
    if not found:
        return None

    text, stage, attempt = found.groups()
    return Version(
        numbers_in(text),
        Stage[stage.upper()] if stage else Stage.STABLE,
        int(attempt or 0),
        text,
    )


def next_version(
    text: str, stage: Stage, existing: Iterable[Version]
) -> Version:
    numbers = numbers_in(text)
    same = [version for version in existing if version.numbers == numbers]

    newest = max(same, default=None)
    if newest and (newest.stage > stage or newest.stage is Stage.STABLE):
        raise ValueError(f"{newest.tag} exists. Use a later stage or number.")

    if stage is Stage.STABLE:
        return Version(numbers, stage, 0, text)

    attempts = [version.attempt for version in same if version.stage is stage]
    return Version(numbers, stage, max(attempts, default=0) + 1, text)


def version_before(
    version: Version, existing: Iterable[Version]
) -> Version | None:
    earlier = [
        other
        for other in existing
        if other < version
        and (version.stage < Stage.STABLE or other.stage is Stage.STABLE)
    ]
    return max(earlier, default=None)


def release_options(version: Version, before: Version | None) -> dict[str, str]:
    is_test = version.stage is not Stage.STABLE
    return {
        "tag": version.tag,
        "title": version.title,
        "prerelease": str(is_test).lower(),
        "notes": TEST_NOTES if is_test else "",
        "changes_since": before.tag if before else "",
    }


def existing_versions(repository: str) -> list[Version]:
    names = github(
        f"repos/{repository}/git/matching-refs/tags/v",
        "--paginate",
        "--jq",
        ".[].ref",
    )
    tags = (name.removeprefix("refs/tags/") for name in names.split())
    return [version for tag in tags if (version := version_from(tag))]


def main() -> int:
    text = os.environ["VERSION"]
    stage = Stage[os.environ["STAGE"].upper()]
    existing = existing_versions(os.environ["GITHUB_REPOSITORY"])

    try:
        version = next_version(text, stage, existing)
    except ValueError as problem:
        print(f"::error::{problem}")
        return 1

    options = release_options(version, version_before(version, existing))
    lines = "".join(f"{name}={value}\n" for name, value in options.items())
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as file:
        file.write(lines)
    print(lines)

    return 0


if __name__ == "__main__":
    sys.exit(main())
