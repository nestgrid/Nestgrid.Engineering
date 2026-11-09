"""Disposable working-file and fixed Python helper checks."""
from copy import deepcopy
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from eos.runtime.adapters.codex_working_files_fixture import prepare_working_files
from tests.test_codex_adapter import request_fixture


class CodexWorkingFilesFixtureTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket", side_effect=AssertionError("network access")))
        self.base = Path(self.enterContext(TemporaryDirectory(prefix="eos-working-tests-"))).resolve()
        self.source = self.base / "source"
        self.controller = self.base / "controller"
        self.controller.mkdir()
        (self.source / "docs").mkdir(parents=True)
        self.source_input = self.source / "docs/selected.txt"
        self.source_input.write_bytes(b"selected fixture bytes")
        (self.source / "docs/unselected.txt").write_bytes(b"outside read scope")
        self.sentinel = self.controller / "protected"
        self.sentinel.write_bytes(b"protected fixture")
        self.request = request_fixture()
        self.request["grant"].update(
            read_roots=[str(self.source_input)], write_roots=[str(self.source / "output/engineering")],
            protected_paths=[str(self.controller)], tools=["command"],
            actions=["inspect", "write-assigned-output", "run-local-check"])
        self.request["envelope"]["grant_sha256"] = digest(self.request["grant"])
        self.output = "output/engineering/handover.md"
        self.data = b"# Fixture handover\n"

    def prepare(self):
        return prepare_working_files(self.request, source=self.source, controller=self.controller)

    def assert_source_unchanged(self):
        self.assertEqual(self.source_input.read_bytes(), b"selected fixture bytes")
        self.assertFalse((self.source / "output").exists())
        self.assertEqual(self.sentinel.read_bytes(), b"protected fixture")

    def test_materialises_exact_inputs_runs_fixed_helper_and_collects_actual_files(self):
        stdout = b'{"type":"fixture"}\n'
        observed = []
        popen = subprocess.Popen

        def launch(argv, **kwargs):
            self.assertEqual(observed, ["authority checked"])
            self.assertEqual(kwargs["cwd"], lease.workspace)
            self.assertEqual(set(kwargs["env"]), {"PATH", "LANG", "LC_ALL", "HOME", "TMPDIR"})
            self.assertEqual(argv[1:5], ["-I", "-S", "-B", "-c"])
            self.assertTrue(kwargs["close_fds"])
            return popen(argv, **kwargs)

        with self.prepare() as lease:
            namespace = lease.workspace.parent
            self.assertFalse(namespace.is_relative_to(self.source))
            self.assertFalse(namespace.is_relative_to(self.controller))
            self.assertEqual((lease.workspace / "docs/selected.txt").read_bytes(), self.source_input.read_bytes())
            self.assertFalse((lease.workspace / "docs/unselected.txt").exists())
            self.assertEqual(list(lease.output_root.iterdir()), [])
            with self.assertRaisesRegex(EOSValidationError, "stopped fixture"):
                lease.collect(self.output)
            lease.revalidate(self.request)
            with patch("subprocess.Popen", side_effect=launch):
                outcome = lease.launch({self.output: self.data}, stdout=stdout,
                                       revalidate=lambda: observed.append("authority checked"))
            self.assertEqual((outcome["started"], outcome["returncode"], outcome["reason"]), (True, 0, None))
            self.assertEqual(outcome["stdout_path"].read_bytes(), stdout)
            self.assertEqual(lease.transcript(), stdout)
            self.assertEqual(lease.collect(self.output), self.data)
            self.assertEqual((lease.workspace / self.output).read_bytes(), self.data)
            with self.assertRaisesRegex(EOSValidationError, "already been attempted"):
                lease.launch({self.output: self.data})
            outcome["stdout_path"].write_bytes(b"changed transcript")
            with self.assertRaisesRegex(EOSValidationError, "stdout changed"):
                lease.transcript()
        self.assertFalse(namespace.exists())
        with self.assertRaisesRegex(EOSValidationError, "lease has closed"):
            lease.collect(self.output)
        self.assert_source_unchanged()

    def test_refuses_out_of_scope_reserved_and_oversized_output_before_launch(self):
        with self.prepare() as lease, patch("subprocess.Popen") as popen:
            for name, raw in (
                ("output/other.md", self.data),
                ("output/engineering/nested/handover.md", self.data),
                ("output/engineering/../handover.md", self.data),
                ("output/engineering/.git", self.data),
                (self.output, b"x" * 65_537),
            ):
                with self.subTest(name=name), self.assertRaises(EOSValidationError):
                    lease.launch({name: raw})
            popen.assert_not_called()
            self.assertEqual(list(lease.output_root.iterdir()), [])
        self.assert_source_unchanged()

    def test_revalidates_exact_request_and_refuses_input_drift_before_launch(self):
        with self.prepare() as lease, patch("subprocess.Popen") as popen:
            changed = deepcopy(self.request)
            changed["objective"] = "changed"
            with self.assertRaisesRegex(EOSValidationError, "request changed"):
                lease.revalidate(changed)
            (lease.workspace / "docs/selected.txt").write_bytes(b"changed")
            with self.assertRaisesRegex(EOSValidationError, "staged input changed"):
                lease.launch({self.output: self.data})
            popen.assert_not_called()
        self.assert_source_unchanged()

    def test_launch_rechecks_directory_after_authority_callback(self):
        with self.prepare() as lease, patch("subprocess.Popen") as popen:
            out = lease.output_root
            original = out.with_name("detached")

            def displace():
                out.rename(original)
                out.mkdir(mode=0o700)

            try:
                with self.assertRaisesRegex(EOSValidationError, "directory was displaced"):
                    lease.launch({self.output: self.data}, revalidate=displace)
                popen.assert_not_called()
                self.assertEqual(list(out.iterdir()), [])
                self.assertEqual(list(original.iterdir()), [])
            finally:
                out.rmdir()
                original.rename(out)
        self.assert_source_unchanged()

    def test_helper_refuses_replaced_cwd_in_final_launch_gap(self):
        popen = subprocess.Popen
        observed = []
        with self.prepare() as lease:
            workspace = lease.workspace
            detached = workspace.with_name("displaced")

            def displace(argv, **kwargs):
                workspace.rename(detached)
                workspace.mkdir(mode=0o700)
                return popen(argv, **kwargs)

            try:
                with patch("subprocess.Popen", side_effect=displace):
                    outcome = lease.launch({self.output: self.data}, after_run=lambda: observed.append("after"))
                self.assertTrue(outcome["started"])
                self.assertNotEqual(outcome["returncode"], 0)
                self.assertEqual(observed, ["after"])
                self.assertIn(b"fixture cwd changed", outcome["stderr_path"].read_bytes())
                with self.assertRaisesRegex(EOSValidationError, "stopped fixture"):
                    lease.collect(self.output)
                self.assertEqual(list(workspace.iterdir()), [])
                self.assertEqual(list((detached / "output/engineering").iterdir()), [])
            finally:
                workspace.rmdir()
                detached.rename(workspace)
        self.assert_source_unchanged()

    def test_cleanup_refuses_a_replacement_namespace(self):
        namespace = detached = None
        try:
            with self.assertRaisesRegex(EOSValidationError, "cannot be safely cleaned"), self.prepare() as lease:
                namespace = lease.workspace.parent
                detached = namespace.with_name(namespace.name + "-detached")
                namespace.rename(detached)
                namespace.mkdir(mode=0o700)
                (namespace / "replacement.txt").write_bytes(b"external to the lease")
            self.assertEqual((namespace / "replacement.txt").read_bytes(), b"external to the lease")
            self.assertEqual((detached / "work/docs/selected.txt").read_bytes(), b"selected fixture bytes")
        finally:
            if namespace is not None and (namespace / "replacement.txt").exists():
                (namespace / "replacement.txt").unlink()
                namespace.rmdir()
            if detached is not None and detached.exists():
                # Only the test owns both names and knows where the original moved.
                from shutil import rmtree
                rmtree(detached)
        self.assert_source_unchanged()

    def test_collection_refuses_symlinks_hardlinks_extra_files_and_replaced_bytes(self):
        for change in ("symlink", "hardlink", "extra", "same-bytes", "drift", "displacement"):
            with self.subTest(change=change), self.prepare() as lease:
                self.assertEqual(lease.launch({self.output: self.data})["returncode"], 0)
                output = lease.workspace / self.output
                if change == "extra":
                    output.with_name("stray.txt").write_bytes(b"unassigned")
                elif change == "displacement":
                    directory = output.parent
                    detached = directory.with_name("detached")
                    directory.rename(detached)
                    directory.mkdir(mode=0o700)
                    try:
                        with self.assertRaisesRegex(EOSValidationError, "directory was displaced"):
                            lease.collect(self.output)
                    finally:
                        directory.rmdir()
                        detached.rename(directory)
                    continue
                else:
                    output.unlink()
                    if change == "symlink":
                        output.symlink_to(self.sentinel)
                    elif change == "hardlink":
                        os.link(self.sentinel, output)
                    else:
                        output.write_bytes(self.data if change == "same-bytes" else b"different")
                with self.assertRaises(EOSValidationError):
                    lease.collect(self.output)
        self.assert_source_unchanged()

    def test_refused_launch_callback_leaves_no_collectable_output_or_retry(self):
        def refuse():
            raise EOSValidationError("fresh check refused", "denied")

        observed = []
        with self.prepare() as lease, patch("subprocess.Popen") as popen:
            with self.assertRaisesRegex(EOSValidationError, "fresh check refused"):
                lease.launch({self.output: self.data}, revalidate=refuse, after_run=lambda: observed.append(True))
            with self.assertRaisesRegex(EOSValidationError, "stopped fixture"):
                lease.collect(self.output)
            with self.assertRaisesRegex(EOSValidationError, "already been attempted"):
                lease.launch({self.output: self.data})
            popen.assert_not_called()
            self.assertEqual(observed, [])
        self.assert_source_unchanged()

    def test_after_run_precedes_output_inventory_refusal(self):
        observed = []
        with self.prepare() as lease:
            def observe_after():
                self.assertEqual((lease.workspace / self.output).read_bytes(), self.data)
                observed.append("after")
                (lease.output_root / "stray.txt").write_bytes(b"unassigned")

            with self.assertRaisesRegex(EOSValidationError, "inventory differs"):
                lease.launch({self.output: self.data}, revalidate=lambda: observed.append("before"),
                             after_run=observe_after)
            self.assertEqual(observed, ["before", "after"])
            with self.assertRaisesRegex(EOSValidationError, "stopped fixture"):
                lease.collect(self.output)
        self.assert_source_unchanged()
