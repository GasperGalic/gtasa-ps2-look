import json
import os
import re
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path

from check_merge_readiness import github
from check_pull_request import commit_details
from game_tests import Situation, current_situations

LABEL = "not tested"
TEST_SECTION = "## Test"
NOT_TESTED = re.compile(r"\W*not tested\W+(.*)", re.IGNORECASE)
NOTHING = re.compile(r"(?:nothing|none)\W*", re.IGNORECASE)
ISSUE = re.compile(r"#(\d+)\b")
CLOSED_ISSUE = re.compile(
    r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?):?\s+"
    r"(?:[\w./-]*#|GH-|https://github\.com/[\w./-]+/issues/)(\d+)\b",
    re.IGNORECASE,
)


def open_untested_issues(repository: str) -> set[int]:
    numbers = github(
        f"repos/{repository}/issues",
        "--method",
        "GET",
        "--paginate",
        "-f",
        f"labels={LABEL}",
        "-f",
        "state=open",
        "--jq",
        ".[] | select(.pull_request | not) | .number",
    )
    return {int(number) for number in numbers.split()}


def list_issue_problems(
    situations: Iterable[Situation], open_issues: set[int]
) -> Iterator[str]:
    issues = {s.issue for s in situations if s.issue is not None}
    for issue in sorted(issues - open_issues):
        yield (
            f"A game test needs issue #{issue}. "
            f'Open the issue and add the label "{LABEL}".'
        )


def test_lines(body: str) -> list[str]:
    lines = [line.strip() for line in body.splitlines()]
    if TEST_SECTION not in lines:
        return []
    return lines[lines.index(TEST_SECTION) + 1 :]


def not_tested_items(body: str) -> list[str]:
    found = map(NOT_TESTED.fullmatch, test_lines(body))
    return [item[1] for item in found if item]


def issues_in(text: str) -> set[int]:
    return {int(number) for number in ISSUE.findall(text)}


def description_problems(body: str, open_issues: set[int]) -> Iterator[str]:
    items = not_tested_items(body)
    if not items:
        yield (
            f'Add one line to "{TEST_SECTION}": "- Not tested: nothing." '
            'or "- Not tested: the part (#issue)."'
        )

    for item in items:
        if NOTHING.fullmatch(item):
            continue

        issues = issues_in(item)
        if not issues or issues - open_issues:
            yield f'Use only open issues with the label "{LABEL}": {item}'


def closing_problems(text: str, needed: set[int]) -> Iterator[str]:
    for number in CLOSED_ISSUE.findall(text):
        if int(number) in needed:
            yield f"Do not close #{number}. It has a part that is not tested."


def main() -> int:
    event = Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8")
    request = json.loads(event)["pull_request"]
    title, body = request["title"], request["body"] or ""
    commits = request["base"]["sha"], request["head"]["sha"]
    messages = commit_details(*commits, "%B")

    situations = current_situations()
    needed = {s.issue for s in situations if s.issue is not None}
    open_issues = open_untested_issues(os.environ["GITHUB_REPOSITORY"])
    needed |= issues_in("\n".join(not_tested_items(body))) & open_issues

    found = [
        *list_issue_problems(situations, open_issues),
        *description_problems(body, open_issues),
        *closing_problems("\n".join((title, body, messages)), needed),
    ]

    for problem in found:
        print(f"::error::{problem}")
    print(f"Untested parts without an open issue: {len(found)}")

    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
