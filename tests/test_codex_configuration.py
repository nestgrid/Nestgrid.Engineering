"""Configuration binding regressions; no provider, listener or native worker runs."""
from copy import deepcopy
import json
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import tomllib
import unittest

from eos.core.errors import EOSValidationError
from eos.runtime.adapters.codex_configuration import inline_arguments
from eos.runtime.adapters.codex_execution_configuration import check_exec_configuration, execution_argv, validate_local_binding
from eos.runtime.adapters.codex_execution_fixture import configuration


class CodexConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        (self.root / "controller/diagnostics").mkdir(parents=True)
        self.helper = self.root / "helper"; self.helper.write_bytes(b"Pinned synthetic helper; never execute")
        self.pin = hashlib.sha256(self.helper.read_bytes()).hexdigest()
        self.nonce = "a" * 32
        runtime = {"stdlib": "/synthetic/stdlib", "native_dependencies": {"/synthetic/python": []}}
        self.cfg = configuration(self.root, runtime, 12345, self.nonce)

    def test_complete_values_roundtrip_without_shell_or_profile_loading(self):
        values = {"model_provider": "eos_fixture", "permissions": {"eos-fixture": {"filesystem": {
            '/with spaces/"quoted"/$(literal)': "read", ":root": "deny"}, "network": {"enabled": False}}},
            "features": {"hooks": False}, "notify": [], "model": "unicode-é\nvalue"}
        args = inline_arguments(values)
        result = {}
        for index in range(0, len(args), 2):
            self.assertEqual(args[index], "-c")
            result.update(tomllib.loads(args[index+1]))
        self.assertEqual(result, values)
        self.assertEqual(args, inline_arguments(dict(reversed(list(values.items())))))
        self.assertNotIn("--profile", args)

    def test_invalid_roots_values_and_auth_material_are_refused(self):
        for value in ({}, {"--search": True}, {"model.provider": "bad"}, {"model": None},
                      {"model": float("nan")}, {"api_key": "never-expose"},
                      {"model_providers": {"x": {"experimental_bearer_token": "never-expose"}}},
                      {"model_providers": {"x": {"http_headers": {"x": "never-expose"}}}}):
            with self.subTest(value=value), self.assertRaises(EOSValidationError) as raised:
                inline_arguments(value)
            self.assertNotIn("never-expose", str(raised.exception))

    def test_exact_loopback_and_rejected_openai_route_are_required(self):
        validate_local_binding(self.cfg, 12345, self.nonce)
        mutations = (
            lambda c: c.update(model_provider="openai"),
            lambda c: c.update(openai_base_url="https://api.openai.com/v1"),
            lambda c: c.update(openai_base_url=c["model_providers"]["eos_fixture"]["base_url"]),
            lambda c: c["model_providers"]["eos_fixture"].update(base_url="http://localhost:12345/" + self.nonce + "/v1"),
            lambda c: c["model_providers"]["eos_fixture"].update(base_url="http://user@127.0.0.1:12345/" + self.nonce + "/v1"),
            lambda c: c["model_providers"]["eos_fixture"].update(base_url=c["model_providers"]["eos_fixture"]["base_url"] + "?redirect=outside"),
            lambda c: c["model_providers"]["eos_fixture"].update(requires_openai_auth=True),
            lambda c: c["model_providers"]["eos_fixture"].update(supports_websockets=True),
            lambda c: c["model_providers"]["eos_fixture"].update(stream_max_retries=1),
            lambda c: c["model_providers"]["eos_fixture"].update(env_key="UNAPPROVED_AUTH"),
            lambda c: c["model_providers"]["eos_fixture"].update(model_catalog_url="https://outside.invalid"),
            lambda c: c["model_providers"].update(other={}),
        )
        for mutate in mutations:
            value = deepcopy(self.cfg); mutate(value)
            with self.assertRaises(ValueError): validate_local_binding(value, 12345, self.nonce)
        for port, nonce in ((0, self.nonce), (True, self.nonce), (12345, "not-a-nonce")):
            with self.assertRaises(ValueError): validate_local_binding(self.cfg, port, nonce)

    def responses(self):
        # Exact retained diagnostics from the pinned actual exec validation path.
        return {
            "exec-config-provider": b"Error: Model provider `eos_preflight_missing_provider` not found\n",
            "exec-config-permission": b"Error: default_permissions refers to undefined profile `eos_preflight_missing_permission`\n",
            "exec-config-strict": b"Error loading config.toml: unknown configuration field `eos_fixture_unknown_control` in -c/--config override\n",
            "exec-config-ready": b"Reading prompt from stdin...\nNo prompt provided via stdin.\n",
        }

    def fake_run(self, corruption=None):
        self.calls = []
        def run(argv, root, name, **kwargs):
            self.calls.append((argv, name))
            self.assertNotIn("--", argv); self.assertNotIn("--profile", argv)
            self.assertIn("--ignore-user-config", argv); self.assertIn("--strict-config", argv)
            self.assertEqual(kwargs["env"], {"CODEX_HOME": "synthetic-private-home"})
            self.assertEqual(kwargs["timeout"], 15)
            code = 1; stdout = b""; stderr = self.responses()[name]
            if corruption == "success": code = 0
            if corruption == "thread": stdout = b'{"type":"thread.started"}\n'
            if corruption == "authentication": stderr = b"401 Unauthorized\n"
            if corruption == "wrong-stage": stderr = self.responses()["exec-config-ready"]
            if corruption == "partial": stderr = stderr.rstrip(b"\n")
            if corruption == "unexpected-warning": stderr += b"Unrecognised startup warning\n"
            for suffix, data in (("stdout", stdout), ("stderr", stderr)):
                (root / "controller/diagnostics" / (name + "." + suffix)).write_bytes(data)
            return code
        return run

    def test_actual_exec_probe_contract_has_no_prompt_and_exact_stage_outcomes(self):
        result = check_exec_configuration(self.helper, self.root, self.cfg,
            {"CODEX_HOME": "synthetic-private-home"}, self.fake_run(), expected_helper_sha256=self.pin)
        self.assertEqual(len(result["exec_configuration_checks"]), 4)
        self.assertEqual([name for _, name in self.calls], list(self.responses()))
        ready = self.calls[-1][0]
        self.assertEqual(ready, execution_argv(self.helper, self.root, self.cfg))
        actual = execution_argv(self.helper, self.root, self.cfg, prompt="fixed synthetic task")
        self.assertEqual(actual[:-2], ready)
        self.assertEqual(actual[-2:], ["--", "fixed synthetic task"])

    def test_unknown_nonzero_or_started_result_stops_before_remaining_checks(self):
        for corruption in ("success", "thread", "authentication", "wrong-stage", "partial", "unexpected-warning"):
            with self.subTest(corruption=corruption):
                with self.assertRaises(ValueError):
                    check_exec_configuration(self.helper, self.root, self.cfg,
                        {"CODEX_HOME": "synthetic-private-home"}, self.fake_run(corruption), expected_helper_sha256=self.pin)
                self.assertEqual(len(self.calls), 1)
                for file in (self.root / "controller/diagnostics").iterdir(): file.unlink()

    def test_changed_helper_or_attempt_replay_cannot_reach_a_process(self):
        self.helper.write_bytes(b"changed")
        run = self.fake_run()
        with self.assertRaises(ValueError):
            check_exec_configuration(self.helper, self.root, self.cfg, {}, run, expected_helper_sha256=self.pin)
        self.assertEqual(self.calls, [])
        self.helper.write_bytes(b"Pinned synthetic helper; never execute")
        check_exec_configuration(self.helper, self.root, self.cfg, {"CODEX_HOME": "synthetic-private-home"}, self.fake_run(), expected_helper_sha256=self.pin)
        with self.assertRaises(FileExistsError):
            check_exec_configuration(self.helper, self.root, self.cfg, {"CODEX_HOME": "synthetic-private-home"}, self.fake_run(), expected_helper_sha256=self.pin)
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
