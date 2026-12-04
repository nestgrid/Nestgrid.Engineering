"""The offline execution composition uses a real, fixed local helper."""
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import loads
from eos.core.provider_identity import ProviderIdentity
from eos.runtime.adapters.codex_working_files_fixture import prepare_working_files
from eos.runtime.composition import compose_helper_handover
from eos.runtime.provider_account_guard import ProviderAccountGuard
from eos.runtime.service import RuntimeService
from tests.support import Fixture, HANDOVER


ACCOUNT = ProviderIdentity("codex-chatgpt", "a" * 64, "b" * 64, "c" * 64)
OTHER_ACCOUNT = ProviderIdentity("codex-chatgpt", "d" * 64, "b" * 64, "c" * 64)
OTHER_WORKSPACE = ProviderIdentity("codex-chatgpt", "a" * 64, "e" * 64, "c" * 64)
HANDOVER_OUTPUT = """# Helper handover

```yaml
owner: {owner}
handover_routing:
  next_role: {target_role}
  next_profile: {target_profile}
  next_stage: {target_stage}
  next_action: Inspect evidence.
  approval_required: None
  blockers: None
```
"""


class HelperHandoverTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket", side_effect=AssertionError("network access")))
        self.fixture = Fixture()
        self.addCleanup(self.fixture.close)
        self.service = None
        self.addCleanup(self.close_service)
        root = self.fixture.root
        (root / "docs/handover.md").write_text(
            HANDOVER.replace("Fixture only, no real authority.", "None").replace("None in synthetic test.", "None"))
        (root / "inputs").mkdir()
        (root / "inputs/selected").write_bytes(b"Explicit synthetic input")
        (root / "inputs/excluded").write_bytes(b"Outside grant")
        permissions = self.fixture.config["product"]["permissions"]
        permissions["read_roots"].append("inputs")
        permissions["actions"] += ["write-assigned-output", "run-local-check"]
        permissions["tools"] = ["command"]
        self.fixture.config["edges"][0]["assignment"] = {
            "objective": "Review disposable helper output", "output_schema_id": "eos-result-v1",
            "read_roots": ["inputs/selected"], "write_roots": ["output/engineering"],
            "actions": permissions["actions"], "tools": permissions["tools"],
        }
        self.fixture.config["bindings"]["Quality Engineer"] = {
            "profile": "ExampleQuality", "performer_id": "quality-performer", "adapter_id": "codex",
        }
        self.fixture.config["edges"].append({
            "edge_id": "review-quality", "source_role": "Independent Reviewer",
            "target_role": "Quality Engineer", "target_profile": "ExampleQuality",
            "target_stage": "Quality", "required_approval_paths": [],
            "assignment": {**self.fixture.config["edges"][0]["assignment"], "write_roots": ["output/review"]},
        })
        self.fixture.write_config()
        self.open_service()
        self.service.start(self.service.context("eos.json", "test")["snapshot_id"])
        self.service.enrol("test", "docs/approval.md", confirm=True)
        self.record_observation("first", ACCOUNT, initial=True)

    def close_service(self):
        if self.service is not None:
            self.service.close()
            self.service = None

    def open_service(self):
        self.service = RuntimeService(self.fixture.root, self.fixture.state)

    def restart(self):
        self.close_service()
        self.open_service()

    def current(self):
        work = self.service.ledger.work("test")
        return {name: work[name] for name in ("snapshot_id", "generation")}

    def record_observation(self, observation_id, account, *, initial=False):
        # Only a trusted test seeds simulated metadata in a disposable controller.
        ledger = self.service.ledger
        binding = loads(ledger.work("test")["binding"])
        record = {"profile_id": "synthetic-profile", "observation_id": observation_id,
                  "identity": account.as_dict()}
        with ledger.transaction():
            ledger.event("test", "provider-identity-observed",
                         {**record, **self.current(), "principal_binding_id": binding["principal_binding_id"]})
            if initial:
                ledger.event("test", "provider-identity-bound",
                             {**record, "authority": "enrolled-local-operator-expectation-only"})

    def advance(self, adapter=None):
        return self.service.advance_sequential("test", adapter, **self.current())

    def account_guard(self, observe):
        return ProviderAccountGuard(self.service.ledger, observe, revalidate=self.service._snapshot)

    def invoke(self, responses, *, failed=False, corrupt=False):
        request = self.service.prepare_request("test", **self.current())
        attempt = request["attempt_id"]
        path = (Path(request["grant"]["write_roots"][0]) / "handover.md").relative_to(self.service.root).as_posix()
        edge = next(edge for edge in self.fixture.config["edges"] if edge["edge_id"] == request["envelope"]["edge_id"])
        text = HANDOVER_OUTPUT.format(owner=request["envelope"]["owner_role"], **edge).encode()
        evidence = {"schema_version": 1, "artifact_id": "helper-handover",
                    "producer_id": request["envelope"]["performer_id"], "attempt_id": attempt,
                    "path": path, "sha256": hashlib.sha256(text).hexdigest(),
                    "input_refs": request["input_refs"], "verification": "candidate", "method": "simulation"}
        result = {"schema_version": 1, "attempt_id": attempt, "outcome": "completed", "evidence": [evidence]}
        events = [{"type": "thread.started", "thread_id": "00000000-0000-4000-8000-000000000001"}]
        if failed:
            events.append({"type": "turn.failed", "error": {"code": "unavailable", "message": "Private mock error"}})
        else:
            events.extend([
                {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(result)}},
                {"type": "turn.completed"},
            ])
        stdout = b"".join((json.dumps(event) + "\n").encode() for event in events)
        with prepare_working_files(request, source=self.service.root,
                                   controller=self.service.ledger.directory) as workspace:
            account = self.account_guard(responses)
            adapter = compose_helper_handover(self.service, "test", workspace, account=account,
                stdout=stdout, outputs={path: b"mismatched bytes" if corrupt else text}, **self.current())
            return self.advance(adapter)

    def journal(self):
        return self.service.ledger.export("test")

    def test_local_helper_checked_output_routes_after_restart(self):
        phases = []
        def observe(phase, profile_id, attempt_id):
            phases.append(phase)
            return ACCOUNT
        self.assertEqual(self.invoke(observe)["outcome"], "completed")
        self.assertEqual(phases, ["before", "after"])
        self.assertEqual(list((self.fixture.root / "output").iterdir()), [])
        self.restart()
        self.assertEqual(self.advance()["state"], "handover-ready")
        self.restart()
        assignment = self.advance()
        self.assertEqual(assignment["envelope"]["owner_role"], "Independent Reviewer")
        self.assertFalse(assignment["genuine_delivery_evidence"])
        self.assertFalse(assignment["automatic_next_dispatch"])
        self.restart()
        self.assertEqual(self.invoke(observe)["outcome"], "completed")
        self.assertEqual(phases, ["before", "after", "before", "after"])
        self.restart()
        self.assertEqual(self.advance()["next_role"], "Quality Engineer")
        self.restart()
        next_owner = self.advance()
        self.assertEqual(next_owner["envelope"]["owner_role"], "Quality Engineer")
        self.assertFalse(next_owner["genuine_delivery_evidence"])

    def test_mismatch_or_missing_precheck_refuses_process_start(self):
        for value in (OTHER_ACCOUNT, OTHER_WORKSPACE, None):
            # Each prelaunch failure leaves its own durable held attempt.
            with self.subTest(value=value), patch("subprocess.Popen", side_effect=AssertionError("launch")):
                with self.assertRaises(EOSValidationError):
                    self.invoke(lambda phase, *_: value)
                self.assertEqual(self.service.status("test")["state"], "outcome-uncertain")
            if value is not None:
                self.doCleanups()
                self.setUp()

    def test_changed_or_missing_postcheck_withholds_output_and_transfer(self):
        for after in (OTHER_ACCOUNT, None):
            with self.subTest(after=after):
                with self.assertRaises(EOSValidationError):
                    self.invoke(lambda phase, *_: ACCOUNT if phase == "before" else after)
                self.restart()
                attempt, = self.journal()["attempts"]
                self.assertEqual(attempt["state"], "outcome-uncertain")
                self.assertNotIn("staged_output", attempt["payload"])
                with self.assertRaisesRegex(EOSValidationError, "outcome-uncertain"):
                    self.advance()
                self.assertEqual(list((self.fixture.root / "output").iterdir()), [])
            if after is not None:
                self.doCleanups()
                self.setUp()

    def test_failed_provider_response_keeps_candidate_out_of_ledger(self):
        self.assertEqual(self.invoke(lambda *_: ACCOUNT, failed=True)["outcome"], "failed")
        attempt, = self.journal()["attempts"]
        self.assertNotIn("staged_output", attempt["payload"])
        self.assertNotIn("Private mock error", json.dumps(self.journal()))
        with self.assertRaisesRegex(EOSValidationError, "Completion evidence"):
            self.advance()

    def test_collected_bytes_must_match_the_reported_evidence(self):
        with self.assertRaisesRegex(EOSValidationError, "differs from the candidate"):
            self.invoke(lambda *_: ACCOUNT, corrupt=True)
        self.assertEqual(self.service.status("test")["state"], "outcome-uncertain")

    def test_interrupted_result_publication_never_replays_helper(self):
        event = self.service.ledger.event
        def interrupted(initiative, kind, payload):
            if kind == "result-received":
                raise RuntimeError("interrupted result publication")
            return event(initiative, kind, payload)
        with (patch.object(self.service.ledger, "event", side_effect=interrupted),
              self.assertRaisesRegex(RuntimeError, "interrupted result publication")):
            self.invoke(lambda *_: ACCOUNT)
        self.restart()
        self.assertEqual(self.service.resume("test")["state"], "outcome-uncertain")
        with self.assertRaisesRegex(EOSValidationError, "outcome-uncertain"):
            self.advance()
        self.assertFalse(any(e["kind"] == "next-assignment" for e in self.journal()["events"]))

    def test_restart_requires_retained_postcheck_before_verification(self):
        self.invoke(lambda *_: ACCOUNT)
        with self.service.ledger.transaction():
            self.service.ledger.db.execute("DELETE FROM events WHERE kind='account-guard-after'")
        self.restart()
        with self.assertRaisesRegex(EOSValidationError, "postcheck"):
            self.advance()
        self.assertEqual(self.service.status("test")["state"], "result-received")

    def test_stale_account_confirmation_is_refused_before_future_work(self):
        self.record_observation("replacement", OTHER_ACCOUNT)
        account = self.account_guard(lambda *_: OTHER_ACCOUNT)
        prior = self.current()
        proposal = account.propose_replacement("test", observation_id="replacement", **prior)
        self.service.pause("test")
        self.service.resume("test")
        with self.assertRaises(EOSValidationError):
            account.confirm_replacement("test", observation_id="replacement", confirm=True,
                                        proposal_sha256=proposal["proposal_sha256"], **prior)
        with self.assertRaisesRegex(EOSValidationError, "differs from the confirmed"):
            self.invoke(lambda *_: OTHER_ACCOUNT)

    def move_account_receipts_after_publication(self):
        # Keep all event payloads and their digests valid while corrupting the sequence.
        with self.service.ledger.transaction():
            self.service.ledger.db.execute(
                "UPDATE events SET sequence=sequence+10000 "
                "WHERE kind IN ('account-guard-before', 'account-guard-after-started', 'account-guard-after')"
            )

    def test_recovery_refuses_account_receipts_after_result_publication(self):
        self.invoke(lambda *_: ACCOUNT)
        self.move_account_receipts_after_publication()
        self.restart()
        with self.assertRaisesRegex(EOSValidationError, "publication order"):
            self.advance()
        self.assertFalse(any(event["kind"] == "next-assignment" for event in self.journal()["events"]))

    def test_published_transfer_cannot_carry_late_account_receipts_to_successor(self):
        self.invoke(lambda *_: ACCOUNT)
        self.advance()
        self.assertEqual(self.advance()["envelope"]["owner_role"], "Independent Reviewer")
        self.move_account_receipts_after_publication()
        self.restart()
        with self.assertRaisesRegex(EOSValidationError, "publication order"):
            self.service.prepare_request("test", **self.current())

    def test_account_replacement_refuses_drift_in_the_pinned_approval(self):
        self.record_observation("replacement", OTHER_ACCOUNT)
        guard = self.account_guard(lambda *_: OTHER_ACCOUNT)
        authority = self.current()
        proposal = guard.propose_replacement("test", observation_id="replacement", **authority)
        approval = self.fixture.root / "docs/approval.md"
        approval.write_bytes(approval.read_bytes() + b"\nChanged.\n")
        self.assertEqual(self.current(), authority)
        with self.assertRaisesRegex(EOSValidationError, "Context changed"):
            guard.confirm_replacement("test", observation_id="replacement", confirm=True,
                                      proposal_sha256=proposal["proposal_sha256"], **authority)
        self.assertFalse(any(event["kind"] == "account-guard-replacement-confirmed"
                             for event in self.journal()["events"]))

    def test_exact_replacement_confirmation_releases_future_work(self):
        self.record_observation("replacement", OTHER_ACCOUNT)
        guard = self.account_guard(lambda *_: OTHER_ACCOUNT)
        authority = self.current()
        proposal = guard.propose_replacement("test", observation_id="replacement", **authority)
        guard.confirm_replacement("test", observation_id="replacement", confirm=True,
                                  proposal_sha256=proposal["proposal_sha256"], **authority)
        with self.assertRaises(EOSValidationError):
            guard.confirm_replacement("test", observation_id="replacement", confirm=True,
                                      proposal_sha256=proposal["proposal_sha256"], **authority)
        self.assertEqual(self.invoke(lambda *_: OTHER_ACCOUNT)["outcome"], "completed")
        self.restart()
        self.assertEqual(self.advance()["state"], "handover-ready")
