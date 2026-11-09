"""Prepare Role-scoped Requests and advance one durable controller step."""
import os

from eos.core.contracts import validate_record
from eos.core.errors import EOSValidationError
from eos.core.json_records import digest, loads
from .next_assignment import NextAssignment
from .repository import overlaps_protected, relative_parts

REQUIRED_CONTROLS = ("resource-isolation", "tool-isolation", "controller-protection",
                     "operator-channel", "network-denial", "identity")


class SequentialDispatcher:
    def __init__(self, service):
        self.service = service
        self.ledger = service.ledger
        self.root = service.root

    @staticmethod
    def require_current(work, snapshot_id, generation):
        if (type(generation) is not int or work["generation"] != generation or
                work["snapshot_id"] != snapshot_id):
            raise EOSValidationError("Stale controller snapshot or generation", "conflicting-authority")

    def _paths(self, paths):
        resolved = []
        for name in paths:
            parts = relative_parts(name)
            path = self.root.joinpath(*parts)
            try:
                if not parts or path.resolve() != path or str(path.relative_to(self.root)) != name:
                    raise EOSValidationError("Assignment path must be canonical and symlink-free", "denied")
                cursor = self.root
                for part in parts:
                    entry = cursor / part
                    if entry.exists() and part not in os.listdir(cursor):
                        raise EOSValidationError("Assignment path uses an alias spelling", "denied")
                    cursor = entry
            except (OSError, RuntimeError) as exc:
                raise EOSValidationError("Assignment path cannot be resolved safely", "denied") from exc
            resolved.append(path)
        return resolved

    def request(self, initiative, work, context):
        route, config = context["route"], context["configuration"]
        if (work["state"] not in {"blocked", "ready"} or work["question"] or not work["binding"] or
                not route["binding"] or route["approval_required"] != "None" or route.get("blockers") != "None"):
            raise EOSValidationError("Assignment awaits authority or reconciliation", "denied")
        binding = loads(work["binding"])
        enrolled = self.ledger.db.execute(
            "SELECT payload FROM events WHERE initiative=? AND kind='enrolled'", (initiative,)).fetchall()
        if (binding.get("uid") != os.getuid() or binding.get("scope") != initiative or
                binding.get("config_sha256") != context["config_sha256"] or
                binding.get("approval_ref") not in context["authority_refs"] or
                len(enrolled) != 1 or loads(enrolled[0][0]) != binding):
            raise EOSValidationError("Enrolled authority binding changed", "denied")

        edges = [e for e in config.get("edges", []) if e["source_role"] == route["next_role"]]
        if len(edges) != 1 or edges[0]["required_approval_paths"] or "assignment" not in edges[0]:
            raise EOSValidationError("One explicit unreserved outgoing Role assignment is required",
                                     "conflicting-authority")
        edge = edges[0]
        if edge["target_role"] == "Project Sponsor":
            raise EOSValidationError("Project Sponsor route requires the existing decision boundary", "denied")
        owner = route["binding"]
        if route["next_role"] == "Independent Reviewer":
            NextAssignment(self.service).require_independence(context, owner["performer_id"])
        target = config["bindings"][edge["target_role"]]
        if (target["performer_id"] == owner["performer_id"] or edge["target_role"] == route["next_role"] or
                target["adapter_id"] != owner["adapter_id"]):
            raise EOSValidationError("Transfer requires a distinct performer on the supported adapter",
                                     "unsupported-capability")

        spec = edge["assignment"]
        ceiling = config["effective"]["permissions"]
        protected = {(self.root / path).resolve() for path in ceiling["protected_paths"]}
        protected.update({self.ledger.directory, self.root / context["config_path"]})
        protected.update(self.root / ref["path"] for ref in context["authority_refs"])
        if "handover_transition" in context:
            transition = context["handover_transition"]
            assignment = NextAssignment(self.service).receipt(initiative, transition["attempt_id"])
            protected.update(self.root.joinpath(path) for path in assignment["grant"]["protected_paths"])

        paths = {}
        for key in ("read_roots", "write_roots"):
            selected, allowed = self._paths(spec[key]), self._paths(ceiling[key])
            if any(not any(path.is_relative_to(root) for root in allowed) for path in selected):
                raise EOSValidationError("Role assignment exceeds the enrolled path ceiling", "denied")
            paths[key] = selected
        if any(overlaps_protected(path, protected) for path in paths["write_roots"]):
            raise EOSValidationError("Role assignment overlaps protected paths", "denied")
        if any(not set(spec[key]) <= set(ceiling[key]) for key in ("tools", "actions")):
            raise EOSValidationError("Role assignment exceeds the enrolled action or tool ceiling", "denied")

        refs = context["authority_refs"]
        work_id = "assignment:" + work["snapshot_id"]
        # One attempt per assignment. A new generation invalidates a previously
        # prepared grant even when the authority snapshot itself has not changed.
        grant_id = work_id + ":" + str(work["generation"])
        grant = {"schema_version": 1, "grant_id": grant_id, "principal_binding_id": binding["principal_binding_id"],
                 "edge_id": edge["edge_id"], **{key: list(map(str, value)) for key, value in paths.items()},
                 "protected_paths": sorted(map(str, protected)),
                 "tools": spec["tools"], "actions": spec["actions"], "command_network": "deny",
                 **config["effective"]["options"], "authority_refs": refs}
        envelope = {"schema_version": 1, "initiative_id": initiative, "work_id": work_id,
                    "workflow_id": config["workflow_id"], "owner_role": route["next_role"], "profile": owner["profile"],
                    "performer_id": owner["performer_id"], "authority_refs": refs, "edge_id": edge["edge_id"],
                    "grant_id": grant_id, "grant_sha256": digest(grant), "config_sha256": context["config_sha256"],
                    "required_capabilities": list(REQUIRED_CONTROLS)}
        return validate_record("Request", {"schema_version": 1, "attempt_id": work_id,
            "objective": spec["objective"], "adapter_id": owner["adapter_id"], "envelope": envelope,
            "grant": grant, "input_refs": refs, "output_schema_id": spec["output_schema_id"]})

    def advance(self, initiative, adapter, *, snapshot_id, generation):
        work = self.ledger.work(initiative)
        self.require_current(work, snapshot_id, generation)
        context = self.service._snapshot(snapshot_id)
        if work["question"] or not work["binding"]:
            raise EOSValidationError("Controller has a pending authority condition", "denied")
        if work["state"] in {"blocked", "ready"}:
            request = self.request(initiative, work, context)
            return self.service.dispatch(initiative, request, adapter)
        if work["state"] == "result-received":
            row = self.ledger.db.execute(
                "SELECT id,payload FROM attempts WHERE initiative=? AND state='result-received'", (initiative,)).fetchone()
            if row is None:
                raise EOSValidationError("No result is eligible for sequential verification", "denied")
            request = loads(row["payload"])["request"]
            return self.service.verify_and_route(initiative, row["id"], request["envelope"]["edge_id"],
                                                  expected_generation=generation)
        if work["state"] == "handover-ready":
            row = self.ledger.db.execute(
                "SELECT payload FROM events WHERE initiative=? AND kind='handover-ready' ORDER BY sequence DESC LIMIT 1",
                (initiative,)).fetchone()
            if row is None:
                raise EOSValidationError("No verified handover is available", "denied")
            transfer = loads(row["payload"])
            return self.service.record_next_assignment(initiative, transfer["attempt_id"], transfer["edge_id"],
                                                       snapshot_id=snapshot_id, generation=generation)
        raise EOSValidationError("Sequential continuation is held in state " + work["state"], "denied")
