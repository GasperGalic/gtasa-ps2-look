import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from check_files import (
    instruction_problems,
    is_forbidden,
    lint_exception_problems,
    personal_folder_problems,
    type_exception_problems,
)
from check_merge_readiness import merge_status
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
    title_problems,
)
from check_versions import include_problems, shared_address_problems
from find_comments import comment_lines

ROOT = Path(__file__).resolve().parents[2]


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
            "tests\\OtherGameTest.exe One Two || exit /b 1"
        )
        plugins, tests = {"One", "Two"}, {"ATest", "OtherGameTest"}

        self.assertFalse(list(build_list_problems(plugins, tests, build)))
        self.assertTrue(
            list(build_list_problems(plugins, {*tests, "BTest"}, build))
        )

        only_built = build.replace("exe One Two", "exe One")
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

    def test_body(self) -> None:
        body = "## What\r\nA\r\n## Why\r\nB\r\n## Test\r\n- C"
        self.assertFalse(list(body_problems(body)))
        self.assertTrue(list(body_problems("## What\nA")))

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


class CheckMergeReadinessTest(unittest.TestCase):
    def assert_state(
        self, expected: str, labels: list[str], files: list[str], threads: int
    ) -> None:
        self.assertEqual(merge_status(labels, files, threads).state, expected)

    def test_risk(self) -> None:
        plugin, document = ["plugin-1.0/QuickSave.cpp"], ["README.md"]

        self.assert_state("success", ["risk: low"], document, 0)
        self.assert_state("success", ["risk: medium"], plugin, 0)
        self.assert_state("failure", ["risk: low"], plugin, 0)
        self.assert_state("failure", ["risk: low", "risk: high"], document, 0)

    def test_waiting(self) -> None:
        self.assert_state("pending", ["bug"], ["README.md"], 0)
        self.assert_state("pending", ["risk: low"], ["README.md"], 2)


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
