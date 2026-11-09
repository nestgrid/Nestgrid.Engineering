"""Offline owner-transfer fixtures; no native provider or genuine delivery."""
import copy
import hashlib
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from eos.core.contracts import validate_record
from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, digest, loads
from eos.runtime.assigned_output_policy import AssignedOutputPolicy
from eos.runtime.service import RuntimeService
from tests.support import Fixture, HANDOVER


class NextAssignmentTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()
        self.addCleanup(self.f.close)
        self.f.config["product"]["permissions"]["actions"].append("write-assigned-output")
        self.f.write_config()
        self.service = RuntimeService(self.f.root, self.f.state,
            control_check=lambda request, context: True, policy_check=AssignedOutputPolicy(self.f.root))
        self.addCleanup(lambda: self.service.close())
        self.snapshot = self.service.context("eos.json", "test")["snapshot_id"]
        self.service.start(self.snapshot)
        self.service.enrol("test", "docs/approval.md", confirm=True)
        self.calls = []
        self.request = self.f.request(self.service)

    def result(self, request):
        self.calls.append(request["attempt_id"])
        text = HANDOVER.replace("status: Fixture only", "status: Fixture only\nowner: Software Engineer")
        text = text.replace("next_role: Software Engineer", "next_role: Independent Reviewer").replace(
            "next_profile: ExampleEngineer", "next_profile: ExampleReviewer").replace(
            "next_stage: Engineering", "next_stage: Engineering Review").replace(
            "approval_required: Fixture only, no real authority.", "approval_required: None").replace(
            "blockers: None in synthetic test.", "blockers: None")
        raw = text.encode()
        (self.f.root / "output/result.md").write_bytes(raw)
        return {"schema_version": 1, "attempt_id": request["attempt_id"], "outcome": "completed",
                "evidence": [{"schema_version": 1, "artifact_id": "owner-output",
                    "producer_id": "test-performer", "attempt_id": request["attempt_id"],
                    "path": "output/result.md", "sha256": hashlib.sha256(raw).hexdigest(),
                    "input_refs": request["input_refs"], "verification": "candidate", "method": "fixture-only"}]}

    def complete(self, mutate=None, *, verify=True):
        def output(request):
            result = self.result(request)
            if mutate:
                mutate(result)
            return result
        self.service.dispatch("test", self.request, SimpleNamespace(invoke=output))
        if verify:
            self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.work = self.service.ledger.work("test")

    def record(self, **overrides):
        args = {"snapshot_id": self.work["snapshot_id"], "generation": self.work["generation"]}
        return self.service.record_next_assignment("test", "attempt-1", "engineering-review", **(args | overrides))

    def export(self):
        return self.service.ledger.export("test")

    def replace_attempt(self, mutate):
        row = self.service.ledger.db.execute("SELECT payload FROM attempts WHERE id='attempt-1'").fetchone()
        value = loads(row[0])
        mutate(value)
        self.service.ledger.db.execute("UPDATE attempts SET payload=? WHERE id='attempt-1'", (canonical(value),))

    def replace_event(self, kind, mutate):
        row = self.service.ledger.db.execute("SELECT sequence,payload FROM events WHERE kind=? ORDER BY sequence DESC", (kind,)).fetchone()
        value = loads(row["payload"])
        mutate(value)
        self.service.ledger.db.execute("UPDATE events SET payload=? WHERE sequence=?", (canonical(value), row["sequence"]))

    def test_records_target_context_envelope_and_configured_grant_without_dispatch(self):
        self.complete()
        verified = self.export()
        source = verified["attempts"]
        policy = next(e["payload"] for e in verified["events"] if e["kind"] == "policy-checked")
        self.assertEqual(policy["output_source"], "repository")
        assignment = self.record()
        validate_record("Envelope", assignment["envelope"])
        validate_record("Grant", assignment["grant"])
        self.assertEqual(assignment["envelope"]["owner_role"], "Independent Reviewer")
        self.assertEqual(assignment["envelope"]["profile"], "ExampleReviewer")
        self.assertEqual(assignment["envelope"]["performer_id"], "different-performer")
        self.assertEqual(assignment["adapter_id"], "codex")
        self.assertEqual(assignment["envelope"]["grant_sha256"], digest(assignment["grant"]))
        self.assertEqual(self.export()["attempts"], source)
        status = self.service.status("test")
        self.assertEqual(status["route"]["next_role"], "Independent Reviewer")
        self.assertEqual(status["state"], "blocked")
        self.assertEqual(status["generation"], self.work["generation"] + 1)
        context = self.service._snapshot(assignment["snapshot_id"])
        self.assertEqual(context["authority_refs"][:-1], self.request["input_refs"])
        self.assertEqual(context["authority_refs"][-1]["path"], "output/result.md")
        self.assertEqual(context["handover_transition"]["source_snapshot_id"], self.snapshot)
        self.assertFalse(context["authority_authenticated"])
        self.assertFalse(status["genuine_dispatch_enabled"])
        self.assertFalse(assignment["automatic_next_dispatch"])
        self.assertFalse(assignment["genuine_delivery_evidence"])
        self.assertEqual(self.calls, ["attempt-1"])

    def test_legacy_file_backed_policy_receipt_can_transfer_and_reopen(self):
        self.complete()
        self.replace_event("policy-checked", lambda policy: policy.pop("output_source"))
        policy = next(e for e in self.export()["events"] if e["kind"] == "policy-checked")
        self.replace_event("handover-ready", lambda ready: ready.update(
            policy_receipt={"sequence": policy["sequence"], "sha256": digest(policy["payload"])}))
        self.record()
        self.service.close()
        self.service = RuntimeService(self.f.root, self.f.state, existing_only=True)
        self.assertEqual(self.service.status("test")["route"]["next_role"], "Independent Reviewer")

    def test_result_claiming_staged_method_cannot_use_repository_output_at_verification(self):
        self.complete(lambda result: result["evidence"][0].update(method="staged-fixture"), verify=False)
        before = self.export()
        with (patch("eos.runtime.service.read_bytes", side_effect=AssertionError("read repository output")),
              self.assertRaisesRegex(EOSValidationError, "Staged fixture output receipt")):
            self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.assertEqual(self.export(), before)

    def test_replay_refused_with_original_and_current_generation(self):
        self.complete()
        self.record()
        before = self.export()
        with self.assertRaises(EOSValidationError):
            self.record()
        with self.assertRaises(EOSValidationError):
            self.record(snapshot_id=before["work"]["snapshot_id"], generation=before["work"]["generation"])
        self.assertEqual(self.export(), before)
        self.assertEqual(len([e for e in before["events"] if e["kind"] == "next-assignment"]), 1)

    def test_stale_generation_snapshot_and_boolean_generation_refused(self):
        self.complete()
        before = self.export()
        for args in ({"generation": self.work["generation"] - 1}, {"snapshot_id": "0" * 64}, {"generation": True}):
            with self.subTest(args=args), self.assertRaises(EOSValidationError):
                self.record(**args)
        self.assertEqual(self.export(), before)

    def test_result_without_runtime_verification_cannot_assign(self):
        self.complete(verify=False)
        with self.assertRaises(EOSValidationError):
            self.record()
        self.assertFalse(any(e["kind"] == "next-assignment" for e in self.export()["events"]))

    def test_pause_api_holds_verified_handover_until_explicit_resume(self):
        self.complete()
        self.service.pause("test")
        before = self.export()
        with self.assertRaisesRegex(EOSValidationError, "Paused"):
            self.record()
        self.assertEqual(self.export(), before)
        self.service.resume("test")
        self.work = self.service.ledger.work("test")
        self.assertEqual(self.record()["envelope"]["owner_role"], "Independent Reviewer")

    def test_pause_uncertain_failed_cancelled_and_pending_question_refused(self):
        self.complete()
        for state in ("paused", "outcome-uncertain", "failed", "cancelled", "awaiting-decision", "blocked"):
            self.service.ledger.db.execute("UPDATE work SET state=?", (state,))
            before = self.export()
            with self.subTest(state=state), self.assertRaises(EOSValidationError):
                self.record()
            self.assertEqual(self.export(), before)
        self.service.ledger.db.execute("UPDATE work SET state='handover-ready',question='{}'")
        with self.assertRaises(EOSValidationError):
            self.record()

    def test_uncertain_attempt_blocks_even_when_work_claims_completed(self):
        self.complete()
        self.service.ledger.db.execute("INSERT INTO attempts VALUES(?,?,?,?)",
                                      ("uncertain", "test", "outcome-uncertain", "{}"))
        before = self.export()
        with self.assertRaises(EOSValidationError):
            self.record()
        self.assertEqual(self.export(), before)

    def test_missing_or_conflicting_policy_receipt_and_handover_refused(self):
        self.complete()
        original = self.export()
        for kind, mutation in (("policy-checked", {"outcome": "failed"}),
                               ("policy-checked", {"request_sha256": "0" * 64}),
                               ("policy-checked", {"output_refs": []}),
                               ("handover-ready", {"next_role": "Software Engineer"})):
            self.replace_event(kind, lambda v: v.update(mutation))
            with self.subTest(kind=kind, mutation=mutation), self.assertRaises(EOSValidationError):
                self.record()
            for event in original["events"]:
                self.service.ledger.db.execute("UPDATE events SET payload=? WHERE sequence=?",
                                              (canonical(event["payload"]), event["sequence"]))
        self.service.ledger.db.execute("DELETE FROM events WHERE kind='policy-checked'")
        with self.assertRaises(EOSValidationError):
            self.record()

    def test_changed_source_request_or_producer_does_not_become_owner_evidence(self):
        self.complete()
        original = self.export()["attempts"][0]["payload"]
        mutations = [lambda v: v["request"]["envelope"].update(performer_id="forged"),
                     lambda v: v["request"].update(adapter_id="forged"),
                     lambda v: v["request"]["envelope"].update(workflow_id="forged"),
                     lambda v: v["result"]["evidence"][0].update(producer_id="forged"),
                     lambda v: v["result"]["evidence"][0].update(verification="failed"),
                     lambda v: v["result"]["evidence"][0].update(input_refs=[])]
        for mutation in mutations:
            self.replace_attempt(mutation)
            before = self.export()
            with self.subTest(mutation=mutation), self.assertRaises(EOSValidationError):
                self.record()
            self.assertEqual(self.export(), before)
            self.service.ledger.db.execute("UPDATE attempts SET payload=? WHERE id='attempt-1'", (canonical(original),))

    def test_protected_path_or_symlink_output_is_not_handover_evidence(self):
        self.complete()
        original = (self.f.root / "output/result.md").read_bytes()
        (self.f.root / "docs/copied.md").write_bytes(original)
        self.replace_attempt(lambda v: v["result"]["evidence"][0].update(path="docs/copied.md"))
        with self.assertRaises(EOSValidationError):
            self.record()
        self.replace_attempt(lambda v: v["result"]["evidence"][0].update(path="output/result.md"))
        (self.f.root / "output/result.md").unlink()
        (self.f.root / "output/result.md").symlink_to(self.f.root / "docs/copied.md")
        with self.assertRaises(EOSValidationError):
            self.record()

    def test_changed_owner_output_or_pinned_authority_refused(self):
        self.complete()
        path = self.f.root / "output/result.md"
        original = path.read_bytes()
        path.write_bytes(original + b"changed")
        before = self.export()
        with self.assertRaises(EOSValidationError):
            self.record()
        self.assertEqual(self.export(), before)
        path.write_bytes(original)
        (self.f.root / "docs/approval.md").write_text("# Test Approval\n\n## Decision\nChanged\n")
        with self.assertRaises(EOSValidationError):
            self.record()

    def test_configured_target_adapter_performer_profile_grant_and_edge_changes_refused(self):
        self.complete()
        original = copy.deepcopy(self.f.config)
        changes = [lambda c: c["bindings"]["Independent Reviewer"].update(adapter_id="other"),
                   lambda c: c["bindings"]["Independent Reviewer"].update(performer_id="other"),
                   lambda c: c["bindings"]["Independent Reviewer"].update(profile="other"),
                   lambda c: c["product"]["permissions"]["write_roots"].append("docs"),
                   lambda c: c["edges"][0].update(required_approval_paths=["docs/approval.md"])]
        for change in changes:
            self.f.config = copy.deepcopy(original)
            change(self.f.config)
            self.f.write_config()
            with self.subTest(change=change), self.assertRaises(EOSValidationError):
                self.record()
        self.f.config = original
        self.f.write_config()

    def test_changed_principal_scope_and_unenrolled_binding_refused(self):
        self.complete()
        original = self.work["binding"]
        for mutation in ({"uid": -1}, {"scope": "other"}, {"principal_binding_id": "other"},
                         {"config_sha256": "0" * 64}):
            self.service.ledger.db.execute("UPDATE work SET binding=?", (canonical(loads(original) | mutation),))
            with self.subTest(mutation=mutation), self.assertRaises(EOSValidationError):
                self.record()
        self.service.ledger.db.execute("UPDATE work SET binding=?", (original,))
        with patch("eos.runtime.next_assignment.os.getuid", return_value=-1):
            with self.assertRaises(EOSValidationError):
                self.record()

    def test_source_grant_narrowing_is_retained_and_outputs_are_protected(self):
        self.request["grant"].update(read_roots=[], actions=["write-assigned-output"], deadline_seconds=10)
        self.request["envelope"]["grant_sha256"] = digest(self.request["grant"])
        self.complete()
        grant = self.record()["grant"]
        for key in ("read_roots", "write_roots", "tools", "actions", "deadline_seconds"):
            self.assertEqual(grant[key], self.request["grant"][key])
        self.assertIn(str(self.service.root / "output/result.md"), grant["protected_paths"])

    def test_changed_grant_binding_or_permission_ceiling_refused(self):
        self.complete()
        original = self.export()["attempts"][0]["payload"]
        changes = [{"principal_binding_id": "forged"}, {"write_roots": [str(self.f.base)]},
                   {"protected_paths": []}, {"deadline_seconds": 1000}]
        for change in changes:
            def mutate(value):
                value["request"]["grant"].update(change)
                value["request"]["envelope"]["grant_sha256"] = digest(value["request"]["grant"])
            self.replace_attempt(mutate)
            with self.subTest(change=change), self.assertRaises(EOSValidationError):
                self.record()
            self.service.ledger.db.execute("UPDATE attempts SET payload=? WHERE id='attempt-1'", (canonical(original),))

    def test_reserved_gate_cannot_be_bypassed_by_verified_state_and_handover_event(self):
        self.service.close()
        self.f.config["edges"][0]["required_approval_paths"] = ["docs/approval.md"]
        self.f.write_config()
        self.service = RuntimeService(self.f.root, self.f.base / "reserved-controller",
            control_check=lambda r, c: True, policy_check=AssignedOutputPolicy(self.f.root))
        self.snapshot = self.service.context("eos.json", "test")["snapshot_id"]
        self.service.start(self.snapshot)
        self.service.enrol("test", "docs/approval.md", confirm=True)
        self.request = self.f.request(self.service)
        self.complete(verify=False)
        with self.assertRaises(EOSValidationError):
            self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.service.ledger.db.execute("UPDATE attempts SET state='verified'")
        self.service.ledger.db.execute("UPDATE work SET state='handover-ready'")
        self.service.ledger.event("test", "handover-ready", {"attempt_id": "attempt-1", "edge_id": "engineering-review",
            "next_role": "Independent Reviewer", "next_profile": "ExampleReviewer"})
        self.work = self.service.ledger.work("test")
        with self.assertRaisesRegex(EOSValidationError, "Reserved"):
            self.record()

    def test_configured_self_assessment_performer_is_refused(self):
        self.service.close()
        self.f.config["bindings"]["Independent Reviewer"]["performer_id"] = "test-performer"
        self.f.write_config()
        self.service = RuntimeService(self.f.root, self.f.base / "self-assessment-controller",
            control_check=lambda r, c: True, policy_check=AssignedOutputPolicy(self.f.root))
        self.snapshot = self.service.context("eos.json", "test")["snapshot_id"]
        self.service.start(self.snapshot)
        self.service.enrol("test", "docs/approval.md", confirm=True)
        self.request = self.f.request(self.service)
        self.complete(verify=False)
        with self.assertRaisesRegex(EOSValidationError, "distinct"):
            self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.assertEqual(self.service.status("test")["state"], "result-received")

    def test_two_routing_outputs_are_ambiguous_even_when_both_match(self):
        def duplicate(result):
            raw = (self.f.root / "output/result.md").read_bytes()
            (self.f.root / "output/second.md").write_bytes(raw)
            result["evidence"].append(result["evidence"][0] | {"artifact_id": "second", "path": "output/second.md"})
        self.complete(duplicate, verify=False)
        with self.assertRaisesRegex(EOSValidationError, "Exactly one"):
            self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.assertEqual(self.service.status("test")["state"], "result-received")

    def test_free_text_approval_or_blocker_does_not_create_eligibility(self):
        self.complete()
        for field, value in (("approval_required", "Sponsor approval"), ("blockers", "Awaiting Security"),
                             ("approval_required", "Probably none")):
            path = self.f.root / "output/result.md"
            old = path.read_bytes()
            raw = old.replace((field + ": None").encode(), (field + ": " + value).encode())
            path.write_bytes(raw)
            self.replace_attempt(lambda v: v["result"]["evidence"][0].update(sha256=hashlib.sha256(raw).hexdigest()))
            # Even a matching trusted policy receipt cannot discharge this condition.
            self.replace_event("policy-checked", lambda v: v.update(output_refs=[{
                "path": "output/result.md", "sha256": hashlib.sha256(raw).hexdigest()}]))
            with self.subTest(field=field, value=value), self.assertRaisesRegex(EOSValidationError, "approval or blocker"):
                self.record()
            path.write_bytes(old)

    def test_crash_during_publication_rolls_back_snapshot_event_and_owner(self):
        self.complete()
        before = self.export()
        snapshots = self.service.ledger.db.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0]
        event = self.service.ledger.event
        def fail(initiative, kind, payload):
            event(initiative, kind, payload)
            if kind == "next-assignment":
                raise KeyboardInterrupt("synthetic interruption before commit")
        with patch.object(self.service.ledger, "event", side_effect=fail):
            with self.assertRaises(KeyboardInterrupt):
                self.record()
        self.assertEqual(self.export(), before)
        self.assertEqual(self.service.ledger.db.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0], snapshots)
        self.assertEqual(self.record()["envelope"]["owner_role"], "Independent Reviewer")
        self.assertEqual(self.calls, ["attempt-1"])

    def test_concurrent_controllers_publish_one_assignment(self):
        self.complete()
        barrier = threading.Barrier(2)
        results = []
        errors = []
        def compete():
            service = RuntimeService(self.f.root, self.f.state)
            try:
                barrier.wait(timeout=5)
                results.append(service.record_next_assignment("test", "attempt-1", "engineering-review",
                    snapshot_id=self.work["snapshot_id"], generation=self.work["generation"]))
            except BaseException as exc:
                errors.append(exc)
            finally:
                service.close()
        threads = [threading.Thread(target=compete) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
            self.assertFalse(thread.is_alive())
        self.assertEqual(len(results), 1)
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], EOSValidationError)
        self.assertEqual(len([e for e in self.export()["events"] if e["kind"] == "next-assignment"]), 1)
        self.assertEqual(self.calls, ["attempt-1"])

    def test_restart_pause_resume_retain_new_owner_and_cannot_dispatch_completed_work(self):
        self.complete()
        assignment = self.record()
        self.service.close()
        self.service = RuntimeService(self.f.root, self.f.state)
        restarted = self.service.status("test")
        self.assertEqual(restarted["snapshot_id"], assignment["snapshot_id"])
        self.assertEqual(restarted["next_action"],
                         "Next owner recorded. Establish the next execution grant and verified controls before dispatch.")
        self.assertEqual(self.service.pause("test")["state"], "paused")
        status = self.service.resume("test")
        self.assertEqual(status["state"], "blocked")
        self.assertEqual(status["route"]["next_role"], "Independent Reviewer")
        next_request = {**self.request, "attempt_id": "attempt-2", "envelope": assignment["envelope"],
                        "grant": assignment["grant"], "input_refs": assignment["envelope"]["authority_refs"]}
        with self.assertRaises(EOSValidationError):
            self.service.dispatch("test", next_request, SimpleNamespace(invoke=lambda r: self.fail("Dispatch held")))
        with self.assertRaises(EOSValidationError):
            self.service.execute("test", next_request)
        self.assertEqual(len(self.export()["attempts"]), 1)
        self.assertEqual(self.calls, ["attempt-1"])

    def test_transition_and_recovery_have_no_process_network_or_adapter_entry_point(self):
        self.complete()
        with patch("subprocess.Popen", side_effect=AssertionError("No process allowed")) as process, \
                patch("socket.socket", side_effect=AssertionError("No network allowed")) as network, \
                patch("eos.runtime.composition.operator_adapter", side_effect=AssertionError("No adapter allowed")) as adapter:
            self.record()
            self.service.status("test")
            self.service.pause("test")
            self.service.resume("test")
            process.assert_not_called()
            network.assert_not_called()
            adapter.assert_not_called()
        self.assertEqual(self.calls, ["attempt-1"])
        self.assertEqual(len(self.export()["attempts"]), 1)

    def test_consumption_survives_replayed_old_work_pointer(self):
        self.complete()
        self.record()
        self.service.ledger.db.execute("UPDATE work SET snapshot_id=?,state='handover-ready',generation=?",
                                      (self.work["snapshot_id"], self.work["generation"]))
        with self.assertRaisesRegex(EOSValidationError, "consumed"):
            self.record()

    def test_derived_context_revalidates_owner_bytes_and_source_receipts_after_restart(self):
        self.complete()
        self.record()
        self.replace_event("policy-checked", lambda v: v.update(outcome="unavailable"))
        with self.assertRaises(EOSValidationError):
            self.service.status("test")
        with self.assertRaises(EOSValidationError):
            self.service.resume("test")

    def test_persisted_assignment_grant_or_adapter_tampering_is_detected(self):
        self.complete()
        assignment = self.record()
        for mutation in ({"adapter_id": "forged"}, {"grant": assignment["grant"] | {"tools": ["forged"]}}):
            self.replace_event("next-assignment", lambda v: v.update(mutation))
            with self.subTest(mutation=mutation), self.assertRaises(EOSValidationError):
                self.service.status("test")
            self.replace_event("next-assignment", lambda v: v.update(assignment))

    def test_staleness_between_validation_and_publication_rolls_back(self):
        self.complete()
        before = self.export()
        original = self.service._snapshot
        calls = []
        def change_before_final_check(ident):
            calls.append(ident)
            if len(calls) == 2:
                path = self.f.root / "output/result.md"
                path.write_bytes(path.read_bytes() + b"\nchanged before publication\n")
            return original(ident)
        with patch.object(self.service, "_snapshot", side_effect=change_before_final_check):
            with self.assertRaises(EOSValidationError):
                self.record()
        self.assertEqual(self.export(), before)


if __name__ == "__main__":
    unittest.main()
