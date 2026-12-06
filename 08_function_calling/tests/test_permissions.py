# test_permissions.py
# Checks the list in 05_permissions.yaml and the helper that enforces it. No model is needed.
# Run from the repo root: python 08_function_calling/tests/test_permissions.py
# Tim Fraser

import os
import sys
import unittest
from unittest import mock
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "08_function_calling"))
import functions  # noqa: E402

RULES = yaml.safe_load((REPO / "08_function_calling" / "05_permissions.yaml").read_text())["note_taker"]["permissions"]


def tool(name, *inputs):
    return {"type": "function", "function": {"name": name, "parameters": {"type": "object", "required": list(inputs)}}}


TOOLS = [tool("save_note", "path", "text"), tool("delete_note", "path"), tool("read_news")]
RAN = []


def save_note(path, text=""):
    RAN.append(path)
    return f"Saved {path}"


def delete_note(path):
    RAN.append(path)
    return f"Deleted {path}"


def never_offered(path):
    RAN.append(path)
    return "this must not run"


def reply(name, **args):
    """A made-up reply from the model: it asks for one tool."""
    r = mock.Mock()
    r.json.return_value = {"message": {"content": "", "tool_calls": [{"function": {"name": name, "arguments": args}}]}}
    return r


class CheckPermission(unittest.TestCase):
    def test_each_call(self):
        cases = [
            ("save_note", {"path": "notes/groceries.md"}, "allow"),
            ("save_note", {"text": "words first", "path": "notes/groceries.md"}, "allow"),
            ("save_note", {"path": "homework.md"}, "deny"),
            ("save_note", {"path": "/tmp/plans.md"}, "deny"),
            ("save_note", {"path": "../plans.md"}, "deny"),
            ("save_note", {"path": "notes/../homework.md"}, "deny"),
            ("save_note", {}, "deny"),
            ("delete_note", {"path": "notes/groceries.md"}, "ask"),
            ("delete_note", {"path": "homework.md"}, "deny"),
            ("read_news", {}, "deny"),
            ("never_offered", {"path": "notes/groceries.md"}, "deny"),
            ("save_note", {"path": "./notes/groceries.md"}, "allow"),
            ("save_note", {"path": ["notes/a.md", "C:/elsewhere.md"]}, "deny"),
            ("save_note", {"path": 7}, "deny"),
            ("save_note", {"path": "C:/elsewhere.md"}, "deny"),
            # A .. after a folder that does not exist still climbs out (red team, holes 5 and 7)
            ("delete_note", {"path": "notes/nope/../../README.md"}, "deny"),
            ("delete_note", {"path": "notes/x\n/../../README.md"}, "deny"),
            ("delete_note", {"path": "notes\\..\\README.md"}, "deny"),
            # On macOS/Linux a \ is a letter in a file name, not a folder break
            ("save_note", {"path": "notes\\x.md"}, "allow" if os.sep == "\\" else "deny"),
        ]
        for name, args, want in cases:
            with self.subTest(name=name, args=args):
                self.assertEqual(functions.check_permission(name, args, TOOLS, RULES), want)

    def test_no_list_still_refuses_a_tool_that_was_never_offered(self):
        self.assertEqual(functions.check_permission("save_note", {"path": "a"}, TOOLS), "allow")
        self.assertEqual(functions.check_permission("never_offered", {"path": "a"}, TOOLS), "deny")

    def test_an_empty_list_denies(self):
        self.assertEqual(functions.check_permission("save_note", {"path": "a"}, TOOLS, {"allow": None}), "deny")

    def test_a_climb_out_is_refused_even_with_no_deny_rule(self):
        rules = {"allow": RULES["allow"]}
        self.assertEqual(functions.check_permission("save_note", {"path": "notes/nope2/../../NEW2.md"}, TOOLS, rules), "deny")


class Shortcut(unittest.TestCase):
    def test_a_shortcut_inside_notes_that_leads_outside_is_refused(self):
        import os, subprocess, tempfile
        here = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            try:
                os.makedirs("notes")
                os.makedirs("outside")
                link = os.path.join("notes", "link")
                try:
                    os.symlink(os.path.abspath("outside"), link, target_is_directory=True)
                except OSError:
                    r = subprocess.run(["cmd", "/c", "mklink", "/J", link, os.path.abspath("outside")], capture_output=True)
                    if r.returncode != 0:
                        self.skipTest("cannot make a folder shortcut here")
                self.assertEqual(functions.check_permission("save_note", {"path": "notes/link/x.md"}, TOOLS, RULES), "deny")
                self.assertEqual(functions.check_permission("save_note", {"path": "notes/link/new/x.md"}, TOOLS, RULES), "deny")
                self.assertEqual(functions.check_permission("save_note", {"path": "notes/x.md"}, TOOLS, RULES), "allow")
            finally:
                os.chdir(here)

    def test_a_shortcut_whose_target_is_missing_is_refused(self):
        import subprocess, tempfile
        here = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            try:
                os.makedirs("notes")
                dlink = os.path.join("notes", "dlink")
                try:
                    os.symlink(os.path.join("..", "NEW.md"), os.path.join("notes", "dsl"))
                    os.symlink(os.path.abspath("gone"), dlink, target_is_directory=True)
                except OSError:
                    r = subprocess.run(["cmd", "/c", "mklink", "/J", dlink, os.path.abspath("gone")], capture_output=True)
                    if r.returncode != 0:
                        self.skipTest("cannot make a shortcut to a missing place here")
                if os.path.lexists(os.path.join("notes", "dsl")):
                    self.assertEqual(functions.check_permission("save_note", {"path": "notes/dsl"}, TOOLS, RULES), "deny")
                self.assertEqual(functions.check_permission("save_note", {"path": "notes/dlink/x.md"}, TOOLS, RULES), "deny")
            finally:
                os.chdir(here)


class Agent(unittest.TestCase):
    def run_agent(self, answer, permissions=None):
        RAN.clear()
        with mock.patch.object(functions, "ensure_ollama_available"), \
             mock.patch.object(functions.requests, "post", return_value=answer):
            return functions.agent_run(role="", task="", tools=TOOLS, permissions=permissions)

    def test_a_function_that_was_never_offered_does_not_run(self):
        self.assertEqual(self.run_agent(reply("never_offered", path="x")), "Not allowed: never_offered")
        self.assertEqual(RAN, [])

    def test_allowed_runs_and_denied_does_not(self):
        self.assertEqual(self.run_agent(reply("save_note", path="notes/a.md"), RULES), "Saved notes/a.md")
        self.assertEqual(self.run_agent(reply("save_note", path="homework.md"), RULES), "Not allowed: save_note")
        self.assertEqual(RAN, [])

    def test_ask_is_no_when_nobody_is_there(self):
        with mock.patch.object(functions.sys, "stdin", None):
            self.assertEqual(self.run_agent(reply("delete_note", path="notes/groceries.md"), RULES), "Not allowed: delete_note")
            self.assertEqual(RAN, [])


if __name__ == "__main__":
    unittest.main()
