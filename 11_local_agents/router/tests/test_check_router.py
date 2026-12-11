# test_check_router.py
# The kit's own test: the check passes the reference router and fails both broken ones
# Course kit, module 16
#
# Run from 11_local_agents/router:  python3 -m unittest tests.test_check_router

import os
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def check(stub):
    env = {**os.environ, "ROUTER_STUB": stub}
    return subprocess.run([sys.executable, str(HERE / "check_router.py")], env=env,
                          capture_output=True, text=True, encoding="utf-8")


class TestCheckRouter(unittest.TestCase):
    def test_reference_router_passes(self):
        out = check("1")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("4 of 4 checks pass", out.stdout)

    def test_never_escalate_fails(self):
        out = check("never")
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("FAIL  R2", out.stdout)
        self.assertIn("FAIL  R3", out.stdout)

    def test_always_escalate_fails(self):
        out = check("always")
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("FAIL  R2", out.stdout)
        self.assertIn("FAIL  R3", out.stdout)


if __name__ == "__main__":
    unittest.main()
