"""Offline candidate policy for one staged, command-scoped Codex assignment."""

from copy import deepcopy
import os
from pathlib import Path
import stat

from eos.core.contracts import validate_record
from eos.core.errors import EOSValidationError
from eos.runtime.repository import overlaps_protected, relative_parts
from .codex_identity_configuration import identity_configuration


def _canonical_path(value):
    try:
        path = Path(value)
        if not path.is_absolute() or str(path) != str(value) or path.resolve() != path:
            raise ValueError
        return path
    except (TypeError, ValueError, OSError, RuntimeError):
        raise EOSValidationError("Worker configuration requires canonical absolute paths", "denied") from None


def worker_configuration(request, *, source, workspace, controller):
    """Translate explicit Role paths into a separate, preselected clean workspace.

    This produces non-secret configuration for the fixed argv builder. Actual
    input staging, identity, effective tool inventory and enforcement require
    their own evidence. The operator registry does not dispatch this policy.
    """
    validate_record("Request", request)
    grant = request["grant"]
    if (request["adapter_id"] != "codex" or "continuation" in request or
            set(grant["actions"]) != {"inspect", "write-assigned-output", "run-local-check"} or
            grant["tools"] != ["command"] or not grant["write_roots"]):
        raise EOSValidationError("Only a fresh, explicitly command-scoped Codex assignment is supported",
                                 "unsupported-capability")

    source, workspace, controller = map(_canonical_path, (source, workspace, controller))
    if (overlaps_protected(workspace, (source, controller)) or overlaps_protected(source, (controller,)) or
            not all(path.is_dir() for path in (source, workspace, controller))):
        raise EOSValidationError("Worker, source and controller directories must be separate", "denied")
    mode = workspace.stat()
    if mode.st_uid != os.getuid() or stat.S_IMODE(mode.st_mode) & 0o077:
        raise EOSValidationError("Worker workspace must be private to the local owner", "denied")

    protected = {_canonical_path(value) for value in grant["protected_paths"]}
    if controller not in protected or overlaps_protected(workspace, protected):
        raise EOSValidationError("Controller and protected resources must remain outside the worker workspace",
                                 "denied")
    mapped_protected = {workspace / path.relative_to(source) for path in protected
                        if path.is_relative_to(source)}
    config = deepcopy(identity_configuration(controller))
    profile = config["permissions"]["eos-worker"]
    filesystem = profile["filesystem"]
    filesystem.update({str(path): "deny" for path in sorted({source} | protected | mapped_protected)})

    reads = []
    for field, permission in (("read_roots", "read"), ("write_roots", "write")):
        for raw in grant[field]:
            path = _canonical_path(raw)
            if path == source or not path.is_relative_to(source):
                raise EOSValidationError("Worker grant must name explicit EOS-relative resources", "denied")
            relative = path.relative_to(source)
            relative_parts(relative.as_posix())
            mapped = _canonical_path(workspace / relative)
            if overlaps_protected(path, protected) or (
                    permission == "write" and overlaps_protected(mapped, reads)):
                raise EOSValidationError("Worker grant overlaps read/write or protected resources", "denied")
            if permission == "read":
                reads.append(mapped)
            filesystem[str(mapped)] = permission
    config["features"].update(shell_tool=True, unified_exec=True)
    return config
