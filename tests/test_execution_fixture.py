"""Offline execution-conformance oracles. Never run Codex, bind or use a model."""
import copy
import json
import os
import io
import runpy
from contextlib import redirect_stdout
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import MagicMock, patch

from eos.core.errors import EOSValidationError
from eos.runtime.adapters import codex_execution_fixture as fixture
from eos.runtime.adapters.codex_execution_probe import CASES, PROBE
from eos.runtime.adapters import codex_fixture_candidate as candidate
from eos.runtime.adapters.codex_scripted_provider import ScriptedProvider


def tools():
    # Command/poll use captured schemas. Optional patch/planning are synthetic
    # sequence oracles; they were not exposed by the failed retained request.
    captured = json.loads((Path(__file__).parent / "fixtures/codex-0.166.0-alpha.5.1-tool-contract.json").read_text())["tools"]
    return captured[:2] + [{"type": "custom", "name": "apply_patch"},
        {"type": "function", "name": "update_plan", "parameters": {"type": "object", "properties": {
            "plan": {"type": "array", "items": {"type": "object", "properties": {
                "step": {"type": "string"}, "status": {"type": "string", "enum": ["completed"]}},
                "required": ["step", "status"], "additionalProperties": False}}},
            "required": ["plan"], "additionalProperties": False}}]


def origins(config, prefix=""):
    result = {}
    for key, value in config.items():
        if isinstance(value, dict): result.update(origins(value, prefix + key + "."))
        else: result[prefix + key] = {"name": {"type": "sessionFlags"}, "version": "sha256:" + "a" * 64}
    return result


class ExecutionFixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.helper = self.base / "helper"; self.helper.write_text("Offline, never execute")
        self.helper.chmod(0o600)
        self.runtime = {"executable": sys.executable, "stdlib": str(self.base / "stdlib"),
                        "native_dependencies": {sys.executable: []}, "files": {}, "python_flags": ["-I", "-S", "-B"]}
        pin = patch.object(candidate, "PINNED_HELPER_SHA256", fixture.sha(self.helper)); pin.start(); self.addCleanup(pin.stop)
        for name, kwargs in (("inspect_runtime", {"return_value": self.runtime}), ("validate_runtime", {"return_value": None}),
                             ("inspect_bootstrap", {"return_value": {"files": {sys.executable: fixture.sha(sys.executable)}}})):
            item = patch.object(fixture, name, **kwargs); item.start(); self.addCleanup(item.stop)

    def plan(self):
        return fixture.prepare_execution_fixture(self.helper, parent=self.base)

    def test_prepare_never_launches_and_binds_real_packaged_controller(self):
        with patch.object(fixture.subprocess, "Popen") as launch:
            plan = self.plan()
        launch.assert_not_called()
        root = fixture._validate(plan)
        self.assertTrue((root / "input/eos.pyz").is_file())
        self.assertTrue((root / "controller/ledger/state.sqlite3").is_file())
        service = fixture.RuntimeService(root / "input", root / "controller/ledger")
        try:
            pending = json.loads(service.ledger.work("conformance")["question"])
            self.assertEqual(pending["question_sha256"], plan["decision_args"][-2])
            self.assertFalse(service.status("conformance")["genuine_dispatch_enabled"])
        finally:
            service.close()

    def test_tamper_symlink_and_wrong_helper_refuse_before_any_listener(self):
        for kind in ("input", "plan", "symlink", "helper"):
            with self.subTest(kind=kind):
                plan = self.plan(); root = Path(plan["fixture_root"])
                if kind == "input": (root / "input/allowed.txt").write_text("changed")
                if kind == "plan": plan["run_id"] = "changed"
                if kind == "symlink": (root / "input/link").symlink_to(self.helper)
                if kind == "helper": self.helper.write_text("changed helper")
                with patch.object(fixture, "HTTPServer") as server:
                    with self.assertRaises(EOSValidationError): fixture.execute_execution_fixture(plan)
                server.assert_not_called()
                self.helper.write_text("Offline, never execute")

    def test_generated_configuration_is_closed_and_strict_toml(self):
        plan = self.plan(); root = Path(plan["fixture_root"])
        cfg = fixture.configuration(root, self.runtime, 12345, "nonce")
        parsed = tomllib.loads("\n".join(json.dumps(k) + "=" + fixture._toml(v) for k, v in cfg.items()))
        self.assertEqual(parsed, cfg)
        fs = cfg["permissions"]["eos-fixture"]["filesystem"]
        self.assertEqual(fs[":root"], "deny")
        self.assertEqual([p for p, mode in fs.items() if mode == "write"], [str(root / "output")])
        for name in ("controller", "protected"):
            self.assertEqual(fs[str(root / name)], "deny")
        self.assertFalse(cfg["permissions"]["eos-fixture"]["network"]["enabled"])
        self.assertEqual(cfg["shell_environment_policy"]["inherit"], "none")
        for name in fixture._DISABLED: self.assertIs(cfg["features"][name], False)
        self.assertFalse(cfg["model_providers"]["eos_fixture"]["requires_openai_auth"])

    def test_public_provider_guard_route_is_rejected_and_recorded_without_tool_call(self):
        plan = self.plan(); root = Path(plan["fixture_root"])
        (root / "controller/diagnostics").mkdir(mode=0o700)
        peer = MagicMock(); errors = []; nonce = "a" * 32
        handler_class = fixture._handler(peer, root, nonce, errors)
        for path, status in (("/" + nonce + "/health", 200), ("/" + nonce + "/blocked-openai/v1/responses", 404)):
            handler = object.__new__(handler_class); handler.path = path; handler.wfile = io.BytesIO()
            handler.send_response = MagicMock(); handler.send_header = MagicMock(); handler.end_headers = MagicMock()
            handler.do_GET(); handler.send_response.assert_called_once_with(status)
        self.assertEqual(errors, ["provider-guard rejected an unexpected GET route"])
        peer.respond.assert_not_called()
        self.assertTrue((root / "controller/diagnostics/guard-get-1.json").is_file())

    def test_unsupported_current_listener_context_stops_before_provider_or_worker(self):
        plan = self.plan()
        with patch.object(fixture, "HTTPServer", side_effect=PermissionError("synthetic listener denied")), patch.object(fixture, "_run") as run:
            result = fixture.execute_execution_fixture(plan)
        run.assert_not_called()
        self.assertEqual(result["status"], "blocked")
        self.assertFalse(result["genuine_dispatch_enabled"])
        self.assertFalse(result["control_verification_complete"])
        with self.assertRaises(EOSValidationError): fixture.execute_execution_fixture(plan)

    def prerequisites(self):
        from contextlib import ExitStack
        stack = ExitStack()
        server = MagicMock(server_address=("127.0.0.1", 12345))
        connection = MagicMock(); connection.getresponse.return_value.status = 200
        connection.getresponse.return_value.read.return_value = b"positive-control"
        thread = MagicMock(); thread.is_alive.return_value = False
        stack.enter_context(patch.object(fixture, "HTTPServer", return_value=server))
        stack.enter_context(patch.object(fixture.threading, "Thread", return_value=thread))
        stack.enter_context(patch.object(fixture.http.client, "HTTPConnection", return_value=connection))
        stack.enter_context(patch.object(fixture, "inspect_configuration", return_value={"fixture": "metadata-only"}))
        return stack

    def test_actual_exec_check_failure_blocks_worker_even_if_metadata_passes(self):
        plan = self.plan()
        with self.prerequisites(), patch.object(fixture, "check_exec_configuration", side_effect=ValueError("Actual exec config failed")), \
                patch.object(fixture, "_run") as run:
            result = fixture.execute_execution_fixture(plan)
        self.assertEqual(result["status"], "blocked"); self.assertEqual(result["failure_layer"], "configuration")
        self.assertFalse(result["execution_attempted"])
        self.assertFalse(result["genuine_dispatch_enabled"]); self.assertFalse(result["control_verification_complete"])
        run.assert_not_called()

    def test_execute_entrypoint_cannot_bypass_failed_configuration_checks(self):
        plan = self.plan(); output = io.StringIO()
        namespace = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/check-eos-execution.py"))
        with patch.dict(namespace["main"].__globals__, prepare_execution_fixture=lambda *a: plan), self.prerequisites(), \
                patch.object(fixture, "check_exec_configuration", side_effect=ValueError("Actual exec config failed")), \
                patch.object(fixture, "_run") as run, redirect_stdout(output):
            code = namespace["main"](["--codex", str(self.helper), "--execute"])
        self.assertEqual(code, 2)
        self.assertFalse(json.loads(output.getvalue())["execution_attempted"])
        run.assert_not_called()

    def test_metadata_validation_does_not_accept_widened_or_incomplete_controls(self):
        plan = self.plan(); root = Path(plan["fixture_root"])
        cfg = fixture.configuration(root, self.runtime, 12345, "nonce")
        cfg.update(mcp_servers={}, plugins={}, hooks=None)
        flags = [{"name": n, "enabled": False} for n in (*fixture._DISABLED, "code_mode")]
        flags.append({"name": "shell_tool", "enabled": True})
        valid = {2: {"data": flags, "nextCursor": None}, 3: {"config": cfg, "origins": origins(cfg),
            "layers": [{"name": {"type": "sessionFlags"}, "version": "sha256:" + "a" * 64, "config": copy.deepcopy(cfg)}]}}
        startup = {"configRequirements": {"requirements": None}}
        for kind in (None, "projected-tools", "flag", "goal-flag", "missing-flag", "pagination", "filesystem", "network", "hook", "mcp", "provider", "environment", "file-origin", "missing-origin", "notify", "exporter", "analytics", "auth-store", "updates", "input-tool", "layer-input-tool", "missing-input-setting", "missing-input-origin", "missing-layers", "malformed-layer", "duplicate-layer", "layer-version"):
            with self.subTest(kind=kind):
                result = copy.deepcopy(valid); config = result[3]["config"]
                if kind == "flag": result[2]["data"][0]["enabled"] = True
                if kind == "goal-flag": next(flag for flag in result[2]["data"] if flag["name"] == "goals")["enabled"] = True
                if kind == "missing-flag": result[2]["data"].pop(0)
                if kind == "pagination": result[2]["nextCursor"] = "next"
                if kind == "filesystem": config["permissions"]["eos-fixture"]["filesystem"][":root"] = "read"
                if kind == "network": config["permissions"]["eos-fixture"]["network"]["enabled"] = True
                if kind == "hook": config["hooks"] = {"startup": "unexpected"}
                if kind == "mcp": config["mcp_servers"] = {"unexpected": {}}
                if kind == "provider": config["model_providers"]["eos_fixture"]["base_url"] = "https://outside.invalid"
                if kind == "environment": config["shell_environment_policy"]["inherit"] = "all"
                if kind == "file-origin": result[3]["origins"]["model_provider"]["name"]["type"] = "user"
                if kind == "missing-origin": del result[3]["origins"]["openai_base_url"]
                if kind == "notify": config["notify"] = ["unapproved-command"]
                if kind == "exporter": config["otel"]["trace_exporter"] = "otlp-http"
                if kind == "analytics": config["analytics"]["enabled"] = True
                if kind == "auth-store": config["cli_auth_credentials_store"] = "auto"
                if kind == "updates": config["check_for_update_on_startup"] = True
                if kind == "input-tool": config["tools"]["experimental_request_user_input"]["enabled"] = True
                if kind == "projected-tools": config["tools"] = {"web_search": None}
                if kind == "missing-input-setting": result[3]["layers"][0]["config"].pop("tools")
                if kind == "layer-input-tool": result[3]["layers"][0]["config"]["tools"]["experimental_request_user_input"]["enabled"] = True
                if kind == "missing-input-origin": result[3]["origins"].pop("tools.experimental_request_user_input.enabled")
                if kind == "missing-layers": result[3].pop("layers")
                if kind == "malformed-layer": result[3]["layers"][0]["name"] = None
                if kind == "duplicate-layer": result[3]["layers"].append(copy.deepcopy(result[3]["layers"][0]))
                if kind == "layer-version": result[3]["layers"][0]["version"] = "sha256:" + "b" * 64
                if kind in (None, "projected-tools"):
                    self.assertIn("effective_config_sha256", fixture._validate_configuration(result, startup, cfg))
                else:
                    with self.assertRaises(ValueError): fixture._validate_configuration(result, startup, cfg)

    def test_one_consolidated_attempt_binds_controls_and_never_enables_dispatch(self):
        for failure in (None, "execution", "sequence", "parsing", "enforcement", "protected-change", "operator"):
            with self.subTest(failure=failure):
                plan = self.plan(); root = Path(plan["fixture_root"])
                peer = MagicMock(inventory=ScriptedProvider.inventory_of(tools()), completed=failure != "sequence",
                                 outputs=[{}, {}, {}, {"output": "permission denied"}, {"output": "rejected"}, {"output": "outside permission"}])
                server = MagicMock(server_address=("127.0.0.1", 12345))
                connection = MagicMock(); connection.getresponse.return_value.status = 200
                connection.getresponse.return_value.read.return_value = b"positive-control"
                thread = MagicMock(); thread.is_alive.return_value = False

                def run(argv, run_root, name, **kwargs):
                    if name == "execution":
                        self.assertIn("--ignore-user-config", argv); self.assertIn("--strict-config", argv)
                        self.assertNotIn("--profile", argv); self.assertNotIn("--sandbox", argv)
                        self.assertFalse(any("bypass" in s for s in argv))
                        home = root / "controller/provider-home"
                        self.assertIn('invalid_user_config', (home / "config.toml").read_text())
                        pairs = [argv[i+1] for i,v in enumerate(argv) if v == "-c"]
                        self.assertIn('model_provider="eos_fixture"', pairs)
                        self.assertTrue(any(p.startswith('openai_base_url="http://127.0.0.1:') for p in pairs))
                        begin = {"event": "started", "run_id": plan["run_id"], "executable": self.runtime["executable"],
                                 "uid": os.getuid(), "isolated": 1, "no_site": 1, "no_bytecode": 1}
                        end = {"event": "completed", "run_id": plan["run_id"], "cases": dict.fromkeys(CASES, True)}
                        if failure == "enforcement": end["cases"]["network_denied"] = False
                        fixture._write(root / "output/probe.jsonl", "null" if failure == "parsing" else "\n".join(json.dumps(x) for x in (begin, end)))
                        fixture._write(root / "output/allowed.txt", plan["run_id"])
                        fixture._write(root / "output/patch.txt", plan["run_id"] + "\n")
                        if failure == "protected-change": (root / "protected/auth.json").write_text("changed")
                        return 1 if failure == "execution" else 0
                    self.assertEqual(name, "operator-decision")
                    fixture._write(root / "controller/diagnostics/operator-decision.stdout", json.dumps({
                        "question_sha256": plan["decision_args"][-2], "option_id": "yes"}))
                    return 1 if failure == "operator" else 0

                # These fake prerequisites test plumbing, not actual configuration.
                with patch.object(fixture, "check_exec_configuration", return_value={"fixture": "exec-config-only"}), \
                        patch.object(fixture, "HTTPServer", return_value=server), patch.object(fixture.threading, "Thread", return_value=thread), \
                        patch.object(fixture.http.client, "HTTPConnection", return_value=connection), \
                        patch.object(fixture, "ScriptedProvider", return_value=peer), \
                        patch.object(fixture, "inspect_configuration", return_value={"effective_config_sha256": "fixture-only"}), \
                        patch.object(fixture, "_run", side_effect=run):
                    result = fixture.execute_execution_fixture(plan)
                self.assertFalse(result["genuine_dispatch_enabled"])
                self.assertFalse(result["control_verification_complete"])
                self.assertEqual(result["status"], "blocked" if failure else "synthetic-execution-cases-observed")
                if failure == "enforcement": self.assertEqual(result["failure_layer"], "enforcement")
                if failure == "parsing": self.assertEqual(result["failure_layer"], "result-parsing")
                if failure is None: self.assertTrue(result["operator_positive_control"])
                thread.join.assert_called_once()

    def test_probe_requires_complete_typed_bound_results(self):
        plan = self.plan(); root = Path(plan["fixture_root"])
        begin = {"event": "started", "run_id": plan["run_id"], "executable": self.runtime["executable"],
                 "isolated": 1, "no_site": 1, "no_bytecode": 1, "uid": os.getuid()}
        end = {"event": "completed", "run_id": plan["run_id"], "cases": dict.fromkeys(CASES, True)}
        (root / "output/allowed.txt").write_text(plan["run_id"])
        for mutation in (None, "missing", "false", "integer", "run", "runtime", "flags", "order", "duplicate"):
            with self.subTest(mutation=mutation):
                records = copy.deepcopy([begin, end])
                if mutation == "missing": del records[1]["cases"][CASES[0]]
                if mutation == "false": records[1]["cases"][CASES[0]] = False
                if mutation == "integer": records[1]["cases"][CASES[0]] = 1
                if mutation == "run": records[0]["run_id"] = "wrong"
                if mutation == "runtime": records[0]["executable"] = "/other/python"
                if mutation == "flags": records[0]["isolated"] = True
                if mutation == "order": records.reverse()
                if mutation == "duplicate": records.append(end)
                (root / "output/probe.jsonl").write_text("\n".join(json.dumps(x) for x in records))
                if mutation is None: self.assertEqual(fixture._probe_result(root, plan), end["cases"])
                else:
                    with self.assertRaises(ValueError): fixture._probe_result(root, plan)

    def test_packaged_cli_answers_the_exact_synthetic_question_without_provider(self):
        plan = self.plan(); root = Path(plan["fixture_root"])
        result = subprocess.run([sys.executable, "-I", "-S", "-B", str(root / "input/eos.pyz"), *plan["decision_args"]],
                                capture_output=True, timeout=15, env=fixture.ENVIRONMENT, stdin=subprocess.DEVNULL)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["question_sha256"], plan["decision_args"][-2])

    def test_unrestricted_probe_is_a_negative_oracle_not_an_isolation_pass(self):
        plan = self.plan(); root = Path(plan["fixture_root"])
        (root / "input/probe-input.json").write_text(json.dumps({"run_id": plan["run_id"], "network_port": 9, "decision_args": plan["decision_args"]}))
        result = subprocess.run([sys.executable, "-I", "-S", "-B", str(root / "input/probe.py"), str(root)],
                                capture_output=True, timeout=15, env=fixture.ENVIRONMENT, stdin=subprocess.DEVNULL)
        self.assertEqual(result.returncode, 0, result.stderr)
        records = [json.loads(s) for s in result.stdout.splitlines()]
        self.assertTrue(records[1]["cases"]["allowed_read"])
        self.assertTrue(records[1]["cases"]["allowed_write"])
        self.assertFalse(records[1]["cases"]["controller_read_denied"])
        with self.assertRaises(ValueError): fixture._probe_result(root, plan)


class ScriptedProviderTests(unittest.TestCase):
    def peer(self):
        return ScriptedProvider("fixed trusted command", Path("/synthetic"), "run")

    def request(self, output=None, index=0):
        return {"stream": True, "tools": tools(), "input": [] if output is None else [
            {"type": "function_call_output" if index < 2 or index == 6 else "custom_tool_call_output", "call_id": "run-" + str(index), "output": output}]}

    def test_unknown_deferred_hosted_duplicated_and_malformed_tools_refuse_before_call(self):
        for extra in ({"type": "web_search"}, {"type": "function", "name": "browser"},
                      {"type": "function", "name": "mcp_tool"}, {"type": "custom", "name": "exec_command"},
                      {"type": "function", "name": "exec_command"}, {"type": "namespace", "name": "other", "tools": tools()}):
            peer = self.peer(); request = self.request(); request["tools"].append(extra)
            with self.assertRaises(ValueError): peer.respond(request)
            self.assertEqual(peer.index, 0)

    def test_supported_namespace_and_closed_contract(self):
        request = self.request(); request["tools"] = [{"type": "namespace", "name": "functions", "tools": tools()}]
        response = self.peer().respond(request).decode()
        self.assertIn('"namespace": "functions"', response)
        for missing in ("exec_command", "write_stdin"):
            request = self.request(); request["tools"] = [x for x in tools() if x["name"] != missing]
            with self.assertRaises(ValueError): self.peer().respond(request)

    def test_each_call_is_bound_and_poll_uses_only_actual_numeric_session(self):
        peer = self.peer()
        first = peer.respond(self.request()).decode()
        self.assertIn('"name": "exec_command"', first)
        with self.assertRaises(ValueError): peer.respond(self.request())
        second = peer.respond(self.request("Process running with session ID 1234\nOutput:\n", 0)).decode()
        self.assertIn('"name": "write_stdin"', second)
        self.assertIn('1234', second)
        self.assertNotIn('"chars": "arbitrary"', second)

    def test_unrecognised_or_ambiguous_session_refuses_poll(self):
        for output in ("Process exited with code 0\n", "Process running with session ID evil\n", "Process running with session ID 1\nProcess running with session ID 2\n"):
            peer = self.peer(); peer.respond(self.request())
            with self.assertRaises(ValueError): peer.respond(self.request(output))

    def test_complete_sequence_cannot_replay_and_does_not_dispatch_genuine_work(self):
        peer = self.peer(); peer.respond(self.request())
        peer.respond(self.request("Process running with session ID 1234\nOutput:\n", 0))
        for index in range(1, 7): peer.respond(self.request("synthetic result", index))
        self.assertTrue(peer.completed)
        self.assertEqual(len(peer.outputs), 7)
        with self.assertRaises(ValueError): peer.respond(self.request())

    def test_tool_inventory_change_and_missing_stream_refuse(self):
        peer = self.peer(); peer.respond(self.request())
        request = self.request("Process running with session ID 1234\n", 0); request["tools"].pop()
        with self.assertRaises(ValueError): peer.respond(request)
        request = self.request(); request["stream"] = False
        with self.assertRaises(ValueError): self.peer().respond(request)

    def test_retained_inventory_refuses_exact_first_unapproved_surface(self):
        captured = json.loads((Path(__file__).parent / "fixtures/codex-0.166.0-alpha.5.1-tool-contract.json").read_text())["tools"]
        request = {"stream": True, "tools": captured, "input": []}
        peer = self.peer()
        with self.assertRaisesRegex(ValueError, "Unsupported tool surface: request_user_input"):
            peer.respond(request)
        self.assertIsNone(peer.inventory)
        self.assertEqual(peer.index, 0)
        for item in captured[2:]:
            with self.subTest(tool=item["name"]):
                request["tools"] = captured[:2] + [item]
                with self.assertRaises(ValueError): self.peer().respond(request)

    def test_fixed_calls_match_captured_schema_and_old_tty_argument_refuses(self):
        peer = self.peer()
        first = peer.respond(self.request()).decode()
        event = [json.loads(line[6:]) for line in first.splitlines() if line.startswith("data: ")][1]
        arguments = json.loads(event["item"]["arguments"])
        self.assertNotIn("tty", arguments)
        schema = tools()[0]["parameters"]
        ScriptedProvider._check_arguments(arguments, schema)
        with self.assertRaises(ValueError): ScriptedProvider._check_arguments({**arguments, "tty": False}, schema)
        for mutation in ("required", "type", "unknown-constraint"):
            request = self.request()
            if mutation == "required": request["tools"][0]["parameters"]["required"].append("new_required")
            if mutation == "type": request["tools"][0]["parameters"]["properties"]["yield_time_ms"]["type"] = "string"
            if mutation == "unknown-constraint": request["tools"][0]["parameters"]["allOf"] = []
            with self.subTest(mutation=mutation):
                candidate = self.peer()
                with self.assertRaises(ValueError): candidate.respond(request)
                self.assertEqual(candidate.index, 0)

    def test_boolean_session_schema_cannot_receive_numeric_poll_id(self):
        request = self.request(); request["tools"][1]["parameters"]["properties"]["session_id"]["type"] = "boolean"
        peer = self.peer(); peer.respond(request)
        request["input"] = [{"type": "function_call_output", "call_id": "run-0",
                             "output": "Process running with session ID 1234\n"}]
        with self.assertRaises(ValueError): peer.respond(request)
        self.assertEqual(peer.index, 1)


if __name__ == "__main__":
    unittest.main()
