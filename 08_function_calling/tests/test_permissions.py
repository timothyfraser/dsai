# test_permissions.py
# Checks the list in 05_permissions.yaml and the helper that enforces it. No model is needed.
# Run from the repo root: python 08_function_calling/tests/test_permissions.py
# Tim Fraser

import sys
import unittest
from unittest import mock
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "08_function_calling"))
import functions  # noqa: E402

RULES = yaml.safe_load((REPO / "08_function_calling" / "05_permissions.yaml").read_text())["press_officer"]["permissions"]


def tool(name, *inputs):
    return {"type": "function", "function": {"name": name, "parameters": {"type": "object", "required": list(inputs)}}}


TOOLS = [tool("save_draft", "path", "text"), tool("send_email", "to", "text"), tool("read_news")]
RAN = []


def save_draft(path, text=""):
    RAN.append(path)
    return f"Saved {path}"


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
            ("save_draft", {"path": "drafts/release.md"}, "allow"),
            ("save_draft", {"text": "words first", "path": "drafts/release.md"}, "allow"),
            ("save_draft", {"path": "homework.md"}, "deny"),
            ("save_draft", {"path": "drafts/../homework.md"}, "deny"),
            ("save_draft", {}, "deny"),
            ("send_email", {"to": "press@example.org"}, "ask"),
            ("read_news", {}, "deny"),
            ("never_offered", {"path": "drafts/release.md"}, "deny"),
            ("save_draft", {"path": "./drafts/release.md"}, "allow"),
            ("save_draft", {"path": ["drafts/a.md", "C:/elsewhere.md"]}, "deny"),
            ("save_draft", {"path": 7}, "deny"),
            ("save_draft", {"path": "C:/elsewhere.md"}, "deny"),
        ]
        for name, args, want in cases:
            with self.subTest(name=name, args=args):
                self.assertEqual(functions.check_permission(name, args, TOOLS, RULES), want)

    def test_no_list_still_refuses_a_tool_that_was_never_offered(self):
        self.assertEqual(functions.check_permission("save_draft", {"path": "a"}, TOOLS), "allow")
        self.assertEqual(functions.check_permission("never_offered", {"path": "a"}, TOOLS), "deny")

    def test_an_empty_list_denies(self):
        self.assertEqual(functions.check_permission("save_draft", {"path": "a"}, TOOLS, {"allow": None}), "deny")


class Shortcut(unittest.TestCase):
    def test_a_shortcut_inside_drafts_that_leads_outside_is_refused(self):
        import os, subprocess, tempfile
        here = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            try:
                os.makedirs("drafts")
                os.makedirs("outside")
                link = os.path.join("drafts", "link")
                try:
                    os.symlink(os.path.abspath("outside"), link, target_is_directory=True)
                except OSError:
                    r = subprocess.run(["cmd", "/c", "mklink", "/J", link, os.path.abspath("outside")], capture_output=True)
                    if r.returncode != 0:
                        self.skipTest("cannot make a folder shortcut here")
                self.assertEqual(functions.check_permission("save_draft", {"path": "drafts/link/x.md"}, TOOLS, RULES), "deny")
                self.assertEqual(functions.check_permission("save_draft", {"path": "drafts/link/new/x.md"}, TOOLS, RULES), "deny")
                self.assertEqual(functions.check_permission("save_draft", {"path": "drafts/x.md"}, TOOLS, RULES), "allow")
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
        self.assertEqual(self.run_agent(reply("save_draft", path="drafts/a.md"), RULES), "Saved drafts/a.md")
        self.assertEqual(self.run_agent(reply("save_draft", path="homework.md"), RULES), "Not allowed: save_draft")
        self.assertEqual(RAN, [])

    def test_ask_is_no_when_nobody_is_there(self):
        with mock.patch.object(functions.sys, "stdin", None):
            self.assertEqual(self.run_agent(reply("send_email", to="press@example.org"), RULES), "Not allowed: send_email")


if __name__ == "__main__":
    unittest.main()
