import json
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

from game_tests import LISTS, Areas, removed_parts

LEVELS = ("low", "medium", "high")
LABEL_PREFIX = "risk: "
MEDIUM_RISK_PATHS = ("plugin-launcher/", "plugin-1.0/")
STATUS_NAME = "Review and risk"
THREADS_QUERY = """
query($owner: String!, $name: String!, $number: Int!, $endCursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      reviewThreads(first: 100, after: $endCursor) {
        nodes { isResolved }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}
"""


class Status(NamedTuple):
    state: str
    text: str


def lowest_allowed_level(files: Sequence[str]) -> str:
    changes_game = any(name.startswith(MEDIUM_RISK_PATHS) for name in files)
    return "medium" if changes_game else "low"


def merge_status(
    labels: Sequence[str],
    files: Sequence[str],
    open_threads: int,
    removed_tests: Sequence[str],
) -> Status:
    levels = [
        label.removeprefix(LABEL_PREFIX)
        for label in labels
        if label.startswith(LABEL_PREFIX)
    ]

    if len(levels) > 1 or any(level not in LEVELS for level in levels):
        return Status("failure", "Use one label: risk: low, medium or high.")

    if open_threads:
        return Status("pending", f"Open review comments: {open_threads}")

    if not levels:
        return Status("pending", "Waiting for the review and the risk label.")

    if removed_tests and levels[0] == "low":
        return Status(
            "failure", "Removed parts of game tests need risk: medium."
        )

    lowest = lowest_allowed_level(files)
    if LEVELS.index(levels[0]) < LEVELS.index(lowest):
        return Status("failure", f"Game files need risk: {lowest} or higher.")

    if levels[0] != "low":
        return Status("success", "The owner must approve this PR.")
    return Status("success", "Ready to merge.")


def github(*arguments: str) -> str:
    command = ["gh", "api", *arguments]
    return subprocess.check_output(command, text=True, encoding="utf-8")


def git(*arguments: str) -> str:
    command = ["git", *arguments]
    return subprocess.check_output(command, text=True, encoding="utf-8")


def count_open_threads(owner: str, name: str, number: str) -> int:
    fields = (f"query={THREADS_QUERY}", f"owner={owner}", f"name={name}")
    arguments = [part for field in fields for part in ("-f", field)]

    pages = json.loads(
        github(
            "graphql",
            "--paginate",
            "--slurp",
            *arguments,
            "-F",
            f"number={number}",
        )
    )

    requests = [page["data"]["repository"]["pullRequest"] for page in pages]
    return sum(
        not thread["isResolved"]
        for request in requests
        for thread in request["reviewThreads"]["nodes"]
    )


def game_test_lists(commit: str) -> Areas:
    names = git("ls-tree", "--name-only", commit, f"{LISTS}/").splitlines()
    return {
        Path(name).stem: json.loads(git("show", f"{commit}:{name}"))
        for name in names
    }


def main() -> int:
    repository = os.environ["GITHUB_REPOSITORY"]
    number = os.environ["PR_NUMBER"]
    owner, name = repository.split("/")

    pull = f"repos/{repository}/pulls/{number}"
    issue = f"repos/{repository}/issues/{number}"

    labels = github(f"{issue}/labels", "--paginate", "--jq", ".[].name")
    changed = ".[] | .filename, (.previous_filename // empty)"
    files = github(f"{pull}/files", "--paginate", "--jq", changed)
    open_threads = count_open_threads(owner, name, number)

    base, merged = game_test_lists("HEAD^1"), game_test_lists("HEAD")
    removed = list(removed_parts(base, merged))

    status = merge_status(
        labels.splitlines(), files.splitlines(), open_threads, removed
    )

    github(
        f"repos/{repository}/statuses/{os.environ['HEAD_COMMIT']}",
        "-f",
        f"state={status.state}",
        "-f",
        f"context={STATUS_NAME}",
        "-f",
        f"description={status.text}",
    )

    print(f"{status.state}: {status.text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
