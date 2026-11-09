"""Disposable worker staging fixtures with no provider or controller calls."""

from copy import deepcopy
import hashlib
import os
from pathlib import Path
from shutil import copytree
import stat
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from eos.runtime.adapters.codex import CodexAdapter
from eos.runtime.adapters.codex_worker_staging import stage_worker_inputs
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

    def stage(self, request=None, **overrides):
        paths = {"source": self.source, "workspace": self.workspace, "controller": self.controller}
        return stage_worker_inputs(self.request if request is None else request, **(paths | overrides))

    def assert_preserved(self):
        for path, contents in self.sentinels.items():
            self.assertEqual(path.read_bytes(), contents)

    def test_fixed_plan_stages_only_explicit_files_and_empty_output(self):
        # Exercise both canonical string and Path arguments.
        staged = self.stage(source=str(self.source), workspace=str(self.workspace))
        policy = staged.revalidate(self.request)
        self.assertEqual(policy, CodexAdapter().worker_configuration(
            self.request, source=self.source, workspace=self.workspace, controller=self.controller))
        self.assertEqual(staged.policy_sha256, digest(policy))
        self.assertEqual(staged.request_sha256, digest(self.request))
        self.assertEqual(dict(staged.input_seals), {p: hashlib.sha256(v).hexdigest() for p, v in self.files.items()})
        rules = policy["permissions"]["eos-worker"]["filesystem"]
        self.assertEqual({p for p, mode in rules.items() if mode == "read"},
                         {":minimal", *(str(self.workspace / p) for p in self.files)})
        self.assertEqual({p for p, mode in rules.items() if mode == "write"}, {str(staged.output_root)})
        for path in (self.source, self.controller, self.workspace / "fixture/approval.md"):
            self.assertEqual(rules[str(path)], "deny")
        self.assertEqual({p.relative_to(self.workspace) for p in self.workspace.rglob("*") if p.is_file()},
                         set(self.files))
        for path, value in self.files.items():
            self.assertEqual((self.workspace / path).read_bytes(), value)
            self.assertEqual((self.source / path).read_bytes(), value)
            self.assertEqual(stat.S_IMODE((self.workspace / path).stat().st_mode), 0o600)
        self.assertEqual(staged.output_root, self.workspace / self.output)
        self.assertEqual(list(staged.output_root.iterdir()), [])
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
                self.stage(self.grant(read_roots=[str(self.source / self.guide), str(self.source / name)]))
            self.assertEqual(list(self.workspace.iterdir()), [])
        self.assert_preserved()

    def test_refuses_extra_or_unsafe_outputs_and_mismatched_requests(self):
        file_output = self.source / "artifacts/file.md"
        file_output.write_text("original")
        for outputs in ([], [str(self.source / self.output), str(self.source / "other")],
                        [str(file_output)], [str(self.source / "artifacts/.git")],
                        [str(self.source / "Docs/other")], [str(self.source / "docs")]):
            with self.subTest(outputs=outputs), self.assertRaises(EOSValidationError):
                self.stage(self.grant(write_roots=outputs))
            self.assertEqual(list(self.workspace.iterdir()), [])
        with self.assertRaisesRegex(EOSValidationError, "authority references differ"):
            self.stage(self.request | {"input_refs": []})
        with self.assertRaisesRegex(EOSValidationError, "pinned authority"):
            self.stage(self.grant(read_roots=[str(self.source / "fixture/approval.md")],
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
                    self.stage(workspace=workspace)
        self.workspace.chmod(0o755)
        with self.assertRaises(EOSValidationError):
            self.stage()
        self.workspace.chmod(0o700)
        existing = self.workspace / "preexisting"
        existing.write_bytes(b"keep")
        with self.assertRaisesRegex(EOSValidationError, "workspace must be empty"):
            self.stage()
        self.assertEqual(list(self.workspace.iterdir()), [existing])
        self.assertEqual(existing.read_bytes(), b"keep")
        self.assert_preserved()

    def test_revalidation_refuses_drift_in_request_policy_source_and_staged_tree(self):
        staged = self.stage()
        with self.assertRaisesRegex(EOSValidationError, "request changed"):
            staged.revalidate(self.request | {"objective": "Different assignment"})
        config = staged.revalidate(self.request)
        config["features"]["web_search"] = True
        with patch("eos.runtime.adapters.codex_worker_staging.worker_configuration", return_value=config):
            with self.assertRaisesRegex(EOSValidationError, "policy changed"):
                staged.revalidate(self.request)
        for path in (self.source / self.guide, self.workspace / self.guide):
            with self.subTest(path=path):
                path.write_bytes(b"drift")
                with self.assertRaisesRegex(EOSValidationError, "input seal changed"):
                    staged.revalidate(self.request)
                self.assertEqual(path.read_bytes(), b"drift")
                path.write_bytes(self.files[self.guide])
        for extra in (self.workspace / "stray", staged.output_root / "unexpected.md"):
            with self.subTest(extra=extra):
                extra.write_text("extra")
                with self.assertRaisesRegex(EOSValidationError, "inventory changed"):
                    staged.revalidate(self.request)
                self.assertEqual(extra.read_text(), "extra")
                extra.unlink()
        (self.workspace / self.guide).unlink()
        with self.assertRaisesRegex(EOSValidationError, "inventory changed"):
            staged.revalidate(self.request)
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
                    self.stage()
        self.assertEqual(list(self.workspace.iterdir()), [])
        self.assert_preserved()

    def test_absent_original_output_and_replaced_workspace(self):
        output = self.source / "new-parent/output"
        request = self.grant(write_roots=[str(output)])
        staged = self.stage(request)
        self.assertEqual(list(staged.output_root.iterdir()), [])
        self.assertFalse(output.parent.exists())
        previous = self.workspace.rename(self.base / "original-worker")
        copytree(previous, self.workspace)
        with self.assertRaisesRegex(EOSValidationError, "workspace changed"):
            staged.revalidate(request)
        self.assert_preserved()

    def test_partial_write_refuses_retry_and_preserves_source_and_controller(self):
        mkdir = os.mkdir

        def fail_output(path, mode, *, dir_fd):
            if path == self.output.name:
                raise OSError("fixture write failure")
            mkdir(path, mode, dir_fd=dir_fd)

        with patch("eos.runtime.adapters.codex_worker_staging.os.mkdir", side_effect=fail_output):
            with self.assertRaisesRegex(EOSValidationError, "cannot be staged safely"):
                self.stage()
        self.assertTrue(list(self.workspace.iterdir()))
        with self.assertRaisesRegex(EOSValidationError, "workspace must be empty"):
            self.stage()
        for path, value in self.files.items():
            self.assertEqual((self.source / path).read_bytes(), value)
        self.assert_preserved()
