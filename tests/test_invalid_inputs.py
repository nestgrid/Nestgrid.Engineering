"""Malformed external records must fail as validation, never a traceback."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from tests.support import Fixture


class InvalidInputTests(unittest.TestCase):
    def test_wrong_typed_mode_and_comparable_fields_exit_two_in_fresh_process(self):
        fixture = Fixture()
        self.addCleanup(fixture.close)
        repo = Path(__file__).resolve().parents[1]
        env = dict(os.environ, PYTHONPATH=str(repo / "src"))
        original = json.loads(json.dumps(fixture.config))
        variants = [{"mode": x} for x in ([], {}, None, True, 123)]
        for variant in variants:
            with self.subTest(variant=variant):
                fixture.config = original | variant
                fixture.write_config()
                result = subprocess.run([sys.executable, "-m", "eos", "context", "--root", str(fixture.root), "--initiative", "test", "--state-dir", str(fixture.state), "--json"], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(json.loads(result.stderr)["error"], "invalid-config")
                self.assertNotIn("Traceback", result.stderr)
                self.assertFalse(json.loads(result.stderr)["genuine_dispatch_enabled"])
                self.assertFalse(result.stdout)
