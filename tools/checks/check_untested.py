import json
import os
import re
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path

from check_merge_readiness import github
from game_tests import Situation, current_situations

LABEL = "not tested"
UNTESTED = re.compile(r"\bnot tested\b|\buntested\b", re.IGNORECASE)
ISSUE = re.compile(r"#(\d+)\b")
CLOSED_ISSUE = re.compile(
    r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?):?\s+#(\d+)\b", re.IGNORECASE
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


def description_problems(
    body: str, situations: Iterable[Situation], open_issues: set[int]
) -> Iterator[str]:
    for line in body.splitlines():
        if not UNTESTED.search(line):
            continue

        issues = {int(number) for number in ISSUE.findall(line)}
        if not issues & open_issues:
            yield f'Add an open issue with the label "{LABEL}": {line.strip()}'

    needed = {s.issue for s in situations}
    for number in CLOSED_ISSUE.findall(body):
        if int(number) in needed:
            yield f"Do not close #{number}. Its game tests are not complete."


def main() -> int:
    event = Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8")
    body = json.loads(event)["pull_request"]["body"] or ""
    situations = current_situations()
    open_issues = open_untested_issues(os.environ["GITHUB_REPOSITORY"])

    found = [
        *list_issue_problems(situations, open_issues),
        *description_problems(body, situations, open_issues),
    ]

    for problem in found:
        print(f"::error::{problem}")
    print(f"Untested parts without an open issue: {len(found)}")

    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
