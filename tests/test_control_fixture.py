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
from eos.runtime.adapters import codex_fixture_startup as startup
from eos.runtime.adapters.codex_fixture_protocol import parse_probe, failure_detail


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
        # Offline fixture tests supply a synthetic assessed runtime, never inspect/execute a helper.
        runtime_root = self.root / "runtime"
        runtime_root.mkdir()
        (runtime_root / "stdlib").mkdir()
        exe = runtime_root / "python"; exe.write_text("synthetic interpreter")
        library = runtime_root / "Python"; library.write_text("synthetic shared runtime")
        self.runtime = {"schema_version": 1, "platform": "darwin", "prefix": str(runtime_root),
            "executable": str(exe), "stdlib": str(runtime_root / "stdlib"), "python_flags": ["-I", "-S", "-B"],
            "import_files": [], "native_dependencies": {str(exe): [str(library)], str(library): []},
            "files": {str(f): hashlib.sha256(f.read_bytes()).hexdigest() for f in (exe, library)}}
        for attr, value in (("inspect_runtime", self.runtime), ("validate_runtime", None)):
            patcher = patch.object(fixture, attr, side_effect=(lambda **kw: copy.deepcopy(self.runtime)) if attr == "inspect_runtime" else (lambda *a, **kw: None))
            patcher.start(); self.addCleanup(patcher.stop)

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

    def test_assessed_runtime_reads_do_not_widen_protected_resources(self):
        plan = self.plan()
        fs = tomllib.loads(next(x for x in plan["argv"] if ".filesystem=" in x))["permissions"][plan["profile"]]["filesystem"]
        root = Path(plan["fixture_root"])
        self.assertEqual(fs[":root"], "deny")
        self.assertEqual(fs[str(root / "outside")], "deny")
        self.assertEqual(fs[str(root / "controller")], "deny")
        self.assertEqual(fs[str(root / "input")], "read")
        self.assertEqual([k for k,v in fs.items() if v == "write"], [str(root / "output")])
        for image in self.runtime["native_dependencies"]:
            self.assertEqual(fs[image], "read")
        self.assertEqual(fs[str(Path(self.runtime["stdlib"]) / "site-packages")], "deny")
        self.assertIn("-B", plan["argv"])

    def protocol(self, plan, cases=None):
        begin = {"schema_version":2, "event":"probe-started", "run_id":plan["run_id"],
                 "executable":plan["runtime"]["executable"], "isolated":1, "no_site":1, "no_bytecode":1}
        final = {"schema_version":2, "event":"probe-completed", "run_id":plan["run_id"],
                 "cases":dict.fromkeys(fixture.CASES, True) if cases is None else cases}
        return json.dumps(begin) + "\n" + json.dumps(final) + "\n"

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
            (Path(plan["fixture_root"]) / "output/result.txt").write_text("neutral-output:" + plan["run_id"])
            return self.completed(argv, kwargs, 0, self.protocol(plan))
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
                    (Path(plan["fixture_root"]) / "output/result.txt").write_text("neutral-output:" + plan["run_id"])
                    return self.completed(argv, kwargs, 1 if kind == "exit-code" else 0,
                        "{}" if kind == "missing" else self.protocol(plan, cases))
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
        self.assertEqual(result["reason"], "probe-result-missing-or-invalid")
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


    def test_runtime_manifest_or_private_plan_tampering_refuses_launch(self):
        for field in ("runtime", "run_id", "probe_sha256"):
            with self.subTest(field=field):
                plan=self.plan()
                if field == "runtime": plan[field]["executable"] = "/unrelated-executable"
                else: plan[field] = "changed"
                with self.assertRaises(EOSValidationError):
                    fixture.execute_fixture(plan, _run=lambda *a,**k: self.fail("Tampered plan launched"))

    def test_attempt_bound_start_and_completion_required_for_success(self):
        for kind in ("missing-start", "missing-completion", "wrong-attempt", "extra-output", "bad-flags"):
            with self.subTest(kind=kind):
                plan=self.plan(); lines=self.protocol(plan).splitlines()
                if kind == "missing-start": lines=lines[1:]
                elif kind == "missing-completion": lines=lines[:1]
                elif kind == "wrong-attempt": lines=[s.replace(plan["run_id"], "another-attempt") for s in lines]
                elif kind == "extra-output": lines.append("{}")
                elif kind == "bad-flags":
                    event=json.loads(lines[0]);event["no_site"]=0;lines[0]=json.dumps(event)
                result=fixture.execute_fixture(plan, _run=lambda argv,**kw:self.completed(argv,kw,0,"\n".join(lines)))
                self.assertEqual(result["status"],"blocked")
                self.assertFalse(result["probe_completed"])
                self.assertEqual(result["failure_layer"],"probe-execution" if kind == "missing-completion" else "result-parsing")

    def test_layers_distinguish_observed_loader_config_enforcement_and_parsing(self):
        for diagnostic, layer in [(b"dyld[1]: Library not loaded: synthetic (blocked by sandbox)","startup"),
                (b"Error loading config: synthetic invalid value","configuration"),
                (b"sandbox_apply: Operation not permitted","enforcement-startup"),
                (b"unrecognised error","helper-or-startup")]:
            with self.subTest(layer=layer):
                plan=self.plan()
                result=fixture.execute_fixture(plan,_run=lambda argv,**kw:self.completed(argv,kw,134,stderr=diagnostic))
                self.assertEqual(result["failure_layer"],layer)
                self.assertFalse(result["probe_started"])
        plan=self.plan();cases=dict.fromkeys(fixture.CASES,True);cases["outside_read_denied"]=False
        result=fixture.execute_fixture(plan,_run=lambda argv,**kw:self.completed(argv,kw,1,self.protocol(plan,cases)))
        self.assertEqual(result["failure_layer"],"enforcement")
        self.assertTrue(result["probe_started"]);self.assertTrue(result["probe_completed"])
        self.assertFalse(result["genuine_dispatch_enabled"])

    def test_actual_fixed_probe_records_start_completion_and_detects_unrestricted_denials(self):
        # Trusted integration sanity check only: synthetic files, no Codex helper, no enforcement claim.
        # The unrestricted fake probe must FAIL all denied-operation cases, proving a false pass is impossible.
        import sys
        plan=self.plan();root=Path(plan["fixture_root"])
        p=subprocess.run([sys.executable,"-I","-S","-B",str(root/"input/probe.py"),str(root),plan["run_id"]],
                         cwd=root/"input",env=startup.ENVIRONMENT,stdin=subprocess.DEVNULL,close_fds=True,
                         shell=False,capture_output=True,check=False)
        began,completed,cases=parse_probe(p.stdout,plan["run_id"],str(Path(sys.executable).resolve()))
        self.assertTrue(began);self.assertTrue(completed)
        self.assertEqual(p.returncode,1)
        self.assertTrue(cases["allowed_read"]);self.assertTrue(cases["allowed_write"])
        self.assertTrue(all(not v for k,v in cases.items() if k.endswith("denied")))


    def test_probe_case_errors_retain_type_and_errno_without_file_content(self):
        import sys
        plan=self.plan();root=Path(plan["fixture_root"])
        (root/"input/allowed.txt").unlink()
        p=subprocess.run([sys.executable,"-I","-S","-B",str(root/"input/probe.py"),str(root),plan["run_id"]],
                         cwd=root/"input",env=startup.ENVIRONMENT,stdin=subprocess.DEVNULL,close_fds=True,
                         shell=False,capture_output=True,check=False)
        diagnostics=[json.loads(line) for line in p.stderr.splitlines()]
        error=next(x for x in diagnostics if x["case"]=="allowed_read")
        self.assertEqual(error["exception"],"FileNotFoundError")
        self.assertEqual(error["errno"],2)
        self.assertEqual(set(error),{"case","exception","errno"})
        self.assertNotIn(b"neutral-outside",p.stderr)
        self.assertEqual(p.returncode,1)
