import json
import os
import sys
from collections.abc import Iterable, Iterator, Mapping

from check_merge_readiness import Status, github
from check_untested import open_untested_issues
from game_tests import Situation, current_situations, release_problems

STATUS_NAME = "Ready for release"
REQUIRED_CHECKS = (
    "Verify (ubuntu-latest)",
    "Verify (windows-latest)",
    "Memory faults in the plugin logic",
    "Build the plugins",
)


def problems(
    situations: Iterable[Situation], open_issues: set[int]
) -> Iterator[str]:
    yield from release_problems(situations)
    for issue in sorted(open_issues):
        yield f"Issue #{issue} has a part that is not tested."


def check_problems(results: Mapping[str, str | None]) -> Iterator[str]:
    for name in REQUIRED_CHECKS:
        if results.get(name) != "success":
            yield f'The check "{name}" did not pass on this commit.'


def check_results(repository: str, commit: str) -> dict[str, str | None]:
    address = f"repos/{repository}/commits/{commit}/check-runs?per_page=100"
    runs = json.loads(github(address))["check_runs"]
    return {run["name"]: run["conclusion"] for run in runs}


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

    commit = os.environ["GITHUB_SHA"]
    only_report = "--report" in sys.argv[1:]
    if not only_report:
        found += check_problems(check_results(repository, commit))

    for problem in found:
        print(problem)
    print(f"Parts that block a release: {len(found)}")

    if only_report:
        report(repository, commit, release_status(found))
        return 0

    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
