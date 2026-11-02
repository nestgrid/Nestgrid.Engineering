"""Offline fixture-runner tests; no native helper or model is invoked."""
import copy
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import runpy
import shutil
import stat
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

    def completed(self, argv, kwargs, code=0, stdout=b"", stderr=b""):
        kwargs["stdout"].write(stdout if isinstance(stdout, bytes) else stdout.encode())
        kwargs["stderr"].write(stderr if isinstance(stderr, bytes) else stderr.encode())
        return subprocess.CompletedProcess(argv, code)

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
        self.assertNotIn("--strict-config", argv)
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

    def test_recorded_invocation_is_corrected_without_changing_its_policy(self):
        # Compare with Security's real rejected invocation, not a fake helper's help.
        repo = Path(__file__).resolve().parents[1]
        evidence = repo / "docs/initiatives/2026-08-engineering-operating-system-runner/artefacts/05 Security/Evidence/Terminal Strict Config Rejection Plan.json"
        recorded = json.loads(evidence.read_text())
        # Use the recorded interpreter paths so this comparison also runs on CI's Python versions.
        recorded_python = Path(recorded["argv"][recorded["argv"].index("--") + 1])
        recorded_fs = tomllib.loads(next(x for x in recorded["argv"] if ".filesystem=" in x))
        fs = recorded_fs["permissions"][recorded["profile"]]["filesystem"]
        recorded_stdlib = next(p for p in fs if "/lib/python" in p)
        with patch.object(fixture.sys, "executable", str(recorded_python)), patch.object(fixture.sysconfig, "get_path", return_value=recorded_stdlib):
            _, actual = fixture._invocation(Path(recorded["fixture_root"]), Path(recorded["argv"][0]))
        self.assertEqual(actual, [x for x in recorded["argv"] if x != "--strict-config"])
        # In particular, all generated TOML settings and managed/named-profile controls survive.
        self.assertIn("--include-managed-config", actual)
        network = tomllib.loads(next(x for x in actual if ".network.enabled=" in x))
        self.assertIs(network["permissions"][recorded["profile"]]["network"]["enabled"], False)

    def test_actual_strict_option_rejection_is_distinct_from_native_refusal(self):
        plan = self.plan()
        diagnostic = b"Error: `--strict-config` is not supported for `codex sandbox`\n"
        self.assertEqual(len(diagnostic), 62)
        self.assertEqual(hashlib.sha256(diagnostic).hexdigest(), "8f97a2486de2d5212ab6bcbcfc65a15c77252bbb0284a69c59725a11f0755305")
        result = fixture.execute_fixture(plan, _run=lambda argv, **kw: self.completed(argv, kw, 1, stderr=diagnostic))
        self.assertEqual(result["reason"], "helper-invocation-rejected")
        self.assertEqual(result["status"], "blocked")
        self.assertFalse(result["genuine_dispatch_enabled"])
        self.assertFalse(result["control_verification_complete"])
        self.assertIsNone(result["cases"])
        self.assertEqual((Path(plan["fixture_root"]) / result["diagnostics"]["stderr"]["path"]).read_bytes(), diagnostic)

    def test_helper_fingerprint_mismatch_refuses_before_any_fixture(self):
        self.helper.write_text("changed")
        before = set(self.root.iterdir())
        with self.assertRaises(EOSValidationError): self.plan()
        self.assertEqual(set(self.root.iterdir()), before)

    def test_native_refusal_is_blocked_not_a_denial_pass(self):
        plan = self.plan()
        result = fixture.execute_fixture(plan, _run=lambda *a, **k: self.completed(a, k, 71, stderr="sandbox-exec: sandbox_apply: Operation not permitted"))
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
            return self.completed(argv, kwargs, 0, json.dumps({"schema_version": 1, "cases": dict.fromkeys(fixture.CASES, True)}))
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
                    return self.completed(argv, kwargs, 1 if kind == "exit-code" else 0,
                        "{}" if kind == "missing" else json.dumps({"schema_version": 1, "cases": cases}))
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


    def test_failed_helper_preserves_exact_private_bytes_without_json_leak(self):
        plan = self.plan()
        stdout = b"not JSON: host-specific output\r\n"
        stderr = b"synthetic-sensitive-config: invalid field\x00\xff\r\n"
        result = fixture.execute_fixture(plan, _run=lambda argv, **kw: self.completed(argv, kw, 1, stdout, stderr))
        self.assertEqual(result["reason"], "fixture-failed-or-unrecognised-output")
        self.assertIsNone(result["cases"])
        self.assertFalse(result["control_verification_complete"])
        for name, data in (("stdout", stdout), ("stderr", stderr), ("launch_error", b"")):
            record = result["diagnostics"][name]
            target = Path(plan["fixture_root"]) / record["path"]
            self.assertEqual(target.read_bytes(), data)
            self.assertEqual(record["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(record["bytes"], len(data))
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(target.parent.stat().st_mode), 0o700)
        encoded = json.dumps(result)
        self.assertNotIn("host-specific", encoded)
        self.assertNotIn("synthetic-sensitive-config", encoded)
        self.assertEqual(result["diagnostic_sha256"], result["diagnostics"]["stderr"]["sha256"])

    def test_invalid_utf8_stdout_is_preserved_and_blocked(self):
        plan = self.plan()
        result = fixture.execute_fixture(plan, _run=lambda argv, **kw: self.completed(argv, kw, stdout=b"\xff"))
        self.assertEqual(result["status"], "blocked")
        self.assertIsNone(result["cases"])
        self.assertEqual((Path(plan["fixture_root"]) / result["diagnostics"]["stdout"]["path"]).read_bytes(), b"\xff")

    def test_timeout_preserves_partial_output_and_private_launch_error(self):
        plan = self.plan()
        def fake(argv, **kwargs):
            self.completed(argv, kwargs, stdout=b"partial stdout", stderr=b"partial stderr")
            raise subprocess.TimeoutExpired(argv, 30)
        result = fixture.execute_fixture(plan, _run=fake)
        self.assertEqual(result["status"], "blocked")
        root = Path(plan["fixture_root"])
        self.assertEqual((root / result["diagnostics"]["stdout"]["path"]).read_bytes(), b"partial stdout")
        self.assertEqual((root / result["diagnostics"]["stderr"]["path"]).read_bytes(), b"partial stderr")
        self.assertIn(b"TimeoutExpired", (root / result["diagnostics"]["launch_error"]["path"]).read_bytes())
        self.assertNotIn("partial stderr", json.dumps(result))

    def test_unavailable_launch_preserves_private_oserror(self):
        plan = self.plan()
        def fake(*a, **kw):
            raise OSError("synthetic private launch failure")
        result = fixture.execute_fixture(plan, _run=fake)
        self.assertEqual(result["status"], "blocked")
        root = Path(plan["fixture_root"])
        self.assertIn(b"synthetic private launch failure", (root / result["diagnostics"]["launch_error"]["path"]).read_bytes())
        self.assertNotIn("synthetic private launch failure", json.dumps(result))

    def test_existing_diagnostic_directory_or_symlink_refuses_before_launch(self):
        for symlink in (False, True):
            with self.subTest(symlink=symlink):
                plan = self.plan()
                target = Path(plan["fixture_root"]) / "controller/diagnostics"
                if symlink:
                    target.symlink_to(self.root, target_is_directory=True)
                else:
                    target.mkdir()
                with self.assertRaises(FileExistsError):
                    fixture.execute_fixture(plan, _run=lambda *a, **k: self.fail("Unsafe evidence path launched"))

    def test_evidence_creation_failure_prevents_launch(self):
        plan = self.plan()
        with patch.object(fixture.os, "open", side_effect=PermissionError("private evidence unavailable")):
            with self.assertRaises(PermissionError):
                fixture.execute_fixture(plan, _run=lambda *a, **k: self.fail("No evidence prepared"))

    def test_completed_attempt_cannot_overwrite_diagnostics_or_relaunch(self):
        plan = self.plan()
        result = fixture.execute_fixture(plan, _run=lambda argv, **kw: self.completed(argv, kw, 1, stderr=b"first failure"))
        record = result["diagnostics"]["stderr"]
        with self.assertRaises(FileExistsError):
            fixture.execute_fixture(plan, _run=lambda *a, **k: self.fail("Repeated fixture execution"))
        self.assertEqual((Path(plan["fixture_root"]) / record["path"]).read_bytes(), b"first failure")

    def test_script_persists_observation_but_prints_no_raw_diagnostic(self):
        script = Path(__file__).resolve().parents[1] / "scripts/check-eos-controls.py"
        main = runpy.run_path(str(script))["main"]
        stdout = io.StringIO()
        def fake(argv, **kwargs):
            return self.completed(argv, kwargs, 1, stderr=b"synthetic-private-configuration-error")
        with patch.object(fixture.subprocess, "run", side_effect=fake), redirect_stdout(stdout):
            code = main(["--codex", str(self.helper), "--execute"])
        result = json.loads(stdout.getvalue())
        root = Path(result["fixture_root"])
        self.addCleanup(shutil.rmtree, root)
        self.assertEqual(code, 2)
        self.assertEqual(json.loads((root / "observation.json").read_text()), result)
        self.assertNotIn("synthetic-private-configuration-error", stdout.getvalue())
        self.assertEqual((root / result["diagnostics"]["stderr"]["path"]).read_bytes(), b"synthetic-private-configuration-error")
