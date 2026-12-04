"""EOS-owned synthetic repositories. None is genuine delivery evidence."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

HANDOVER = '''# Test EOS Handover

```yaml
title: Test EOS Handover
status: Fixture only
handover_routing:
  next_stage: Engineering
  next_role: Software Engineer
  next_profile: ExampleEngineer
  next_action: Inspect test inputs.
  approval_required: Fixture only, no real authority.
  blockers: None in synthetic test.
```

## Current

Synthetic input, never a real handover.
'''


class Fixture:
    def __init__(self):
        self.temp = TemporaryDirectory(prefix="eos-test-")
        self.base = Path(self.temp.name)
        self.root = self.base / "repo"
        self.state = self.base / "controller"
        (self.root / "docs").mkdir(parents=True)
        (self.root / "output").mkdir()
        (self.root / "docs/handover.md").write_text(HANDOVER)
        (self.root / "docs/approval.md").write_text("# Test Approval\n\n## Decision\n\nSynthetic fixture only.\n")
        self.config = {
            "schema_version": 1, "initiative_id": "test", "workflow_id": "engineering", "mode": "repository",
            "bindings": {"Software Engineer": {"profile": "ExampleEngineer", "performer_id": "test-performer", "adapter_id": "codex"},
                         "Independent Reviewer": {"profile": "ExampleReviewer", "performer_id": "different-performer", "adapter_id": "codex"}},
            "authority_sources": [{"path": "docs/handover.md", "kind": "handover", "section": "Test EOS Handover"},
                                  {"path": "docs/approval.md", "kind": "decision", "section": "Decision"}],
            "routing_source": "docs/handover.md",
            "product": {"permissions": {"read_roots": ["docs"], "write_roots": ["output"], "protected_paths": ["docs"],
                                         "tools": [], "actions": ["inspect"], "command_network": "deny"}},
            "edges": [{"edge_id": "engineering-review", "source_role": "Software Engineer", "target_role": "Independent Reviewer",
                       "target_profile": "ExampleReviewer", "target_stage": "Engineering Review", "required_approval_paths": []}]}
        self.write_config()

    def write_config(self):
        (self.root / "eos.json").write_text(json.dumps(self.config))

    def close(self):
        self.temp.cleanup()

    def request(self, service, attempt="attempt-1"):
        from eos.core.json_records import loads, digest
        work = service.ledger.work("test")
        context = service._snapshot(work["snapshot_id"])
        binding = loads(work["binding"])
        permissions = context["configuration"]["effective"]["permissions"]
        grant = {"schema_version": 1, "grant_id": "grant-1", "principal_binding_id": binding["principal_binding_id"],
                 "edge_id": "engineering-review", **copy.deepcopy(permissions), "deadline_seconds": 600,
                 "cancel_grace_seconds": 5, "pre_dispatch_retry_limit": 0, "authority_refs": context["authority_refs"]}
        for key in ("read_roots", "write_roots", "protected_paths"):
            grant[key] = [str((self.root / p).resolve()) for p in permissions[key]]
        grant["protected_paths"].append(str(service.ledger.directory))
        envelope = {"schema_version": 1, "initiative_id": "test", "work_id": "work-1", "workflow_id": "engineering",
                    "owner_role": "Software Engineer", "profile": "ExampleEngineer", "performer_id": "test-performer",
                    "authority_refs": context["authority_refs"], "edge_id": "engineering-review", "grant_id": "grant-1",
                    "grant_sha256": digest(grant), "config_sha256": context["config_sha256"],
                    "required_capabilities": ["resource-isolation", "tool-isolation", "controller-protection", "operator-channel", "network-denial", "identity"]}
        return {"schema_version": 1, "attempt_id": attempt, "objective": "Synthetic fixture", "adapter_id": "codex",
                "envelope": envelope, "grant": grant, "input_refs": context["authority_refs"], "output_schema_id": "eos-result-v1"}
