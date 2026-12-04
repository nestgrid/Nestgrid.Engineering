"""Exercise authorised controller sequencing with in-memory EOS-owned performers."""
import hashlib
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from eos.runtime.assigned_output_policy import AssignedOutputPolicy
from eos.runtime.next_assignment import NextAssignment
from eos.runtime.service import RuntimeService
from tests.support import Fixture, HANDOVER


class SequentialDispatcherTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()
        self.addCleanup(self.f.close)
        self.addCleanup(self.close_service)
        self.service = None
        self.calls = []
        self.adapter = SimpleNamespace(invoke=self.complete)
        self.f.config["product"]["permissions"]["actions"].append("write-assigned-output")
        self.f.config["product"]["permissions"]["read_roots"].append("inputs")
        (self.f.root / "inputs").mkdir()
        (self.f.root / "docs/handover.md").write_text(
            HANDOVER.replace("Fixture only, no real authority.", "None").replace("None in synthetic test.", "None"))
        self.roles = ["Software Engineer", "Independent Reviewer", "Quality Engineer", "Security Engineer"]
        self.outputs = ["output/engineering", "output/review", "output/quality"]
        for idx, role in enumerate(self.roles[2:], 2):
            self.f.config["bindings"][role] = {"profile": f"Example{idx}", "performer_id": f"performer-{idx}",
                                               "adapter_id": "codex"}
        self.edges = []
        for idx, output in enumerate(self.outputs):
            (self.f.root / output).mkdir()
            self.edges.append({"edge_id": f"step-{idx}", "source_role": self.roles[idx],
                "target_role": self.roles[idx + 1],
                "target_profile": self.f.config["bindings"][self.roles[idx + 1]]["profile"],
                "target_stage": f"Stage {idx + 1}", "required_approval_paths": [],
                "assignment": {"objective": f"Complete fixture step {idx}", "output_schema_id": "eos-result-v1",
                               "read_roots": ["inputs"], "write_roots": [output], "tools": [],
                               "actions": ["inspect", "write-assigned-output"]}})
        self.f.config["edges"] = self.edges

    def open_service(self):
        self.service = RuntimeService(self.f.root, self.f.state,
            control_check=lambda request, context: True, policy_check=AssignedOutputPolicy(self.f.root))

    def close_service(self):
        if self.service is not None:
            self.service.close()
            self.service = None

    def start(self):
        self.f.write_config()
        self.open_service()
        self.service.start(self.service.context("eos.json", "test")["snapshot_id"])
        self.service.enrol("test", "docs/approval.md", confirm=True)

    def current(self):
        work = self.service.ledger.work("test")
        return {"snapshot_id": work["snapshot_id"], "generation": work["generation"]}

    def prepare(self):
        return self.service.prepare_request("test", **self.current())

    def advance(self, adapter=None, **overrides):
        return self.service.advance_sequential("test", adapter or self.adapter, **(self.current() | overrides))

    def complete(self, request, *, approval="None", blocker="None"):
        self.calls.append(request)
        edge = next(e for e in self.edges if e["edge_id"] == request["envelope"]["edge_id"])
        envelope = request["envelope"]
        path = str((self.service.root / request["grant"]["write_roots"][0] / "handover.md").relative_to(
            self.service.root))
        raw = f"""# Fixture transfer

```yaml
owner: {envelope['owner_role']}
handover_routing:
  next_role: {edge['target_role']}
  next_profile: {edge['target_profile']}
  next_stage: {edge['target_stage']}
  next_action: Continue the fixture.
  approval_required: {approval}
  blockers: {blocker}
```
""".encode()
        (self.f.root / path).write_bytes(raw)
        return {"schema_version": 1, "attempt_id": request["attempt_id"], "outcome": "completed",
                "evidence": [{"schema_version": 1, "artifact_id": "handover", "producer_id": envelope["performer_id"],
                              "attempt_id": request["attempt_id"], "path": path, "input_refs": request["input_refs"],
                              "sha256": hashlib.sha256(raw).hexdigest(), "verification": "candidate", "method": "fixture"}]}

    def test_three_distinct_handoffs_with_restart_and_protected_outputs(self):
        self.start()
        for idx, role in enumerate(self.roles[:-1]):
            with self.subTest(role=role):
                before = self.service.ledger.export("test")
                request = self.prepare()
                self.assertEqual(self.service.ledger.export("test"), before)
                self.assertEqual(request["objective"], f"Complete fixture step {idx}")
                self.assertEqual(request["envelope"]["owner_role"], role)
                self.assertEqual(request["grant"]["write_roots"], [str(self.service.root / self.outputs[idx])])
                self.assertEqual(request["envelope"]["grant_sha256"], digest(request["grant"]))
                self.assertNotIn("continuation", request)
                for output in self.outputs[:idx]:
                    self.assertIn(str(self.service.root / output / "handover.md"), request["grant"]["protected_paths"])
                self.assertEqual(self.advance()["outcome"], "completed")
                self.close_service()
                self.open_service()
                self.assertEqual(self.advance()["state"], "handover-ready")
                self.assertEqual(self.service.status("test")["state"], "handover-ready")
                self.close_service()
                self.open_service()
                assignment = self.advance()
                self.assertEqual(assignment["envelope"]["owner_role"], self.roles[idx + 1])
                self.assertFalse(assignment["genuine_delivery_evidence"])
        with self.assertRaisesRegex(EOSValidationError, "explicit unreserved"):
            self.advance()
        self.assertEqual(len(self.calls), 3)
        self.assertFalse(self.service.status("test")["genuine_dispatch_enabled"])

    def test_forged_grant_with_valid_digest_and_stale_generation_cannot_dispatch(self):
        self.start()
        request = self.prepare()
        request["grant"]["write_roots"] = [str(self.f.root / "output")]
        request["envelope"]["grant_sha256"] = digest(request["grant"])
        with self.assertRaisesRegex(EOSValidationError, "admitted Role assignment"):
            self.service.dispatch("test", request, self.adapter)
        old = self.current()
        stale = self.prepare()
        self.service.pause("test")
        self.service.resume("test")
        with self.assertRaisesRegex(EOSValidationError, "Stale"):
            self.advance(**old)
        with self.assertRaisesRegex(EOSValidationError, "admitted Role assignment"):
            self.service.dispatch("test", stale, self.adapter)
        self.assertEqual(self.calls, [])

    def test_reserved_or_ambiguous_edge_stops_before_invocation(self):
        self.edges[0]["required_approval_paths"] = ["docs/approval.md"]
        self.start()
        with self.assertRaisesRegex(EOSValidationError, "explicit unreserved"):
            self.advance()
        self.assertEqual(self.calls, [])

    def test_ambiguous_outgoing_edge_cannot_select_one(self):
        self.edges.append({**self.edges[0], "edge_id": "alternate"})
        self.start()
        with self.assertRaisesRegex(EOSValidationError, "explicit unreserved"):
            self.advance()
        self.assertEqual(self.calls, [])

    def test_output_ceiling_and_protected_predecessor_are_enforced(self):
        self.edges[1]["assignment"]["write_roots"] = ["output"]
        self.start()
        self.advance()
        self.advance()
        self.advance()
        with self.assertRaisesRegex(EOSValidationError, "overlaps protected"):
            self.advance()
        self.assertEqual(len(self.calls), 1)

    def test_case_alias_cannot_overwrite_a_predecessor_output(self):
        self.edges[1]["assignment"]["write_roots"] = ["output/Engineering"]
        self.start()
        for _ in range(3):
            self.advance()
        original = self.f.root / self.outputs[0] / "handover.md"
        before = original.read_bytes()
        with self.assertRaisesRegex(EOSValidationError, "alias spelling|overlaps protected"):
            self.advance()
        self.assertEqual(original.read_bytes(), before)
        self.assertEqual(len(self.service.ledger.export("test")["attempts"]), 1)
        self.assertEqual(len(self.calls), 1)

    def test_independent_review_of_earlier_performer_refuses_transfer(self):
        reviewer = self.f.config["bindings"]["Independent Reviewer"]
        reviewer["performer_id"] = self.f.config["bindings"]["Software Engineer"]["performer_id"]
        self.edges[0].update(target_role="Quality Engineer", target_profile="Example2")
        self.edges[1].update(source_role="Quality Engineer", target_role="Independent Reviewer",
                             target_profile=reviewer["profile"])
        self.edges[2]["source_role"] = "Independent Reviewer"
        self.start()
        for _ in range(4):
            self.advance()
        self.close_service()
        self.open_service()
        with self.assertRaisesRegex(EOSValidationError, "performed work under review"):
            self.advance()
        self.assertEqual(self.service.status("test")["state"], "result-received")
        self.assertEqual(self.service.status("test")["route"]["next_role"], "Quality Engineer")
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(len(self.service.ledger.export("test")["attempts"]), 2)

    def test_detached_review_requires_verified_subject_before_intent(self):
        route = self.f.root / "docs/handover.md"
        route.write_text(route.read_text().replace("next_role: Software Engineer", "next_role: Independent Reviewer")
                         .replace("next_profile: ExampleEngineer", "next_profile: ExampleReviewer"))
        self.start()
        with self.assertRaisesRegex(EOSValidationError, "requires a verified subject"):
            self.advance()
        self.assertEqual(self.calls, [])
        self.assertEqual(self.service.ledger.export("test")["attempts"], [])

    def test_sponsor_target_is_held_at_the_decision_boundary(self):
        self.f.config["bindings"]["Project Sponsor"] = {"profile": "Sponsor", "performer_id": "sponsor",
                                                        "adapter_id": "codex"}
        self.edges[0].update(target_role="Project Sponsor", target_profile="Sponsor")
        self.start()
        with self.assertRaisesRegex(EOSValidationError, "decision boundary"):
            self.advance()
        self.assertEqual(self.calls, [])
        self.assertEqual(self.service.ledger.export("test")["attempts"], [])

    def test_existing_result_for_sponsor_is_held_after_restart(self):
        self.f.config["bindings"]["Project Sponsor"] = {"profile": "Sponsor", "performer_id": "sponsor",
                                                        "adapter_id": "codex"}
        self.edges[0].update(edge_id="engineering-review", target_role="Project Sponsor", target_profile="Sponsor")
        self.edges[0].pop("assignment")
        self.start()
        self.service.dispatch("test", self.f.request(self.service), self.adapter)
        self.close_service()
        self.open_service()
        with self.assertRaisesRegex(EOSValidationError, "decision boundary"):
            self.advance()
        self.assertEqual(self.service.status("test")["state"], "result-received")
        self.assertEqual(len(self.calls), 1)

    def test_blocked_result_stays_held_before_and_after_restart(self):
        self.start()
        self.advance(SimpleNamespace(invoke=lambda request: self.complete(request, blocker="Awaiting assurance")))
        for _ in range(2):
            with self.assertRaisesRegex(EOSValidationError, "approval or blocker"):
                self.advance()
            self.assertEqual(self.service.status("test")["state"], "result-received")
            self.assertFalse(any(event["kind"] == "handover-ready" for event in self.service.ledger.export("test")["events"]))
            self.close_service()
            self.open_service()
        self.assertEqual(len(self.calls), 1)

    def assert_legacy_ready_is_held(self, target, profile, reason):
        # Recreate the stored receipt from controllers that published ready
        # before testing the full route.
        with patch.object(NextAssignment, "check_result_route",
                          return_value=({"next_role": target, "next_profile": profile}, None, None)):
            self.advance()
        self.close_service()
        self.open_service()
        before = self.service.ledger.export("test")
        status = self.service.status("test")
        self.assertEqual(before["work"]["state"], "handover-ready")
        self.assertEqual(status["state"], "blocked")
        self.assertIn("Reconcile the recorded handover", status["next_action"])
        self.assertEqual(status["route"]["next_role"], "Software Engineer")
        self.assertEqual(status["generation"], before["work"]["generation"])
        with self.assertRaisesRegex(EOSValidationError, reason):
            self.advance()
        self.assertEqual(self.service.ledger.export("test"), before)
        self.assertEqual(len(self.calls), 1)

    def test_status_holds_persisted_ineligible_ready_without_rewriting_history(self):
        self.start()
        self.advance(SimpleNamespace(invoke=lambda request: self.complete(request, blocker="Awaiting assurance")))
        self.assert_legacy_ready_is_held("Independent Reviewer", "ExampleReviewer", "approval or blocker")

    def test_status_holds_persisted_sponsor_ready_without_rewriting_history(self):
        self.f.config["bindings"]["Project Sponsor"] = {"profile": "Sponsor", "performer_id": "sponsor",
                                                        "adapter_id": "codex"}
        self.edges[0].update(edge_id="engineering-review", target_role="Project Sponsor", target_profile="Sponsor")
        self.edges[0].pop("assignment")
        self.start()
        self.service.dispatch("test", self.f.request(self.service), self.adapter)
        self.assert_legacy_ready_is_held("Project Sponsor", "Sponsor", "decision boundary")

    def test_symlink_change_after_control_check_stops_before_intent(self):
        self.start()
        output = self.f.root / self.outputs[0]

        def change_path(request, context):
            output.rmdir()
            output.symlink_to(self.f.root / "docs", target_is_directory=True)
            return True

        self.service.control_check = change_path
        with self.assertRaisesRegex(EOSValidationError, "symlink-free"):
            self.advance()
        self.assertEqual(self.calls, [])
        self.assertEqual(self.service.ledger.export("test")["attempts"], [])

    def test_pause_and_resume_at_second_verified_boundary_do_not_lose_completion(self):
        self.start()
        for _ in range(5):
            self.advance()
        self.assertEqual(self.service.pause("test")["state"], "handover-ready")
        with self.assertRaisesRegex(EOSValidationError, "Paused"):
            self.advance()
        self.assertEqual(self.service.resume("test")["state"], "handover-ready")
        self.assertEqual(self.advance()["envelope"]["owner_role"], "Quality Engineer")
        self.assertEqual(len(self.calls), 2)

    def test_interrupted_launch_stays_uncertain_after_restart(self):
        self.start()
        with patch.object(self.adapter, "invoke", side_effect=RuntimeError("fixture interrupted")) as invoke:
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                self.advance()
            self.close_service()
            self.open_service()
            self.assertEqual(self.service.resume("test")["state"], "outcome-uncertain")
            with self.assertRaisesRegex(EOSValidationError, "outcome-uncertain"):
                self.advance()
            invoke.assert_called_once()
        self.assertEqual(len(self.service.ledger.export("test")["attempts"]), 1)

    def test_later_policy_receipt_cannot_replace_the_committed_verification(self):
        self.start()
        self.advance()
        self.advance()
        previous = next(e["payload"] for e in self.service.ledger.export("test")["events"]
                        if e["kind"] == "policy-checked")
        with self.service.ledger.transaction():
            self.service.ledger.event("test", "policy-checked", previous | {"outcome": "failed"})
        self.assertEqual(self.advance()["envelope"]["owner_role"], "Independent Reviewer")
        self.assertEqual(len(self.calls), 1)

    def test_shipped_composition_cannot_use_prepared_request(self):
        self.start()
        self.service.control_check = None
        with self.assertRaisesRegex(EOSValidationError, "unverified"):
            self.service.execute("test", self.prepare())
        self.assertEqual(self.service.ledger.export("test")["attempts"], [])
