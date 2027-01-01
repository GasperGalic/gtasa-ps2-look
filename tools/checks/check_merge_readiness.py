import json
import os
import re
import subprocess
import sys
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import NamedTuple, TypedDict

from game_tests import LISTS, Areas, removed_parts

LEVELS = ("low", "medium", "high")
LABEL_PREFIX = "risk: "
MEDIUM_RISK_PATHS = ("plugin-launcher/", "plugin-1.0/")
REVIEW_RESULT = re.compile(r"Code review \(\w+\): (\d+) important problems?\.")
QA_RESULT = re.compile(r"QA: (\d+) problems?\.")
QA_FILE = re.compile(
    r"README\.md"
    r"|plugin-(?:1\.0|launcher)/[^/]+\.(?:asi|ini)"
    r"|tools/(?:install|sharp-hud)/(?!test_).+\.(?:py|txt)"
)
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


class Review(TypedDict):
    commit_id: str | None
    author_association: str
    body: str


def results_of(
    reviews: Iterable[Review], form: re.Pattern[str]
) -> list[tuple[str | None, int]]:
    return [
        (review["commit_id"], int(result[1]))
        for review in reviews
        if review["author_association"] == "OWNER"
        and (result := form.match(review["body"]))
    ]


def problems_in_last_review(
    reviews: Iterable[Review], commit: str
) -> int | None:
    results = [
        problems
        for reviewed, problems in results_of(reviews, REVIEW_RESULT)
        if reviewed == commit
    ]

    return results[-1] if results else None


def files_for_qa(files: Iterable[str]) -> list[str]:
    return [name for name in files if QA_FILE.fullmatch(name)]


def problems_in_last_qa(
    reviews: Iterable[Review],
    files_changed_since: Callable[[str], list[str] | None],
) -> int | None:
    results = results_of(reviews, QA_RESULT)
    if not results:
        return None

    commit, problems = results[-1]
    changed = files_changed_since(commit) if commit else None
    if changed is None or files_for_qa(changed):
        return None

    return problems


def lowest_allowed_level(files: Sequence[str]) -> str:
    changes_game = any(name.startswith(MEDIUM_RISK_PATHS) for name in files)
    return "medium" if changes_game else "low"


def merge_status(
    labels: Sequence[str],
    files: Sequence[str],
    open_threads: int,
    removed_tests: Sequence[str],
    review_problems: int | None,
    qa_problems: int | None,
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

    if review_problems is None:
        return Status("pending", "The last commit needs a code review.")

    if review_problems:
        return Status("pending", f"Problems in the review: {review_problems}")

    if files_for_qa(files) and qa_problems is None:
        return Status("pending", "The last version needs a QA run.")

    if qa_problems:
        return Status("pending", f"Problems in the QA run: {qa_problems}")

    if not levels:
        return Status("pending", "Waiting for the risk label.")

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


def files_changed_between(old: str, new: str) -> list[str] | None:
    try:
        names = git("diff", "--name-only", "--no-renames", old, new)
    except subprocess.CalledProcessError:
        return None

    return names.splitlines()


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


def read_reviews(pull: str) -> list[Review]:
    pages = json.loads(github(f"{pull}/reviews", "--paginate", "--slurp"))
    return [review for page in pages for review in page]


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

    commit = os.environ["HEAD_COMMIT"]
    reviews = read_reviews(pull)
    review_problems = problems_in_last_review(reviews, commit)
    qa_problems = problems_in_last_qa(
        reviews, lambda tested: files_changed_between(tested, commit)
    )

    base, merged = game_test_lists("HEAD^1"), game_test_lists("HEAD")
    removed = list(removed_parts(base, merged))

    status = merge_status(
        labels.splitlines(),
        files.splitlines(),
        open_threads,
        removed,
        review_problems,
        qa_problems,
    )

    github(
        f"repos/{repository}/statuses/{commit}",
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
