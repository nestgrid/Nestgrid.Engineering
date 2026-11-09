"""Actual fixed local helper processes, synthetic ports only; no model or native isolation."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import threading
import time
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import digest, loads
from eos.runtime.service import RuntimeService
from eos.runtime.assigned_output_policy import AssignedOutputPolicy
from eos.runtime.composition import compose_synthetic_codex
from eos.runtime.adapters.codex import CodexAdapter
from eos.runtime.adapters.codex_synthetic_binding import CodexSyntheticBinding
from eos.runtime.adapters.codex_execution_fixture import configuration, _toml
from eos.runtime.process_supervisor import ProcessSupervisor
from tests.support import Fixture, HANDOVER


class RuntimeExecutionTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture(); self.addCleanup(self.f.close)
        self.f.base = self.f.base.resolve()
        self.f.root = self.f.root.resolve()
        self.f.state = self.f.state.resolve()
        (self.f.root / "input").mkdir()
        (self.f.root / "input/allowed.txt").write_text("Synthetic input only")
        self.f.config["product"]["permissions"].update(read_roots=["input"],
            actions=["inspect", "write-assigned-output", "run-local-check"], tools=["command"])
        self.f.write_config()
        self.service = RuntimeService(self.f.root, self.f.state)
        self.addCleanup(self.service.close)
        snapshot = self.service.context("eos.json", "test")["snapshot_id"]
        self.service.start(snapshot)
        self.service.enrol("test", "docs/approval.md", confirm=True, decision_right="workflow-choice")
        self.request = self.f.request(self.service)
        self.request["objective"] = CodexSyntheticBinding.objective
        self.request["grant"].update(deadline_seconds=1, cancel_grace_seconds=1)
        self.request["envelope"]["grant_sha256"] = digest(self.request["grant"])
        self.context = self.service._snapshot(snapshot)
        self.home = self.f.state / "home"; self.home.mkdir(mode=0o700)
        self.attempts = self.f.state / "processes"; self.attempts.mkdir(mode=0o700)
        self.policy = self.f.state / "eos-worker.config.toml"
        self.schema = self.f.state / "result.schema.json"; self.schema.write_text('{"type":"object"}')
        self.helper = self.f.state / "fixed-provider"
        self.write_policy()

    def write_policy(self, mutate=None):
        cfg = configuration(self.f.root, {"stdlib": "/synthetic-unused-runtime", "native_dependencies": {}}, 12345, "a" * 32)
        cfg["default_permissions"] = "eos-worker"
        grant = self.request["grant"]
        fs = {":root": "deny", ":minimal": "read", **dict.fromkeys(grant["read_roots"], "read"),
              **dict.fromkeys(grant["write_roots"], "write"), **dict.fromkeys(grant["protected_paths"], "deny")}
        cfg["permissions"] = {"eos-worker": {"filesystem": fs, "network": {"enabled": False}}}
        if mutate: mutate(cfg)
        self.policy.write_text("\n".join(json.dumps(k) + "=" + _toml(v) for k,v in cfg.items()))

    def prepare(self, mode="complete"):
        handover = HANDOVER.replace("status: Fixture only", "status: Fixture only\nowner: Software Engineer").replace(
            "Fixture only, no real authority.", "None").replace("None in synthetic test.", "None")
        handover = handover.replace("next_role: Software Engineer", "next_role: Independent Reviewer").replace(
            "next_profile: ExampleEngineer", "next_profile: ExampleReviewer").replace("next_stage: Engineering", "next_stage: Engineering Review")
        if mode == "bad-link": handover += "\n[missing](missing.md)\n"
        raw = handover.encode()
        if mode == "preexisting":
            (self.f.root / "output/result.md").write_bytes(raw)
        result = {"schema_version": 1, "attempt_id": self.request["attempt_id"], "outcome": "completed",
            "evidence": [{"schema_version": 1, "artifact_id": "synthetic-result", "producer_id": "test-performer",
                "attempt_id": self.request["attempt_id"], "path": "output/result.md", "sha256": hashlib.sha256(raw).hexdigest(),
                "input_refs": self.request["input_refs"], "verification": "passed", "method": "untrusted-provider-claim"}]}
        # This fixed EOS-owned provider stand-in is the trusted process, not a
        # sandboxed command. Reading its test ledger establishes intent ordering.
        script = f'''#!{sys.executable}
import json, pathlib, sqlite3, sys, time
state = pathlib.Path({str(self.f.state)!r})
db = sqlite3.connect((state / "state.sqlite3").as_uri()+"?mode=ro", uri=True)
assert db.execute("select state from attempts").fetchone()[0] == "dispatched"
db.close()
(state / "started.marker").write_text("synthetic provider started")
def emit(x): print(json.dumps(x), flush=True)
emit({{"type":"thread.started","thread_id":"11111111-1111-4111-8111-111111111111"}})
emit({{"type":"turn.started"}})
if {mode!r} == "wait": time.sleep(10)
if {mode!r} == "malformed":
    print("invalid-json", flush=True); sys.exit(0)
if {mode!r} == "input-mutation":
    pathlib.Path({str(self.f.root / 'input/allowed.txt')!r}).write_text("changed by synthetic stand-in")
if {mode!r} != "preexisting": pathlib.Path({str(self.f.root / 'output/result.md')!r}).write_text({handover!r})
emit({{"type":"item.completed","item":{{"type":"agent_message","text":{json.dumps(result)!r}}}}})
emit({{"type":"turn.completed","usage":{{"input_tokens":0,"output_tokens":0}}}})
if {mode!r} == "conflicting-exit": sys.exit(7)
'''
        self.helper.write_text(script); self.helper.chmod(0o700)
        binding = CodexSyntheticBinding(self.request, self.context, executable=self.helper, policy_file=self.policy,
            schema_file=self.schema, home=self.home, diagnostics=self.attempts / "attempt-1")
        return binding, compose_synthetic_codex(self.service, binding)

    def test_same_runtime_adapter_supervisor_result_policy_and_handover_path(self):
        binding, adapter = self.prepare()
        result = self.service.dispatch("test", self.request, adapter)
        self.assertEqual(result["outcome"], "completed")
        self.assertEqual(result["evidence"][0]["verification"], "candidate")
        self.assertEqual(result["evidence"][0]["method"], "provider-assertion")
        records = self.service.export("test")
        events = [e["payload"] for e in records["events"] if e["kind"] == "execution-event"]
        self.assertEqual([e["source_sequence"] for e in events], list(range(len(events))))
        self.assertEqual(events[-1]["event"]["kind"], "completed")
        self.assertTrue(all(e["execution_scope"] == "synthetic-conformance" for e in events))
        before = len(records["events"])
        self.service._record_execution_events("test", self.request, adapter.events({"adapter_id":"codex","attempt_id":"attempt-1"}), "synthetic-conformance")
        self.assertEqual(len(self.service.export("test")["events"]), before)
        routed = self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.assertFalse(routed["automatic_next_dispatch"])
        self.assertFalse(routed["genuine_delivery_evidence"])
        self.assertFalse(self.service.status("test")["genuine_dispatch_enabled"])
        receipt = [e["payload"] for e in self.service.export("test")["events"] if e["kind"] == "policy-checked"][-1]
        self.assertEqual(receipt["outcome"], "passed")
        self.assertEqual(receipt["request_sha256"], digest(self.request))
        self.assertEqual(receipt["input_refs"], self.request["input_refs"])
        self.assertEqual(receipt["output_refs"], [{"path": e["path"], "sha256": e["sha256"]} for e in result["evidence"]])
        invocation = loads((binding.diagnostics / "invocation.json").read_text())
        self.assertIn("--ignore-user-config", invocation["argv"])
        self.assertIn("--strict-config", invocation["argv"])
        self.assertEqual(invocation["stdin"], "DEVNULL")
        self.assertEqual(invocation["environment_keys"], ["CODEX_HOME", "LANG", "LC_ALL", "PATH"])
        with self.assertRaises(EOSValidationError):
            self.service.dispatch("test", self.f.request(self.service, "attempt-2"), adapter)

    def test_terminal_record_and_nonzero_exit_are_uncertain(self):
        _, adapter = self.prepare("conflicting-exit")
        result = self.service.dispatch("test", self.request, adapter)
        self.assertEqual(result["outcome"], "unknown")
        self.assertEqual(self.service.status("test")["state"], "outcome-uncertain")
        with self.assertRaises(EOSValidationError): self.service.verify_and_route("test", "attempt-1", "engineering-review")

    def test_malformed_stream_cannot_complete(self):
        _, adapter = self.prepare("malformed")
        result = self.service.dispatch("test", self.request, adapter)
        self.assertEqual(result["outcome"], "unknown")
        self.assertEqual(self.service.status("test")["state"], "outcome-uncertain")

    def test_os_launch_failure_is_retained_without_claiming_completion(self):
        binding, adapter = self.prepare()
        self.helper.chmod(0o600)  # Same sealed bytes; OS refuses this test executable.
        result = self.service.dispatch("test", self.request, adapter)
        self.assertEqual(result["outcome"], "failed")
        self.assertEqual(result["failure"]["code"], "unavailable")
        self.assertTrue((binding.diagnostics / "invocation.json").exists())
        self.assertFalse((self.f.state / "started.marker").exists())

    def test_deadline_records_uncertainty_and_restart_does_not_retry(self):
        _, adapter = self.prepare("wait")
        begin = time.monotonic()
        result = self.service.dispatch("test", self.request, adapter)
        self.assertLess(time.monotonic()-begin, 5)
        self.assertEqual(result["outcome"], "unknown")
        events = [e["payload"]["event"] for e in self.service.export("test")["events"] if e["kind"] == "execution-event"]
        self.assertEqual(events[0]["kind"], "started")
        self.assertIsNotNone(events[0]["session_ref"])
        self.assertEqual(events[-1]["kind"], "failed")
        reopened = RuntimeService(self.f.root, self.f.state)
        try:
            self.assertEqual(reopened.resume("test")["state"], "outcome-uncertain")
            with self.assertRaises(EOSValidationError): reopened.dispatch("test", self.request, adapter)
        finally: reopened.close()

    def test_operator_pause_stops_owned_process_and_preserves_pause(self):
        self.request["grant"]["deadline_seconds"] = 5
        self.request["envelope"]["grant_sha256"] = digest(self.request["grant"])
        _, adapter = self.prepare("wait")
        failures = []
        def pause():
            try:
                stop = time.monotonic()+3
                while not (self.f.state / "started.marker").exists():
                    if time.monotonic() > stop: raise AssertionError("helper never started")
                    time.sleep(0.01)
                operator = RuntimeService(self.f.root, self.f.state)
                try: operator.pause("test")
                finally: operator.close()
            except BaseException as exc: failures.append(exc)
        thread = threading.Thread(target=pause); thread.start()
        result = self.service.dispatch("test", self.request, adapter)
        thread.join(timeout=5)
        self.assertFalse(thread.is_alive()); self.assertFalse(failures)
        self.assertEqual(result["outcome"], "unknown")
        self.assertEqual(self.service.status("test")["state"], "paused")
        self.assertEqual(self.service.resume("test")["state"], "outcome-uncertain")

    def test_changed_helper_policy_or_added_ambient_input_blocks_before_intent(self):
        binding, adapter = self.prepare()
        original = self.helper.read_text()
        for kind in ("helper", "policy", "ambient"):
            with self.subTest(kind=kind):
                if kind == "helper": self.helper.write_text(original+"\n# changed\n")
                if kind == "policy": self.policy.write_text(self.policy.read_text()+"\n# changed\n")
                if kind == "ambient": (self.f.root / "AGENTS.md").write_text("Unexpected ambient input")
                with patch("eos.runtime.process_supervisor.subprocess.Popen") as launch:
                    with self.assertRaises(EOSValidationError): self.service.dispatch("test", self.request, adapter)
                    launch.assert_not_called()
                self.assertEqual(self.service.ledger.db.execute("select count(*) from attempts").fetchone()[0], 0)
                self.helper.write_text(original)
                self.write_policy()
                (self.f.root / "AGENTS.md").unlink(missing_ok=True)

    def test_changed_binding_cannot_launch_another_request(self):
        _, adapter = self.prepare()
        changed = copy.deepcopy(self.request); changed["attempt_id"] = "other"
        with self.assertRaises(EOSValidationError): self.service.dispatch("test", changed, adapter)
        self.assertFalse((self.f.state / "started.marker").exists())

    def test_caller_proof_does_not_enable_a_bound_or_default_adapter(self):
        _, adapter = self.prepare()
        for candidate in (adapter, CodexAdapter()):
            with self.assertRaises(EOSValidationError): candidate.invoke(self.request, control_evidence={"verified":True})
        with self.assertRaises(EOSValidationError): CodexAdapter(execution={"verified":True})
        self.assertFalse((self.f.state / "started.marker").exists())

    def test_adapter_cannot_bypass_durable_admission(self):
        _, adapter = self.prepare()
        with self.assertRaisesRegex(EOSValidationError, "durable dispatch admission"):
            adapter.invoke(self.request)
        self.assertFalse((self.f.state / "started.marker").exists())

    def test_synthetic_binding_rejects_a_genuine_objective(self):
        self.prepare()
        request = copy.deepcopy(self.request); request["objective"] = "Perform genuine product work"
        with self.assertRaisesRegex(EOSValidationError, "genuine objective"):
            CodexSyntheticBinding(request, self.context, executable=self.helper, policy_file=self.policy,
                schema_file=self.schema, home=self.home, diagnostics=self.attempts/"genuine")

    def test_changed_readonly_input_cannot_be_reported_as_completed(self):
        _, adapter = self.prepare("input-mutation")
        result = self.service.dispatch("test", self.request, adapter)
        self.assertEqual(result["outcome"], "unknown")
        self.assertEqual(self.service.status("test")["state"], "outcome-uncertain")

    def test_default_execute_blocks_before_intent_and_rejects_fake_verification_fields(self):
        for field in (None, "verified", "control_evidence", "execution_scope"):
            request = copy.deepcopy(self.request)
            if field: request[field] = True
            with self.subTest(field=field), self.assertRaises(EOSValidationError): self.service.execute("test", request)
        self.assertEqual(self.service.ledger.db.execute("select count(*) from attempts").fetchone()[0], 0)

    def test_unsupported_provider_or_widened_policy_cannot_bind(self):
        self.prepare()
        for mutate in (lambda c:c.update(model_provider="openai"),
                       lambda c:c["permissions"]["eos-worker"]["network"].update(enabled=True),
                       lambda c:c["permissions"]["eos-worker"]["filesystem"].update({str(self.f.base):"read"}),
                       lambda c:c["features"].update(goals=True), lambda c:c.update(features=True)):
            self.write_policy(mutate)
            with self.assertRaises(EOSValidationError):
                CodexSyntheticBinding(self.request, self.context, executable=self.helper, policy_file=self.policy,
                    schema_file=self.schema, home=self.home, diagnostics=self.attempts/"other")

    def test_explicit_cancel_before_admission_never_records_intent(self):
        _, adapter = self.prepare()
        adapter.cancel({"adapter_id":"codex","attempt_id":"attempt-1"})
        with self.assertRaises(EOSValidationError): self.service.dispatch("test", self.request, adapter)
        self.assertEqual(self.service.ledger.db.execute("select count(*) from attempts").fetchone()[0], 0)

    def test_pause_during_control_check_cannot_be_overwritten_by_dispatch(self):
        _, adapter = self.prepare()
        checked = self.service.control_check
        service = self.service
        class PausingCheck:
            execution_scope = "synthetic-conformance"
            def check(self, request, context):
                allowed = checked(request, context)
                service.pause("test")
                return allowed
        self.service.control_check = PausingCheck().check
        with self.assertRaises(EOSValidationError): self.service.dispatch("test", self.request, adapter)
        self.assertEqual(self.service.status("test")["state"], "paused")
        self.assertEqual(self.service.ledger.db.execute("select count(*) from attempts").fetchone()[0], 0)
        self.assertFalse((self.f.state / "started.marker").exists())

    def test_output_link_or_content_mutation_does_not_publish_handover(self):
        _, adapter = self.prepare()
        self.service.dispatch("test", self.request, adapter)
        path = self.f.root / "output/result.md"
        path.write_text(path.read_text()+"\n[escape](/etc/passwd)\n")
        with self.assertRaises(EOSValidationError): self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.assertNotEqual(self.service.status("test")["state"], "handover-ready")

    def test_link_policy_rejects_valid_hash_but_broken_handover(self):
        _, adapter = self.prepare("bad-link")
        self.service.dispatch("test", self.request, adapter)
        with self.assertRaisesRegex(EOSValidationError, "policy"):
            self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.assertEqual(self.service.status("test")["state"], "result-received")
        receipt = self.service.export("test")["events"][-1]
        self.assertEqual(receipt["kind"], "policy-checked")
        self.assertEqual(receipt["payload"]["outcome"], "failed")
        self.assertEqual(receipt["payload"]["check_id"], AssignedOutputPolicy.check_id)
        self.assertEqual(receipt["payload"]["method"], AssignedOutputPolicy.method)
        self.service.close()
        self.service = RuntimeService(self.f.root, self.f.state); self.addCleanup(self.service.close)
        self.assertEqual(self.service.export("test")["events"][-1], receipt)

    def test_preexisting_output_outside_narrowed_attempt_grant_is_not_credited(self):
        self.request["grant"]["write_roots"] = []
        self.request["envelope"]["grant_sha256"] = digest(self.request["grant"])
        self.write_policy()
        _, adapter = self.prepare("preexisting")
        result = self.service.dispatch("test", self.request, adapter)
        self.assertEqual(result["outcome"], "completed")
        self.assertFalse(self.service.policy_check(self.context, result, self.request))
        with self.assertRaisesRegex(EOSValidationError, "outside assignment"):
            self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.assertEqual(self.service.status("test")["state"], "result-received")

    def test_unavailable_policy_receipt_survives_restart_and_safe_recheck(self):
        _, adapter = self.prepare()
        self.service.dispatch("test", self.request, adapter)
        self.service.policy_check = None
        with self.assertRaises(EOSValidationError) as raised:
            self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.assertEqual(raised.exception.code, "unavailable")
        receipt = self.service.export("test")["events"][-1]
        self.assertEqual(receipt["payload"]["outcome"], "unavailable")
        self.service.close()
        self.service = RuntimeService(self.f.root, self.f.state); self.addCleanup(self.service.close)
        self.assertEqual(self.service.export("test")["events"][-1], receipt)
        self.service.policy_check = AssignedOutputPolicy(self.f.root)
        self.assertEqual(self.service.verify_and_route("test", "attempt-1", "engineering-review")["state"], "handover-ready")
        records = self.service.export("test")["events"]
        self.assertEqual([e["payload"]["outcome"] for e in records if e["kind"] == "policy-checked"], ["unavailable", "passed"])
        self.assertEqual(len([e for e in records if e["kind"] == "intent-recorded"]), 1)

    def test_checker_error_or_invalid_return_is_durably_unavailable_and_sanitised(self):
        _, adapter = self.prepare()
        self.service.dispatch("test", self.request, adapter)
        def broken(context, result, request):
            raise RuntimeError("private-test-diagnostic-do-not-export")
        for checker, reason in ((broken, "checker-error"), (lambda c,r,q: "passed", "invalid-check-result")):
            self.service.policy_check = checker
            with self.assertRaises(EOSValidationError) as raised:
                self.service.verify_and_route("test", "attempt-1", "engineering-review")
            self.assertEqual(raised.exception.code, "unavailable")
            receipt = self.service.export("test")["events"][-1]
            self.assertEqual(receipt["payload"]["outcome"], "unavailable")
            self.assertEqual(receipt["payload"]["reason"], reason)
            self.assertNotIn("private-test-diagnostic", json.dumps(receipt))
            self.assertEqual(self.service.status("test")["state"], "result-received")

    def test_output_changed_during_policy_check_cannot_publish_success(self):
        _, adapter = self.prepare()
        self.service.dispatch("test", self.request, adapter)
        def changing(context, result, request):
            (self.f.root / "output/result.md").write_text("changed after validation")
            return True
        self.service.policy_check = changing
        with self.assertRaises(EOSValidationError):
            self.service.verify_and_route("test", "attempt-1", "engineering-review")
        receipt = self.service.export("test")["events"][-1]["payload"]
        self.assertEqual(receipt["outcome"], "failed")
        self.assertEqual(receipt["reason"], "evidence-changed-during-check")

    def test_partial_or_conflicting_events_cannot_publish_completion(self):
        _, adapter = self.prepare()
        original = adapter.events
        adapter.events = lambda handle: list(original(handle)) + [{"kind":"completed"}]
        with self.assertRaisesRegex(EOSValidationError, "event batch"):
            self.service.dispatch("test", self.request, adapter)
        self.assertEqual(self.service.status("test")["state"], "outcome-uncertain")
        self.assertFalse(any(e["kind"] == "execution-event" for e in self.service.export("test")["events"]))

    def test_conflicting_batch_replay_cannot_replace_retained_events(self):
        _, adapter = self.prepare()
        self.service.dispatch("test", self.request, adapter)
        events = copy.deepcopy(list(adapter.events({"adapter_id":"codex","attempt_id":"attempt-1"})))
        events[0]["payload"] = {"forged":True}
        before = self.service.export("test")
        with self.assertRaisesRegex(EOSValidationError, "Conflicting"):
            self.service._record_execution_events("test", self.request, events, "synthetic-conformance")
        self.assertEqual(self.service.export("test"), before)

    def test_new_invoke_signature_refuses_cleanly_through_runtime(self):
        self.service.control_check = lambda request, context: True  # Explicit fixture port.
        with self.assertRaises(EOSValidationError) as error:
            self.service.dispatch("test", self.request, CodexAdapter())
        self.assertEqual(error.exception.code, "unsupported-capability")

    def test_nonobject_execute_input_is_a_structured_cli_error(self):
        for value in (None, [], True, "not-a-request"):
            (self.f.root / "request.json").write_text(json.dumps(value))
            command = [sys.executable, "-m", "eos", "execute", "--root", str(self.f.root), "--initiative", "test",
                       "--state-dir", str(self.f.state), "--request", "request.json", "--json"]
            result = subprocess.run(command, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(loads(result.stderr)["genuine_dispatch_enabled"])

    def test_execute_cli_uses_runtime_gate_with_no_bypass_option(self):
        (self.f.root / "request.json").write_text(json.dumps(self.request))
        command = [sys.executable, "-m", "eos", "execute", "--root", str(self.f.root), "--initiative", "test",
                   "--state-dir", str(self.f.state), "--request", "request.json", "--json"]
        result = subprocess.run(command, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(loads(result.stderr)["error"], "unsupported-capability")
        self.assertFalse(loads(result.stderr)["genuine_dispatch_enabled"])
        self.assertEqual(self.service.ledger.db.execute("select count(*) from attempts").fetchone()[0], 0)
        result = subprocess.run(command+["--verified"], capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 2)

    def test_supervisor_retains_bounded_private_output_and_refuses_replay(self):
        self.helper.write_text("print('x'*10000, flush=True)\n")
        supervisor = ProcessSupervisor(); target = self.attempts / "bounded"
        result = supervisor.run("bounded", [sys.executable, str(self.helper)], cwd=self.f.root,
            environment={"PATH":"/usr/bin:/bin"}, diagnostics=target, deadline_seconds=1,
            cancel_grace_seconds=1, revalidate=lambda:None, stdout_limit=128, stderr_limit=128)
        self.assertEqual(result["reason"], "output-limit")
        self.assertEqual((target/"stdout.bin").stat().st_size, 128)
        self.assertEqual((target/"stdout.bin").stat().st_mode & 0o777, 0o600)
        with self.assertRaises(FileExistsError):
            supervisor.run("bounded", [sys.executable, str(self.helper)], cwd=self.f.root,
                environment={}, diagnostics=target, deadline_seconds=1, cancel_grace_seconds=1, revalidate=lambda:None)


if __name__ == "__main__":
    unittest.main()
