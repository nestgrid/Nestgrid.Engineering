"""Closed in-process handover fixture for an exact worker input plan."""
import hashlib

from eos.core.errors import EOSValidationError
from eos.core.json_records import digest


class CodexStagedHandoverFixture:
    execution_scope = "synthetic-conformance"
    output_source = "staged-fixture-ledger"
    evidence_method = "staged-fixture"
    output_limit = 65_536

    def __init__(self, plan, edge):
        self.plan = plan
        self.target = (edge["target_role"], edge["target_profile"], edge["target_stage"])

    def check(self, request, context):
        self._check_edge(request, context)
        self.plan.revalidate(request)
        return True

    def _check_edge(self, request, context):
        envelope = request["envelope"]
        targets = [(edge["target_role"], edge["target_profile"], edge["target_stage"])
                   for edge in context["configuration"].get("edges", [])
                   if edge["edge_id"] == envelope["edge_id"] and edge["source_role"] == envelope["owner_role"]
                   and not edge["required_approval_paths"]]
        if request["output_schema_id"] != "eos-result-v1" or targets != [self.target]:
            raise EOSValidationError("Staged fixture requires its exact enrolled handover edge and schema", "denied")
        return True

    def _render(self, owner):
        role, profile, stage = self.target
        inputs = digest([(path.as_posix(), seal) for path, seal in self.plan.input_seals])
        return f"""# Staged fixture handover

```yaml
owner: {owner}
handover_routing:
  next_role: {role}
  next_profile: {profile}
  next_stage: {stage}
  next_action: Inspect the fixture evidence.
  approval_required: None
  blockers: None
```

Fixture input manifest SHA-256: {inputs}
Fixture policy SHA-256: {self.plan.policy_sha256}
"""

    def complete(self, request):
        self.plan.revalidate(request)
        envelope = request["envelope"]
        text = self._render(envelope["owner_role"])
        raw = text.encode("utf-8")
        if len(raw) > self.output_limit:
            raise EOSValidationError("Staged fixture output exceeds its limit", "denied")
        # This is a logical evidence name. Neither the source nor the workspace
        # is opened for writing, even when an ancestor is displaced.
        path = (self.plan.output_root.relative_to(self.plan.workspace) / "handover.md").as_posix()
        evidence = {"schema_version": 1, "artifact_id": "staged-fixture-handover",
                    "producer_id": envelope["performer_id"], "attempt_id": request["attempt_id"],
                    "path": path, "sha256": hashlib.sha256(raw).hexdigest(),
                    "input_refs": request["input_refs"], "verification": "candidate", "method": self.evidence_method}
        result = {"schema_version": 1, "attempt_id": request["attempt_id"],
                  "outcome": "completed", "evidence": [evidence]}
        return result, {"request_sha256": self.plan.request_sha256, "path": path, "text": text}
