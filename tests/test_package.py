"""Exercise the shipped artifact in a fresh process, not just imported functions."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from tests.support import Fixture


class PackageTests(unittest.TestCase):
    def test_zipapp_matches_module_success_and_error_exit_codes(self):
        repo = Path(__file__).resolve().parents[1]
        fixture = Fixture()
        self.addCleanup(fixture.close)
        with TemporaryDirectory(prefix="eos-package-") as directory:
            artifact = Path(directory) / "eos.pyz"
            built = subprocess.run([sys.executable, str(repo / "scripts/build-eos.py"), "--output", str(artifact)], capture_output=True, text=True)
            self.assertEqual(built.returncode, 0, built.stderr)
            env = dict(os.environ)
            env.pop("PYTHONPATH", None)
            args = ["context", "--root", str(fixture.root), "--initiative", "test", "--state-dir", str(fixture.state), "--json"]
            good = subprocess.run([sys.executable, str(artifact), *args], env=env, capture_output=True, text=True, cwd=directory)
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertIn('"genuine_dispatch_enabled": false', good.stdout)
            args[args.index("test")] = "wrong"
            bad = subprocess.run([sys.executable, str(artifact), *args], env=env, capture_output=True, text=True, cwd=directory)
            self.assertEqual(bad.returncode, 2, bad.stdout)
            self.assertIn('"error":', bad.stderr)
