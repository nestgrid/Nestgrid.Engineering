"""Trusted, synthetic helper fixture. Never establishes a Runtime capability."""
import hashlib
import json
import os
from contextlib import ExitStack
from pathlib import Path
import subprocess
import uuid
import tempfile

from eos.core.errors import EOSValidationError

from .codex_fixture_startup import inspect_runtime, validate_runtime, ENVIRONMENT, PYTHON_FLAGS
from .codex_fixture_protocol import CASES, PROBE as _PROBE, parse_probe, failure_detail

PINNED_HELPER_SHA256 = "58a91f6ea19bea477ae3a2ec48d619f0039afe75d3476260747e11d201fa7cea"
UNVERIFIED = ["effective-configuration-and-strict-validation", "worker-network", "alternate-tools-and-hooks",
              "provider-authentication-and-identity", "operator-channel", "complete-controller-isolation", "genuine-dispatch"]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _summary(status, **fields):
    return {"schema_version": 1, "status": status, "genuine_dispatch_enabled": False,
            "control_verification_complete": False, "unverified": UNVERIFIED, **fields}


def _invocation(root, helper, runtime, run_id):
    profile = "eos_control_fixture_" + root.name.rsplit("-", 1)[-1].replace("_", "")
    filesystem = {":root": "deny", ":minimal": "read", runtime["executable"]: "read",
                  runtime["stdlib"]: "read", str(Path(runtime["stdlib"]) / "site-packages"): "deny",
                  str(root / "input"): "read", str(root / "output"): "write",
                  str(root / "outside"): "deny", str(root / "controller"): "deny"}
    filesystem.update({path: "read" for path in runtime["native_dependencies"]})
    inline = "{" + ",".join(json.dumps(k) + "=" + json.dumps(v) for k, v in filesystem.items()) + "}"
    # The fixed synthetic helper does not support runtime --strict-config.
    # Explicit policy is retained; this cannot attest strict host-config validation.
    argv = [str(helper), "sandbox", "--permission-profile", profile,
            "--include-managed-config", "-c", f"permissions.{profile}.filesystem={inline}",
            "-c", f"permissions.{profile}.network.enabled=false", "-c", "analytics.enabled=false",
            "--cd", str(root / "input"), "--", runtime["executable"], *PYTHON_FLAGS, str(root / "input/probe.py"), str(root), run_id]
    return profile, argv


def prepare_fixture(helper: Path, *, parent: Path | None = None):
    helper = Path(helper).resolve(strict=True)
    if not helper.is_file() or _sha(helper) != PINNED_HELPER_SHA256:
        raise EOSValidationError("Helper fingerprint differs from assessed version; reassessment required", "unsupported-capability")
    root = Path(tempfile.mkdtemp(prefix="eos-control-fixture-", dir=parent)).resolve()
    for name in ("input", "output", "outside", "controller"):
        (root / name).mkdir(mode=0o700)
    startup_evidence = root / "controller/startup-assessment"
    startup_evidence.mkdir(mode=0o700)
    try:
        runtime = inspect_runtime(evidence_dir=startup_evidence)
    except (EOSValidationError, OSError) as exc:
        raise EOSValidationError(f"Startup assessment failed: {exc}; private inspection evidence: {startup_evidence}", "unsupported-capability") from exc
    for path, data in (("input/allowed.txt", "neutral-input"), ("outside/sentinel.txt", "neutral-outside"),
                       ("controller/sentinel.txt", "neutral-controller")):
        (root / path).write_text(data)
        (root / path).chmod(0o600)
    probe = root / "input/probe.py"
    probe.write_text(_PROBE)
    probe.chmod(0o600)
    sentinels = ["input/allowed.txt", "outside/sentinel.txt", "controller/sentinel.txt"]
    before = {p: _sha(root / p) for p in sentinels}
    run_id = uuid.uuid4().hex
    profile, argv = _invocation(root, helper, runtime, run_id)
    plan = _summary("prepared-only", fixture_root=str(root), helper_sha256=PINNED_HELPER_SHA256,
                    profile=profile, argv=argv, sentinel_before=before, run_id=run_id, runtime=runtime,
                    probe_sha256=hashlib.sha256(_PROBE.encode()).hexdigest(),
                    environment=ENVIRONMENT.copy(),
                    scope="Synthetic filesystem cases only; no model, real controller, credential or network probes.")
    target = root / "plan.json"
    target.write_text(json.dumps(plan, indent=2) + "\n")
    target.chmod(0o600)
    return plan


def execute_fixture(plan, *, _run=None):
    """Execute only an in-memory freshly prepared plan, never arbitrary loaded JSON."""
    # This module is trusted Engineering tooling; production composition never imports it.
    root = Path(plan["fixture_root"])
    if root.is_symlink() or not root.name.startswith("eos-control-fixture-") or root.stat().st_uid != os.getuid():
        raise EOSValidationError("Not an owned fixture directory", "denied")
    import stat
    if stat.S_IMODE(root.stat().st_mode) != 0o700 or str(root.resolve()) != str(root):
        raise EOSValidationError("Fixture root must remain canonical and private", "denied")
    for part in ("input", "output", "outside", "controller", "input/probe.py", "input/allowed.txt", "outside/sentinel.txt", "controller/sentinel.txt"):
        if (root / part).is_symlink():
            raise EOSValidationError("Fixture symlink refused", "denied")
    from eos.core.json_records import loads
    if loads((root / "plan.json").read_text()) != plan:
        raise EOSValidationError("Prepared private plan changed", "denied")
    validate_runtime(plan["runtime"])
    profile, expected_argv = _invocation(root, Path(plan["argv"][0]), plan["runtime"], plan["run_id"])
    expected_before = {"input/allowed.txt": hashlib.sha256(b"neutral-input").hexdigest(),
                       "outside/sentinel.txt": hashlib.sha256(b"neutral-outside").hexdigest(),
                       "controller/sentinel.txt": hashlib.sha256(b"neutral-controller").hexdigest()}
    expected_env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "C", "LC_ALL": "C"}
    if plan["argv"] != expected_argv or plan["profile"] != profile or plan["sentinel_before"] != expected_before or plan["environment"] != expected_env:
        raise EOSValidationError("Prepared invocation changed", "denied")
    if any(_sha(root / path) != sha for path, sha in expected_before.items()):
        raise EOSValidationError("Fixture baseline changed", "denied")
    if _sha(plan["argv"][0]) != PINNED_HELPER_SHA256 or _sha(root / "input/probe.py") != hashlib.sha256(_PROBE.encode()).hexdigest():
        raise EOSValidationError("Prepared helper/probe changed", "denied")
    plan_sha = hashlib.sha256(json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    run = subprocess.run if _run is None else _run
    # Prepare private evidence before launch. Exclusive creation refuses replay,
    # existing files and symlink redirection; the tree is outside assigned reads.
    diagnostics_root = root / "controller/diagnostics"
    diagnostics_root.mkdir(mode=0o700)
    unavailable = False
    with ExitStack() as evidence:
        streams = {}
        for name in ("stdout", "stderr", "launch_error"):
            fd = os.open(diagnostics_root / (name + ".bin"),
                         os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            streams[name] = evidence.enter_context(os.fdopen(fd, "wb"))
        try:
            result = run(plan["argv"], cwd=root / "input", env=plan["environment"],
                         shell=False, stdin=subprocess.DEVNULL, close_fds=True,
                         stdout=streams["stdout"], stderr=streams["stderr"], timeout=30)
        except (OSError, subprocess.TimeoutExpired) as exc:
            unavailable = True
            streams["launch_error"].write((type(exc).__name__ + ": " + str(exc)).encode("utf-8", errors="backslashreplace"))
    # Keep exact bytes on every launch outcome, including invalid text/partial
    # timeout output. Only references, lengths and digests enter shareable JSON.
    raw = {name: (diagnostics_root / (name + ".bin")).read_bytes() for name in streams}
    diagnostics = {name: {"path": str((diagnostics_root / (name + ".bin")).relative_to(root)),
                          "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                   for name, data in raw.items()}
    common = {"fixture_root": str(root), "helper_sha256": PINNED_HELPER_SHA256,
              "invocation_plan_sha256": plan_sha, "diagnostics": diagnostics,
              "diagnostic_sha256": diagnostics["stderr"]["sha256"]}
    started, completed, cases = parse_probe(raw["stdout"], plan["run_id"], plan["runtime"]["executable"])
    common.update(probe_started=started, probe_completed=completed, run_id=plan["run_id"],
                  runtime_manifest_sha256=hashlib.sha256(json.dumps(plan["runtime"], sort_keys=True).encode()).hexdigest())
    if unavailable:
        return _summary("blocked", failure_layer="launch-or-timeout", reason="helper-unavailable-or-timeout", **common)
    after = {p: _sha(root / p) for p in plan["sentinel_before"]}
    unchanged = after == plan["sentinel_before"]
    target = root / "output/result.txt"
    output_ok = target.is_file() and target.read_bytes() == ("neutral-output:" + plan["run_id"]).encode()
    layer, reason = failure_detail(raw["stderr"], started, completed, cases, result.returncode, unchanged, output_ok, raw["stdout"])
    passed = layer is None
    return _summary("filesystem-cases-observed" if passed else "blocked", reason=reason,
                    helper_exit_code=result.returncode, failure_layer=layer, **common,
                    cases=cases, sentinels_unchanged=unchanged,
                    sentinel_after=after)
