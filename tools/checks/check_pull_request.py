import itertools
import json
import os
import re
import subprocess
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

TYPES = "feat|fix|docs|refactor|test|chore"
DOMAINS = "save|memory|graphics|tools|docs|repo"
TITLE = re.compile(rf"({TYPES})\(({DOMAINS})\): \S.*[^.\s]")
RELEASE_TITLE = re.compile(
    r"chore\(repo\): release version \d+\.\d+(\.\d+)?( (alpha|beta|rc) \d+)?"
)
BRANCH = re.compile(rf"({TYPES})/({DOMAINS})/[a-z0-9]+(-[a-z0-9]+)*")
MAXIMUM_TITLE = 72
DEVELOPMENT_BRANCH = "development"
RELEASE_BRANCH = "master"
PERSON_LINE = re.compile(r"^[\w -]+-by:.*", re.MULTILINE | re.IGNORECASE)
EMAIL = re.compile(r"[^\s<>,;:]+@[^\s<>,;:]+")
IDENTITY_EMAIL = re.compile(r"<([^<>]*)>")
PUBLIC_EMAIL = re.compile(
    r".+@users\.noreply\.github\.com|noreply@github\.com", re.IGNORECASE
)
SECTIONS = ("## What", "## Why", "## Test")
PICTURE_SECTION = "## Before and after"
VISIBLE_FILE = re.compile(
    r"plugin-(?:1\.0|launcher)/.+\.(?:asi|ini)"
    r"|tools/sharp-hud/(?:(?!test_).+\.py|requirements\.txt)"
    r"|tools/install/(?:parked_cars|car_decals|short_haze)\.py"
)
PICTURE = re.compile(
    r"!\[[^\]]+\]\(https://\S+\)|<img\s[^>]*src=\"https://[^\"]+\""
)
NO_VISIBLE_CHANGE = re.compile(r"- No visible change: \S.*")
ATTRIBUTION = re.compile(
    r"co-authored-by:.*claude|claude-session:|generated with \[?claude"
    r"|claude\.ai/code/session",
    re.IGNORECASE,
)


def length_problems(title: str) -> Iterator[str]:
    if len(title) > MAXIMUM_TITLE:
        yield f"The title is longer than {MAXIMUM_TITLE} characters."


def title_problems(title: str, branch: str) -> Iterator[str]:
    title_match = TITLE.fullmatch(title)
    branch_match = BRANCH.fullmatch(branch)

    if not title_match:
        yield "The title must be: type(domain): result"
    yield from length_problems(title)

    if not branch_match:
        yield "The branch name must be: type/domain/short-name"

    if (
        title_match
        and branch_match
        and title_match.groups() != branch_match.groups()[:2]
    ):
        yield "The title and the branch must have the same type and domain."


def release_problems(title: str, branch: str) -> Iterator[str]:
    if branch != DEVELOPMENT_BRANCH:
        yield (
            f"Change the base of this PR to {DEVELOPMENT_BRANCH}. "
            f"Only {DEVELOPMENT_BRANCH} goes into {RELEASE_BRANCH}."
        )

    if not RELEASE_TITLE.fullmatch(title):
        yield "The title must be: chore(repo): release version 1.1"


def body_problems(body: str) -> Iterator[str]:
    headings = {line.strip() for line in body.splitlines()}
    for section in SECTIONS:
        if section not in headings:
            yield f"The description needs the section: {section}"


def section_lines(body: str, heading: str) -> list[str]:
    lines = [line.strip() for line in body.splitlines()]
    if heading not in lines:
        return []

    after = lines[lines.index(heading) + 1 :]
    return list(itertools.takewhile(lambda x: not x.startswith("## "), after))


def picture_problems(body: str, files: Iterable[str]) -> Iterator[str]:
    if not any(map(VISIBLE_FILE.fullmatch, files)):
        return

    lines = section_lines(body, PICTURE_SECTION)
    if any(
        PICTURE.search(line) or NO_VISIBLE_CHANGE.fullmatch(line)
        for line in lines
    ):
        return

    yield (
        f'Add pictures to the section "{PICTURE_SECTION}", '
        'or the line "- No visible change: the reason."'
    )


def attribution_problems(texts: Iterable[str]) -> Iterator[str]:
    if any(ATTRIBUTION.search(text) for text in texts):
        yield "Remove the Claude attribution from the commits and the PR."


def emails_in(text: str) -> list[str]:
    return EMAIL.findall("\n".join(PERSON_LINE.findall(text)))


def email_problems(emails: Iterable[str]) -> Iterator[str]:
    if any(not PUBLIC_EMAIL.fullmatch(email) for email in emails):
        yield "A commit shows a private email. Use your GitHub noreply address."


def local_emails() -> list[str]:
    identities = [
        subprocess.check_output(
            ["git", "var", name], text=True, encoding="utf-8"
        )
        for name in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT")
    ]
    return IDENTITY_EMAIL.findall("".join(identities))


def commit_details(base: str, head: str, layout: str) -> str:
    command = ["git", "log", f"--format={layout}", f"{base}..{head}"]
    return subprocess.check_output(command, text=True, encoding="utf-8")


def changed_files(base: str, head: str) -> list[str]:
    command = ["git", "diff", "--name-only", f"{base}...{head}"]
    return subprocess.check_output(
        command, text=True, encoding="utf-8"
    ).splitlines()


def report(found: list[str]) -> int:
    for problem in found:
        print(f"::error::{problem}")
    print(f"PR problems found: {len(found)}")
    return 1 if found else 0


def check_commit_message(path: str) -> int:
    message = Path(path).read_text(encoding="utf-8")
    title = message.partition("\n")[0]

    found = [
        *length_problems(title),
        *attribution_problems([message]),
        *email_problems(emails_in(message)),
    ]

    return report(found)


def change_problems(
    title: str, branch: str, body: str, base: str, head: str
) -> Iterator[str]:
    messages = commit_details(base, head, "%B")
    emails = commit_details(base, head, "%ae%n%ce").splitlines()

    yield from title_problems(title, branch)
    yield from picture_problems(body, changed_files(base, head))
    yield from attribution_problems([messages])
    yield from email_problems([*emails, *emails_in(messages)])


def request_problems(request: dict[str, Any]) -> Iterator[str]:
    title, body = request["title"], request["body"] or ""
    base, head = request["base"], request["head"]

    if base["ref"] == RELEASE_BRANCH:
        yield from release_problems(title, head["ref"])
    else:
        yield from change_problems(
            title, head["ref"], body, base["sha"], head["sha"]
        )

    yield from body_problems(body)
    yield from attribution_problems([title, body])


def main() -> int:
    if sys.argv[1:2] == ["--commit-message"]:
        return check_commit_message(sys.argv[2]) or report(
            list(email_problems(local_emails()))
        )

    event = Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8")
    request = json.loads(event)["pull_request"]

    return report(list(request_problems(request)))


if __name__ == "__main__":
    sys.exit(main())
