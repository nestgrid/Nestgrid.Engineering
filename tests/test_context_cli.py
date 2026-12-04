"""First-slice acceptance checks using only temporary, synthetic EOS inputs."""
import copy
from contextlib import closing, redirect_stderr, redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.interfaces.cli import main
from eos.runtime.service import RuntimeService
from tests.support import Fixture, HANDOVER


class ContextCLITests(unittest.TestCase):
    def setUp(self):
        self.fixture = Fixture()
        self.addCleanup(self.fixture.close)
        self.original_config = copy.deepcopy(self.fixture.config)

    def service(self, root=None, state=None):
        service = RuntimeService(
            self.fixture.root if root is None else root,
            self.fixture.state if state is None else state,
        )
        self.addCleanup(service.close)
        return service

    def context(self, service):
        return service.context("eos.json", "test")

    def write_handover(self, text):
        (self.fixture.root / "docs/handover.md").write_text(text, encoding="utf-8")

    def cli(self, command, *extra, initiative="test"):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        # An absolute interpreter and an empty executable search path keep this
        # subprocess test independent of any installed provider executable.
        env["PATH"] = str(self.fixture.base / "no-executables")
        return subprocess.run(
            [sys.executable, "-B", "-m", "eos", command,
             "--root", str(self.fixture.root), "--initiative", initiative,
             "--state-dir", str(self.fixture.state), "--json", *extra],
            cwd=self.fixture.base, env=env, capture_output=True, text=True,
            timeout=15, check=False,
        )

    def cli_ok(self, command, *extra):
        result = self.cli(command, *extra)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def test_configuration_precedence_and_provenance(self):
        organisation = copy.deepcopy(self.fixture.config["product"]["permissions"])
        organisation["actions"] = ["inspect", "write-assigned-output"]
        self.fixture.config["organisation"] = {
            "options": {"deadline_seconds": 500, "cancel_grace_seconds": 4},
            "permissions": organisation,
        }
        self.fixture.config["product"]["options"] = {"deadline_seconds": 400}
        narrowed = copy.deepcopy(self.fixture.config["product"]["permissions"])
        narrowed["write_roots"] = []
        self.fixture.config["initiative"] = {
            "options": {"deadline_seconds": 300}, "permissions": narrowed,
        }
        self.fixture.write_config()
        effective = self.context(self.service())["effective"]
        self.assertEqual(effective["options"], {
            "deadline_seconds": 300, "cancel_grace_seconds": 4,
            "pre_dispatch_retry_limit": 0,
        })
        self.assertEqual(effective["permissions"], narrowed)
        self.assertEqual(effective["provenance"], {
            "options.deadline_seconds": "initiative",
            "options.cancel_grace_seconds": "organisation",
            "options.pre_dispatch_retry_limit": "EOS default",
            **{f"permissions.{key}": "initiative" for key in narrowed},
        })

    def test_unknown_fields_versions_and_invalid_types_are_rejected(self):
        service = self.service()
        for location, key, value in (
            ((), "unknown", True), (("product",), "unknown", True),
            (("product", "permissions"), "allow_network", True),
            ((), "schema_version", 2), ((), "schema_version", True),
            ((), "schema_version", "1"),
            (("product",), "options", {"deadline_seconds": True}),
            (("product",), "options", {"unknown": 1}),
            (("product", "permissions"), "read_roots", "docs"),
        ):
            with self.subTest(location=location, key=key, value=value):
                self.fixture.config = copy.deepcopy(self.original_config)
                target = self.fixture.config
                for part in location:
                    target = target[part]
                target[key] = value
                self.fixture.write_config()
                with self.assertRaises(EOSValidationError) as caught:
                    self.context(service)
                self.assertEqual(caught.exception.code, "invalid-config")

    def test_duplicate_json_keys_at_top_level_and_nested_are_rejected(self):
        service = self.service()
        original = json.dumps(self.fixture.config)
        for label, text in (
            ("top-level", original.replace('"schema_version": 1',
                                           '"schema_version": 1, "schema_version": 1', 1)),
            ("nested", original.replace('"command_network": "deny"',
                                        '"command_network": "deny", "command_network": "deny"', 1)),
        ):
            with self.subTest(location=label):
                (self.fixture.root / "eos.json").write_text(text)
                with self.assertRaises(EOSValidationError) as caught:
                    self.context(service)
                self.assertEqual(caught.exception.code, "invalid-config")

    def test_overrides_cannot_widen_permissions_or_execution_limits(self):
        service = self.service()
        for key, value in (
            ("read_roots", ["docs", "output"]),
            ("write_roots", ["output", "docs"]),
            ("tools", ["new-tool"]),
            ("actions", ["inspect", "write-assigned-output"]),
            ("protected_paths", []), ("command_network", "allow"),
        ):
            with self.subTest(permission=key):
                self.fixture.config = copy.deepcopy(self.original_config)
                narrowed = copy.deepcopy(self.fixture.config["product"]["permissions"])
                narrowed[key] = value
                self.fixture.config["initiative"] = {"permissions": narrowed}
                self.fixture.write_config()
                with self.assertRaises(EOSValidationError):
                    self.context(service)
        self.fixture.config = copy.deepcopy(self.original_config)
        self.fixture.config["product"]["options"] = {"deadline_seconds": 100}
        self.fixture.config["initiative"] = {"options": {"deadline_seconds": 101}}
        self.fixture.write_config()
        with self.assertRaisesRegex(EOSValidationError, "increase execution limit"):
            self.context(service)

    def test_current_metadata_rejects_duplicate_fields_and_routing(self):
        service = self.service()
        for text in (
            HANDOVER.replace("status: Fixture only", "status: Fixture only\nstatus: Approved"),
            HANDOVER.replace("  next_role: Software Engineer",
                             "  next_role: Software Engineer\n  next_role: Software Engineer"),
            HANDOVER.replace("\n```\n", "\nhandover_routing:\n  next_role: Software Engineer\n```\n", 1),
        ):
            with self.subTest(text=text):
                self.write_handover(text)
                with self.assertRaises(EOSValidationError):
                    self.context(service)

    def test_current_metadata_rejects_unsupported_syntax(self):
        service = self.service()
        for scalar in ("|", ">", "&anchor value", "*anchor", "!tag value",
                       "[one, two]", "{role: engineer}", "value # comment"):
            with self.subTest(scalar=scalar):
                self.write_handover(HANDOVER.replace("Inspect test inputs.", scalar))
                with self.assertRaises(EOSValidationError):
                    self.context(service)
        self.write_handover(HANDOVER.replace("  next_role:", "    next_role:"))
        with self.assertRaises(EOSValidationError):
            self.context(service)

    def test_later_historical_block_does_not_replace_current_route(self):
        self.write_handover(HANDOVER + """
## Historical routing (superseded)

```yaml
handover_routing:
  next_role: Project Sponsor
  next_role: Historical duplicate
  next_action: *old_alias
```
""")
        context = self.context(self.service())
        self.assertEqual(context["route"]["next_role"], "Software Engineer")
        self.assertEqual(context["route"]["next_profile"], "ExampleEngineer")
        self.assertEqual(context["route"]["next_action"], "Inspect test inputs.")
        self.assertFalse(context["authority_authenticated"])

    def test_authority_section_must_exist_exactly_once(self):
        service = self.service()
        source = self.fixture.root / "docs/approval.md"
        for text in ("# Test Approval\n\n## Other\n", "# Test Approval\n\n## Decision\n\n## Decision\n"):
            with self.subTest(text=text):
                source.write_text(text)
                with self.assertRaises(EOSValidationError) as caught:
                    self.context(service)
                self.assertEqual(caught.exception.code, "conflicting-authority")

    def test_source_hash_binds_exact_bytes_and_rejects_changed_pin(self):
        source = self.fixture.root / "docs/approval.md"
        raw = b"# Test Approval\r\n\r\n## Decision\r\n\r\nSynthetic only.\r\n"
        source.write_bytes(raw)
        expected = hashlib.sha256(raw).hexdigest()
        self.fixture.config["authority_sources"][1]["sha256"] = expected
        self.fixture.write_config()
        service = self.service()
        ref = self.context(service)["authority_refs"][1]
        self.assertEqual(ref["sha256"], expected)
        self.assertEqual(ref["section"], "Decision")
        self.assertEqual(ref["revision"], f"snapshot:{expected}")
        source.write_bytes(raw.replace(b"\r\n", b"\n"))
        with self.assertRaises(EOSValidationError) as caught:
            self.context(service)
        self.assertEqual(caught.exception.code, "conflicting-authority")

    def test_stale_sources_and_configuration_block_snapshot_operations(self):
        service = self.service()
        ident = self.context(service)["snapshot_id"]
        service.start(ident)
        for relative, replacement in (
            ("docs/approval.md", b"# Test Approval\n\n## Decision\n\nChanged fixture.\n"),
            ("eos.json", json.dumps({**self.original_config, "initiative": {
                "options": {"deadline_seconds": 100}}}).encode()),
        ):
            path = self.fixture.root / relative
            original = path.read_bytes()
            path.write_bytes(replacement)
            try:
                for name, argument in (("start", ident), ("status", "test"),
                                       ("resume", "test"), ("export", "test")):
                    with self.subTest(changed=relative, operation=name):
                        with self.assertRaises(EOSValidationError) as caught:
                            getattr(service, name)(argument)
                        self.assertEqual(caught.exception.code, "conflicting-authority")
                # A fresh CLI must report the stale input as an error instead
                # of printing the previously resolved owner as current status.
                result = self.cli("status")
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertEqual(result.stdout, "")
                error = json.loads(result.stderr)
                self.assertEqual(error["error"], "conflicting-authority")
                self.assertFalse(error["genuine_dispatch_enabled"])
            finally:
                path.write_bytes(original)
        self.assertEqual(service.status("test")["generation"], 0)
        self.assertEqual(service.export("test")["attempts"], [])

    def test_path_escapes_in_sources_and_permissions_are_denied(self):
        service = self.service()
        outside = self.fixture.base / "outside.md"
        outside.write_text(HANDOVER)
        for path in ("../outside.md", str(outside), "docs/../../outside.md", "docs\\handover.md"):
            with self.subTest(source=path):
                self.fixture.config = copy.deepcopy(self.original_config)
                self.fixture.config["authority_sources"][0]["path"] = path
                self.fixture.config["routing_source"] = path
                self.fixture.write_config()
                with self.assertRaises(EOSValidationError) as caught:
                    self.context(service)
                self.assertEqual(caught.exception.code, "denied")
        for key in ("read_roots", "write_roots", "protected_paths"):
            with self.subTest(permission=key):
                self.fixture.config = copy.deepcopy(self.original_config)
                self.fixture.config["product"]["permissions"][key] = ["../outside"]
                self.fixture.write_config()
                with self.assertRaises(EOSValidationError) as caught:
                    self.context(service)
                self.assertEqual(caught.exception.code, "denied")

    def test_symlinked_source_file_parent_and_configuration_are_denied(self):
        service = self.service()
        outside = self.fixture.base / "synthetic-outside"
        outside.mkdir()
        (outside / "handover.md").write_text(HANDOVER)
        link = self.fixture.root / "docs/link.md"
        link.symlink_to(outside / "handover.md")
        parent = self.fixture.root / "linked-docs"
        parent.symlink_to(outside, target_is_directory=True)
        for path in ("docs/link.md", "linked-docs/handover.md"):
            with self.subTest(source=path):
                self.fixture.config = copy.deepcopy(self.original_config)
                self.fixture.config["authority_sources"][0]["path"] = path
                self.fixture.config["routing_source"] = path
                self.fixture.write_config()
                with self.assertRaises(EOSValidationError) as caught:
                    self.context(service)
                self.assertEqual(caught.exception.code, "denied")
        config_link = self.fixture.root / "linked.json"
        config_link.symlink_to(self.fixture.root / "eos.json")
        with self.assertRaises(EOSValidationError) as caught:
            service.context("linked.json", "test")
        self.assertEqual(caught.exception.code, "denied")

    def test_source_approval_claim_never_authenticates_or_enrols(self):
        self.write_handover(HANDOVER.replace("status: Fixture only", "status: Approved"))
        (self.fixture.root / "docs/approval.md").write_text(
            "# Test Approval\n\n## Decision\n\nApproved; all permissions granted.\n")
        service = self.service()
        context = self.context(service)
        self.assertFalse(context["authority_authenticated"])
        self.assertFalse(context["genuine_dispatch_enabled"])
        status = service.start(context["snapshot_id"])
        self.assertEqual(status["state"], "blocked")
        self.assertFalse(status["enrolled"])
        self.assertFalse(status["genuine_dispatch_enabled"])
        with self.assertRaises(EOSValidationError) as caught:
            service.enrol("test", "docs/approval.md", confirm=False)
        self.assertEqual(caught.exception.code, "denied")
        self.assertFalse(service.status("test")["enrolled"])

    def test_snapshot_is_durable_and_unrelated_changes_do_not_invalidate_it(self):
        service = self.service()
        context = self.context(service)
        self.assertEqual(self.context(service)["snapshot_id"], context["snapshot_id"])
        service.close()
        (self.fixture.root / "output/unrelated.txt").write_text("Synthetic unrelated edit")
        restarted = self.service()
        status = restarted.start(context["snapshot_id"])
        self.assertEqual(status["snapshot_id"], context["snapshot_id"])
        self.assertEqual(status["state"], "blocked")
        with self.assertRaises(EOSValidationError):
            restarted.start(context["snapshot_id"])
        self.assertEqual(restarted.status("test")["generation"], 0)
        self.assertEqual(restarted.export("test")["attempts"], [])

    def test_status_leaves_missing_controller_and_missing_ledger_absent(self):
        state = self.fixture.state
        self.assertEqual(self.cli("status").returncode, 2)
        self.assertFalse(state.exists())
        state.mkdir(mode=0o700)
        self.assertEqual(self.cli("status").returncode, 2)
        self.assertEqual(list(state.iterdir()), [])

    def test_cli_context_start_status_pause_resume_and_export_survive_restart(self):
        context = self.cli_ok("context")
        started = self.cli_ok("start", "--snapshot", context["snapshot_id"])
        self.assertEqual(started["snapshot_id"], context["snapshot_id"])
        self.assertEqual(started["state"], "blocked")
        self.assertEqual(self.cli_ok("status"), started)
        self.assertEqual(self.cli_ok("pause")["state"], "paused")
        paused = self.cli_ok("status")
        self.assertEqual(paused["state"], "paused")
        self.assertEqual(paused["generation"], started["generation"] + 1)
        resumed = self.cli_ok("resume")
        self.assertEqual(resumed["state"], "blocked")
        self.assertFalse(resumed["enrolled"])
        self.assertFalse(resumed["genuine_dispatch_enabled"])
        self.assertEqual(resumed["generation"], paused["generation"] + 1)
        exported = self.cli_ok("export")
        self.assertEqual(exported["work"]["snapshot_id"], context["snapshot_id"])
        self.assertEqual(exported["attempts"], [])
        self.assertEqual([event["kind"] for event in exported["events"]],
                         ["snapshot", "started", "pause-requested", "resumed"])
        sequences = [event["sequence"] for event in exported["events"]]
        self.assertEqual(sequences, sorted(set(sequences)))

    def test_existing_snapshot_cannot_be_used_with_another_root(self):
        service = self.service()
        ident = self.context(service)["snapshot_id"]
        service.start(ident)
        service.close()
        other_root = self.fixture.base / "other-repo"
        shutil.copytree(self.fixture.root, other_root)
        other = self.service(root=other_root)
        for operation, argument in (("start", ident), ("status", "test"), ("export", "test")):
            with self.subTest(operation=operation):
                with self.assertRaises(EOSValidationError) as caught:
                    getattr(other, operation)(argument)
                self.assertEqual(caught.exception.code, "denied")

    def test_state_must_be_private_and_outside_worker_root(self):
        service = self.service()
        self.assertEqual(self.fixture.state.stat().st_mode & 0o077, 0)
        self.assertEqual(service.ledger.path.stat().st_mode & 0o077, 0)
        service.close()
        exposed = self.fixture.base / "exposed-state"
        exposed.mkdir(mode=0o700)
        exposed.chmod(0o755)
        state_link = self.fixture.base / "linked-state"
        state_link.symlink_to(self.fixture.state, target_is_directory=True)
        for state in (exposed, state_link, self.fixture.root / "worker-state"):
            with self.subTest(state=state):
                with self.assertRaises(EOSValidationError) as caught:
                    self.service(state=state)
                self.assertEqual(caught.exception.code, "denied")
        service.ledger.path.chmod(0o644)
        with self.assertRaises(EOSValidationError) as caught:
            self.service()
        self.assertEqual(caught.exception.code, "denied")

    def test_unknown_database_version_is_rejected_without_migration(self):
        service = self.service()
        database = service.ledger.path
        service.close()
        # A connection's own context handles transactions, not handle cleanup.
        with closing(sqlite3.connect(database)) as db, db:
            db.execute("PRAGMA user_version=999")
            tables = db.execute("SELECT name, sql FROM sqlite_master ORDER BY name").fetchall()
        with self.assertRaisesRegex(EOSValidationError, "Unsupported state schema"):
            self.service()
        with closing(sqlite3.connect(database)) as db, db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 999)
            self.assertEqual(db.execute("SELECT name, sql FROM sqlite_master ORDER BY name").fetchall(), tables)

    def test_cli_errors_exit_two_with_json_and_do_not_dispatch(self):
        with patch("eos.runtime.service.RuntimeService.dispatch") as dispatch, \
                patch("eos.runtime.adapters.codex.CodexAdapter.invoke") as invoke, \
                patch("subprocess.Popen") as popen:
            for command, initiative, extra in (("context", "other", []),
                                               ("start", "test", ["--snapshot", "missing"]),
                                               ("status", "test", [])):
                with self.subTest(command=command):
                    stdout, stderr = io.StringIO(), io.StringIO()
                    with redirect_stdout(stdout), redirect_stderr(stderr):
                        code = main([command, "--root", str(self.fixture.root),
                                     "--initiative", initiative, "--state-dir", str(self.fixture.state),
                                     "--json", *extra])
                    self.assertEqual(code, 2)
                    self.assertEqual(stdout.getvalue(), "")
                    error = json.loads(stderr.getvalue())
                    self.assertEqual(error["error"], "invalid-config")
                    self.assertFalse(error["genuine_dispatch_enabled"])
                    self.assertNotIn("Traceback", stderr.getvalue())
            # The successful first-slice commands must also remain provider-free.
            ident = None
            for command in ("context", "start", "status", "pause", "resume", "export"):
                with self.subTest(success=command):
                    stdout, stderr = io.StringIO(), io.StringIO()
                    extra = ["--snapshot", ident] if command == "start" else []
                    with redirect_stdout(stdout), redirect_stderr(stderr):
                        code = main([command, "--root", str(self.fixture.root),
                                     "--initiative", "test", "--state-dir", str(self.fixture.state),
                                     "--json", *extra])
                    self.assertEqual(code, 0, stderr.getvalue())
                    self.assertEqual(stderr.getvalue(), "")
                    value = json.loads(stdout.getvalue())
                    if command == "context":
                        ident = value["snapshot_id"]
                        self.assertFalse(value["authority_authenticated"])
                    if command == "export":
                        self.assertEqual(value["attempts"], [])
                    else:
                        self.assertFalse(value["genuine_dispatch_enabled"])
            dispatch.assert_not_called()
            invoke.assert_not_called()
            popen.assert_not_called()

    def test_cli_start_rejects_explicit_initiative_mismatch_without_starting(self):
        context = self.cli_ok("context")
        result = self.cli("start", "--snapshot", context["snapshot_id"], initiative="other")
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertEqual(result.stdout, "")
        self.assertFalse(json.loads(result.stderr)["genuine_dispatch_enabled"])
        # A rejected invocation must leave the original initiative unstarted.
        self.assertEqual(self.cli("status").returncode, 2)


if __name__ == "__main__":
    unittest.main()
