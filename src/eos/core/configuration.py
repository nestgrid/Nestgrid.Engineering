"""Typed effective configuration and non-escalating overrides."""
from .errors import EOSValidationError
from .json_records import object_fields, string, strings, digest

_OPTIONS = {"deadline_seconds", "cancel_grace_seconds", "pre_dispatch_retry_limit"}
_PERMISSION_KEYS = {"read_roots", "write_roots", "protected_paths", "tools", "actions", "command_network"}
_ACTIONS = {"inspect", "write-assigned-output", "run-local-check"}
_ROUTE_KEYS = {"next_role", "next_profile", "next_stage", "next_action", "approval_required", "blockers"}


def resolve_configuration(config: dict, initiative_id: str) -> dict:
    object_fields(config, {"schema_version", "initiative_id", "workflow_id", "mode", "bindings",
                           "authority_sources", "routing_source", "product"},
                  {"organisation", "initiative", "edges"}, "configuration")
    if type(config["schema_version"]) is not int or config["schema_version"] != 1:
        raise EOSValidationError("Unsupported configuration version")
    if config["initiative_id"] != initiative_id:
        raise EOSValidationError("Explicit initiative does not match configuration")
    for key in ("initiative_id", "workflow_id", "routing_source"):
        string(config[key], key)
    string(config["mode"], "mode")
    if config["mode"] not in {"repository", "fixture"}:
        raise EOSValidationError("Unknown configuration mode")
    bindings = config["bindings"]
    if not isinstance(bindings, dict) or not bindings:
        raise EOSValidationError("Explicit Role bindings are required")
    for role, binding in bindings.items():
        string(role, "Role")
        object_fields(binding, {"profile", "performer_id", "adapter_id"}, label="binding")
        for key, value in binding.items():
            string(value, key)
    sources = config["authority_sources"]
    if not isinstance(sources, list) or not sources:
        raise EOSValidationError("Authority sources are required")
    paths = []
    for source in sources:
        object_fields(source, {"path", "kind", "section"}, {"sha256"}, "source")
        for key, value in source.items():
            string(value, key)
        if source["kind"] not in {"product", "decision", "handover", "review", "workflow"}:
            raise EOSValidationError("Unknown authority kind")
        paths.append(source["path"])
    if len(paths) != len(set(paths)) or config["routing_source"] not in paths:
        raise EOSValidationError("Duplicate sources or missing routing source")
    options = {"deadline_seconds": 600, "cancel_grace_seconds": 5, "pre_dispatch_retry_limit": 0}
    permissions = None
    provenance = {f"options.{key}": "EOS default" for key in options}
    for name in ("organisation", "product", "initiative"):
        layer = config.get(name, {})
        object_fields(layer, set(), {"options", "permissions"}, name)
        proposed_options = layer.get("options", {})
        object_fields(proposed_options, set(), _OPTIONS, "options")
        for key, value in proposed_options.items():
            if type(value) is not int or value < (0 if key == "pre_dispatch_retry_limit" else 1):
                raise EOSValidationError(f"Invalid option: {key}")
            if value > options[key]:
                raise EOSValidationError(f"Override cannot increase execution limit: {key}")
            options[key] = value
            provenance[f"options.{key}"] = name
        if "permissions" not in layer:
            continue
        new = layer["permissions"]
        object_fields(new, _PERMISSION_KEYS, label="permissions")
        if new["command_network"] != "deny":
            raise EOSValidationError("Command network access cannot be enabled")
        for key in _PERMISSION_KEYS - {"command_network"}:
            strings(new[key], key)
        if not set(new["actions"]) <= _ACTIONS:
            raise EOSValidationError("Unknown action")
        if permissions is not None:
            for key in ("read_roots", "write_roots", "tools", "actions"):
                if not set(new[key]) <= set(permissions[key]):
                    raise EOSValidationError(f"Override widens permissions: {key}")
            if not set(new["protected_paths"]) >= set(permissions["protected_paths"]):
                raise EOSValidationError("Override removes protected paths")
        permissions = dict(new)
        provenance.update({f"permissions.{key}": name for key in new})
    if permissions is None:
        raise EOSValidationError("Explicit permissions are required")
    edges = config.get("edges", [])
    if not isinstance(edges, list):
        raise EOSValidationError("Workflow edges must be an array")
    edge_ids = set()
    for edge in edges:
        object_fields(edge, {"edge_id", "source_role", "target_role", "target_profile", "target_stage",
                             "required_approval_paths"}, {"assignment"}, "edge")
        for key in ("edge_id", "source_role", "target_role", "target_profile", "target_stage"):
            string(edge[key], key)
        strings(edge["required_approval_paths"], "required_approval_paths")
        if edge["edge_id"] in edge_ids or edge["target_role"] not in bindings or edge["source_role"] not in bindings:
            raise EOSValidationError("Duplicate edge or unbound target Role")
        if edge["target_profile"] != bindings[edge["target_role"]]["profile"]:
            raise EOSValidationError("Edge target Profile conflicts with Role binding")
        decision_paths = {s["path"] for s in sources if s["kind"] == "decision"}
        if not set(edge["required_approval_paths"]) <= decision_paths:
            raise EOSValidationError("Edge requires an unreferenced decision source")
        if "assignment" in edge:
            assignment = edge["assignment"]
            object_fields(assignment, {"objective", "output_schema_id", "read_roots", "write_roots",
                                       "tools", "actions"}, label="Role assignment")
            for key in ("objective", "output_schema_id"):
                string(assignment[key], key)
            for key in ("read_roots", "write_roots", "tools", "actions"):
                strings(assignment[key], key)
            if (not set(assignment["actions"]) <= _ACTIONS or not assignment["write_roots"] or
                    "write-assigned-output" not in assignment["actions"] or
                    ("run-local-check" in assignment["actions"]) != bool(assignment["tools"])):
                raise EOSValidationError("Role assignment requires explicit handover outputs and consistent tool rights")
        edge_ids.add(edge["edge_id"])
    effective = {"options": options, "permissions": permissions, "provenance": provenance}
    return {**config, "effective": effective, "config_sha256": digest(config)}


def resolve_route(metadata, config):
    route = metadata["handover_routing"]
    if set(route) - _ROUTE_KEYS or not {"next_role", "next_stage", "next_action", "approval_required"} <= route.keys():
        raise EOSValidationError("Unsupported or incomplete routing", "conflicting-authority")
    if any(not route[key].strip() for key in ("next_role", "next_stage", "next_action", "approval_required")):
        raise EOSValidationError("Required routing value is empty", "conflicting-authority")
    if route["next_role"] == "Project Sponsor":
        return {**route, "state": "awaiting-decision", "binding": None}
    binding = config["bindings"].get(route["next_role"])
    if not binding or route.get("next_profile", "") != binding["profile"]:
        raise EOSValidationError("Unbound or conflicting next performer", "conflicting-authority")
    return {**route, "state": "context-resolved", "binding": dict(binding)}
