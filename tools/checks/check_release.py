import os
import sys
from collections.abc import Iterable, Iterator

from check_merge_readiness import Status, github
from check_untested import open_untested_issues
from game_tests import Situation, current_situations, release_problems

STATUS_NAME = "Ready for release"


def problems(
    situations: Iterable[Situation], open_issues: set[int]
) -> Iterator[str]:
    yield from release_problems(situations)
    for issue in sorted(open_issues):
        yield f"Issue #{issue} has a part that is not tested."


def release_status(found: list[str]) -> Status:
    if found:
        return Status("pending", f"Not tested or not complete: {len(found)}")
    return Status("success", "Each part is tested.")


def report(repository: str, commit: str, status: Status) -> None:
    github(
        f"repos/{repository}/statuses/{commit}",
        "-f",
        f"state={status.state}",
        "-f",
        f"context={STATUS_NAME}",
        "-f",
        f"description={status.text}",
    )


def main() -> int:
    repository = os.environ["GITHUB_REPOSITORY"]
    open_issues = open_untested_issues(repository)
    found = list(problems(current_situations(), open_issues))

    for problem in found:
        print(problem)
    print(f"Parts that block a release: {len(found)}")

    if "--report" in sys.argv[1:]:
        commit = os.environ["GITHUB_SHA"]
        report(repository, commit, release_status(found))
        return 0

    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
