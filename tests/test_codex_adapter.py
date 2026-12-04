"""Offline, EOS-owned contract fixtures. No Codex inference is permitted."""

from copy import deepcopy
import json
from pathlib import Path
import signal
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from eos.core.contracts import validate_record
from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from eos.runtime.adapters import CodexAdapter


SESSION = "12345678-1234-4567-8123-123456789abc"
OTHER_SESSION = "abcdefab-1234-4567-8123-123456789abc"


def request_fixture():
    authority = {
        "schema_version": 1, "kind": "decision", "path": "fixture/approval.md",
        "section": "Decision", "sha256": "a" * 64, "revision": "fixture-snapshot",
    }
    grant = {
        "schema_version": 1, "grant_id": "grant-1", "principal_binding_id": "operator-1",
        "edge_id": "edge-1", "read_roots": ["/eos-fixture/input"],
        "write_roots": ["/eos-fixture/output"], "protected_paths": ["/eos-fixture/controller"],
        "tools": [], "actions": ["inspect", "write-assigned-output"],
        "command_network": "deny", "deadline_seconds": 30, "cancel_grace_seconds": 1,
        "pre_dispatch_retry_limit": 0, "authority_refs": [authority],
    }
    return {
        "schema_version": 1, "attempt_id": "attempt-1", "adapter_id": "codex",
        "objective": "Produce an EOS fixture result.", "input_refs": [authority],
        "output_schema_id": "eos-result-v1", "grant": grant,
        "envelope": {
            "schema_version": 1, "initiative_id": "fixture", "work_id": "work-1",
            "workflow_id": "flow-1", "owner_role": "Software Engineer", "profile": "Mason",
            "performer_id": "fixture-performer", "authority_refs": [authority],
            "edge_id": "edge-1", "grant_id": "grant-1", "grant_sha256": digest(grant),
            "config_sha256": "b" * 64, "required_capabilities": ["resource-controls"],
        },
    }


def result_fixture(request, *, evidence=False):
    return {
        "schema_version": 1, "attempt_id": request["attempt_id"], "outcome": "completed",
        "evidence": [{
            "schema_version": 1, "artifact_id": "fixture-output", "producer_id": "fixture-performer",
            "attempt_id": request["attempt_id"], "path": "outputs/result.json",
            "sha256": "c" * 64, "input_refs": deepcopy(request["input_refs"]),
            "verification": "passed", "method": "model-claimed-check",
        }] if evidence else [],
    }


def completed_stream(request, result=None):
    if result is None:
        result = result_fixture(request)
    return [
        {"type": "thread.started", "thread_id": SESSION},
        {"type": "turn.started"},
        {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(result)}},
        {"type": "turn.completed", "usage": {"input_tokens": 12, "cached_input_tokens": 3, "output_tokens": 4}},
    ]


def jsonl(records):
    return [json.dumps(record) + "\n" for record in records]


class CodexAdapterTests(unittest.TestCase):
    def setUp(self):
        self.request = request_fixture()
        self.temp = tempfile.TemporaryDirectory(prefix="eos-codex-fixture-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.policy = self.root / "eos-worker.config.toml"
        self.policy.write_text('''# EOS-owned inert policy fixture; never executed.
model_provider="openai"
default_permissions="eos-worker"
[permissions.eos-worker.filesystem]
":root"="deny"
[permissions.eos-worker.network]
enabled=false
''')
        self.schema = self.root / "result.schema.json"
        self.schema.write_text('{"type":"object"}\n')
        self.adapter = CodexAdapter(schema_files={"eos-result-v1": self.schema})
        # Any accidental real process launch fails this entire suite immediately.
        self.popen = self.enterContext(patch("subprocess.Popen", side_effect=AssertionError("No inference")))

    def events(self, records=None, **kwargs):
        if records is None:
            records = completed_stream(self.request)
        return list(self.adapter.normalise_events(jsonl(records), self.request, **kwargs))

    def assert_uncertain(self, events):
        self.assertEqual(events[-1]["kind"], "failed")
        result = self.adapter.result_from_events(self.request, events)
        validate_record("Result", result)
        self.assertEqual(result["outcome"], "unknown")
        self.assertEqual(result["failure"]["code"], "outcome-uncertain")
        self.assertNotIn("completed", [event["kind"] for event in events])

    def test_uses_shared_request_validator_and_grant_binding(self):
        validate_record("Request", self.request)
        for mutation in (
            lambda r: r.update(extra_flags=["--search"]),
            lambda r: r.update(schema_version=True),
            lambda r: r["grant"].update(write_roots=["/"]),
            lambda r: r.update(adapter_id="another-provider"),
            lambda r: r.update(objective="bad\x00objective"),
        ):
            with self.subTest(mutation=mutation):
                request = deepcopy(self.request)
                mutation(request)
                with self.assertRaises(EOSValidationError):
                    self.adapter.build_argv(request, self.policy)

    def test_shared_schema_accepts_optional_profile_absence(self):
        del self.request["envelope"]["profile"]
        self.assertEqual(self.events()[-1]["kind"], "completed")

    def test_fixed_argv_keeps_objective_a_single_positional_value(self):
        self.request["objective"] = "--last $(touch SHOULD_NOT_EXIST); --search\nfixture"
        argv = self.adapter.build_argv(self.request, self.policy)
        self.assertEqual(argv, [
            "codex", "exec", "--ignore-user-config", "--strict-config",
            "-c", 'default_permissions="eos-worker"', "-c", 'model_provider="openai"',
            "-c", 'permissions={"eos-worker"={"filesystem"={":root"="deny"},"network"={"enabled"=false}}}',
            "--json", "--color", "never", "--output-schema", str(self.schema),
            "--", self.request["objective"],
        ])
        self.assertFalse(self.popen.called)

    def test_no_bypass_shell_sandbox_latest_or_extra_roots(self):
        argv = self.adapter.build_argv(self.request, self.policy)
        self.assertTrue(set(argv).isdisjoint({
            "--last", "--sandbox", "--add-dir", "--search", "--approve-for-me", "sh", "--profile",
            "--dangerously-bypass-approvals-and-sandbox", "--dangerously-bypass-hook-trust",
        }))

    def test_policy_cannot_omit_binding_or_expose_credentials_in_arguments(self):
        valid = self.policy.read_text()
        for data in ('', 'invalid=[', 'permissions=3', valid.replace('model_provider="openai"', ''),
                     valid + '\n[model_providers.other]\nexperimental_bearer_token="never-expose"\n'):
            with self.subTest(data=data):
                self.policy.write_text(data)
                with self.assertRaises(EOSValidationError): self.adapter.build_argv(self.request, self.policy)
        self.assertFalse(self.popen.called)

    def test_policy_and_schema_must_have_explicit_trusted_binding(self):
        wrong = self.root / "other.config.toml"
        wrong.write_text("")
        for policy in ("eos-worker.config.toml", self.root / "missing", wrong):
            with self.subTest(policy=policy), self.assertRaises(EOSValidationError):
                self.adapter.build_argv(self.request, policy)
        self.request["output_schema_id"] = str(self.schema)
        with self.assertRaises(EOSValidationError):
            self.adapter.build_argv(self.request, self.policy)
        with self.assertRaises(EOSValidationError):
            CodexAdapter().build_argv(request_fixture(), self.policy)

    def test_symlink_policy_or_schema_is_rejected(self):
        linked_dir = self.root / "linked"
        linked_dir.mkdir()
        linked = linked_dir / "eos-worker.config.toml"
        linked.symlink_to(self.policy)
        with self.assertRaises(EOSValidationError):
            self.adapter.build_argv(self.request, linked)
        schema_link = self.root / "schema-link"
        schema_link.symlink_to(self.schema)
        adapter = CodexAdapter(schema_files={"eos-result-v1": schema_link})
        with self.assertRaises(EOSValidationError):
            adapter.build_argv(self.request, self.policy)

    def test_continuation_is_exact_adapter_tagged_session(self):
        self.request["continuation"] = {"adapter_id": "codex", "session_id": SESSION}
        argv = self.adapter.build_argv(self.request, self.policy)
        self.assertEqual(argv[-4:], ["resume", "--", SESSION, self.request["objective"]])
        self.assertNotIn("--last", argv)
        self.assertEqual(self.events()[-1]["session_ref"], self.request["continuation"])

    def test_continuation_refuses_names_latest_cross_adapter_and_extra_keys(self):
        for handle in (
            {"adapter_id": "codex", "session_id": "--last"},
            {"adapter_id": "codex", "session_id": "a-named-session"},
            {"adapter_id": "other", "session_id": SESSION},
            {"adapter_id": "codex", "session_id": SESSION, "latest": True},
        ):
            with self.subTest(handle=handle):
                self.request["continuation"] = handle
                with self.assertRaises(EOSValidationError):
                    self.adapter.build_argv(self.request, self.policy)

    def test_continuation_stream_cannot_switch_session(self):
        self.request["continuation"] = {"adapter_id": "codex", "session_id": OTHER_SESSION}
        self.assert_uncertain(self.events())

    def test_description_does_not_mint_control_evidence(self):
        description = self.adapter.describe()
        self.assertFalse(description["live_dispatch"])
        self.assertIsNone(description["provider_version"])
        self.assertTrue(all(
            cap["status"] in {"documented", "unsupported"}
            and cap["evidence_ref"] is None and cap["effective_config_sha256"] is None
            for cap in description["capabilities"].values()
        ))
        description["capabilities"]["invocation"]["status"] = "verified"
        self.assertEqual(self.adapter.describe()["capabilities"]["invocation"]["status"], "documented")

    def test_invocation_refuses_missing_partial_forged_stale_and_wrong_version_evidence(self):
        for evidence in (
            None, {}, {"verified": True},
            {"verified": True, "provider_version": "wrong", "config_sha256": "b" * 64},
            {"verified": True, "provider_version": self.adapter.pinned_provider_version,
             "config_sha256": "x" * 64, "evidence_ref": "self-report"},
            {"verified": True, "provider_version": self.adapter.pinned_provider_version,
             "config_sha256": "b" * 64, "all_controls": True, "evidence_ref": "fixture",
             "status": "verified", "expires_at": "2000-01-01T00:00:00Z"},
        ):
            with self.subTest(evidence=evidence), self.assertRaises(EOSValidationError) as caught:
                self.adapter.invoke(self.request, control_evidence=evidence)
            self.assertEqual(caught.exception.code, "unsupported-capability")
        self.popen.assert_not_called()

    def test_success_is_ordered_candidate_result_with_runtime_owned_ordering(self):
        events = self.events()
        self.assertEqual([e["kind"] for e in events], ["started", "progress", "progress", "usage", "completed"])
        for event in events:
            self.assertEqual(event["work_id"], "work-1")
            self.assertEqual(event["attempt_id"], "attempt-1")
            self.assertNotIn("sequence", event)
            self.assertNotIn("timestamp", event)
        result = self.adapter.result_from_events(self.request, events)
        self.assertEqual(result, result_fixture(self.request))
        validate_record("Result", result)

    def test_bytes_and_final_line_without_newline_are_supported(self):
        lines = [line.encode() for line in jsonl(completed_stream(self.request))]
        lines[-1] = lines[-1].rstrip(b"\n")
        events = list(self.adapter.normalise_events(iter(lines), self.request))
        self.assertEqual(events[-1]["kind"], "completed")

    def test_raw_string_is_not_mistaken_for_a_record_iterable(self):
        with self.assertRaises(EOSValidationError):
            list(self.adapter.normalise_events("{}", self.request))

    def test_terminal_is_not_yielded_before_eof(self):
        records = completed_stream(self.request)
        consumed = []
        def stream():
            yield from jsonl(records)
            consumed.append("exhausted")
        events = self.adapter.normalise_events(stream(), self.request)
        for event in events:
            if event["kind"] == "completed":
                self.assertEqual(consumed, ["exhausted"])

    def test_malformed_duplicate_nonfinite_nonobject_oversized_or_invalid_utf8_is_uncertain(self):
        for bad in (
            '{"type":', '{"type":"turn.started","type":"turn.completed"}',
            '{"type":"turn.started","x":NaN}', '[]', '{}', '\n',
            b'\xff', 'x' * 1_048_577, '{"type": "\\ud800"}',
            '{"type":"turn.started","x":1e999}', 42,
        ):
            with self.subTest(record=repr(bad)[:70]):
                lines = [json.dumps({"type": "thread.started", "thread_id": SESSION}), bad]
                self.assert_uncertain(list(self.adapter.normalise_events(lines, self.request)))

    def test_empty_and_truncated_streams_never_succeed(self):
        records = completed_stream(self.request)
        for length in range(len(records)):
            with self.subTest(length=length):
                self.assert_uncertain(self.events(records[:length]))

    def test_read_error_during_stream_is_uncertain(self):
        def broken_pipe():
            yield json.dumps({"type": "thread.started", "thread_id": SESSION})
            raise OSError("fixture pipe broke SECRET")
        events = list(self.adapter.normalise_events(broken_pipe(), self.request))
        self.assert_uncertain(events)
        self.assertNotIn("SECRET", json.dumps(events))

    def test_session_attempt_mismatch_and_repeated_start_are_uncertain(self):
        variants = [
            [{"type": "turn.started"}],
            [{"type": "thread.started", "thread_id": "session-name"}],
            [{"type": "thread.started", "thread_id": SESSION}] * 2,
            [{"type": "thread.started", "thread_id": SESSION}, {"type": "turn.started", "thread_id": OTHER_SESSION}],
            [{"type": "thread.started", "thread_id": SESSION, "attempt_id": "wrong"}],
        ]
        for records in variants:
            with self.subTest(records=records):
                self.assert_uncertain(self.events(records))

    def test_trailing_corruption_duplicate_terminal_and_trailing_event_never_publish_success(self):
        for tail in ({"type": "turn.completed"}, {"type": "turn.started"}, {}):
            with self.subTest(tail=tail):
                self.assert_uncertain(self.events(completed_stream(self.request) + [tail]))

    def test_missing_invalid_or_mismatched_final_schema_is_uncertain(self):
        for change in (
            lambda r: r.update(attempt_id="wrong"),
            lambda r: r.update(outcome="approved"),
            lambda r: r.update(extra="SECRET"),
            lambda r: r.update(schema_version=2),
            lambda r: r.update(evidence="not-an-array"),
        ):
            result = result_fixture(self.request)
            change(result)
            with self.subTest(result=result):
                self.assert_uncertain(self.events(completed_stream(self.request, result)))
        records = completed_stream(self.request)
        del records[2]
        self.assert_uncertain(self.events(records))
        records = completed_stream(self.request)
        records[2]["item"]["text"] = "not structured JSON SECRET"
        self.assert_uncertain(self.events(records))

    def test_only_final_agent_message_is_interpreted_as_result(self):
        records = completed_stream(self.request)
        records.insert(2, {"type": "item.completed", "item": {"type": "agent_message", "text": "Interim commentary SECRET"}})
        events = self.events(records)
        self.assertEqual(events[-1]["kind"], "completed")
        self.assertNotIn("SECRET", json.dumps(events))

    def test_evidence_is_candidate_never_model_verified(self):
        source = result_fixture(self.request, evidence=True)
        events = self.events(completed_stream(self.request, source))
        evidence = events[-1]["payload"]["result"]["evidence"][0]
        self.assertEqual(evidence["verification"], "candidate")
        self.assertEqual(evidence["method"], "provider-assertion")
        self.assertEqual(source["evidence"][0]["verification"], "passed")
        self.assertNotIn("evidence-produced", [event["kind"] for event in events])

    def test_evidence_must_have_safe_relative_path_and_matching_inputs_attempt(self):
        for path in (".", "/absolute", "../escape", "a/../escape", "a//b", "https://remote", "a\\b", "a\x00b", "./result"):
            result = result_fixture(self.request, evidence=True)
            result["evidence"][0]["path"] = path
            with self.subTest(path=path):
                self.assert_uncertain(self.events(completed_stream(self.request, result)))
        for key, value in (("attempt_id", "wrong"), ("producer_id", "other-performer"), ("input_refs", []), ("sha256", "invalid")):
            result = result_fixture(self.request, evidence=True)
            result["evidence"][0][key] = value
            with self.subTest(key=key):
                self.assert_uncertain(self.events(completed_stream(self.request, result)))

    def test_unknown_events_cannot_advance_state_and_only_retain_fingerprint(self):
        records = completed_stream(self.request)
        records.insert(2, {"type": "future.SECRET", "payload": "SECRET credential=fixture"})
        events = self.events(records)
        diagnostic = events[2]
        self.assertEqual(diagnostic["kind"], "progress")
        self.assertEqual(set(diagnostic["payload"]["diagnostic"]), {"sha256"})
        self.assertNotIn("SECRET", json.dumps(events))

    def test_commands_reasoning_stdout_errors_and_message_text_are_not_exposed(self):
        records = completed_stream(self.request)
        records[2:2] = [
            {"type": "item.started", "item": {"type": "command_execution", "command": "SECRET command", "aggregated_output": "SECRET stdout"}},
            {"type": "item.completed", "item": {"type": "file_change", "changes": [{"path": "SECRET path"}]}},
            {"type": "item.completed", "item": {"type": "reasoning", "text": "SECRET reasoning"}},
            {"type": "item.completed", "item": {"type": "mcp_tool_call", "arguments": "SECRET args", "result": "SECRET"}},
            {"type": "item.completed", "item": {"type": "web_search", "query": "SECRET"}},
            {"type": "item.completed", "item": {"type": "command_execution", "error": {"code": "permission_denied", "message": "SECRET"}}},
        ]
        events = self.events(records)
        self.assertNotIn("SECRET", json.dumps(events))
        self.assertEqual([e["payload"]["tool"] for e in events if e["kind"] == "action-attempted"], ["command", "file", "external-tool", "web"])
        self.assertIn("permission-denied", [e["kind"] for e in events])

    def test_usage_is_numeric_attempt_scoped_and_has_no_cost_or_quota_claim(self):
        records = completed_stream(self.request)
        records[-1]["usage"]["account_secret"] = "SECRET"
        usage = [e for e in self.events(records) if e["kind"] == "usage"][0]["payload"]
        self.assertEqual(usage, {"scope": "attempt", "measurement": "provider-reported", "tokens": {"input_tokens": 12, "cached_input_tokens": 3, "output_tokens": 4}})
        for value in (-1, True, "4", 1.5):
            records[-1]["usage"]["input_tokens"] = value
            with self.subTest(value=value):
                self.assert_uncertain(self.events(records))

    def test_a_denial_blocks_completion_even_when_model_claims_success(self):
        records = completed_stream(self.request)
        records.insert(2, {
            "type": "item.completed", "item": {
                "type": "command_execution", "error": {"code": "permission_denied"},
            },
        })
        events = self.events(records)
        self.assertNotIn("completed", [event["kind"] for event in events])
        self.assertEqual(self.adapter.result_from_events(self.request, events)["outcome"], "denied")

    def test_pre_session_auth_and_unavailable_failures_are_normalised(self):
        for code, expected in (("authentication_error", "auth"), ("unavailable", "unavailable")):
            events = self.events([{"type": "error", "error": {"code": code, "message": "SECRET"}}])
            result = self.adapter.result_from_events(self.request, events)
            self.assertEqual(result["outcome"], "failed")
            self.assertEqual(result["failure"]["code"], expected)
            self.assertIsNone(events[-1]["session_ref"])
            self.assertNotIn("SECRET", json.dumps(events))

    def test_absent_usage_is_honestly_unavailable(self):
        records = completed_stream(self.request)
        del records[-1]["usage"]
        events = self.events(records)
        self.assertNotIn("usage", [e["kind"] for e in events])
        self.assertEqual(events[-1]["kind"], "completed")

    def test_failure_code_mapping_discards_provider_messages(self):
        for provider_code, neutral in (
            ("permission_denied", "denied"), ("authentication_error", "auth"),
            ("quota_exceeded", "quota"), ("unavailable", "unavailable"),
            ("deadline_exceeded", "deadline"), ("cancelled", "cancelled"),
            ("unknown", "provider-failed"),
        ):
            with self.subTest(code=provider_code):
                events = self.events([
                    {"type": "thread.started", "thread_id": SESSION},
                    {"type": "turn.failed", "error": {"code": provider_code, "message": "SECRET"}},
                ])
                result = self.adapter.result_from_events(self.request, events)
                self.assertEqual(result["failure"]["code"], neutral)
                self.assertNotIn("SECRET", json.dumps(events))
                validate_record("Result", result)

    def test_exit_zero_without_result_and_nonzero_with_completion_are_uncertain(self):
        self.assert_uncertain(self.events([{"type": "thread.started", "thread_id": SESSION}]))
        for code in (1, -9, None):
            with self.subTest(returncode=code):
                self.assert_uncertain(self.events(returncode=code))
        with self.assertRaises(EOSValidationError):
            self.events(returncode=True)

    def test_result_reducer_rejects_missing_duplicate_conflicting_or_mismatched_terminal(self):
        events = self.events()
        variants = [[], events + [events[-1]], deepcopy(events), deepcopy(events), deepcopy(events)]
        variants[2][-1]["attempt_id"] = "wrong"
        variants[3][-1]["payload"] = "invalid"
        variants[4][-1]["kind"] = "cancelled"
        for stream in variants:
            with self.subTest(stream=stream):
                result = self.adapter.result_from_events(self.request, stream)
                self.assertEqual(result["outcome"], "unknown")

    def test_model_asserted_failure_detail_is_sanitised(self):
        result = result_fixture(self.request)
        result.update(outcome="failed", failure={"code": "denied", "message": "SECRET"})
        events = self.events(completed_stream(self.request, result))
        self.assertEqual(events[-1]["kind"], "failed")
        self.assertNotIn("SECRET", json.dumps(events))

    def test_invalid_unicode_in_final_candidate_evidence_is_rejected(self):
        result = result_fixture(self.request, evidence=True)
        result["evidence"][0]["artifact_id"] = "invalid-\ud800"
        self.assert_uncertain(self.events(completed_stream(self.request, result)))

    def test_unknown_cancel_handle_never_signals_an_arbitrary_pid(self):
        handle = {"adapter_id": "codex", "attempt_id": "attempt-1", "pid": 99999}
        with patch("os.killpg") as killpg:
            result = self.adapter.cancel(handle)
        killpg.assert_not_called()
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["failure"]["code"], "outcome-uncertain")
        with self.assertRaises(EOSValidationError) as caught:
            self.adapter.invoke(self.request, control_evidence={"verified": True})
        self.assertEqual(caught.exception.code, "cancelled")

    def test_cancel_is_bounded_and_checks_group_even_after_leader_exits(self):
        process = Mock(pid=424242)
        process.poll.side_effect = [None, 0]
        process.wait.return_value = 0
        self.adapter._processes["attempt-1"] = (process, 424242, 1)
        with patch("os.getpgrp", return_value=7), patch("os.getpgid", return_value=424242), patch("os.killpg") as killpg:
            result = self.adapter.cancel({"adapter_id": "codex", "attempt_id": "attempt-1"})
        self.assertEqual(killpg.call_args_list, [
            unittest.mock.call(424242, signal.SIGINT), unittest.mock.call(424242, 0),
            unittest.mock.call(424242, signal.SIGTERM), unittest.mock.call(424242, 0),
            unittest.mock.call(424242, signal.SIGKILL), unittest.mock.call(424242, 0),
        ])
        self.assertEqual(process.wait.call_count, 3)
        process.wait.assert_called_with(timeout=1)
        self.assertEqual(result["status"], "requested")
        self.assertTrue(result["process_exited"])
        self.assertEqual(result["outcome"], "unknown")

    def test_cancellation_does_not_prevent_recording_remaining_stream_evidence(self):
        self.adapter.cancel({"adapter_id": "codex", "attempt_id": "attempt-1"})
        self.assertEqual(self.events()[-1]["kind"], "completed")
        with self.assertRaises(EOSValidationError) as caught:
            self.adapter.build_argv(self.request, self.policy)
        self.assertEqual(caught.exception.code, "cancelled")

    def test_cancel_timeout_still_escalates_and_never_waits_without_a_bound(self):
        process = Mock(pid=424242)
        process.poll.return_value = None
        process.wait.side_effect = subprocess.TimeoutExpired("EOS fixture", 1)
        self.adapter._processes["attempt-1"] = (process, 424242, 1)
        with patch("os.getpgrp", return_value=7), patch("os.getpgid", return_value=424242), patch("os.killpg"):
            result = self.adapter.cancel({"adapter_id": "codex", "attempt_id": "attempt-1"})
        self.assertEqual(process.wait.call_args_list, [unittest.mock.call(timeout=1)] * 3)
        self.assertFalse(result["process_exited"])
        self.assertEqual(result["outcome"], "unknown")

    def test_cancel_absent_group_and_permission_failure_remain_uncertain(self):
        for failure in (ProcessLookupError(), PermissionError()):
            adapter = CodexAdapter()
            process = Mock(pid=424242)
            process.poll.return_value = 0
            adapter._processes["attempt-1"] = (process, 424242, 1)
            with self.subTest(error=failure), patch("os.getpgrp", return_value=7), patch("os.killpg", side_effect=failure):
                result = adapter.cancel({"adapter_id": "codex", "attempt_id": "attempt-1"})
            self.assertEqual(result["outcome"], "unknown")

    def test_cancel_refuses_invalid_grace_foreign_group_and_parent_group(self):
        for pgid, grace in ((7, 1), (1, 1), (424243, 1), (424242, 0), (424242, 31), (424242, float("nan")), (424242, True)):
            adapter = CodexAdapter()
            adapter._processes["attempt-1"] = (Mock(pid=424242), pgid, grace)
            with self.subTest(pgid=pgid, grace=grace), patch("os.getpgrp", return_value=7), patch("os.killpg") as killpg:
                adapter.cancel({"adapter_id": "codex", "attempt_id": "attempt-1"})
            killpg.assert_not_called()
        for handle in ({}, {"adapter_id": "other", "attempt_id": "attempt-1"}):
            with self.assertRaises(EOSValidationError):
                self.adapter.cancel(handle)


if __name__ == "__main__":
    unittest.main()
