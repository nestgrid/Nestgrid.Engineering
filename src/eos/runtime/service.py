"""Trusted application boundary. No interface may bypass dispatch controls."""
import os
import uuid
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from eos.core.contracts import validate_record
from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, loads, digest
from .adapters.codex_helper_handover import CodexHelperHandover
from .adapters.codex_staged_handover_fixture import CodexStagedHandoverFixture
from .assigned_output_policy import AssignedOutputPolicy
from .context import resolve_context, revalidate_snapshot
from .ledger import Ledger
from .next_assignment import NextAssignment
from .repository import read_bytes
from .sequential_dispatcher import REQUIRED_CONTROLS, SequentialDispatcher


class RuntimeService:
    def __init__(self, root: Path, state_dir: Path, *, control_check=None, policy_check=None, existing_only=False,
                 read_only=False):
        self.root = Path(root).resolve(strict=True)
        state = Path(state_dir).resolve()
        if state.is_relative_to(self.root):
            raise EOSValidationError("Controller state must be outside the EOS worker root", "denied")
        self.ledger = Ledger(Path(state_dir), existing_only=existing_only, read_only=read_only)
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
        if "handover_transition" in snapshot["payload"]:
            NextAssignment(self).revalidate(snapshot)
        else:
            revalidate_snapshot(snapshot)
        return snapshot["payload"]

    def record_next_assignment(self, initiative, attempt_id, edge_id, *, snapshot_id, generation):
        """Persist an eligible next owner without creating or dispatching a Request."""
        return NextAssignment(self).record(initiative, attempt_id, edge_id,
                                            snapshot_id=snapshot_id, generation=generation)

    def prepare_request(self, initiative, *, snapshot_id, generation):
        """Inspect the current enrolled Role assignment without recording an attempt."""
        dispatcher = SequentialDispatcher(self)
        with self.ledger.transaction():
            work = self.ledger.work(initiative)
            dispatcher.require_current(work, snapshot_id, generation)
            return dispatcher.request(initiative, work, self._snapshot(snapshot_id))

    def advance_sequential(self, initiative, adapter, *, snapshot_id, generation):
        """Trusted composition entry point. Advance one step without provider fallback."""
        return SequentialDispatcher(self).advance(initiative, adapter, snapshot_id=snapshot_id, generation=generation)

    def _current_verified(self, initiative, context):
        latest = self.ledger.db.execute(
            "SELECT id FROM attempts WHERE initiative=? AND state='verified' ORDER BY rowid DESC LIMIT 1",
            (initiative,)).fetchone()
        return latest is not None and latest["id"] != context.get("handover_transition", {}).get("attempt_id")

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
        state = work["state"]
        blocked_action = "Resolve pending authority/control conditions; no genuine dispatch is enabled."
        if state == "blocked" and "handover_transition" in context:
            blocked_action = "Next owner recorded. Establish the next execution grant and verified controls before dispatch."
        if state == "handover-ready":
            try:
                NextAssignment(self).validate_ready(initiative, context)
            except EOSValidationError:
                # Older controllers could record readiness before evaluating the
                # full route. Keep their journal and expose the current hold.
                state = "blocked"
                blocked_action = "Reconcile the recorded handover's evidence and authority before transfer."
        return {"schema_version": 1, "initiative_id": initiative, "snapshot_id": work["snapshot_id"],
                "state": state, "generation": work["generation"], "route": context["route"],
                "enrolled": work["binding"] is not None, "question": question,
                "genuine_dispatch_enabled": False,
                "next_action": {"paused": "Resume only after inspecting any in-flight effects.",
                                "outcome-uncertain": "Reconcile actual effects; do not retry the attempt.",
                                "awaiting-decision": "Inspect the pending question and its authority before answering.",
                                "result-received": "Verify evidence and policy before any handover.",
                                "handover-ready": "Inspect the recorded handover and any pause before transfer."}.get(state, blocked_action) }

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
            context = self.ledger.snapshot(work["snapshot_id"])["payload"]
            if self._current_verified(initiative, context) or work["state"] == "handover-ready":
                self.ledger.event(initiative, "pause-retained-completion", {"state": "handover-ready"})
                return {"state": "handover-ready", "genuine_dispatch_enabled": False}
            self.ledger.db.execute("UPDATE work SET state='paused', generation=generation+1 WHERE initiative=?", (initiative,))
            self.ledger.event(initiative, "pause-requested", {"previous_state": work["state"]})
        return {"state": "paused", "genuine_dispatch_enabled": False}

    def resume(self, initiative):
        with self.ledger.transaction():
            work = self.ledger.work(initiative)
            context = self._snapshot(work["snapshot_id"])
            active = self.ledger.db.execute("SELECT id FROM attempts WHERE initiative=? AND state IN ('intent-recorded','dispatched','result-received','outcome-uncertain')", (initiative,)).fetchall()
            states = [r["state"] for r in self.ledger.db.execute("SELECT state FROM attempts WHERE initiative=? AND state IN ('intent-recorded','dispatched','result-received','outcome-uncertain')", (initiative,))]
            uncertain = any(x in {"intent-recorded", "dispatched", "outcome-uncertain"} for x in states)
            completed = self._current_verified(initiative, context)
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
        request = loads(canonical(request))  # External adapters cannot mutate the admitted grant.
        request_sha256 = digest(request)
        work = self.ledger.work(initiative)
        context = self._snapshot(work["snapshot_id"])
        envelope = request["envelope"]
        if work["state"] not in {"blocked", "ready"} or not work["binding"] or work["question"]:
            raise EOSValidationError("Work is not eligible for dispatch", "denied")
        if envelope["initiative_id"] != initiative or envelope["config_sha256"] != context["config_sha256"] or envelope["authority_refs"] != context["authority_refs"] or request["input_refs"] != context["authority_refs"]:
            raise EOSValidationError("Request authority does not match enrolled context", "conflicting-authority")
        if self._current_verified(initiative, context):
            raise EOSValidationError("Completed work requires an explicitly authorised new assignment", "denied")
        route = context["route"]
        scoped = "handover_transition" in context or any(
            edge["source_role"] == route["next_role"] and "assignment" in edge
            for edge in context["configuration"].get("edges", []))
        if scoped and request != SequentialDispatcher(self).request(initiative, work, context):
            raise EOSValidationError("Request does not match the admitted Role assignment", "conflicting-authority")
        if envelope["owner_role"] != route["next_role"] or envelope.get("profile") != route["next_profile"] or envelope["performer_id"] != route["binding"]["performer_id"] or request["adapter_id"] != route["binding"]["adapter_id"]:
            raise EOSValidationError("Performer/owner/adapter mismatch", "conflicting-authority")
        if route["next_role"] == "Independent Reviewer" and not scoped:
            NextAssignment(self).require_independence(context, envelope["performer_id"])
        binding = loads(work["binding"])
        grant = request["grant"]
        if binding["uid"] != os.getuid() or grant["principal_binding_id"] != binding["principal_binding_id"] or grant["authority_refs"] != context["authority_refs"]:
            raise EOSValidationError("Grant principal/authority binding mismatch", "denied")
        permissions = context["configuration"]["effective"]["permissions"]
        if not scoped:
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
        if not set(REQUIRED_CONTROLS) <= set(envelope["required_capabilities"]):
            raise EOSValidationError("Required control capability omitted", "denied")
        checker = getattr(self.control_check, "__self__", None)
        fixture = type(adapter) in (CodexStagedHandoverFixture, CodexHelperHandover)
        if isinstance(adapter, CodexStagedHandoverFixture) or isinstance(checker, CodexStagedHandoverFixture):
            if (not fixture or self.control_check != adapter.check or
                    adapter.plan.source != self.root or adapter.plan.controller != self.ledger.directory):
                raise EOSValidationError("Staged fixture and its controller check must match", "denied")
        if type(adapter) is CodexHelperHandover and (
                adapter.account.ledger is not self.ledger or adapter.account.revalidate != self._snapshot):
            raise EOSValidationError("Helper account guard belongs to another controller", "denied")
        control_scope = getattr(checker, "execution_scope", "unverified")
        execution_scope = getattr(adapter, "execution_scope", "unverified")
        if control_scope != execution_scope or execution_scope not in {"unverified", "synthetic-conformance"}:
            raise EOSValidationError("Execution and control composition scopes differ", "denied")
        if self.control_check is None or self.control_check(request, context) is not True:
            with self.ledger.transaction():
                self.ledger.event(initiative, "dispatch-blocked", {"reason": "effective controls not verified"})
            raise EOSValidationError("Effective controls are unverified; genuine dispatch disabled", "unsupported-capability")
        if digest(request) != request_sha256:
            raise EOSValidationError("Control checker changed the admitted request", "denied")
        self._snapshot(work["snapshot_id"])
        ident = request["attempt_id"]
        with self.ledger.transaction():
            current = self.ledger.work(initiative)
            if current["generation"] != work["generation"] or current["state"] == "paused":
                raise EOSValidationError("Dispatch invalidated by concurrent change")
            if scoped and request != SequentialDispatcher(self).request(initiative, current, context):
                raise EOSValidationError("Role assignment changed before dispatch", "conflicting-authority")
            if self.ledger.db.execute("SELECT 1 FROM attempts WHERE id=? OR (initiative=? AND state IN "
                    "('intent-recorded','dispatched','result-received','outcome-uncertain'))",
                    (ident, initiative)).fetchone():
                raise EOSValidationError("An existing attempt must be reconciled before dispatch", "denied")
            self.ledger.db.execute("INSERT INTO attempts VALUES(?,?,?,?)", (ident, initiative, "intent-recorded", canonical(request)))
            self.ledger.db.execute("UPDATE work SET state='intent-recorded',generation=generation+1 WHERE initiative=?", (initiative,))
            intent = {"attempt_id": ident, "execution_scope": execution_scope}
            if fixture:
                intent["output_source"] = CodexStagedHandoverFixture.output_source
            if type(adapter) is CodexHelperHandover:
                intent["account_policy"] = CodexHelperHandover.account_policy
            self.ledger.event(initiative, "intent-recorded", intent)
        try:
            with self.ledger.transaction():
                current = self.ledger.work(initiative)
                if current["state"] != "intent-recorded" or current["generation"] != work["generation"] + 1:
                    raise EOSValidationError("Launch invalidated by concurrent change", "denied")
                self.ledger.db.execute("UPDATE attempts SET state='dispatched' WHERE id=?", (ident,))
                self.ledger.db.execute("UPDATE work SET state='dispatched',generation=generation+1 WHERE initiative=?", (initiative,))
            if fixture:
                result, staged_output = adapter.complete(loads(canonical(request)))
            else:
                result = adapter.invoke(loads(canonical(request)))
            if hasattr(adapter, "events"):
                self._record_execution_events(initiative, request, adapter.events(
                    {"adapter_id": request["adapter_id"], "attempt_id": ident}), execution_scope)
            validate_record("Result", result)
            if result["attempt_id"] != ident:
                raise EOSValidationError("Mismatched result attempt", "protocol-error")
            self._snapshot(work["snapshot_id"])
        except BaseException:
            with self.ledger.transaction():
                self.ledger.db.execute("UPDATE attempts SET state='outcome-uncertain' WHERE id=?", (ident,))
                self.ledger.db.execute("UPDATE work SET state=CASE WHEN state IN ('paused','awaiting-decision') THEN state ELSE 'outcome-uncertain' END,generation=generation+1 WHERE initiative=?", (initiative,))
                self.ledger.event(initiative, "outcome-uncertain", {"attempt_id": ident})
            raise
        with self.ledger.transaction():
            state = "outcome-uncertain" if result["outcome"] == "unknown" else "result-received"
            payload = {"request": request, "result": result}
            receipt = {"attempt_id": ident, "outcome": result["outcome"]}
            if fixture and staged_output is not None:
                payload["staged_output"] = staged_output
                receipt["staged_result_sha256"] = digest(payload)
            self.ledger.db.execute("UPDATE attempts SET state=?,payload=? WHERE id=?", (state, canonical(payload), ident))
            self.ledger.db.execute("UPDATE work SET state=CASE WHEN state IN ('paused','awaiting-decision') THEN state ELSE ? END,generation=generation+1 WHERE initiative=?", (state, initiative))
            self.ledger.event(initiative, "result-received", receipt)
        return result

    def execute(self, initiative, request):
        """Operator entry point: shipped composition supplies no verification bypass."""
        from .composition import operator_adapter
        validate_record("Request", request)
        return self.dispatch(initiative, request, operator_adapter(request["adapter_id"]))

    def provider_prepare(self, initiative, executable):
        from .provider_profiles import ProviderProfiles
        return ProviderProfiles(self).prepare(initiative, executable)

    @classmethod
    def provider_prepare_initial_preview(cls, root, state_dir, initiative, descriptor_id, *, snapshot_id,
                                         generation, principal_binding_id, include_structural_methods=False):
        from .provider_initial_profile import ProviderInitialProfile
        service = cls(root, state_dir, read_only=True)
        try:
            return ProviderInitialProfile(service).prepare(initiative, descriptor_id, snapshot_id=snapshot_id,
                generation=generation, principal_binding_id=principal_binding_id,
                include_structural_methods=include_structural_methods)
        finally:
            service.close()

    def provider_status(self, initiative):
        from .provider_profiles import ProviderProfiles
        return ProviderProfiles(self).status(initiative)

    def provider_update(self, initiative, profile_id, *, confirm=False, snapshot_id=None, reconcile=False):
        from .provider_profiles import ProviderProfiles
        return ProviderProfiles(self).update(initiative, profile_id, confirm=confirm,
            snapshot_id=snapshot_id, reconcile=reconcile)

    def provider_observe(self, initiative, profile_id, *, confirm=False, reconcile=False):
        from .provider_profiles import ProviderProfiles
        return ProviderProfiles(self).observe(initiative, profile_id, confirm=confirm, reconcile=reconcile)

    def provider_bind(self, initiative, profile_id, observation_id, *, confirm=False, reconcile=False):
        from .provider_profiles import ProviderProfiles
        from .provider_intent_confirmation import require_legacy_binding
        profiles = ProviderProfiles(self)
        with profiles._operation_lock():
            require_legacy_binding(self, initiative, observation_id)
            return profiles._bind(initiative, profile_id, observation_id, confirm=confirm, reconcile=reconcile)

    def provider_qualify(self, initiative, profile_id, descriptor_id, *, confirm=False):
        from .provider_profiles import ProviderProfiles
        return ProviderProfiles(self).qualify(initiative, profile_id, descriptor_id, confirm=confirm)

    def provider_backup(self, initiative, profile_id, *, confirm=False):
        from .provider_profiles import ProviderProfiles
        return ProviderProfiles(self).backup(initiative, profile_id, confirm=confirm)

    def provider_transition_preview(self, initiative, profile_id, descriptor_id, qualification_id, backup_path):
        from .provider_profiles import ProviderProfiles
        return ProviderProfiles(self).transition_preview(initiative, profile_id, descriptor_id, qualification_id, backup_path)

    def provider_transition(self, initiative, preview_path, *, confirm=False):
        from .provider_profiles import ProviderProfiles
        return ProviderProfiles(self).transition_file(initiative, preview_path, confirm=confirm)

    def _record_execution_events(self, initiative, request, events, scope):
        """Atomically retain a bounded batch; Runtime supplies ordering and receipt time.

        The supervisor retains private streaming bytes. Until the batch commits,
        interruption is represented by the already durable dispatch intent.
        """
        records = []
        for index, event in enumerate(events):
            if (index >= 10000 or not isinstance(event, dict) or
                    set(event) != {"schema_version", "work_id", "attempt_id", "adapter_id", "session_ref", "kind", "payload"} or
                    type(event["schema_version"]) is not int or event["schema_version"] != 1 or
                    event["attempt_id"] != request["attempt_id"] or event["adapter_id"] != request["adapter_id"] or
                    event["work_id"] != request["envelope"]["work_id"] or not isinstance(event["payload"], dict) or
                    event["kind"] not in {"started", "progress", "action-attempted", "permission-denied", "evidence-produced", "usage", "completed", "failed", "cancelled"}):
                raise EOSValidationError("Invalid execution event batch", "protocol-error")
            session = event["session_ref"]
            if session is not None and (not isinstance(session, dict) or set(session) != {"adapter_id", "session_id"} or
                    session["adapter_id"] != request["adapter_id"] or not isinstance(session["session_id"], str) or not session["session_id"]):
                raise EOSValidationError("Invalid execution session reference", "protocol-error")
            records.append({"attempt_id": request["attempt_id"], "source_sequence": index,
                "received_at": datetime.now(timezone.utc).isoformat(), "execution_scope": scope,
                "event_sha256": digest(event), "event": event})
        with self.ledger.transaction():
            attempt = self.ledger.db.execute("SELECT payload FROM attempts WHERE id=? AND initiative=?",
                (request["attempt_id"], initiative)).fetchone()
            if attempt is None:
                raise EOSValidationError("Execution events have no admitted attempt", "denied")
            stored = loads(attempt[0])
            if digest(stored.get("request", stored)) != digest(request):
                raise EOSValidationError("Execution event request differs", "conflicting-authority")
            existing = [loads(row[0]) for row in self.ledger.db.execute(
                "SELECT payload FROM events WHERE initiative=? AND kind='execution-event' ORDER BY sequence", (initiative,))]
            previous = [row for row in existing if row["attempt_id"] == request["attempt_id"]]
            if previous:
                if [row["event_sha256"] for row in previous] != [row["event_sha256"] for row in records]:
                    raise EOSValidationError("Conflicting execution event replay", "conflicting-authority")
                return
            for record in records:
                self.ledger.event(initiative, "execution-event", record)

    def verify_and_route(self, initiative, attempt_id, edge_id, *, expected_generation=None):
        work = self.ledger.work(initiative)
        if expected_generation is not None and work["generation"] != expected_generation:
            raise EOSValidationError("Verification invalidated by concurrent change", "conflicting-authority")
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
        assignment = NextAssignment(self)
        assignment.check_result_route(context, payload["request"], result, edge_id)
        policy_receipt, output_source = self._check_output_policy(initiative, payload["request"], context, result)
        self._snapshot(work["snapshot_id"])
        with self.ledger.transaction():
            if self.ledger.work(initiative)["generation"] != work["generation"]:
                raise EOSValidationError("Work changed concurrently")
            route, _, _ = assignment.check_result_route(context, payload["request"], result, edge_id,
                                                        output_source=output_source)
            self.ledger.db.execute("UPDATE attempts SET state='verified' WHERE id=? AND state='result-received'", (attempt_id,))
            self.ledger.db.execute("UPDATE work SET state='handover-ready',generation=generation+1 WHERE initiative=?", (initiative,))
            self.ledger.event(initiative, "handover-ready", {"attempt_id": attempt_id, "edge_id": edge_id,
                                                         "next_role": route["next_role"], "next_profile": route["next_profile"],
                                                         "policy_receipt": policy_receipt})
        return {"state": "handover-ready", "next_role": route["next_role"], "next_profile": route["next_profile"],
                "automatic_next_dispatch": False, "genuine_delivery_evidence": False}

    def _check_output_policy(self, initiative, request, context, result):
        """Retain trusted check outcomes, including refusal, without changing work state."""
        staged = self._staged_output(request, result)
        output_source = "repository" if staged is None else CodexStagedHandoverFixture.output_source
        check = self.policy_check if staged is None else AssignedOutputPolicy(self.root, staged_output=staged)
        outcome, reason = "unavailable", "checker-unavailable"
        check_id, method = "mandatory-output-policy", "trusted-runtime-policy-port"
        if check is not None:
            try:
                check_id = getattr(check, "check_id", check_id)
                method = getattr(check, "method", method)
                if any(not isinstance(v, str) or not v or len(v) > 256 for v in (check_id, method)):
                    raise ValueError("Invalid trusted check identity")
                value = check(loads(canonical(context)), loads(canonical(result)), loads(canonical(request)))
                if type(value) is bool:
                    outcome = "passed" if value else "failed"
                    reason = "check-completed"
                else:
                    reason = "invalid-check-result"
            except Exception:
                # Diagnostic text may contain private file contents or credentials.
                outcome, reason = "unavailable", "checker-error"
                check_id, method = "mandatory-output-policy", "trusted-runtime-policy-port"
        if outcome == "passed":
            try:
                # A successful checker must refer to the same bytes validated above.
                if any(hashlib.sha256(self._read_output(request, result, e["path"],
                                                       output_source=output_source)).hexdigest() != e["sha256"]
                       for e in result["evidence"]):
                    outcome, reason = "failed", "evidence-changed-during-check"
            except (EOSValidationError, OSError):
                outcome, reason = "failed", "evidence-changed-during-check"
        receipt = {"schema_version": 1, "attempt_id": request["attempt_id"],
            "check_id": check_id, "method": method, "outcome": outcome, "reason": reason,
            "checked_at": datetime.now(timezone.utc).isoformat(), "request_sha256": digest(request),
            "config_sha256": context["config_sha256"], "input_refs": request["input_refs"],
            "output_source": output_source,
            "output_refs": [{"path": e["path"], "sha256": e["sha256"]} for e in result["evidence"]]}
        with self.ledger.transaction():
            sequence = self.ledger.event(initiative, "policy-checked", receipt)
        if outcome != "passed":
            raise EOSValidationError("Mandatory policy verification " + outcome,
                                     "denied" if outcome == "failed" else "unavailable")
        return {"sequence": sequence, "sha256": digest(receipt)}, output_source

    @staticmethod
    def _policy_output_source(check):
        # Earlier receipts identified staged verification by the built-in method.
        legacy_source = (CodexStagedHandoverFixture.output_source
                         if check.get("method") == AssignedOutputPolicy.staged_method else "repository")
        source = check.get("output_source", legacy_source)
        if source != legacy_source:
            raise EOSValidationError("Output source conflicts with the verified policy", "conflicting-authority")
        return source

    def _staged_output(self, request, result, *, output_source=None):
        initiative, attempt = request["envelope"]["initiative_id"], request["attempt_id"]
        history = NextAssignment(self)
        intents = history._event(initiative, "intent-recorded", attempt)
        results = history._event(initiative, "result-received", attempt)
        row = self.ledger.db.execute("SELECT payload FROM attempts WHERE id=? AND initiative=?",
                                     (attempt, initiative)).fetchone()
        payload = loads(row["payload"]) if row else {}
        staged_source = CodexStagedHandoverFixture.output_source
        # A result can require refusal, but only the complete ledger binding
        # can establish that its bytes came from the closed fixture.
        if (output_source != staged_source and
                not any(e["method"] == CodexStagedHandoverFixture.evidence_method for e in result["evidence"]) and
                "staged_output" not in payload and
                not any("output_source" in event for _, event in intents) and
                not any("staged_result_sha256" in event for _, event in results)):
            return None
        if output_source == "repository":
            raise EOSValidationError("Output source conflicts with the verified policy", "conflicting-authority")
        output = payload.get("staged_output")
        fields = {"request_sha256", "path", "text"}
        account_policy = intents[0][1].get("account_policy") if len(intents) == 1 else None
        if account_policy is not None:
            if account_policy != CodexHelperHandover.account_policy:
                raise EOSValidationError("Staged output lacks required account evidence", "conflicting-authority")
            fields.add("account_check")
        if (len(intents) != 1 or len(results) != 1 or results[0][0] <= intents[0][0] or
                intents[0][1].get("output_source") != staged_source or
                results[0][1].get("staged_result_sha256") != digest(payload) or
                payload.get("result") != result or
                not isinstance(output, dict) or set(output) != fields or
                output["request_sha256"] != digest(request) or
                not isinstance(output["path"], str) or not isinstance(output["text"], str)):
            raise EOSValidationError("Staged fixture output receipt changed or is missing", "conflicting-authority")
        if account_policy is not None:
            from .provider_account_guard import ProviderAccountGuard
            guard = ProviderAccountGuard(self.ledger, None, revalidate=self._snapshot)
            account_receipt = guard.require_after(initiative, attempt, publication=(intents[0][0], results[0][0]))
            if output["account_check"] != digest(account_receipt):
                raise EOSValidationError("Staged output lacks required account evidence", "conflicting-authority")
        raw = output["text"].encode("utf-8")
        if len(raw) > CodexStagedHandoverFixture.output_limit:
            raise EOSValidationError("Staged fixture output exceeds its limit", "denied")
        return output["path"], raw

    def _read_output(self, request, result, path, *, output_source=None):
        staged = self._staged_output(request, result, output_source=output_source)
        if staged is None:
            return read_bytes(self.root, path)
        name, raw = staged
        if path != name:
            raise EOSValidationError("Evidence is outside the retained fixture output", "denied")
        return raw

    def export(self, initiative):
        self._snapshot(self.ledger.work(initiative)["snapshot_id"])
        return self.ledger.export(initiative)
