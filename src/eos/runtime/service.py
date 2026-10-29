"""Trusted application boundary. No interface may bypass dispatch controls."""
import os
import uuid
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from eos.core.contracts import validate_record
from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, loads, digest
from eos.core.metadata import current_metadata
from .context import resolve_context, revalidate_snapshot
from .ledger import Ledger
from .repository import read_bytes


class RuntimeService:
    def __init__(self, root: Path, state_dir: Path, *, control_check=None, policy_check=None):
        self.root = Path(root).resolve(strict=True)
        state = Path(state_dir).resolve()
        if state.is_relative_to(self.root):
            raise EOSValidationError("Controller state must be outside the EOS worker root", "denied")
        self.ledger = Ledger(Path(state_dir))
        # Trusted composition/test ports, never populated from repository/model/CLI JSON.
        # The shipped composition has no verified effective control evidence yet.
        self.control_check = control_check
        self.policy_check = policy_check

    def close(self):
        self.ledger.close()

    def context(self, config_path, initiative):
        payload = resolve_context(self.root, config_path, initiative)
        ident = self.ledger.save_snapshot(self.root, config_path, payload)
        return self._public_context(payload, ident)

    @staticmethod
    def _public_context(payload, ident):
        return {key: payload[key] for key in ("schema_version", "initiative_id", "root", "config_path", "config_sha256", "route", "mode", "authority_authenticated", "genuine_dispatch_enabled")} | {
            "snapshot_id": ident, "effective": payload["configuration"]["effective"],
            "authority_refs": payload["authority_refs"]}

    def _snapshot(self, ident):
        snapshot = self.ledger.snapshot(ident)
        if snapshot["root"] != str(self.root):
            raise EOSValidationError("State belongs to another EOS root", "denied")
        revalidate_snapshot(snapshot)
        return snapshot["payload"]

    def start(self, snapshot_id, initiative=None):
        context = self._snapshot(snapshot_id)
        if initiative is not None and initiative != context["initiative_id"]:
            raise EOSValidationError("Explicit initiative does not match snapshot", "conflicting-authority")
        initiative = context["initiative_id"]
        state = "awaiting-decision" if context["route"]["state"] == "awaiting-decision" else "blocked"
        with self.ledger.transaction():
            if self.ledger.db.execute("SELECT 1 FROM work").fetchone():
                raise EOSValidationError("One initiative per controller instance; use status or a separate stopped instance")
            self.ledger.db.execute("INSERT INTO work VALUES(?,?,?,?,?,?)", (initiative, snapshot_id, state, 0, None, None))
            self.ledger.event(initiative, "started", {"state": state, "reason": "trusted enrolment and verified controls required"})
        return self.status(initiative)

    def status(self, initiative):
        work = self.ledger.work(initiative)
        context = self._snapshot(work["snapshot_id"])
        question = loads(work["question"]) if work["question"] else None
        return {"schema_version": 1, "initiative_id": initiative, "snapshot_id": work["snapshot_id"],
                "state": work["state"], "generation": work["generation"], "route": context["route"],
                "enrolled": work["binding"] is not None, "question": question,
                "genuine_dispatch_enabled": False,
                "next_action": {"paused": "Resume only after inspecting any in-flight effects.",
                                "outcome-uncertain": "Reconcile actual effects; do not retry the attempt.",
                                "awaiting-decision": "Inspect the pending question and its authority before answering.",
                                "result-received": "Verify evidence and policy before any handover.",
                                "handover-ready": "Inspect the recorded eligible handover; automatic dispatch remains disabled."}.get(work["state"], "Resolve pending authority/control conditions; no genuine dispatch is enabled.") }

    def enrol(self, initiative, approval_path, *, confirm=False, decision_right=None):
        work = self.ledger.work(initiative)
        context = self._snapshot(work["snapshot_id"])
        refs = [r for r in context["authority_refs"] if r["path"] == approval_path and r["kind"] == "decision"]
        if not confirm or len(refs) != 1 or context["mode"] == "fixture":
            raise EOSValidationError("Explicit trusted bootstrap and pinned decision source required", "denied")
        if decision_right not in {None, "workflow-choice"}:
            raise EOSValidationError("Unsupported named decision right", "denied")
        rights = [] if decision_right is None else [{"right": "workflow-choice", "scope": initiative,
                 "edge_ids": [e["edge_id"] for e in context["configuration"].get("edges", [])
                              if e["source_role"] == context["route"]["next_role"]],
                 "authority_ref": refs[0]}]
        # Local authorised operator is the explicit bootstrap trust root (not source authentication).
        binding = {"principal_binding_id": str(uuid.uuid4()), "uid": os.getuid(),
                   "approval_ref": refs[0], "scope": initiative, "config_sha256": context["config_sha256"],
                   "decision_rights": rights}
        with self.ledger.transaction():
            current = self.ledger.work(initiative)
            if current["binding"]:
                raise EOSValidationError("Existing binding cannot be replaced by bootstrap", "denied")
            self.ledger.db.execute("UPDATE work SET binding=?, generation=generation+1 WHERE initiative=?", (canonical(binding), initiative))
            self.ledger.event(initiative, "enrolled", binding)
        return {"principal_binding_id": binding["principal_binding_id"], "uid": binding["uid"],
                "authority_authenticated": "trusted-local-operator-confirmation", "genuine_dispatch_enabled": False}

    def pause(self, initiative):
        with self.ledger.transaction():
            work = self.ledger.work(initiative)
            completed = self.ledger.db.execute("SELECT 1 FROM attempts WHERE initiative=? AND state='verified'", (initiative,)).fetchone()
            if completed or work["state"] == "handover-ready":
                self.ledger.event(initiative, "pause-retained-completion", {"state": "handover-ready"})
                return {"state": "handover-ready", "genuine_dispatch_enabled": False}
            self.ledger.db.execute("UPDATE work SET state='paused', generation=generation+1 WHERE initiative=?", (initiative,))
            self.ledger.event(initiative, "pause-requested", {"previous_state": work["state"]})
        return {"state": "paused", "genuine_dispatch_enabled": False}

    def resume(self, initiative):
        work = self.ledger.work(initiative)
        self._snapshot(work["snapshot_id"])
        with self.ledger.transaction():
            active = self.ledger.db.execute("SELECT id FROM attempts WHERE initiative=? AND state IN ('intent-recorded','dispatched','result-received','outcome-uncertain')", (initiative,)).fetchall()
            states = [r["state"] for r in self.ledger.db.execute("SELECT state FROM attempts WHERE initiative=? AND state IN ('intent-recorded','dispatched','result-received','outcome-uncertain')", (initiative,))]
            uncertain = any(x in {"intent-recorded", "dispatched", "outcome-uncertain"} for x in states)
            completed = self.ledger.db.execute("SELECT 1 FROM attempts WHERE initiative=? AND state='verified'", (initiative,)).fetchone()
            state = "handover-ready" if completed or work["state"] == "handover-ready" else ("outcome-uncertain" if uncertain else ("result-received" if "result-received" in states else ("awaiting-decision" if work["question"] else "blocked")))
            for row in active:
                self.ledger.db.execute("UPDATE attempts SET state='outcome-uncertain' WHERE id=? AND state IN ('intent-recorded','dispatched')", (row["id"],))
            self.ledger.db.execute("UPDATE work SET state=?, generation=generation+1 WHERE initiative=?", (state, initiative))
            self.ledger.event(initiative, "resumed", {"state": state, "retried": False})
        return self.status(initiative)

    @staticmethod
    def _decision_right(work, context, edge_id, scope):
        if not work["binding"] or work["state"] == "handover-ready":
            raise EOSValidationError("No eligible enrolled decision right", "denied")
        binding = loads(work["binding"])
        edges = context["configuration"].get("edges", [])
        eligible = any(e["edge_id"] == edge_id and e["source_role"] == context["route"]["next_role"] for e in edges)
        rights = binding.get("decision_rights", [])
        permitted = any(r.get("right") == "workflow-choice" and r.get("scope") == scope
                        and edge_id in r.get("edge_ids", []) and r.get("authority_ref") == binding["approval_ref"] for r in rights)
        if binding["uid"] != os.getuid() or scope != work["initiative"] or binding["scope"] != scope or not eligible or not permitted:
            raise EOSValidationError("Decision scope/edge/right is not enrolled", "denied")
        return binding

    def request_decision(self, initiative, question, options, *, edge_id, scope):
        work = self.ledger.work(initiative)
        context = self._snapshot(work["snapshot_id"])
        self._decision_right(work, context, edge_id, scope)
        if not isinstance(options, list) or len(options) < 2 or len(set(options)) != len(options) or any(not isinstance(x, str) or not x for x in options):
            raise EOSValidationError("Decision options must be distinct strings")
        if not all(isinstance(x, str) and x for x in (question, edge_id, scope)):
            raise EOSValidationError("Decision question, scope and edge are required")
        pending = {"decision_id": str(uuid.uuid4()), "question": question, "options": options,
                   "edge_id": edge_id, "scope": scope, "snapshot_id": work["snapshot_id"]}
        pending["question_sha256"] = digest(pending)
        with self.ledger.transaction():
            if self.ledger.work(initiative)["question"]:
                raise EOSValidationError("A decision is already pending")
            self.ledger.db.execute("UPDATE work SET state='awaiting-decision',question=?,generation=generation+1 WHERE initiative=?", (canonical(pending), initiative))
            self.ledger.event(initiative, "decision-requested", pending)
        return pending

    def decision(self, initiative, decision_id, option_id, question_sha256):
        work = self.ledger.work(initiative)
        context = self._snapshot(work["snapshot_id"])
        if not work["binding"] or not work["question"]:
            raise EOSValidationError("No enrolled principal or pending decision", "denied")
        pending = loads(work["question"])
        binding = self._decision_right(work, context, pending["edge_id"], pending["scope"])
        if binding["uid"] != os.getuid() or binding["scope"] != initiative or binding["config_sha256"] != context["config_sha256"]:
            raise EOSValidationError("Principal or scope mismatch", "denied")
        if pending["question_sha256"] != digest({k: v for k, v in pending.items() if k != "question_sha256"}):
            raise EOSValidationError("Pending question integrity mismatch", "denied")
        if pending["decision_id"] != decision_id or pending["question_sha256"] != question_sha256 or pending["snapshot_id"] != work["snapshot_id"] or option_id not in pending["options"]:
            raise EOSValidationError("Stale or invalid decision response", "denied")
        # Capturing an answer cannot expand grants, approve arbitrary gates or enable dispatch.
        record = {"schema_version": 1, "decision_id": decision_id,
                  "principal_binding_id": binding["principal_binding_id"], "edge_id": pending["edge_id"],
                  "scope": pending["scope"], "authority_refs": [binding["approval_ref"]],
                  "question_sha256": question_sha256, "config_sha256": context["config_sha256"],
                  "option_id": option_id, "captured_at": datetime.now(timezone.utc).isoformat()}
        validate_record("Approval", record)
        with self.ledger.transaction():
            current = self.ledger.work(initiative)
            if current["question"] != work["question"] or current["binding"] != work["binding"]:
                raise EOSValidationError("Decision changed concurrently", "conflicting-authority")
            self.ledger.db.execute("INSERT INTO decisions VALUES(?,?,?)", (decision_id, initiative, canonical(record)))
            self.ledger.db.execute("UPDATE work SET question=NULL,state='blocked',generation=generation+1 WHERE initiative=?", (initiative,))
            self.ledger.event(initiative, "decision-captured", record)
        return record

    def dispatch(self, initiative, request, adapter):
        validate_record("Request", request)
        work = self.ledger.work(initiative)
        context = self._snapshot(work["snapshot_id"])
        envelope = request["envelope"]
        if work["state"] not in {"blocked", "ready"} or not work["binding"] or work["question"]:
            raise EOSValidationError("Work is not eligible for dispatch", "denied")
        if envelope["initiative_id"] != initiative or envelope["config_sha256"] != context["config_sha256"] or envelope["authority_refs"] != context["authority_refs"] or request["input_refs"] != context["authority_refs"]:
            raise EOSValidationError("Request authority does not match enrolled context", "conflicting-authority")
        if self.ledger.db.execute("SELECT 1 FROM attempts WHERE initiative=? AND state='verified'", (initiative,)).fetchone():
            raise EOSValidationError("Completed work requires an explicitly authorised new assignment", "denied")
        route = context["route"]
        if envelope["owner_role"] != route["next_role"] or envelope.get("profile") != route["next_profile"] or envelope["performer_id"] != route["binding"]["performer_id"] or request["adapter_id"] != route["binding"]["adapter_id"]:
            raise EOSValidationError("Performer/owner/adapter mismatch", "conflicting-authority")
        binding = loads(work["binding"])
        grant = request["grant"]
        if binding["uid"] != os.getuid() or grant["principal_binding_id"] != binding["principal_binding_id"] or grant["authority_refs"] != context["authority_refs"]:
            raise EOSValidationError("Grant principal/authority binding mismatch", "denied")
        permissions = context["configuration"]["effective"]["permissions"]
        for key in ("read_roots", "write_roots", "tools", "actions"):
            allowed = permissions[key]
            if key.endswith("roots"):
                allowed = [str((self.root / p).resolve()) for p in allowed]
            if not set(grant[key]) <= set(allowed):
                raise EOSValidationError("Grant exceeds effective permissions", "denied")
        protected = {str((self.root / p).resolve()) for p in permissions["protected_paths"]} | {str(self.ledger.directory)}
        if not protected <= set(grant["protected_paths"]):
            raise EOSValidationError("Grant omits controller/protected paths", "denied")
        for key in ("deadline_seconds", "cancel_grace_seconds", "pre_dispatch_retry_limit"):
            if grant[key] > context["configuration"]["effective"]["options"][key]:
                raise EOSValidationError("Grant widens execution limits", "denied")
        required = {"resource-isolation", "tool-isolation", "controller-protection", "operator-channel", "network-denial", "identity"}
        if not required <= set(envelope["required_capabilities"]):
            raise EOSValidationError("Required control capability omitted", "denied")
        if self.control_check is None or self.control_check(request, context) is not True:
            with self.ledger.transaction():
                self.ledger.event(initiative, "dispatch-blocked", {"reason": "effective controls not verified"})
            raise EOSValidationError("Effective controls are unverified; genuine dispatch disabled", "unsupported-capability")
        ident = request["attempt_id"]
        with self.ledger.transaction():
            current = self.ledger.work(initiative)
            if current["generation"] != work["generation"] or current["state"] == "paused":
                raise EOSValidationError("Dispatch invalidated by concurrent change")
            self.ledger.db.execute("INSERT INTO attempts VALUES(?,?,?,?)", (ident, initiative, "intent-recorded", canonical(request)))
            self.ledger.db.execute("UPDATE work SET state='intent-recorded',generation=generation+1 WHERE initiative=?", (initiative,))
            self.ledger.event(initiative, "intent-recorded", {"attempt_id": ident})
        try:
            with self.ledger.transaction():
                self.ledger.db.execute("UPDATE attempts SET state='dispatched' WHERE id=?", (ident,))
                self.ledger.db.execute("UPDATE work SET state='dispatched',generation=generation+1 WHERE initiative=?", (initiative,))
            result = adapter.invoke(request)
            validate_record("Result", result)
            if result["attempt_id"] != ident:
                raise EOSValidationError("Mismatched result attempt", "protocol-error")
            self._snapshot(work["snapshot_id"])
        except BaseException:
            with self.ledger.transaction():
                self.ledger.db.execute("UPDATE attempts SET state='outcome-uncertain' WHERE id=?", (ident,))
                self.ledger.db.execute("UPDATE work SET state='outcome-uncertain',generation=generation+1 WHERE initiative=?", (initiative,))
                self.ledger.event(initiative, "outcome-uncertain", {"attempt_id": ident})
            raise
        with self.ledger.transaction():
            self.ledger.db.execute("UPDATE attempts SET state='result-received',payload=? WHERE id=?", (canonical({"request": request, "result": result}), ident))
            self.ledger.db.execute("UPDATE work SET state=CASE WHEN state='paused' THEN 'paused' ELSE 'result-received' END,generation=generation+1 WHERE initiative=?", (initiative,))
            self.ledger.event(initiative, "result-received", {"attempt_id": ident, "outcome": result["outcome"]})
        return result

    def verify_and_route(self, initiative, attempt_id, edge_id):
        work = self.ledger.work(initiative)
        context = self._snapshot(work["snapshot_id"])
        row = self.ledger.db.execute("SELECT * FROM attempts WHERE id=? AND initiative=?", (attempt_id, initiative)).fetchone()
        if not row or row["state"] != "result-received" or work["state"] != "result-received":
            raise EOSValidationError("Attempt is not eligible for verification")
        payload = loads(row["payload"])
        result = payload["result"]
        if result["outcome"] != "completed" or not result["evidence"]:
            raise EOSValidationError("Completion evidence is missing", "denied")
        if payload["request"]["envelope"]["edge_id"] != edge_id:
            raise EOSValidationError("Result is bound to another edge", "denied")
        permitted = context["configuration"]["effective"]["permissions"]["write_roots"]
        handovers = []
        for evidence in result["evidence"]:
            if evidence["input_refs"] != context["authority_refs"] or evidence["producer_id"] != payload["request"]["envelope"]["performer_id"]:
                raise EOSValidationError("Evidence identity/input mismatch", "denied")
            if evidence["attempt_id"] != attempt_id or not any(Path(evidence["path"]).is_relative_to(Path(r)) for r in permitted):
                raise EOSValidationError("Evidence producer/path is outside assignment", "denied")
            raw = read_bytes(self.root, evidence["path"])
            if evidence["path"].endswith(".md"):
                try:
                    handovers.append(current_metadata(raw.decode("utf-8")))
                except (EOSValidationError, UnicodeError):
                    pass
            if hashlib.sha256(raw).hexdigest() != evidence["sha256"]:
                raise EOSValidationError("Evidence content mismatch", "denied")
        if self.policy_check is None or self.policy_check(context, result) is not True:
            raise EOSValidationError("Mandatory policy verification unavailable", "unavailable")
        edges = [e for e in context["configuration"].get("edges", []) if e["edge_id"] == edge_id and e["source_role"] == context["route"]["next_role"]]
        if len(edges) != 1:
            raise EOSValidationError("Unknown or ineligible workflow edge")
        edge = edges[0]
        if not any(h.get("owner") == edge["source_role"] and
                   h["handover_routing"].get("next_role") == edge["target_role"] and
                   h["handover_routing"].get("next_profile") == edge["target_profile"] and
                   h["handover_routing"].get("next_stage") == edge["target_stage"] for h in handovers):
            raise EOSValidationError("Matching owner-produced handover evidence required", "denied")
        # Model-owned evidence cannot introduce a new approved handover or reserved authority.
        if edge["required_approval_paths"]:
            raise EOSValidationError("Reserved gate requires a newly reconciled trusted authority snapshot", "conflicting-authority")
        with self.ledger.transaction():
            if self.ledger.work(initiative)["generation"] != work["generation"]:
                raise EOSValidationError("Work changed concurrently")
            self.ledger.db.execute("UPDATE attempts SET state='verified' WHERE id=? AND state='result-received'", (attempt_id,))
            self.ledger.db.execute("UPDATE work SET state='handover-ready',generation=generation+1 WHERE initiative=?", (initiative,))
            self.ledger.event(initiative, "handover-ready", {"attempt_id": attempt_id, "edge_id": edge_id,
                                                         "next_role": edge["target_role"], "next_profile": edge["target_profile"]})
        return {"state": "handover-ready", "next_role": edge["target_role"], "next_profile": edge["target_profile"],
                "automatic_next_dispatch": False, "genuine_delivery_evidence": False}

    def export(self, initiative):
        self._snapshot(self.ledger.work(initiative)["snapshot_id"])
        return self.ledger.export(initiative)
