import contextlib
import json
import os
import subprocess
import tempfile
import unittest
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest import mock

from check_files import (
    instruction_problems,
    is_forbidden,
    lint_exception_problems,
    personal_folder_problems,
    type_exception_problems,
)
from check_files import problems as file_problems
from check_merge_readiness import (
    Review,
    merge_status,
    problems_in_last_qa,
    problems_in_last_review,
)
from check_plugins import (
    Record,
    address_problems,
    build_list_problems,
    record_problems,
)
from check_pull_request import (
    attribution_problems,
    body_problems,
    check_commit_message,
    email_problems,
    emails_in,
    picture_problems,
    release_problems,
    request_problems,
    title_problems,
)
from check_release import REQUIRED_CHECKS, check_problems, release_status
from check_release import problems as release_blockers
from check_untested import (
    closing_problems,
    description_problems,
    list_issue_problems,
)
from check_versions import include_problems, shared_address_problems
from find_comments import comment_lines
from find_comments import main as find_comments_main
from game_tests import (
    WHOLE_GAME,
    Areas,
    Result,
    change_problems,
    contents_of,
    list_problems,
    removed_parts,
    section_of,
    situations_in,
    version_of,
)
from release_version import (
    Stage,
    Version,
    next_version,
    release_options,
    version_before,
    version_from,
)

ROOT = Path(__file__).resolve().parents[2]


@contextlib.contextmanager
def repository_with(name: str, text: str) -> Iterator[None]:
    outside_git = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("GIT_")
    }

    with (
        mock.patch.dict(os.environ, outside_git, clear=True),
        tempfile.TemporaryDirectory() as folder,
        contextlib.chdir(folder),
    ):
        Path(name).write_text(text, encoding="utf-8")
        subprocess.run(["git", "init", "--quiet"], check=True)
        subprocess.run(["git", "add", "."], check=True)
        yield


def places_in(node: dict[str, Any]) -> list[str]:
    places = list(node.get("where", []))

    for option in node.get("options", {}).values():
        places += places_in(option)

    return places


class FindCommentsTest(unittest.TestCase):
    def assert_lines(self, name: str, text: str, expected: list[int]) -> None:
        self.assertEqual(comment_lines(Path(name), text), expected)

    def test_python(self) -> None:
        self.assert_lines("a.py", "a = '#'\nb = 1  # note\n", [2])
        self.assert_lines("a.py", 'def f():\n    """Note."""\n', [2])
        self.assert_lines("a.py", "#!/usr/bin/env python\na = 1\n", [])

    def test_cpp(self) -> None:
        self.assert_lines("a.cpp", 'f("http://a");\nint b; // note\n', [2])
        self.assert_lines("a.h", "int a; /* note */\n", [1])
        self.assert_lines("a.cpp.txt", "int a; // note\n", [1])

    def test_web_address(self) -> None:
        address = "https://example.com/issues/1"
        self.assert_lines("a.cpp", f"// {address}\nint a;\n", [])
        self.assert_lines("a.cpp", f"// see {address}\nint a;\n", [1])

        self.assert_lines("a.py", f"a = 1  # {address}\n", [])
        self.assert_lines("a.py", "a = 1  # noqa\n", [1])

    def test_warning_switch(self) -> None:
        text = "int a;\n#pragma warning(disable : 4996)\n"
        self.assert_lines("a.cpp", text, [2])
        self.assert_lines("a.h", "#pragma once\n", [])

    def test_powershell(self) -> None:
        self.assert_lines("a.ps1", "$a='#32770'\n$b=1 # note\n", [2])
        self.assert_lines("a.ps1", "$a=@'\n # text\n'@\n<# note #>\n", [4])

    def test_shell_and_workflow(self) -> None:
        self.assert_lines(
            ".githooks/pre-commit", "#!/bin/sh\n# note\necho $#\n", [2]
        )
        self.assert_lines("a.yml", "a: 1 # note\nb: '# text'\n", [1])

    def test_batch_and_settings(self) -> None:
        self.assert_lines("a.bat", "@echo off\nrem note\n:: note\n", [2, 3])
        self.assert_lines("a.bat", "echo remove\ndel *.obj\n", [])
        self.assert_lines("a.ini", "[A]\n; note\nKey=1\n", [2])


class CheckFilesTest(unittest.TestCase):
    def test_instruction_limits(self) -> None:
        accepted, path = b"a\n" * 200, Path("CLAUDE.md")

        self.assertFalse(list(instruction_problems(path, accepted)))
        self.assertTrue(list(instruction_problems(path, b"a\n" * 201)))
        self.assertFalse(list(instruction_problems(path, b"a" * 10240)))
        self.assertTrue(list(instruction_problems(path, b"a" * 10241)))

    def test_exceptions(self) -> None:
        old = '[lint.per-file-ignores]\n"tools/launcher/*" = ["E"]\n'
        new = '[lint.per-file-ignores]\n"tools/auto/*" = ["E"]\n'

        self.assertFalse(list(lint_exception_problems(old)))
        self.assertTrue(list(lint_exception_problems(new)))
        self.assertTrue(list(lint_exception_problems('[lint]\nignore=["E"]')))

        self.assertFalse(list(type_exception_problems("[mypy]\n")))
        self.assertTrue(list(type_exception_problems("[mypy-a]\n")))

    def test_personal_folders(self) -> None:
        name, accented, public = "Someone", "\u017dan", "public"
        paths = (
            rf"C:\Users\{name}\Games",
            rf"c:\\Users\\{name}",
            f"C:/Users/{name}/Games",
            f"/Users/{name}/games",
            f"see /home/{name}/games",
            f"/c/Users/{name}",
            f"/mnt/c/Users/{name}",
            f"/cygdrive/c/Users/{name}",
            f"-I/home/{name}",
            f"-IC:/Users/{name}",
            f"C:/Users/{public}-{name}",
            f"C:/Users/{accented}",
        )
        for text in paths:
            for encoding in ("utf-8", "utf-16"):
                with self.subTest(text, encoding=encoding):
                    content = text.encode(encoding)
                    found = personal_folder_problems(Path("a"), content)
                    self.assertTrue(list(found))

        for text in (
            r"C:\Games\GTASA",
            "C:/Users/Public/a",
            "https://example.com/users/a",
            "/home",
        ):
            with self.subTest(text):
                found = personal_folder_problems(Path("a"), text.encode())
                self.assertFalse(list(found))

    def test_personal_folder_in_plugin(self) -> None:
        name = "Someone"
        wide_text = f"C:/Users/{name}".encode("utf-16-le")
        found = personal_folder_problems(Path("a.asi"), b"MZ\x01" + wide_text)
        self.assertTrue(list(found))

    def test_file_name_with_special_letters(self) -> None:
        name = "Someone"

        with repository_with("\u017diga.py", f"# C:/Users/{name}/a\n"):
            self.assertEqual(len(list(file_problems())), 1)
            self.assertEqual(find_comments_main(), 1)

    def test_forbidden_files(self) -> None:
        self.assertTrue(is_forbidden(Path("models/hud.txd")))
        self.assertFalse(is_forbidden(Path("plugin-1.0/QuickSave.asi")))


class CheckPluginsTest(unittest.TestCase):
    def test_game_addresses(self) -> None:
        plugin, header = "plugin-1.0/A.cpp", "plugin-1.0/game/State.h"
        address = "int a;\nint b = 0xB6F5F0;\n"

        self.assertEqual(len(list(address_problems(plugin, address))), 1)
        self.assertTrue(list(address_problems(plugin, "At<BYTE>(a);")))
        self.assertFalse(list(address_problems(plugin, "key & 0x8000")))
        self.assertFalse(list(address_problems(header, address)))

    def test_build_list(self) -> None:
        build = (
            "for %%t in (ATest) do cl tests\\%%t.cpp\n"
            "for %%f in (One Two) do cl %%f.cpp\n"
            "tests\\OtherGameTest.exe One trial\\Two || exit /b 1"
        )
        plugins, tests = {"One", "Two"}, {"ATest", "OtherGameTest"}

        self.assertFalse(list(build_list_problems(plugins, tests, build)))
        self.assertTrue(
            list(build_list_problems(plugins, {*tests, "BTest"}, build))
        )

        only_built = build.replace("One trial\\Two", "One")
        self.assertTrue(list(build_list_problems(plugins, tests, only_built)))

    def test_build_record(self) -> None:
        built: Record = {"sources": "a", "plugins": {"A.asi": "b"}}
        changed: Record = {"sources": "c", "plugins": {"A.asi": "b"}}
        self.assertFalse(list(record_problems(built, built)))
        self.assertTrue(list(record_problems(built, changed)))


class CheckVersionsTest(unittest.TestCase):
    def test_shared_addresses(self) -> None:
        old, new = ["a = 0xB6F5F0"], ["b = 0xb6f5f0"]

        self.assertTrue(list(shared_address_problems(old, new)))
        self.assertFalse(list(shared_address_problems(old, ["0xC0F0D0"])))
        self.assertFalse(
            list(shared_address_problems(["0x400000"], ["0x400000"]))
        )

    def test_includes(self) -> None:
        other = '#include "../plugin-1.0/game/State.h"'
        self.assertTrue(list(include_problems("a.cpp", other)))
        self.assertFalse(list(include_problems("a.cpp", '#include "a.h"')))

        windows = "#include <windows.h>"
        self.assertTrue(list(include_problems("a.logic.h", windows)))
        self.assertFalse(list(include_problems("a.h", windows)))


class CheckPullRequestTest(unittest.TestCase):
    def test_title_and_branch(self) -> None:
        title = "feat(save): open the save menu with F5"

        self.assertFalse(list(title_problems(title, "feat/save/quick-save")))
        self.assertTrue(list(title_problems(title, "fix/save/quick-save")))
        self.assertTrue(list(title_problems("Add a menu", "feat/save/menu")))
        self.assertTrue(list(title_problems(title + ".", "feat/save/menu")))

    def test_only_development_goes_into_master(self) -> None:
        title = "chore(repo): release version 1.1"

        self.assertFalse(list(release_problems(title, "development")))
        self.assertFalse(
            list(release_problems(title + " beta 1", "development"))
        )
        self.assertTrue(list(release_problems(title, "chore/repo/release")))
        self.assertTrue(list(release_problems("Release 1.1", "development")))

    def test_an_old_commit_message_does_not_block_a_release(self) -> None:
        request = {
            "title": "chore(repo): release version 1.1",
            "body": "## What\nA\n## Why\nB\n## Test\n- C",
            "base": {"ref": "master", "sha": "1"},
            "head": {"ref": "development", "sha": "2"},
        }

        with mock.patch(
            "check_pull_request.commit_details",
            return_value="Co-Authored-By: Claude <private@example.com>",
        ):
            self.assertFalse(list(request_problems(request)))

    def test_body(self) -> None:
        body = "## What\r\nA\r\n## Why\r\nB\r\n## Test\r\n- C"
        self.assertFalse(list(body_problems(body)))
        self.assertTrue(list(body_problems("## What\nA")))

    def test_visible_change_shows_before_and_after(self) -> None:
        heading = "## Before and after\n"
        picture = "![A sign before and after](https://example.com/a.png)"
        dragged = '<img width="9" alt="A" src="https://example.com/a" />'
        reason = "- No visible change: it corrects a crash."

        for text in (picture, dragged, reason):
            body = heading + text
            self.assertFalse(list(picture_problems(body, ["plugin-1.0/A.asi"])))

        for body in (
            "",
            heading,
            f"{heading}## Test\n{picture}",
            heading + "- No visible change:",
        ):
            self.assertTrue(list(picture_problems(body, ["plugin-1.0/A.asi"])))

    def test_files_that_can_change_the_picture(self) -> None:
        for file in (
            "plugin-1.0/A.asi",
            "plugin-1.0/A.ini",
            "plugin-launcher/A.asi",
            "tools/sharp-hud/build.py",
            "tools/sharp-hud/requirements.txt",
            "tools/install/parked_cars.py",
            "tools/install/car_decals.py",
            "tools/install/short_haze.py",
        ):
            self.assertTrue(list(picture_problems("", ["NOTES.md", file])))

        others = [
            "NOTES.md",
            "tools/sharp-hud/test_picture_tools.py",
            "tools/install/plugins.py",
        ]
        self.assertFalse(list(picture_problems("", others)))

    def test_attribution(self) -> None:
        line = "Co-Authored-By: Claude <a@example.com>"
        self.assertTrue(list(attribution_problems([line])))
        self.assertFalse(list(attribution_problems(["Update CLAUDE.md"])))

    def test_private_emails(self) -> None:
        public = ["1+a@users.noreply.github.com", "noreply@github.com"]
        self.assertFalse(list(email_problems(public)))
        self.assertTrue(list(email_problems([*public, "a@example.com"])))

        message = "Title\n\nSigned-off-by: A <a@example.com>"
        self.assertEqual(emails_in(message), ["a@example.com"])
        self.assertFalse(emails_in("Write to <a@example.com>"))

        two = "Reported-by: a@example.com, B <b@example.com>"
        self.assertEqual(emails_in(two), ["a@example.com", "b@example.com"])

    def test_commit_message(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "message")
            path.write_text("fix(repo): correct a check", encoding="utf-8")
            self.assertEqual(check_commit_message(str(path)), 0)

            line = "Co-Authored-By: Claude <a@example.com>"
            path.write_text(line, encoding="utf-8")
            self.assertEqual(check_commit_message(str(path)), 1)

    def test_commit_title_length(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "message")
            path.write_text("a" * 72 + "\n\n" + "b" * 90, encoding="utf-8")
            self.assertEqual(check_commit_message(str(path)), 0)

            path.write_text("a" * 73, encoding="utf-8")
            self.assertEqual(check_commit_message(str(path)), 1)


def one_review(body: str, author: str = "OWNER") -> Review:
    return {"commit_id": "new", "author_association": author, "body": body}


class CheckMergeReadinessTest(unittest.TestCase):
    def assert_state(
        self, expected: str, labels: list[str], files: list[str], threads: int
    ) -> None:
        status = merge_status(labels, files, threads, [], 0, 0)
        self.assertEqual(status.state, expected)

    def test_risk(self) -> None:
        plugin, document = ["plugin-1.0/QuickSave.cpp"], ["README.md"]

        self.assert_state("success", ["risk: low"], document, 0)
        self.assert_state("success", ["risk: medium"], plugin, 0)
        self.assert_state("failure", ["risk: low"], plugin, 0)
        self.assert_state("failure", ["risk: low", "risk: high"], document, 0)

    def test_waiting(self) -> None:
        self.assert_state("pending", ["bug"], ["README.md"], 0)
        self.assert_state("pending", ["risk: low"], ["README.md"], 2)

    def test_merge_waits_for_a_clean_review(self) -> None:
        for problems, expected in (
            (None, "pending"),
            (2, "pending"),
            (0, "success"),
        ):
            with self.subTest(problems):
                status = merge_status(
                    ["risk: low"], ["README.md"], 0, [], problems, 0
                )
                self.assertEqual(status.state, expected)

    def test_each_commit_needs_its_own_review(self) -> None:
        clean = one_review("Code review (medium): 0 important problems.")

        self.assertEqual(problems_in_last_review([clean], "new"), 0)
        self.assertIsNone(problems_in_last_review([clean], "newer"))

    def test_last_review_of_a_commit_counts(self) -> None:
        found = one_review("Code review (medium): 1 important problem.\n\nText")
        clean = one_review("Code review (medium): 0 important problems.")

        self.assertEqual(problems_in_last_review([clean, found], "new"), 1)
        self.assertEqual(problems_in_last_review([found, clean], "new"), 0)

    def test_only_a_code_review_of_the_owner_counts(self) -> None:
        text = "Code review (medium): 0 important problems."
        stranger = one_review(text, "NONE")
        other_text = one_review("Looks good.")

        self.assertIsNone(
            problems_in_last_review([stranger, other_text], "new")
        )

    def test_owner_approves_a_removed_game_test(self) -> None:
        lists = ["game-tests/quick-save.json"]
        for risk, expected in (("low", "failure"), ("medium", "success")):
            status = merge_status(
                [f"risk: {risk}"], lists, 0, ["F5 on foot"], 0, None
            )
            self.assertEqual(status.state, expected)

    def test_parts_for_the_user_wait_for_a_clean_qa_run(self) -> None:
        for problems, expected in (
            (None, "pending"),
            (2, "pending"),
            (0, "success"),
        ):
            for file in (
                "README.md",
                "plugin-1.0/QuickSave.asi",
                "plugin-1.0/QuickSave.ini",
                "tools/install/plugins.py",
                "tools/sharp-hud/build.py",
            ):
                with self.subTest(problems=problems, file=file):
                    status = merge_status(
                        ["risk: medium"], [file], 0, [], 0, problems
                    )
                    self.assertEqual(status.state, expected)

    def test_other_parts_need_no_qa_run(self) -> None:
        files = ["NOTES.md", "tools/install/test_plugins.py"]
        status = merge_status(["risk: low"], files, 0, [], 0, None)
        self.assertEqual(status.state, "success")

    def test_qa_run_counts_until_a_part_for_the_user_changes(self) -> None:
        clean = one_review("QA: 0 problems.\n\nText")
        found = one_review("QA: 1 problem.\n\nText")

        for changed, expected in (
            ([], 0),
            (["NOTES.md"], 0),
            (["README.md"], None),
            (None, None),
        ):
            with self.subTest(changed):
                result = problems_in_last_qa(
                    [found, clean], mock.Mock(return_value=changed)
                )
                self.assertEqual(result, expected)

        self.assertEqual(problems_in_last_qa([clean, found], lambda _: []), 1)

    def test_only_a_qa_run_of_the_owner_counts(self) -> None:
        stranger = one_review("QA: 0 problems.", "NONE")
        review = one_review("Code review (medium): 0 important problems.")

        self.assertIsNone(problems_in_last_qa([stranger, review], lambda _: []))


PASSED: Result = {"passed_version": "new", "proof": 36}
UNTESTED_RESULT: Result = {"untested_issue": 60}


def one_area(result: Result, area: str = "quick-save") -> Areas:
    return {area: {"files": [], "situations": {"F5 on foot": result}}}


class GameTestsTest(unittest.TestCase):
    def change_is_blocked(self, areas: Areas, version: str = "new") -> bool:
        versions = dict.fromkeys(areas, version)
        return bool(list(change_problems(situations_in(areas, versions))))

    def release_is_blocked(
        self, areas: Areas, issues: set[int], version: str = "new"
    ) -> bool:
        versions = dict.fromkeys(areas, version)
        situations = situations_in(areas, versions)
        return bool(list(release_blockers(situations, issues)))

    def test_changed_part_needs_a_new_result(self) -> None:
        passed = one_area(PASSED)
        self.assertFalse(self.change_is_blocked(passed))
        self.assertTrue(self.change_is_blocked(passed, "newer"))

        self.assertFalse(self.change_is_blocked(one_area(UNTESTED_RESULT)))
        self.assertTrue(self.change_is_blocked(one_area({})))

    def test_result_without_proof_does_not_count(self) -> None:
        for result in (
            Result(passed_version="new"),
            Result(passed_version="new", proof=0),
            Result(passed_version="new", proof=36, untested_issue=60),
        ):
            with self.subTest(result):
                self.assertTrue(self.change_is_blocked(one_area(result)))

    def test_whole_game_tests_wait_for_the_release(self) -> None:
        areas = one_area(PASSED, WHOLE_GAME)
        self.assertFalse(self.change_is_blocked(areas, "newer"))
        self.assertTrue(self.release_is_blocked(areas, set(), "newer"))

    def test_untested_part_blocks_the_release(self) -> None:
        passed = one_area(PASSED)
        self.assertFalse(self.release_is_blocked(passed, set()))
        self.assertTrue(self.release_is_blocked(passed, {60}))
        self.assertTrue(self.release_is_blocked(passed, set(), "newer"))

        untested = one_area(UNTESTED_RESULT)
        self.assertTrue(self.release_is_blocked(untested, set()))

        self.assertEqual(release_status([]).state, "success")
        self.assertEqual(release_status(["F5 on foot"]).state, "pending")

    def test_released_file_needs_a_list(self) -> None:
        areas = one_area(PASSED) | one_area(PASSED, WHOLE_GAME)
        file = {"plugin-1.0/New.asi"}

        self.assertTrue(list(list_problems(areas, file, set())))
        self.assertFalse(list(list_problems(areas, file, file)))

    def test_removed_part_is_found(self) -> None:
        before = one_area(PASSED)
        self.assertFalse(list(removed_parts(before, before)))
        self.assertTrue(list(removed_parts(before, {})))

        with_file = one_area(PASSED)
        with_file["quick-save"]["files"] = ["README.md"]
        self.assertTrue(list(removed_parts(with_file, before)))

    def test_failed_check_blocks_the_release(self) -> None:
        passed: dict[str, str | None] = dict.fromkeys(
            REQUIRED_CHECKS, "success"
        )
        self.assertFalse(list(check_problems(passed)))

        for result in ("failure", None):
            changed = passed | {REQUIRED_CHECKS[0]: result}
            self.assertTrue(list(check_problems(changed)))
        self.assertTrue(list(check_problems({})))

    def test_shared_tool_changes_the_version(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "moon.py").write_text("import shared\n", encoding="utf-8")
            (root / "shared.py").write_text("import deep\n", encoding="utf-8")
            versions = set()

            for text in ("a = 1\n", "a = 2\n"):
                (root / "deep.py").write_text(text, encoding="utf-8")
                versions.add(version_of(contents_of(root, ["moon.py"])))

        self.assertEqual(len(versions), 2)

    def test_section_has_only_its_own_text(self) -> None:
        text = "# A\n## Mods\n- one\n\n## Tests\n- two\n"
        self.assertEqual(section_of(text, "Mods"), "## Mods\n- one")


class CheckUntestedTest(unittest.TestCase):
    situations = tuple(
        situations_in(one_area({"untested_issue": 60}), {"quick-save": "new"})
    )

    def test_list_needs_an_open_issue(self) -> None:
        self.assertFalse(list(list_issue_problems(self.situations, {60})))
        self.assertTrue(list(list_issue_problems(self.situations, {61})))

    def test_description_needs_an_open_issue(self) -> None:
        for body, accepted in (
            ("- Not tested: nothing.", True),
            ("- Not tested: the jet (#60).", True),
            ("- **Not tested:** the jet (#60).", True),
            ("- The save loads.", False),
            ("- Not tested: the jet.", False),
            ("- Not tested: the jet (#59).", False),
            ("- Not tested: the jet (#59), the boat (#60).", False),
            ("- Not tested:\n  - the jet (#60)", False),
            ("- Not tested: nothing in the air.", False),
        ):
            with self.subTest(body):
                text = f"## What\nStop if not tested.\n## Test\n{body}"
                found = description_problems(text, {60})
                self.assertEqual(not list(found), accepted)

    def test_needed_issue_stays_open(self) -> None:
        for text, accepted in (
            ("Closes #59", True),
            ("See #60", True),
            ("Closes #60", False),
            ("Fixes a/b#60", False),
            ("Resolves https://github.com/a/b/issues/60", False),
        ):
            with self.subTest(text):
                found = closing_problems(text, {60})
                self.assertEqual(not list(found), accepted)


def versions(*tags: str) -> list[Version]:
    return [version for tag in tags if (version := version_from(tag))]


class ReleaseVersionTest(unittest.TestCase):
    def test_tag_shows_the_stage(self) -> None:
        for stage, existing, tag in (
            (Stage.ALPHA, [], "v2.0-alpha.1"),
            (Stage.ALPHA, ["v2.0-alpha.9", "v2.0-alpha.10"], "v2.0-alpha.11"),
            (Stage.BETA, ["v2.0-alpha.2", "v1.0"], "v2.0-beta.1"),
            (Stage.RC, ["v2.0-beta.1"], "v2.0-rc.1"),
            (Stage.STABLE, ["v2.0-rc.1"], "v2.0"),
        ):
            with self.subTest(tag):
                found = next_version("2.0", stage, versions(*existing))
                self.assertEqual(found.tag, tag)

    def test_version_never_goes_back(self) -> None:
        for text, stage, existing in (
            ("2.0", Stage.ALPHA, "v2.0-beta.1"),
            ("2.0", Stage.RC, "v2.0"),
            ("2.0", Stage.STABLE, "v2.0"),
            ("2.0.0", Stage.STABLE, "v2.0"),
        ):
            with self.subTest(text, stage=stage), self.assertRaises(ValueError):
                next_version(text, stage, versions(existing))

    def test_number_does_not_contain_the_stage(self) -> None:
        for text in ("2", "v2.0", "2.0-beta.1", "2.0\n", ""):
            with self.subTest(text), self.assertRaises(ValueError):
                next_version(text, Stage.STABLE, [])

    def test_only_a_stable_version_is_for_all_players(self) -> None:
        for stage in Stage:
            with self.subTest(stage):
                version = next_version("2.0", stage, [])
                options = release_options(version, None)
                expected = "false" if stage is Stage.STABLE else "true"
                self.assertEqual(options["prerelease"], expected)

    def test_stable_notes_have_all_changes_since_the_last_stable(self) -> None:
        existing = versions("v1.0", "v2.0-beta.1", "v2.0-rc.1", "v3.0")
        for stage, before in ((Stage.RC, "v2.0-rc.1"), (Stage.STABLE, "v1.0")):
            with self.subTest(stage):
                version = next_version("2.0", stage, existing)
                found = version_before(version, existing)
                self.assertEqual(found and found.tag, before)


class GuideTest(unittest.TestCase):
    def test_each_place_exists(self) -> None:
        page = (ROOT / "docs" / "guide.html").read_text(encoding="utf-8")
        data = page.partition('id="guide">')[2].partition("</script>")[0]

        places = places_in(json.loads(data))
        missing = [place for place in places if not (ROOT / place).exists()]

        self.assertTrue(places)
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
