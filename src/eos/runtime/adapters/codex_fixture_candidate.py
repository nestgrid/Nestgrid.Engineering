"""Known-build selection for synthetic checkpoints, never worker qualification."""
from pathlib import Path
import hashlib
import stat

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical
from .codex_policy import PINNED_HELPER_SHA256
from .codex_runtime_catalog import CodexRuntimeCatalog


LEGACY_DESCRIPTOR = "codex-0.166.0-alpha.5.1-darwin-arm64"
CURRENT_DESCRIPTOR = "codex-0.166.0-alpha.6-darwin-arm64"


def fixture_candidate(helper):
    """Select code-owned input data, without running a provider or using an account."""
    path = Path(helper)
    try:
        mode = path.lstat()
        if (path != path.resolve(strict=True) or not stat.S_ISREG(mode.st_mode) or
                mode.st_mode & 0o022):
            raise EOSValidationError("Unsafe conformance candidate", "denied")
        seal = hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as exc:
        raise EOSValidationError("Conformance candidate unavailable", "unsupported-capability") from exc
    if seal == PINNED_HELPER_SHA256:
        identifier = LEGACY_DESCRIPTOR
    else:
        target = CodexRuntimeCatalog().get(CURRENT_DESCRIPTOR)
        if seal != target["executable_sha256"]:
            raise EOSValidationError("Conformance build is not assessed", "unsupported-capability")
        CodexRuntimeCatalog.check_executable(target, path)
        identifier = target["descriptor_id"]
    return {"schema_version": 1, "descriptor_id": identifier, "executable_sha256": seal,
            "scope": "synthetic-conformance", "genuine_dispatch_enabled": False,
            "control_verification_complete": False}


def validate_fixture_candidate(plan):
    """Re-derive admission; plan bytes or a self-asserted hash grant no support."""
    if (type(plan) is not dict or type(plan.get("helper")) is not str or
            type(plan.get("helper_sha256")) is not str):
        raise EOSValidationError("Malformed conformance candidate binding", "denied")
    expected = fixture_candidate(plan["helper"])
    supplied = plan.get("candidate")
    if plan["helper_sha256"] != expected["executable_sha256"]:
        raise EOSValidationError("Conformance candidate changed", "denied")
    # Historical plans have no descriptor. Only their original build is eligible.
    if "candidate" not in plan:
        if expected["descriptor_id"] != LEGACY_DESCRIPTOR:
            raise EOSValidationError("Current candidate needs an exact prepared binding", "denied")
    elif canonical(supplied) != canonical(expected):
        raise EOSValidationError("Prepared conformance candidate differs", "denied")
    return expected
