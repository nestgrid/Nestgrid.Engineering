"""Resolve inspectable context without authenticating approval or dispatching work."""
from pathlib import Path
from eos.core.configuration import resolve_configuration, resolve_route
from eos.core.errors import EOSValidationError
from eos.core.json_records import loads, digest
from eos.core.metadata import current_metadata
from .repository import read_bytes, read_source, relative_parts


def resolve_context(root: Path, config_path: str, initiative: str):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise EOSValidationError("Explicit EOS root must be a directory")
    config = resolve_configuration(loads(read_bytes(root, config_path).decode("utf-8")), initiative)
    refs, contents = [], {}
    for source in config["authority_sources"]:
        ref, text = read_source(root, source)
        refs.append(ref)
        contents[source["path"]] = text
    for key in ("read_roots", "write_roots", "protected_paths"):
        for name in config["effective"]["permissions"][key]:
            if key == "protected_paths":
                from pathlib import PurePosixPath
                if PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts or "\\" in name:
                    raise EOSValidationError("Protected path escapes EOS root", "denied")
            else:
                relative_parts(name)
            target = (root / name).resolve()
            if not target.is_relative_to(root):
                raise EOSValidationError("Permission path escapes EOS root", "denied")
    route = resolve_route(current_metadata(contents[config["routing_source"]]), config)
    return {"schema_version": 1, "initiative_id": initiative, "root": str(root),
            "config_path": config_path, "config_sha256": config["config_sha256"],
            "configuration": config, "authority_refs": refs, "source_content": contents,
            "route": route, "mode": config["mode"],
            "authority_authenticated": False, "genuine_dispatch_enabled": False}


def revalidate_snapshot(snapshot):
    value = snapshot["payload"]
    actual = resolve_context(Path(snapshot["root"]), snapshot["config_path"], value["initiative_id"])
    if digest(actual) != digest(value):
        raise EOSValidationError("Context changed; trusted reconciliation required", "conflicting-authority")
    return actual
