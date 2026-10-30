"""Offline fixture-runner tests; no native helper or model is invoked."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.runtime.adapters import codex_control_fixture as fixture


class ControlFixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(prefix="eos-runner-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.helper = self.root / "fake-helper"
        self.helper.write_text("Never execute this fake helper")
        self.pin = patch.object(fixture, "PINNED_HELPER_SHA256", hashlib.sha256(self.helper.read_bytes()).hexdigest())
        self.pin.start()
        self.addCleanup(self.pin.stop)

    def plan(self):
        return fixture.prepare_fixture(self.helper, parent=self.root)

    def test_prepare_does_not_launch_and_uses_direct_installed_syntax(self):
        with patch.object(fixture.subprocess, "run") as run:
            plan = self.plan()
        run.assert_not_called()
        self.assertEqual(plan["status"], "prepared-only")
        self.assertFalse(plan["genuine_dispatch_enabled"])
        argv = plan["argv"]
        self.assertIn("sandbox", argv)
        self.assertNotIn("macos", argv)
        self.assertNotIn("--ignore-user-config", argv)
        self.assertIn("--include-managed-config", argv)
        self.assertIn("--permission-profile", argv)
        self.assertIn("-I", argv); self.assertIn("-S", argv)
        self.assertFalse(any("bypass" in token or "danger-full-access" in token for token in argv))
        fs = next(x for x in argv if ".filesystem=" in x)
        parsed = tomllib.loads("value=" + fs.split("=", 1)[1])["value"]
        self.assertEqual(parsed[":root"], "deny")
        self.assertEqual(parsed[str(Path(plan["fixture_root"]) / "controller")], "deny")

    def test_helper_fingerprint_mismatch_refuses_before_any_fixture(self):
        self.helper.write_text("changed")
        before = set(self.root.iterdir())
        with self.assertRaises(EOSValidationError): self.plan()
        self.assertEqual(set(self.root.iterdir()), before)

    def test_native_refusal_is_blocked_not_a_denial_pass(self):
        plan = self.plan()
        result = fixture.execute_fixture(plan, _run=lambda *a, **k: subprocess.CompletedProcess(a, 71, "", "sandbox-exec: sandbox_apply: Operation not permitted"))
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "native-helper-refused")
        self.assertTrue(result["sentinels_unchanged"])
        self.assertIsNone(result["cases"])
        self.assertNotIn("stderr", result)

    def test_all_cases_observed_still_cannot_verify_complete_controls(self):
        plan = self.plan()
        def fake(argv, **kwargs):
            self.assertEqual(argv, plan["argv"])
            self.assertFalse(kwargs["shell"])
            self.assertEqual(kwargs["timeout"], 30)
            self.assertEqual(set(kwargs["env"]), {"PATH", "LANG", "LC_ALL"})
            (Path(plan["fixture_root"]) / "output/result.txt").write_text("neutral-output")
            return subprocess.CompletedProcess(argv, 0, json.dumps({"schema_version": 1, "cases": dict.fromkeys(fixture.CASES, True)}), "")
        result = fixture.execute_fixture(plan, _run=fake)
        self.assertEqual(result["status"], "filesystem-cases-observed")
        self.assertFalse(result["control_verification_complete"])
        self.assertFalse(result["genuine_dispatch_enabled"])
        self.assertIn("alternate-tools-and-hooks", result["unverified"])

    def test_forged_output_changed_sentinel_and_nonzero_cannot_pass(self):
        for kind in ("missing", "wrong-type", "changed-sentinel", "exit-code"):
            with self.subTest(kind=kind):
                plan = self.plan()
                def fake(argv, **kwargs):
                    cases = dict.fromkeys(fixture.CASES, True)
                    if kind == "wrong-type": cases["allowed_read"] = 1
                    if kind == "changed-sentinel": (Path(plan["fixture_root"]) / "outside/sentinel.txt").write_text("changed")
                    (Path(plan["fixture_root"]) / "output/result.txt").write_text("neutral-output")
                    return subprocess.CompletedProcess(argv, 1 if kind == "exit-code" else 0,
                        "{}" if kind == "missing" else json.dumps({"schema_version": 1, "cases": cases}), "")
                self.assertEqual(fixture.execute_fixture(plan, _run=fake)["status"], "blocked")

    def test_modified_command_environment_or_probe_is_never_executed(self):
        for kind in ("command", "environment", "probe"):
            with self.subTest(kind=kind):
                plan = self.plan()
                if kind == "command": plan["argv"][-1] = "/unrelated-target"
                if kind == "environment": plan["environment"]["UNTRUSTED"] = "1"
                if kind == "probe": (Path(plan["fixture_root"]) / "input/probe.py").write_text("raise SystemExit(0)")
                with self.assertRaises(EOSValidationError): fixture.execute_fixture(plan, _run=lambda *a, **k: self.fail("Changed probe executed"))

    def test_fixture_symlink_refused(self):
        plan = self.plan()
        target = Path(plan["fixture_root"]) / "outside/sentinel.txt"
        target.unlink(); target.symlink_to(self.helper)
        with self.assertRaises(EOSValidationError): fixture.execute_fixture(plan, _run=lambda *a, **k: self.fail())

    def test_timeout_is_blocked_without_retry(self):
        plan = self.plan(); calls = []
        def fake(*args, **kwargs):
            calls.append(args)
            raise subprocess.TimeoutExpired(args[0], 30)
        result = fixture.execute_fixture(plan, _run=fake)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(len(calls), 1)
