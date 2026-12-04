"""Provider-free checkpoint on disposable state through the sequential dispatcher."""
from dataclasses import replace
import hashlib
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, digest, loads
from eos.runtime.composition import compose_staged_handover_fixture
from eos.runtime.service import RuntimeService
from tests.support import Fixture, HANDOVER


class StagedHandoverFixtureTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("subprocess.Popen", side_effect=AssertionError("process launch")))
        self.enterContext(patch("socket.socket", side_effect=AssertionError("network access")))
        self.f = Fixture()
        self.addCleanup(self.f.close)
        self.service = None
        self.addCleanup(self.close_service)
        self.workspace = self.f.base.resolve() / "worker"
        self.workspace.mkdir(mode=0o700)
        inputs = self.f.root / "inputs"
        inputs.mkdir()
        self.selected = inputs / "selected.txt"
        self.selected.write_bytes(b"explicit fixture input")
        (inputs / "unselected.txt").write_bytes(b"outside the fixture grant")
        (self.f.root / "docs/handover.md").write_text(
            HANDOVER.replace("Fixture only, no real authority.", "None").replace("None in synthetic test.", "None"))
        permissions = self.f.config["product"]["permissions"]
        permissions["read_roots"].append("inputs")
        permissions["actions"] += ["write-assigned-output", "run-local-check"]
        permissions["tools"] = ["command"]
        spec = {"objective": "Inspect explicit staged fixture bytes", "output_schema_id": "eos-result-v1",
                "read_roots": ["inputs/selected.txt"], "write_roots": ["output/engineering"],
                "tools": permissions["tools"], "actions": permissions["actions"]}
        self.f.config["edges"][0]["assignment"] = spec
        self.f.config["bindings"]["Quality Engineer"] = {
            "profile": "ExampleQuality", "performer_id": "quality-performer", "adapter_id": "codex"}
        self.review = {"edge_id": "review-quality", "source_role": "Independent Reviewer",
                       "target_role": "Quality Engineer", "target_profile": "ExampleQuality",
                       "target_stage": "Quality", "required_approval_paths": [],
                       "assignment": {**spec, "write_roots": ["output/review"]}}
        self.f.config["edges"].append(self.review)

    def close_service(self):
        if self.service is not None:
            self.service.close()
            self.service = None

    def start(self):
        self.f.write_config()
        self.service = RuntimeService(self.f.root, self.f.state)
        self.service.start(self.service.context("eos.json", "test")["snapshot_id"])
        self.service.enrol("test", "docs/approval.md", confirm=True)

    def restart(self):
        self.close_service()
        self.service = RuntimeService(self.f.root, self.f.state, existing_only=True)

    def current(self):
        work = self.service.ledger.work("test")
        return {key: work[key] for key in ("snapshot_id", "generation")}

    def compose(self):
        return compose_staged_handover_fixture(self.service, "test", self.workspace, **self.current())

    def advance(self, adapter=None, **overrides):
        return self.service.advance_sequential("test", adapter, **(self.current() | overrides))

    def exported(self):
        return self.service.ledger.export("test")

    def assert_no_workspace_output(self):
        self.assertEqual(list(self.workspace.iterdir()), [])
        self.assertEqual(list((self.f.root / "output").iterdir()), [])

    def test_consumes_explicit_bytes_and_routes_from_retained_output_across_restarts(self):
        self.start()
        before = self.exported()
        fixture = self.compose()
        self.assertEqual(self.exported(), before)
        self.assertEqual([(str(path), raw) for path, raw in fixture.plan.input_bytes],
                         [("inputs/selected.txt", b"explicit fixture input")])
        self.restart()  # Prepared but never attempted.
        fixture = self.compose()
        stale_dispatch = self.current()
        result = self.advance(fixture)
        payload = self.exported()["attempts"][0]["payload"]
        output = payload["staged_output"]
        self.assertEqual(output["request_sha256"], digest(payload["request"]))
        self.assertEqual(output["path"], "output/engineering/handover.md")
        self.assertEqual(hashlib.sha256(output["text"].encode()).hexdigest(), result["evidence"][0]["sha256"])
        input_manifest = digest([["inputs/selected.txt", hashlib.sha256(self.selected.read_bytes()).hexdigest()]])
        self.assertIn(input_manifest, output["text"])
        self.assertIn(fixture.plan.policy_sha256, output["text"])
        self.assert_no_workspace_output()
        self.restart()  # The control adapter and the original input plan are gone.
        with self.assertRaisesRegex(EOSValidationError, "Stale"):
            self.advance(fixture, **stale_dispatch)
        ready = self.advance()
        self.assertEqual(ready["state"], "handover-ready")
        self.assertFalse(ready["genuine_delivery_evidence"])
        policy = next(event["payload"] for event in self.exported()["events"] if event["kind"] == "policy-checked")
        self.assertEqual(policy["method"], "assigned-ledger-markdown-owner-no-link-markup")
        self.assertEqual(policy["output_source"], "staged-fixture-ledger")
        self.assertEqual(policy["outcome"], "passed")
        self.restart()
        stale_handover = self.current()
        assignment = self.advance()
        self.assertEqual(assignment["envelope"]["owner_role"], "Independent Reviewer")
        self.assertFalse(assignment["automatic_next_dispatch"])
        self.assertFalse(assignment["genuine_delivery_evidence"])
        self.restart()
        self.assertEqual(self.service.status("test")["route"]["next_role"], "Independent Reviewer")
        self.assertFalse(self.service.status("test")["genuine_dispatch_enabled"])
        request = self.service.prepare_request("test", **self.current())
        self.assertEqual(request["envelope"]["performer_id"], "different-performer")
        self.assertIn(str(self.service.root / output["path"]), request["grant"]["protected_paths"])
        with self.assertRaisesRegex(EOSValidationError, "Stale"):
            self.advance(**stale_handover)
        self.assertEqual(len(self.exported()["attempts"]), 1)
        self.assertEqual(sum(e["kind"] == "next-assignment" for e in self.exported()["events"]), 1)
        self.assert_no_workspace_output()

    def test_input_drift_and_incomplete_plan_refuse_before_intent(self):
        self.start()
        fixture = self.compose()
        raw = self.selected.read_bytes()
        self.selected.write_bytes(b"changed")
        with self.assertRaisesRegex(EOSValidationError, "input seal changed"):
            self.advance(fixture)
        self.selected.write_bytes(raw)
        fixture.plan = replace(fixture.plan, input_bytes=())
        with self.assertRaisesRegex(EOSValidationError, "layout changed"):
            self.advance(fixture)
        self.assertEqual(self.exported()["attempts"], [])
        self.assert_no_workspace_output()

    def test_workspace_replacement_before_consumption_refuses(self):
        self.start()
        fixture = self.compose()
        detached = self.workspace.with_name("detached")
        self.workspace.rename(detached)
        self.workspace.mkdir(mode=0o700)
        with self.assertRaisesRegex(EOSValidationError, "workspace changed"):
            self.advance(fixture)
        self.assertEqual(self.exported()["attempts"], [])
        self.assertEqual(list(detached.iterdir()), [])
        self.assert_no_workspace_output()

    def test_late_displacement_has_no_worker_filesystem_effect(self):
        self.start()
        fixture = self.compose()
        render = fixture._render
        detached = self.workspace.with_name("detached")
        docs = self.f.root / "docs"
        protected = {p.name: p.read_bytes() for p in docs.iterdir()}

        def displaced(owner):
            self.workspace.rename(detached)
            self.workspace.symlink_to(docs, target_is_directory=True)
            return render(owner)

        with patch.object(fixture, "_render", side_effect=displaced):
            self.assertEqual(self.advance(fixture)["outcome"], "completed")
        self.assertTrue(self.workspace.is_symlink())
        self.assertEqual(list(detached.iterdir()), [])
        self.assertEqual({p.name: p.read_bytes() for p in docs.iterdir()}, protected)
        self.assertEqual(list((self.f.root / "output").iterdir()), [])
        self.restart()
        self.assertEqual(self.advance()["state"], "handover-ready")

    def test_trusted_policy_refuses_local_links_in_fixture_output(self):
        self.start()
        fixture = self.compose()
        render = fixture._render
        with patch.object(fixture, "_render", side_effect=lambda owner: render(owner) +
                          "\n[Approval](../../docs/approval.md)\n"):
            self.advance(fixture)
        self.restart()
        with self.assertRaisesRegex(EOSValidationError, "Mandatory policy verification failed"):
            self.advance()
        events = self.exported()["events"]
        self.assertEqual(next(e["payload"]["outcome"] for e in events if e["kind"] == "policy-checked"), "failed")
        self.assertFalse(any(e["kind"] == "handover-ready" for e in events))
        self.assertEqual(self.service.status("test")["state"], "result-received")
        self.assert_no_workspace_output()

    def test_receipt_damage_never_uses_matching_repository_output_after_restart(self):
        self.start()
        fixture = self.compose()
        self.advance(fixture)
        self.advance()
        saved = self.exported()
        attempt = saved["attempts"][0]
        intent = next(e for e in saved["events"] if e["kind"] == "intent-recorded")
        received = next(e for e in saved["events"] if e["kind"] == "result-received")
        output = attempt["payload"]["staged_output"]
        decoy = self.f.root / output["path"]
        decoy.parent.mkdir()
        decoy.write_text(output["text"], encoding="utf-8")  # A fallback would see the expected digest.
        for damage in ("missing-intent", "changed-marker", "missing-receipt", "missing-payload", "rehash"):
            with self.subTest(damage=damage):
                payload = loads(canonical(attempt["payload"]))
                start = dict(intent["payload"])
                finish = dict(received["payload"])
                if damage == "missing-intent":
                    start.pop("output_source")
                    finish.pop("staged_result_sha256")  # Payload alone still identifies the fixture.
                elif damage == "changed-marker":
                    start["output_source"] = "repository"
                elif damage == "missing-receipt":
                    finish.pop("staged_result_sha256")
                    payload.pop("staged_output")  # Intent alone still identifies the fixture.
                elif damage == "missing-payload":
                    payload.pop("staged_output")
                    start.pop("output_source")  # Result receipt alone still identifies the fixture.
                else:
                    text = output["text"] + "altered\n"
                    payload["staged_output"]["text"] = text
                    payload["result"]["evidence"][0]["sha256"] = hashlib.sha256(text.encode()).hexdigest()
                db = self.service.ledger.db
                db.execute("UPDATE events SET payload=? WHERE sequence=?", (canonical(start), intent["sequence"]))
                db.execute("UPDATE events SET payload=? WHERE sequence=?", (canonical(finish), received["sequence"]))
                db.execute("UPDATE attempts SET payload=? WHERE id=?", (canonical(payload), attempt["id"]))
                self.restart()
                self.assertEqual(self.service.status("test")["state"], "blocked")
                with self.assertRaisesRegex(EOSValidationError, "Staged fixture output receipt"):
                    self.advance()
                self.assertFalse(any(e["kind"] == "next-assignment" for e in self.exported()["events"]))
                self.assertEqual(decoy.read_text(encoding="utf-8"), output["text"])

    def lose_staged_provenance(self):
        saved = self.exported()
        attempt = saved["attempts"][0]
        payload = attempt["payload"]
        output = payload.pop("staged_output")
        decoy = self.f.root / output["path"]
        decoy.parent.mkdir()
        decoy.write_bytes(output["text"].encode("utf-8"))
        db = self.service.ledger.db
        for event in saved["events"]:
            if (event["kind"] in {"intent-recorded", "result-received"} and
                    event["payload"]["attempt_id"] == attempt["id"]):
                db.execute("DELETE FROM events WHERE sequence=?", (event["sequence"],))
        db.execute("UPDATE attempts SET payload=? WHERE id=?", (canonical(payload), attempt["id"]))
        self.restart()

    def test_transfer_refuses_total_staged_provenance_loss_with_identical_repository_bytes(self):
        self.start()
        self.advance(self.compose())
        self.advance()
        self.lose_staged_provenance()
        before = self.exported()
        with patch("eos.runtime.service.read_bytes", side_effect=AssertionError("read repository output")):
            with self.assertRaisesRegex(EOSValidationError, "Staged fixture output receipt"):
                self.advance()
            self.assertEqual(self.service.status("test")["state"], "blocked")
        self.assertEqual(self.exported(), before)

    def test_successor_refuses_total_staged_provenance_loss_with_identical_repository_bytes(self):
        self.start()
        self.advance(self.compose())
        self.advance()
        self.advance()
        self.lose_staged_provenance()
        before = self.exported()
        with patch("eos.runtime.service.read_bytes", side_effect=AssertionError("read repository output")):
            with self.assertRaisesRegex(EOSValidationError, "Staged fixture output receipt"):
                self.service.prepare_request("test", **self.current())
        self.assertEqual(self.exported(), before)

    def test_bound_policy_source_requires_ledger_without_a_result_hint(self):
        self.start()
        self.advance(self.compose())
        self.advance()
        policy, handover = (next(e for e in self.exported()["events"] if e["kind"] == kind)
                            for kind in ("policy-checked", "handover-ready"))
        self.lose_staged_provenance()
        attempt = self.exported()["attempts"][0]
        attempt["payload"]["result"]["evidence"][0]["method"] = "file-backed"
        db = self.service.ledger.db
        db.execute("UPDATE attempts SET payload=? WHERE id=?", (canonical(attempt["payload"]), attempt["id"]))
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                if legacy:
                    policy["payload"].pop("output_source")
                    handover["payload"]["policy_receipt"]["sha256"] = digest(policy["payload"])
                    for event in (policy, handover):
                        db.execute("UPDATE events SET payload=? WHERE sequence=?",
                                   (canonical(event["payload"]), event["sequence"]))
                with (patch("eos.runtime.service.read_bytes", side_effect=AssertionError("read repository output")),
                      self.assertRaisesRegex(EOSValidationError, "Staged fixture output receipt")):
                    self.advance()

    def test_reviewer_cannot_reuse_predecessor_output_scope(self):
        self.review["assignment"]["write_roots"] = ["output"]
        self.start()
        self.advance(self.compose())
        self.advance()
        self.advance()
        self.restart()
        with self.assertRaisesRegex(EOSValidationError, "overlaps protected"):
            self.compose()
        self.assertEqual(len(self.exported()["attempts"]), 1)
        self.assert_no_workspace_output()

    def test_reserved_output_name_refuses_before_intent(self):
        self.f.config["edges"][0]["assignment"]["write_roots"] = ["output/credentials"]
        self.start()
        with self.assertRaisesRegex(EOSValidationError, "unsafe or reserved"):
            self.compose()
        self.assertEqual(self.exported()["attempts"], [])
        self.assert_no_workspace_output()

    def test_fixture_check_cannot_admit_another_adapter(self):
        self.start()
        fixture = self.compose()
        other = SimpleNamespace(execution_scope="synthetic-conformance", invoke=lambda _: self.fail("invoked"))
        with self.assertRaisesRegex(EOSValidationError, "controller check must match"):
            self.advance(other)

        class OpenFixture(type(fixture)):
            def invoke(self, request):
                raise AssertionError("fixture subclass invoked")

        alternate = OpenFixture(fixture.plan, self.f.config["edges"][0])
        self.service.control_check = alternate.check
        with self.assertRaisesRegex(EOSValidationError, "controller check must match"):
            self.advance(alternate)
        self.assertEqual(self.exported()["attempts"], [])

    def test_interrupted_result_commit_restarts_uncertain_without_replay(self):
        self.start()
        fixture = self.compose()
        event = self.service.ledger.event

        def interrupted(initiative, kind, payload):
            if kind == "result-received":
                raise RuntimeError("interrupted result commit")
            return event(initiative, kind, payload)

        with (patch.object(self.service.ledger, "event", side_effect=interrupted),
              patch.object(fixture, "complete", wraps=fixture.complete) as complete):
            with self.assertRaisesRegex(RuntimeError, "interrupted result commit"):
                self.advance(fixture)
            self.restart()
            self.assertEqual(self.service.resume("test")["state"], "outcome-uncertain")
            with self.assertRaisesRegex(EOSValidationError, "outcome-uncertain"):
                self.advance(fixture)
            complete.assert_called_once()
        saved = self.exported()
        self.assertEqual([attempt["state"] for attempt in saved["attempts"]], ["outcome-uncertain"])
        self.assertFalse(any(e["kind"] in {"result-received", "handover-ready", "next-assignment"}
                             for e in saved["events"]))
        self.assert_no_workspace_output()
