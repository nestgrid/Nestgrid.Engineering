"""Disposable worker staging fixtures with no provider or controller calls."""

from copy import deepcopy
import hashlib
import os
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from eos.runtime.adapters import codex_worker_staging
from eos.runtime.adapters.codex import CodexAdapter
from eos.runtime.adapters.codex_worker_staging import prepare_worker_inputs
from tests.test_codex_adapter import request_fixture


class CodexWorkerStagingTests(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(TemporaryDirectory(prefix="eos-worker-staging-"))).resolve()
        self.source = self.base / "source"
        self.workspace = self.base / "worker"
        self.controller = self.base / "controller"
        self.home = self.base / "home"
        for path in (self.workspace, self.controller, self.home):
            path.mkdir(mode=0o700)
        self.enterContext(patch.dict(os.environ, {"HOME": str(self.home)}))
        self.enterContext(patch("subprocess.Popen", side_effect=AssertionError("No process launch")))
        self.enterContext(patch("socket.socket", side_effect=AssertionError("No network")))
        self.guide = Path("docs/Local EOS CLI Guide.md")
        self.evidence = Path("docs/evidence/recovery.json")
        self.output = Path("artifacts/first-controlled/engineering")
        self.files = {
            self.guide: b"# Local EOS CLI guide\r\n",
            self.evidence: b'{"recovery":"fixture"}\n',
        }
        self.sentinels = {
            self.source / self.output / "previous.md": b"original output",
            self.source / "docs/unselected.md": b"unselected fixture",
            self.source / "fixture/approval.md": b"protected authority fixture",
            self.controller / "protected": b"controller fixture",
            self.home / ".codex/auth.json": b"inert ambient sentinel",
        }
        for path, value in ({self.source / p: v for p, v in self.files.items()} | self.sentinels).items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value)
        self.request = request_fixture()
        self.request["objective"] = "Draft the first-use and stopped-controller recovery amendment."
        self.request = self.grant(
            read_roots=[str(self.source / p) for p in self.files],
            write_roots=[str(self.source / self.output)],
            protected_paths=[str(self.controller), str(self.source / "fixture/approval.md")],
            actions=["inspect", "write-assigned-output", "run-local-check"], tools=["command"])

    def grant(self, **fields):
        request = deepcopy(self.request)
        request["grant"].update(fields)
        request["envelope"]["grant_sha256"] = digest(request["grant"])
        return request

    def prepare(self, request=None, **overrides):
        paths = {"source": self.source, "workspace": self.workspace, "controller": self.controller}
        return prepare_worker_inputs(self.request if request is None else request, **(paths | overrides))

    def assert_preserved(self):
        for path, contents in self.sentinels.items():
            self.assertEqual(path.read_bytes(), contents)

    def test_fixed_plan_seals_only_explicit_bytes_and_leaves_workspace_empty(self):
        open_file = os.open

        def read_only(path, flags, *args, **kwargs):
            self.assertFalse(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
            return open_file(path, flags, *args, **kwargs)

        with patch.object(os, "open", side_effect=read_only), patch.object(
            os, "mkdir", side_effect=AssertionError("Preparation must be read-only")
        ):
            plan = self.prepare(source=str(self.source), workspace=str(self.workspace))
            self.assertIsNone(plan.revalidate(self.request))
        policy = CodexAdapter().worker_configuration(
            self.request, source=self.source, workspace=self.workspace, controller=self.controller)
        self.assertEqual(plan.policy_sha256, digest(policy))
        self.assertEqual(plan.request_sha256, digest(self.request))
        self.assertEqual(dict(plan.input_bytes), self.files)
        self.assertEqual(dict(plan.input_seals), {p: hashlib.sha256(v).hexdigest() for p, v in self.files.items()})
        rules = policy["permissions"]["eos-worker"]["filesystem"]
        self.assertEqual({p for p, mode in rules.items() if mode == "read"},
                         {":minimal", *(str(self.workspace / p) for p in self.files)})
        self.assertEqual({p for p, mode in rules.items() if mode == "write"}, {str(plan.output_root)})
        for path in (self.source, self.controller, self.workspace / "fixture/approval.md"):
            self.assertEqual(rules[str(path)], "deny")
        for path, value in self.files.items():
            self.assertEqual((self.source / path).read_bytes(), value)
        self.assertEqual(plan.output_root, self.workspace / self.output)
        self.assertFalse(plan.output_root.exists())
        self.assertEqual(list(self.workspace.iterdir()), [])
        self.assert_preserved()

    def test_refuses_broad_missing_linked_alias_and_ambient_inputs_before_writes(self):
        symlink = self.source / "docs/linked.md"
        symlink.symlink_to(self.controller / "protected")
        (self.source / "outside").symlink_to(self.controller, target_is_directory=True)
        hardlink = self.source / "docs/hardlinked.md"
        os.link(self.controller / "protected", hardlink)
        fifo = self.source / "docs/fifo"
        os.mkfifo(fifo)
        for name in ("docs/.env", "docs/AUTH.JSON", "docs/AGENTS.md", "docs/inert.pem"):
            (self.source / name).write_text("inert sentinel")
        for name in ("docs", "docs/missing.md", "docs/linked.md", "outside/protected", "docs/hardlinked.md",
                     "docs/fifo", str(self.guide).lower(), "fixture/approval.md", "docs/.env",
                     "docs/AUTH.JSON", "docs/AGENTS.md", "docs/inert.pem", "../controller/protected",
                     "docs/.CoDeX/auth.json"):
            with self.subTest(name=name), self.assertRaises(EOSValidationError):
                self.prepare(self.grant(read_roots=[str(self.source / self.guide), str(self.source / name)]))
            self.assertEqual(list(self.workspace.iterdir()), [])
        self.assert_preserved()

    def test_refuses_extra_or_unsafe_outputs_and_mismatched_requests(self):
        file_output = self.source / "artifacts/file.md"
        file_output.write_text("original")
        for outputs in ([], [str(self.source / self.output), str(self.source / "other")],
                        [str(file_output)], [str(self.source / "artifacts/.git")],
                        [str(self.source / "Docs/other")], [str(self.source / "docs")]):
            with self.subTest(outputs=outputs), self.assertRaises(EOSValidationError):
                self.prepare(self.grant(write_roots=outputs))
            self.assertEqual(list(self.workspace.iterdir()), [])
        with self.assertRaisesRegex(EOSValidationError, "authority references differ"):
            self.prepare(self.request | {"input_refs": []})
        with self.assertRaisesRegex(EOSValidationError, "pinned authority"):
            self.prepare(self.grant(read_roots=[str(self.source / "fixture/approval.md")],
                                  protected_paths=[str(self.controller)]))
        self.assertEqual(file_output.read_text(), "original")
        self.assertEqual(list(self.workspace.iterdir()), [])
        self.assert_preserved()

    def test_refuses_unsafe_or_nonempty_workspace_without_overwriting(self):
        alias = self.base / "alias"
        alias.symlink_to(self.workspace, target_is_directory=True)
        empty_home = self.base / "empty-home"
        empty_home.mkdir(mode=0o700)
        with patch.dict(os.environ, {"HOME": str(empty_home)}):
            for workspace in (self.source, self.controller, alias, empty_home, self.base / "missing"):
                with self.subTest(workspace=workspace), self.assertRaises(EOSValidationError):
                    self.prepare(workspace=workspace)
        self.workspace.chmod(0o755)
        with self.assertRaises(EOSValidationError):
            self.prepare()
        self.workspace.chmod(0o700)
        existing = self.workspace / "preexisting"
        existing.write_bytes(b"keep")
        with self.assertRaisesRegex(EOSValidationError, "workspace must be empty"):
            self.prepare()
        self.assertEqual(list(self.workspace.iterdir()), [existing])
        self.assertEqual(existing.read_bytes(), b"keep")
        self.assert_preserved()

    def test_revalidation_refuses_drift_in_request_policy_source_and_workspace(self):
        plan = self.prepare()
        with self.assertRaisesRegex(EOSValidationError, "request changed"):
            plan.revalidate(self.request | {"objective": "Different assignment"})
        config = CodexAdapter().worker_configuration(
            self.request, source=self.source, workspace=self.workspace, controller=self.controller)
        config["features"]["web_search"] = True
        with patch("eos.runtime.adapters.codex_worker_staging.worker_configuration", return_value=config):
            with self.assertRaisesRegex(EOSValidationError, "policy changed"):
                plan.revalidate(self.request)
        source = self.source / self.guide
        source.write_bytes(b"drift")
        with self.assertRaisesRegex(EOSValidationError, "input seal changed"):
            plan.revalidate(self.request)
        self.assertEqual(source.read_bytes(), b"drift")
        self.assertEqual(dict(plan.input_bytes), self.files)
        source.write_bytes(self.files[self.guide])
        extra = self.workspace / "stray"
        extra.write_text("extra")
        with self.assertRaisesRegex(EOSValidationError, "workspace must be empty"):
            plan.revalidate(self.request)
        self.assertEqual(extra.read_text(), "extra")
        self.assert_preserved()

    def test_policy_with_additional_permission_or_missing_deny_refuses_before_writes(self):
        for path, mode in ((self.workspace / "extra", "read"), (self.controller, None)):
            config = CodexAdapter().worker_configuration(
                self.request, source=self.source, workspace=self.workspace, controller=self.controller)
            rules = config["permissions"]["eos-worker"]["filesystem"]
            if mode:
                rules[str(path)] = mode
            else:
                del rules[str(path)]
            with self.subTest(path=path), patch(
                "eos.runtime.adapters.codex_worker_staging.worker_configuration", return_value=config
            ):
                with self.assertRaisesRegex(EOSValidationError, "differ from the compiled policy"):
                    self.prepare()
        self.assertEqual(list(self.workspace.iterdir()), [])
        self.assert_preserved()

    def test_absent_original_output_and_replaced_workspace(self):
        output = self.source / "new-parent/output"
        request = self.grant(write_roots=[str(output)])
        plan = self.prepare(request)
        self.assertFalse(plan.output_root.exists())
        self.assertFalse(output.parent.exists())
        previous = self.workspace.rename(self.base / "original-worker")
        copytree(previous, self.workspace)
        with self.assertRaisesRegex(EOSValidationError, "workspace changed"):
            plan.revalidate(request)
        self.assert_preserved()

    def test_output_parent_displacement_and_intermediate_symlink_during_preparation(self):
        read = codex_worker_staging._read
        parent = self.workspace / self.output.parent
        displaced = self.base / "displaced-output-parent"

        for substitute_link in (False, True):
            def displace(root_fd, path):
                if not displaced.exists():
                    # Inject after the initial empty-workspace check, where
                    # the old implementation would proceed to materialise.
                    parent.mkdir(parents=True)
                    parent.rename(displaced)
                    if substitute_link:
                        parent.symlink_to(displaced, target_is_directory=True)
                return read(root_fd, path)

            with self.subTest(substitute_link=substitute_link), patch.object(
                codex_worker_staging, "_read", side_effect=displace
            ), self.assertRaisesRegex(EOSValidationError, "workspace must be empty"):
                self.prepare()
            self.assertEqual(list(displaced.iterdir()), [])
            if substitute_link:
                self.assertEqual(parent.readlink(), displaced)
                parent.unlink()
            else:
                self.assertFalse(parent.exists())
            self.assertEqual(list(parent.parent.iterdir()), [])
            displaced.rmdir()
            parent.parent.rmdir()
        self.assert_preserved()

    def test_named_workspace_replacement_during_revalidation_refuses(self):
        plan = self.prepare()
        displaced = self.base / "displaced-workspace"
        unexpected = self.workspace / "unexpected"
        read = codex_worker_staging._read

        def replace(root_fd, path):
            if not displaced.exists():
                self.workspace.rename(displaced)
                self.workspace.mkdir(mode=0o700)
                unexpected.write_bytes(b"replacement")
            return read(root_fd, path)

        with patch.object(codex_worker_staging, "_read", side_effect=replace):
            with self.assertRaisesRegex(EOSValidationError, "workspace changed"):
                plan.revalidate(self.request)
        self.assertEqual(list(displaced.iterdir()), [])
        self.assertEqual(list(self.workspace.iterdir()), [unexpected])
        self.assertEqual(unexpected.read_bytes(), b"replacement")
        self.assert_preserved()
