"""Synthetic recovery/authority tests; no provider executes or transfer counts."""
import copy
import hashlib
import json
import sqlite3
import unittest
from unittest.mock import patch
from eos.core.contracts import validate_record
from eos.core.errors import EOSValidationError
from eos.core.json_records import loads, digest
from eos.runtime.service import RuntimeService
from tests.support import Fixture, HANDOVER


class RuntimeStateTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()
        self.service = RuntimeService(self.f.root, self.f.state)
        self.snapshot = self.service.context("eos.json", "test")["snapshot_id"]
        self.service.start(self.snapshot)
        self.service.enrol("test", "docs/approval.md", confirm=True, decision_right="workflow-choice")

    def tearDown(self):
        self.service.close()
        self.f.close()

    def fixture_ports(self):
        # Explicit trusted fixture injection, never a production verification path.
        self.service.control_check = lambda request, context: True
        self.service.policy_check = lambda context, result, request: True

    def result(self, request, *, handover=True):
        data = HANDOVER.replace("next_role: Software Engineer", "next_role: Independent Reviewer").replace("next_profile: ExampleEngineer", "next_profile: ExampleReviewer").replace("next_stage: Engineering", "next_stage: Engineering Review") if handover else "ordinary output"
        # Fixture owner must be explicit; next owner alone is not a handover.
        data = data.replace("status: Fixture only", "status: Fixture only\nowner: Software Engineer").replace(
            "Fixture only, no real authority.", "None").replace("None in synthetic test.", "None")
        path = "output/result.md"
        raw = data.encode()
        (self.f.root / path).write_bytes(raw)
        return {"schema_version": 1, "attempt_id": request["attempt_id"], "outcome": "completed",
                "evidence": [{"schema_version": 1, "artifact_id": "result", "producer_id": "test-performer",
                              "attempt_id": request["attempt_id"], "path": path, "sha256": hashlib.sha256(raw).hexdigest(),
                              "input_refs": request["input_refs"], "verification": "candidate", "method": "synthetic-fixture"}]}

    def adapter(self, fn):
        class FixtureAdapter:
            def invoke(self, request):
                return fn(request)
        return FixtureAdapter()

    def test_default_controls_cannot_be_forged_in_request_or_bootstrap(self):
        request = self.f.request(self.service)
        never = self.adapter(lambda r: self.fail("Unverified provider was invoked"))
        with self.assertRaisesRegex(EOSValidationError, "controls are unverified"):
            self.service.dispatch("test", request, never)
        self.assertEqual(self.service.ledger.db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0], 0)
        self.assertFalse(self.service.status("test")["genuine_dispatch_enabled"])

    def test_request_grant_cannot_widen_context(self):
        self.fixture_ports()
        request = self.f.request(self.service)
        request["grant"]["write_roots"].append(str(self.f.base))
        request["envelope"]["grant_sha256"] = digest(request["grant"])
        with self.assertRaisesRegex(EOSValidationError, "exceeds"):
            self.service.dispatch("test", request, self.adapter(lambda r: self.fail()))

    def test_request_cannot_change_performer_principal_or_omit_controls(self):
        self.fixture_ports()
        for kind in ("performer", "principal", "controls"):
            request = self.f.request(self.service)
            if kind == "performer": request["envelope"]["performer_id"] = "forged"
            if kind == "principal": request["grant"]["principal_binding_id"] = "forged"
            if kind == "controls": request["envelope"]["required_capabilities"] = []
            request["envelope"]["grant_sha256"] = digest(request["grant"])
            with self.subTest(kind=kind), self.assertRaises(EOSValidationError):
                self.service.dispatch("test", request, self.adapter(lambda r: self.fail()))

    def test_failure_after_attempt_never_retries_on_fresh_resume(self):
        self.fixture_ports()
        def fail(_): raise OSError("fixture lost outcome")
        with self.assertRaises(OSError): self.service.dispatch("test", self.f.request(self.service), self.adapter(fail))
        self.service.close()
        self.service = RuntimeService(self.f.root, self.f.state)
        self.assertEqual(self.service.resume("test")["state"], "outcome-uncertain")
        self.assertEqual(len(self.service.export("test")["attempts"]), 1)
        with self.assertRaises(EOSValidationError):
            self.service.dispatch("test", self.f.request(self.service, "attempt-2"), self.adapter(lambda r: self.fail()))

    def test_intent_launch_gap_stays_uncertain(self):
        request = self.f.request(self.service)
        with self.service.ledger.transaction():
            self.service.ledger.db.execute("INSERT INTO attempts VALUES(?,?,?,?)", ("attempt-1", "test", "intent-recorded", json.dumps(request)))
        self.assertEqual(self.service.resume("test")["state"], "outcome-uncertain")
        self.assertEqual(self.service.export("test")["attempts"][0]["state"], "outcome-uncertain")

    def test_result_before_verification_recovers_without_dispatch(self):
        self.fixture_ports()
        self.service.dispatch("test", self.f.request(self.service), self.adapter(self.result))
        self.service.close()
        self.service = RuntimeService(self.f.root, self.f.state)
        self.assertEqual(self.service.resume("test")["state"], "result-received")

    def test_pause_during_fixture_attempt_does_not_publish_progress(self):
        self.fixture_ports()
        def complete(request):
            self.service.pause("test")
            return self.result(request)
        self.service.dispatch("test", self.f.request(self.service), self.adapter(complete))
        self.assertEqual(self.service.status("test")["state"], "paused")
        with self.assertRaises(EOSValidationError): self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.assertEqual(self.service.resume("test")["state"], "result-received")

    def test_success_requires_output_policy_and_real_matching_handover(self):
        self.fixture_ports()
        self.service.dispatch("test", self.f.request(self.service), self.adapter(self.result))
        self.service.policy_check = None
        with self.assertRaisesRegex(EOSValidationError, "policy"): self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.service.policy_check = lambda c, r, q: True
        result = self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.assertEqual(result["next_role"], "Independent Reviewer")
        self.assertFalse(result["genuine_delivery_evidence"])
        self.assertFalse(result["automatic_next_dispatch"])
        with self.assertRaises(EOSValidationError): self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.assertEqual(len([e for e in self.service.export("test")["events"] if e["kind"] == "handover-ready"]), 1)

    def test_plain_output_is_not_owner_handover(self):
        self.fixture_ports()
        self.service.dispatch("test", self.f.request(self.service), self.adapter(lambda r: self.result(r, handover=False)))
        with self.assertRaisesRegex(EOSValidationError, "handover"): self.service.verify_and_route("test", "attempt-1", "engineering-review")

    def test_evidence_change_and_wrong_edge_block_transfer(self):
        self.fixture_ports()
        self.service.dispatch("test", self.f.request(self.service), self.adapter(self.result))
        with self.assertRaises(EOSValidationError): self.service.verify_and_route("test", "attempt-1", "different-edge")
        (self.f.root / "output/result.md").write_text("changed")
        with self.assertRaisesRegex(EOSValidationError, "mismatch"): self.service.verify_and_route("test", "attempt-1", "engineering-review")

    def test_decision_requires_exact_pending_question_and_cannot_replay(self):
        pending = self.service.request_decision("test", "Synthetic choice", ["stop", "inspect"], edge_id="engineering-review", scope="test")
        with self.assertRaises(EOSValidationError): self.service.decision("test", pending["decision_id"], "inspect", "0" * 64)
        with patch("eos.runtime.service.os.getuid", return_value=-1):
            with self.assertRaises(EOSValidationError): self.service.decision("test", pending["decision_id"], "inspect", pending["question_sha256"])
        record = self.service.decision("test", pending["decision_id"], "inspect", pending["question_sha256"])
        validate_record("Approval", record)
        with self.assertRaises(EOSValidationError): self.service.decision("test", pending["decision_id"], "inspect", pending["question_sha256"])
        self.assertEqual(self.service.status("test")["state"], "blocked")
        self.assertFalse(self.service.status("test")["genuine_dispatch_enabled"])

    def test_authority_change_invalidates_decision_and_dispatch(self):
        pending = self.service.request_decision("test", "Synthetic", ["a", "b"], edge_id="engineering-review", scope="test")
        (self.f.root / "docs/approval.md").write_text("# Changed\n\n## Decision\n\nChanged.")
        with self.assertRaises(EOSValidationError): self.service.decision("test", pending["decision_id"], "a", pending["question_sha256"])
        with self.assertRaises(EOSValidationError): self.service.resume("test")

    def test_bootstrap_cannot_replace_binding_or_derive_git_identity(self):
        with self.assertRaises(EOSValidationError): self.service.enrol("test", "docs/approval.md", confirm=True, decision_right="workflow-choice")
        binding = loads(self.service.ledger.work("test")["binding"])
        self.assertIn("uid", binding)
        self.assertNotIn("git_author", binding)

    def test_completed_transfer_survives_resume_pause_and_restart_without_reexecution(self):
        self.fixture_ports()
        calls = []
        def complete(request):
            calls.append(request["attempt_id"])
            return self.result(request)
        self.service.dispatch("test", self.f.request(self.service), self.adapter(complete))
        self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.assertEqual(self.service.resume("test")["state"], "handover-ready")
        self.assertEqual(self.service.pause("test")["state"], "handover-ready")
        self.service.close()
        self.service = RuntimeService(self.f.root, self.f.state)
        self.fixture_ports()
        self.assertEqual(self.service.resume("test")["state"], "handover-ready")
        with self.assertRaises(EOSValidationError):
            self.service.dispatch("test", self.f.request(self.service, "attempt-2"), self.adapter(complete))
        self.assertEqual(calls, ["attempt-1"])
        self.assertEqual(len(self.service.export("test")["attempts"]), 1)

    def test_completed_attempt_cannot_be_replayed_even_with_old_blocked_work_state(self):
        self.fixture_ports()
        self.service.dispatch("test", self.f.request(self.service), self.adapter(self.result))
        self.service.verify_and_route("test", "attempt-1", "engineering-review")
        self.service.ledger.db.execute("UPDATE work SET state='blocked' WHERE initiative='test'")
        with self.assertRaisesRegex(EOSValidationError, "Completed work"):
            self.service.dispatch("test", self.f.request(self.service, "attempt-2"), self.adapter(lambda r: self.fail()))

    def test_out_of_scope_and_unbound_decision_requests_do_not_mutate_state(self):
        before = self.service.export("test")
        for edge, scope in [("not-enrolled", "test"), ("engineering-review", "other-initiative")]:
            with self.subTest(edge=edge, scope=scope), self.assertRaises(EOSValidationError):
                self.service.request_decision("test", "Fixture", ["a", "b"], edge_id=edge, scope=scope)
        self.assertEqual(self.service.export("test"), before)
        self.assertIsNone(self.service.ledger.work("test")["question"])

    def test_legacy_binding_without_explicit_decision_right_is_not_elevated(self):
        work = self.service.ledger.work("test")
        binding = loads(work["binding"])
        binding.pop("decision_rights")
        self.service.ledger.db.execute("UPDATE work SET binding=? WHERE initiative='test'", (json.dumps(binding),))
        with self.assertRaisesRegex(EOSValidationError, "right"):
            self.service.request_decision("test", "Fixture", ["a", "b"], edge_id="engineering-review", scope="test")
        self.assertIsNone(self.service.ledger.work("test")["question"])

    def test_tampered_pending_scope_or_options_are_not_captured_as_approval(self):
        question = self.service.request_decision("test", "Fixture", ["a", "b"], edge_id="engineering-review", scope="test")
        for mutation in [{"scope": "other"}, {"edge_id": "unknown"}, {"options": ["a", "forged"]}]:
            self.service.ledger.db.execute("UPDATE work SET question=? WHERE initiative='test'", (json.dumps(question | mutation),))
            with self.assertRaises(EOSValidationError):
                self.service.decision("test", question["decision_id"], "a", question["question_sha256"])
        self.assertEqual(self.service.ledger.db.execute("SELECT COUNT(*) FROM decisions").fetchone()[0], 0)

    def test_snapshot_tampering_and_future_state_schema_fail_closed(self):
        row = self.service.ledger.snapshot(self.snapshot)
        changed = row["payload"] | {"genuine_dispatch_enabled": True}
        self.service.ledger.db.execute("UPDATE snapshots SET payload=? WHERE id=?", (json.dumps(changed), self.snapshot))
        with self.assertRaisesRegex(EOSValidationError, "integrity"): self.service.status("test")
        self.service.close()
        db = sqlite3.connect(self.f.state / "state.sqlite3")
        db.execute("PRAGMA user_version=999"); db.close()
        with self.assertRaisesRegex(EOSValidationError, "schema"): RuntimeService(self.f.root, self.f.state)
        # Reopen only for teardown; restore the fixture, never a real state migration.
        db = sqlite3.connect(self.f.state / "state.sqlite3"); db.execute("PRAGMA user_version=1"); db.close()
        self.service = RuntimeService(self.f.root, self.f.state)


if __name__ == "__main__": unittest.main()
