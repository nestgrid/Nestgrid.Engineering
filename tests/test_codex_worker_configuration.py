"""Production configuration planning through real Request and argv boundaries."""

from copy import deepcopy
import json
import unittest

from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from eos.runtime.adapters.codex import CodexAdapter
from eos.runtime.adapters.codex_configuration import toml_value
from eos.runtime.service import RuntimeService
from tests.support import Fixture, HANDOVER


class CodexWorkerConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()
        self.addCleanup(self.f.close)
        self.source = self.f.root.resolve()
        self.workspace = self.source.parent / "staged"
        self.workspace.mkdir(mode=0o700)
        self.adapter = CodexAdapter()
        self.f.config["product"]["permissions"].update(
            read_roots=["docs", "output"], protected_paths=["docs/approval.md", "output/prior"],
            actions=["inspect", "write-assigned-output", "run-local-check"], tools=["command"])
        self.f.config["edges"][0]["assignment"] = {
            "objective": "Draft the EOS operator recovery guide amendment from permitted evidence.",
            "output_schema_id": "eos-result-v1", "read_roots": ["docs/guide.md"], "write_roots": ["output/engineering"],
            "tools": ["command"], "actions": ["inspect", "write-assigned-output", "run-local-check"]}
        (self.source / "docs/handover.md").write_text(
            HANDOVER.replace("Fixture only, no real authority.", "None").replace("None in synthetic test.", "None"))
        (self.source / "docs/guide.md").write_text("# Operator guide fixture\n")
        self.f.write_config()
        self.service = RuntimeService(self.source, self.f.state)
        self.addCleanup(self.service.close)
        self.snapshot = self.service.context("eos.json", "test")["snapshot_id"]
        self.service.start(self.snapshot)
        self.service.enrol("test", "docs/approval.md", confirm=True)
        work = self.service.ledger.work("test")
        self.request = self.service.prepare_request("test", snapshot_id=self.snapshot, generation=work["generation"])

    def plan(self, request=None, **overrides):
        paths = {"source": self.source, "workspace": self.workspace, "controller": self.service.ledger.directory}
        return self.adapter.worker_configuration(request or self.request, **(paths | overrides))

    def change_grant(self, **fields):
        value = deepcopy(self.request)
        value["grant"].update(fields)
        value["envelope"]["grant_sha256"] = digest(value["grant"])
        return value

    def test_staged_paths_and_real_provider_defaults_flow_into_fixed_argv(self):
        before = self.service.ledger.export("test")
        config = self.plan()
        self.assertEqual(config["model_provider"], "openai")
        self.assertEqual(config["cli_auth_credentials_store"], "keyring")
        self.assertEqual(config["chatgpt_base_url"], "https://chatgpt.com/backend-api")
        self.assertNotIn("model_providers", config)
        self.assertEqual(config["shell_environment_policy"]["inherit"], "none")
        profile = config["permissions"]["eos-worker"]
        self.assertEqual(profile["network"], {"enabled": False})
        self.assertEqual(profile["filesystem"][":root"], "deny")
        self.assertEqual(profile["filesystem"][str(self.source)], "deny")
        self.assertEqual(profile["filesystem"][str(self.service.ledger.directory)], "deny")
        self.assertEqual(profile["filesystem"][str(self.workspace / "docs/guide.md")], "read")
        self.assertEqual(profile["filesystem"][str(self.workspace / "docs/approval.md")], "deny")
        self.assertEqual(profile["filesystem"][str(self.workspace / "output/prior")], "deny")
        self.assertEqual(profile["filesystem"][str(self.workspace / "output/engineering")], "write")
        self.assertNotIn(str(self.source / "output/engineering"), profile["filesystem"])
        self.assertEqual(list(self.workspace.iterdir()), [])

        policy = self.service.ledger.directory / "eos-worker.config.toml"
        policy.write_text("\n".join(json.dumps(k) + "=" + toml_value(v) for k, v in config.items()))
        schema = self.service.ledger.directory / "result-schema.json"
        schema.write_text("{}")
        adapter = CodexAdapter(schema_files={"eos-result-v1": schema})
        argv = adapter.build_argv(self.request, policy)
        self.assertEqual(argv[:4], ["codex", "exec", "--ignore-user-config", "--strict-config"])
        self.assertNotIn("--sandbox", argv)
        self.assertEqual(argv[-2:], ["--", self.request["objective"]])
        self.assertEqual(self.service.ledger.export("test"), before)

    def test_policy_plan_cannot_enable_shipped_dispatch(self):
        self.plan()
        with self.assertRaisesRegex(EOSValidationError, "controls are unverified"):
            self.service.execute("test", self.request)
        self.assertEqual(self.service.ledger.export("test")["attempts"], [])
        self.assertFalse(self.service.status("test")["genuine_dispatch_enabled"])

    def test_unsupported_tool_inventory_or_continuation_refuses(self):
        for tools in ([], ["command", "mcp"], ["browser"]):
            with self.subTest(tools=tools), self.assertRaisesRegex(EOSValidationError, "command-scoped"):
                self.plan(self.change_grant(tools=tools))
        with self.assertRaisesRegex(EOSValidationError, "command-scoped"):
            self.plan(self.request | {"continuation": {"adapter_id": "codex",
                                                     "session_id": "00000000-0000-0000-0000-000000000001"}})

    def test_conflicting_write_roots_refuse_before_configuration(self):
        for target in ("output", "output/PRIOR", "docs/approval.md", ".", ".git"):
            with self.subTest(target=target), self.assertRaises(EOSValidationError):
                self.plan(self.change_grant(write_roots=[str(self.source / target)]))
        with self.assertRaisesRegex(EOSValidationError, "outside the worker workspace"):
            self.plan(self.change_grant(protected_paths=[]))

    def test_read_roots_cannot_include_protected_resources_and_modes_cannot_overlap(self):
        with self.assertRaisesRegex(EOSValidationError, "protected resources"):
            self.plan(self.change_grant(read_roots=[str(self.source / "docs")]))
        with self.assertRaisesRegex(EOSValidationError, "read/write"):
            self.plan(self.change_grant(read_roots=[str(self.source / "output/Engineering")]))

    def test_reserved_aliases_refuse_in_scoped_request_and_worker_policy(self):
        (self.source / "docs/.CoDeX").mkdir()
        for field, relative in (("write_roots", "output/.GIT"), ("read_roots", "docs/.CoDeX")):
            with self.subTest(field=field):
                with self.assertRaisesRegex(EOSValidationError, "outside permitted EOS content"):
                    self.plan(self.change_grant(**{field: [str(self.source / relative)]}))
                config = deepcopy(self.f.config)
                config["edges"][0]["assignment"][field] = [relative]
                (self.source / "draft.json").write_text(json.dumps(config))
                service = RuntimeService(self.source, self.source.parent / ("alias-" + field))
                self.addCleanup(service.close)
                snapshot = service.context("draft.json", "test")["snapshot_id"]
                service.start(snapshot)
                service.enrol("test", "docs/approval.md", confirm=True)
                with self.assertRaisesRegex(EOSValidationError, "outside permitted EOS content"):
                    service.prepare_request("test", snapshot_id=snapshot, generation=1)
                self.assertEqual(service.ledger.export("test")["attempts"], [])
        self.assertFalse((self.source / "output/.GIT").exists())

    def test_draft_values_cannot_change_shared_configuration(self):
        config = self.plan()
        config["shell_environment_policy"]["set"]["LANG"] = "changed"
        self.assertEqual(self.plan()["shell_environment_policy"]["set"]["LANG"], "C")

    def test_workspace_must_be_separate_and_staged_paths_must_not_be_symlinks(self):
        with self.assertRaisesRegex(EOSValidationError, "must be separate"):
            self.plan(workspace=self.source)
        (self.workspace / "docs").symlink_to(self.source / "docs")
        with self.assertRaisesRegex(EOSValidationError, "canonical"):
            self.plan()
