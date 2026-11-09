"""Offline, transactional owner transfer. This module never invokes a provider."""
import hashlib
import os
from pathlib import Path

from eos.core.configuration import resolve_route
from eos.core.contracts import validate_record
from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, digest, loads
from eos.core.metadata import current_metadata, require_section
from .repository import overlaps_protected


class NextAssignment:
    def __init__(self, service):
        self.service = service
        self.ledger = service.ledger

    def _event(self, initiative, kind, attempt_id):
        rows = [(r["sequence"], loads(r["payload"])) for r in self.ledger.db.execute(
            "SELECT sequence,payload FROM events WHERE initiative=? AND kind=? ORDER BY sequence",
            (initiative, kind))]
        return [(seq, value) for seq, value in rows if value.get("attempt_id") == attempt_id]

    def receipt(self, initiative, attempt_id):
        records = self._event(initiative, "next-assignment", attempt_id)
        if len(records) != 1:
            raise EOSValidationError("Assignment receipt is missing or ambiguous", "conflicting-authority")
        return records[0][1]

    def ready_receipt(self, initiative):
        row = self.ledger.db.execute(
            "SELECT payload FROM events WHERE initiative=? AND kind='handover-ready' ORDER BY sequence DESC LIMIT 1",
            (initiative,)).fetchone()
        if row is None:
            raise EOSValidationError("No verified handover is available", "denied")
        receipt = loads(row["payload"])
        if not isinstance(receipt, dict) or not all(
                isinstance(receipt.get(key), str) and receipt[key] for key in ("attempt_id", "edge_id")):
            raise EOSValidationError("Verified handover receipt is invalid", "conflicting-authority")
        return receipt

    def validate_ready(self, initiative, context):
        transfer = self.ready_receipt(initiative)
        self._verified(initiative, transfer["attempt_id"], transfer["edge_id"], context)

    def require_independence(self, context, reviewer, contributor=None):
        # Each contributing non-review performer in the pinned input chain is
        # in scope. A direct or detached review with no subject is ambiguous.
        subjects = {contributor} if contributor else set()
        while "handover_transition" in context:
            transition = context["handover_transition"]
            row = self.ledger.db.execute(
                "SELECT payload FROM attempts WHERE initiative=? AND id=? AND state='verified'",
                (context["initiative_id"], transition["attempt_id"])).fetchone()
            if row is None:
                raise EOSValidationError("Review subject provenance is unavailable", "denied")
            producer = loads(row["payload"])["request"]["envelope"]
            if producer["owner_role"] != "Independent Reviewer":
                subjects.add(producer["performer_id"])
            context = self.ledger.snapshot(transition["source_snapshot_id"])["payload"]
        if not subjects:
            raise EOSValidationError("Independent review requires a verified subject", "denied")
        if reviewer in subjects:
            raise EOSValidationError("Independent reviewer performed work under review", "denied")

    def check_result_route(self, context, request, result, edge_id, *, output_source=None):
        """Apply the same evidence and route checks before ready and at transfer."""
        attempt_id = request["attempt_id"]
        envelope = request["envelope"]
        edges = [e for e in context["configuration"].get("edges", [])
                 if e["edge_id"] == edge_id and e["source_role"] == envelope["owner_role"]]
        if len(edges) != 1 or edges[0]["required_approval_paths"]:
            raise EOSValidationError("Reserved or ambiguous edge needs trusted reconciliation", "conflicting-authority")
        edge = edges[0]
        if edge["target_role"] == "Project Sponsor":
            raise EOSValidationError("Project Sponsor route requires the existing decision boundary", "denied")
        target = context["configuration"]["bindings"][edge["target_role"]]
        if target["adapter_id"] != request["adapter_id"]:
            raise EOSValidationError("Cross-adapter assignment requires trusted reconciliation", "unsupported-capability")
        if (edge["target_profile"] != target["profile"] or
                target["performer_id"] == envelope["performer_id"] or
                edge["target_role"] == envelope["owner_role"]):
            raise EOSValidationError("Next owner must have a distinct configured performer", "denied")
        if edge["target_role"] == "Independent Reviewer":
            self.require_independence(context, target["performer_id"], envelope["performer_id"])

        handovers = []
        for evidence in result["evidence"]:
            path = self.service.root / evidence["path"]
            if (evidence["attempt_id"] != attempt_id or
                    evidence["verification"] not in {"candidate", "passed"} or
                    evidence["producer_id"] != envelope["performer_id"] or
                    evidence["input_refs"] != context["authority_refs"] or
                    not any(path.is_relative_to(root) for root in request["grant"]["write_roots"]) or
                    overlaps_protected(path, request["grant"]["protected_paths"])):
                raise EOSValidationError("Handover evidence is outside assignment scope", "denied")
            raw = self.service._read_output(request, result, evidence["path"], output_source=output_source)
            if hashlib.sha256(raw).hexdigest() != evidence["sha256"]:
                raise EOSValidationError("Evidence content mismatch", "conflicting-authority")
            if evidence["path"].endswith(".md"):
                try:
                    text = raw.decode("utf-8")
                    metadata = current_metadata(text)
                except (EOSValidationError, UnicodeError) as exc:
                    raise EOSValidationError("A valid owner handover is required", "denied") from exc
                handovers.append((evidence, text, metadata))
        # Do not choose one of several routing artefacts, even if routes agree.
        if len(handovers) != 1:
            raise EOSValidationError("Exactly one owner handover is required", "conflicting-authority")
        evidence, text, metadata = handovers[0]
        next_route = resolve_route(metadata, context["configuration"])
        if (metadata.get("owner") != edge["source_role"] or
                next_route["next_role"] != edge["target_role"] or
                next_route.get("next_profile") != edge["target_profile"] or
                next_route["next_stage"] != edge["target_stage"]):
            raise EOSValidationError("Matching owner-produced handover evidence required", "conflicting-authority")
        # Free-text approvals/blockers cannot discharge a gate. Support only an
        # explicit absence here; other scalars require existing reconciliation.
        if next_route["approval_required"] != "None" or next_route.get("blockers") != "None":
            raise EOSValidationError("Unresolved approval or blocker representation", "conflicting-authority")
        section = text.splitlines()[0][2:]
        require_section(text, section)
        ref = {"schema_version": 1, "kind": "handover", "path": evidence["path"],
               "section": section, "sha256": evidence["sha256"], "revision": "snapshot:" + evidence["sha256"]}
        if ref["path"] in context["source_content"]:
            raise EOSValidationError("Owner output cannot replace pinned authority", "denied")

        return next_route, ref, text

    def _verified(self, initiative, attempt_id, edge_id, context, *, expected_policy_receipt=None):
        row = self.ledger.db.execute("SELECT state,payload FROM attempts WHERE initiative=? AND id=?",
                                     (initiative, attempt_id)).fetchone()
        if row is None or row["state"] != "verified":
            raise EOSValidationError("Next assignment requires a verified owner attempt", "denied")
        payload = loads(row["payload"])
        request, result = payload["request"], payload["result"]
        validate_record("Request", request)
        validate_record("Result", result)
        envelope = request["envelope"]
        route = context["route"]
        if (request["attempt_id"] != attempt_id or result["attempt_id"] != attempt_id or
                result["outcome"] != "completed" or not result["evidence"] or
                envelope["initiative_id"] != initiative or envelope["edge_id"] != edge_id or
                envelope["workflow_id"] != context["configuration"]["workflow_id"] or
                envelope["config_sha256"] != context["config_sha256"] or
                envelope["authority_refs"] != context["authority_refs"] or
                request["input_refs"] != context["authority_refs"] or
                request["grant"]["authority_refs"] != context["authority_refs"] or
                envelope["owner_role"] != route["next_role"] or
                envelope.get("profile") != route["next_profile"] or
                envelope["performer_id"] != route["binding"]["performer_id"] or
                request["adapter_id"] != route["binding"]["adapter_id"]):
            raise EOSValidationError("Verified request no longer matches owner authority", "conflicting-authority")
        grant = request["grant"]
        effective = context["configuration"]["effective"]
        for key in ("read_roots", "write_roots", "tools", "actions"):
            allowed = effective["permissions"][key]
            if key.endswith("roots"):
                allowed = [(self.service.root / p).resolve() for p in allowed]
                within_ceiling = all(any(Path(path).is_relative_to(root) for root in allowed)
                                     for path in grant[key])
            else:
                within_ceiling = set(grant[key]) <= set(allowed)
            if not within_ceiling:
                raise EOSValidationError("Source grant exceeds pinned permissions", "denied")
        protected = {str((self.service.root / p).resolve())
                     for p in effective["permissions"]["protected_paths"]} | {str(self.ledger.directory)}
        controls = {"resource-isolation", "tool-isolation", "controller-protection",
                    "operator-channel", "network-denial", "identity"}
        if (not protected <= set(grant["protected_paths"]) or
                not controls <= set(envelope["required_capabilities"]) or
                any(grant[k] > effective["options"][k] for k in effective["options"])):
            raise EOSValidationError("Source grant/control limits no longer match", "denied")
        handover = self._event(initiative, "handover-ready", attempt_id)
        checks = self._event(initiative, "policy-checked", attempt_id)
        ready = handover[0][1] if len(handover) == 1 else {}
        receipt = ready.get("policy_receipt")
        selected = checks[-1] if checks and ready else None
        if receipt is not None:
            matching = [(seq, value) for seq, value in checks
                        if receipt == {"sequence": seq, "sha256": digest(value)}]
            selected = matching[0] if len(matching) == 1 else None
        bound_check = {"sequence": selected[0], "sha256": digest(selected[1])} if selected else None
        if expected_policy_receipt is not None and bound_check != expected_policy_receipt:
            raise EOSValidationError("Trusted verification receipt no longer matches", "conflicting-authority")
        # Select the source from the bound check before reading output bytes.
        output_source = self.service._policy_output_source(selected[1]) if selected else None
        next_route, ref, text = self.check_result_route(context, request, result, edge_id, output_source=output_source)
        if len(handover) != 1 or not checks:
            raise EOSValidationError("Trusted handover/policy receipt is missing or ambiguous", "denied")
        if selected is None:
            raise EOSValidationError("Bound policy receipt changed", "conflicting-authority")
        sequence, check = selected
        if (check.get("outcome") != "passed" or check.get("request_sha256") != digest(request) or
                check.get("config_sha256") != context["config_sha256"] or
                check.get("input_refs") != request["input_refs"] or
                check.get("output_refs") != [{"path": e["path"], "sha256": e["sha256"]} for e in result["evidence"]] or
                sequence >= handover[0][0] or ready.get("edge_id") != edge_id or
                ready.get("next_role") != next_route["next_role"] or
                ready.get("next_profile") != next_route["next_profile"]):
            raise EOSValidationError("Trusted verification receipt no longer matches", "conflicting-authority")
        return request, result, next_route, ref, text, bound_check

    def _assignment(self, context, next_id, transition, source_grant, required_capabilities, output_refs):
        route = context["route"]
        edge_id = transition["edge_id"]
        # Retain the already admitted grant ceiling, including any narrowing of
        # configured permissions. Protect the actual owner's output paths.
        grant = {**source_grant, "grant_id": "handover:" + next_id,
                 "authority_refs": context["authority_refs"],
                 "protected_paths": sorted(set(source_grant["protected_paths"]) |
                     {str(self.service.root / e["path"]) for e in output_refs})}
        envelope = {"schema_version": 1, "initiative_id": context["initiative_id"],
                    "work_id": "handover:" + next_id,
                    "workflow_id": context["configuration"]["workflow_id"], "owner_role": route["next_role"],
                    "profile": route["next_profile"], "performer_id": route["binding"]["performer_id"],
                    "authority_refs": context["authority_refs"], "edge_id": edge_id,
                    "grant_id": grant["grant_id"], "grant_sha256": digest(grant),
                    "config_sha256": context["config_sha256"], "required_capabilities": required_capabilities}
        validate_record("Grant", grant)
        validate_record("Envelope", envelope)
        # edge_id denotes the consumed transfer. This is an assignment, not a
        # provider Request or permission to select an outgoing workflow edge.
        return {"schema_version": 1, "attempt_id": transition["attempt_id"], "edge_id": edge_id,
                "source_snapshot_id": transition["source_snapshot_id"], "snapshot_id": next_id,
                "adapter_id": route["binding"]["adapter_id"], "envelope": envelope, "grant": grant,
                "automatic_next_dispatch": False, "genuine_delivery_evidence": False}

    def record(self, initiative, attempt_id, edge_id, *, snapshot_id, generation):
        if type(generation) is not int:
            raise EOSValidationError("Exact controller generation required")
        # Reads, eligibility, consumption and next-owner publication share the
        # single-writer lease. Rollback leaves the verified handover recoverable.
        with self.ledger.transaction():
            work = self.ledger.work(initiative)
            if (work["snapshot_id"] != snapshot_id or work["generation"] != generation or
                    work["state"] != "handover-ready" or work["question"] or not work["binding"]):
                raise EOSValidationError("Stale, paused or ineligible handover", "conflicting-authority")
            if self._event(initiative, "next-assignment", attempt_id):
                raise EOSValidationError("Handover has already been consumed", "denied")
            last_boundary = self.ledger.db.execute("SELECT kind FROM events WHERE initiative=? AND kind IN "
                "('pause-retained-completion','resumed','handover-ready') ORDER BY sequence DESC LIMIT 1",
                (initiative,)).fetchone()
            if last_boundary and last_boundary[0] == "pause-retained-completion":
                raise EOSValidationError("Paused completed handover cannot assign a next owner", "denied")
            if self.ledger.db.execute("SELECT 1 FROM attempts WHERE initiative=? AND state IN "
                    "('intent-recorded','dispatched','result-received','outcome-uncertain')", (initiative,)).fetchone():
                raise EOSValidationError("In-flight or uncertain effects block assignment", "denied")
            context = self.service._snapshot(snapshot_id)
            binding = loads(work["binding"])
            enrolled = self.ledger.db.execute("SELECT payload FROM events WHERE initiative=? AND kind='enrolled'",
                                             (initiative,)).fetchall()
            if (binding.get("uid") != os.getuid() or binding.get("scope") != initiative or
                    binding.get("config_sha256") != context["config_sha256"] or
                    binding.get("approval_ref") not in context["authority_refs"] or
                    len(enrolled) != 1 or loads(enrolled[0][0]) != binding):
                raise EOSValidationError("Enrolled authority binding changed", "denied")
            request, result, route, ref, text, check = self._verified(initiative, attempt_id, edge_id, context)
            if request["grant"]["principal_binding_id"] != binding["principal_binding_id"]:
                raise EOSValidationError("Source grant principal is not enrolled", "denied")
            transition = {"source_snapshot_id": snapshot_id, "attempt_id": attempt_id, "edge_id": edge_id,
                          "binding_sha256": digest(binding), "request_sha256": digest(request),
                          "result_sha256": digest(result), "policy_receipt": check}
            assigned = {**context, "route": route, "authority_refs": [*context["authority_refs"], ref],
                        "source_content": {**context["source_content"], ref["path"]: text},
                        "handover_transition": transition}
            next_id = digest(assigned)
            assignment = self._assignment(assigned, next_id, transition, request["grant"],
                                          request["envelope"]["required_capabilities"], result["evidence"])
            # Re-read authority and all outputs immediately before publication.
            self.service._snapshot(snapshot_id)
            self._verified(initiative, attempt_id, edge_id, context)
            self.ledger.db.execute("INSERT INTO snapshots VALUES(?,?,?,?)",
                (next_id, str(self.service.root), context["config_path"], canonical(assigned)))
            self.ledger.event(initiative, "next-assignment", assignment)
            self.ledger.db.execute("UPDATE work SET snapshot_id=?,state='blocked',generation=generation+1 WHERE initiative=?",
                                   (next_id, initiative))
        return assignment

    def revalidate(self, snapshot):
        value = snapshot["payload"]
        transition = value["handover_transition"]
        parent = self.service._snapshot(transition["source_snapshot_id"])
        work = self.ledger.work(value["initiative_id"])
        if not work["binding"] or digest(loads(work["binding"])) != transition["binding_sha256"]:
            raise EOSValidationError("Assignment authority binding changed", "conflicting-authority")
        request, result, route, ref, text, check = self._verified(
            value["initiative_id"], transition["attempt_id"], transition["edge_id"], parent,
            expected_policy_receipt=transition["policy_receipt"])
        expected = {**parent, "route": route, "authority_refs": [*parent["authority_refs"], ref],
                    "source_content": {**parent["source_content"], ref["path"]: text},
                    "handover_transition": {**transition, "request_sha256": digest(request),
                                           "result_sha256": digest(result), "policy_receipt": check}}
        receipt = self.receipt(value["initiative_id"], transition["attempt_id"])
        assignment = self._assignment(expected, snapshot["id"], transition, request["grant"],
                                      request["envelope"]["required_capabilities"], result["evidence"])
        if digest(expected) != digest(value) or receipt != assignment:
            raise EOSValidationError("Assignment snapshot/provenance changed", "conflicting-authority")
        return value
