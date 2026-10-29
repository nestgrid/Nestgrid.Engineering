"""Provider-neutral contract v1: validate at every external boundary."""
import re
from datetime import datetime
from .errors import EOSValidationError
from .json_records import object_fields, string, strings, digest

_FIELDS = {
 "authorityref": ({"kind", "path", "section", "sha256", "revision"}, set()),
 "envelope": ({"initiative_id", "work_id", "workflow_id", "owner_role", "performer_id", "authority_refs", "edge_id", "grant_id", "grant_sha256", "config_sha256", "required_capabilities"}, {"profile"}),
 "grant": ({"grant_id", "principal_binding_id", "edge_id", "read_roots", "write_roots", "protected_paths", "tools", "actions", "command_network", "deadline_seconds", "cancel_grace_seconds", "pre_dispatch_retry_limit", "authority_refs"}, set()),
 "approval": ({"decision_id", "principal_binding_id", "edge_id", "scope", "authority_refs", "question_sha256", "config_sha256", "option_id", "captured_at"}, set()),
 "request": ({"attempt_id", "objective", "adapter_id", "envelope", "grant", "input_refs", "output_schema_id"}, {"continuation"}),
 "result": ({"attempt_id", "outcome", "evidence"}, {"failure"}),
 "evidence": ({"artifact_id", "producer_id", "attempt_id", "path", "sha256", "input_refs", "verification", "method"}, set()),
}
_ENUMS = {"kind": {"product", "decision", "handover", "review", "workflow"},
          "outcome": {"completed", "denied", "failed", "cancelled", "unknown"},
          "verification": {"candidate", "passed", "failed", "unavailable"}}
_LISTS = {"read_roots", "write_roots", "protected_paths", "tools", "actions", "required_capabilities"}


def validate_record(name: str, value: dict) -> dict:
    name = name.lower().replace("_", "")
    if name not in _FIELDS:
        raise EOSValidationError("Unknown neutral record")
    required, optional = _FIELDS[name]
    object_fields(value, required | {"schema_version"}, optional, name)
    if type(value["schema_version"]) is not int or value["schema_version"] != 1:
        raise EOSValidationError("Unsupported neutral record version")
    for key, item in value.items():
        if key == "schema_version":
            continue
        if key in {"authority_refs", "input_refs"}:
            if not isinstance(item, list) or (key == "authority_refs" and not item):
                raise EOSValidationError(f"Invalid {key}")
            for ref in item:
                validate_record("AuthorityRef", ref)
        elif key == "evidence":
            if not isinstance(item, list):
                raise EOSValidationError("Evidence must be an array")
            for ref in item:
                validate_record("Evidence", ref)
        elif key in {"envelope", "grant"}:
            validate_record(key, item)
        elif key == "continuation":
            object_fields(item, {"adapter_id", "session_id"}, label="continuation")
            for field in item:
                string(item[field], field)
            if item["adapter_id"] != value["adapter_id"]:
                raise EOSValidationError("Cannot continue across adapters")
        elif key == "failure":
            object_fields(item, {"code", "message"}, label="failure")
            for field in item:
                string(item[field], field)
        elif key in _LISTS:
            strings(item, key)
        elif key in {"deadline_seconds", "cancel_grace_seconds", "pre_dispatch_retry_limit"}:
            if type(item) is not int or item < (0 if key == "pre_dispatch_retry_limit" else 1):
                raise EOSValidationError(f"Invalid {key}")
        else:
            string(item, key)
            if key.endswith("sha256") and not re.fullmatch(r"[a-f0-9]{64}", item):
                raise EOSValidationError(f"Invalid digest: {key}")
            if key in _ENUMS and item not in _ENUMS[key]:
                raise EOSValidationError(f"Unknown {key}")
            if key == "command_network" and item != "deny":
                raise EOSValidationError("Network permission exceeds boundary")
            if key == "captured_at":
                try:
                    parsed = datetime.fromisoformat(item)
                    if parsed.utcoffset() is None or parsed.utcoffset().total_seconds() != 0:
                        raise ValueError()
                except ValueError as exc:
                    raise EOSValidationError("Expected UTC decision timestamp") from exc
    if name == "grant" and not set(value["actions"]) <= {"inspect", "write-assigned-output", "run-local-check"}:
        raise EOSValidationError("Unknown grant action")
    if name == "request":
        envelope, grant = value["envelope"], value["grant"]
        if envelope["grant_sha256"] != digest(grant) or envelope["grant_id"] != grant["grant_id"] or envelope["edge_id"] != grant["edge_id"]:
            raise EOSValidationError("Request grant binding mismatch", "conflicting-authority")
    return value
