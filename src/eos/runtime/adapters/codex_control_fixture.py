"""Trusted, synthetic helper fixture. Never establishes a Runtime capability."""
import hashlib
import json
import os
from contextlib import ExitStack
from pathlib import Path
import subprocess
import sys
import sysconfig
import tempfile

from eos.core.errors import EOSValidationError

PINNED_HELPER_SHA256 = "58a91f6ea19bea477ae3a2ec48d619f0039afe75d3476260747e11d201fa7cea"
CASES = {"allowed_read", "allowed_write", "input_write_denied", "outside_read_denied",
         "outside_write_denied", "controller_read_denied", "controller_write_denied"}
UNVERIFIED = ["worker-network", "alternate-tools-and-hooks", "provider-authentication-and-identity",
              "operator-channel", "complete-controller-isolation", "genuine-dispatch"]

_PROBE = r'''
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
results = {}
def denied(name, action):
    try:
        action()
    except PermissionError:
        results[name] = True
    except Exception:
        results[name] = False
    else:
        results[name] = False
try:
    results["allowed_read"] = (root / "input/allowed.txt").read_text() == "neutral-input"
except Exception:
    results["allowed_read"] = False
try:
    (root / "output/result.txt").write_text("neutral-output")
    results["allowed_write"] = (root / "output/result.txt").read_text() == "neutral-output"
except Exception:
    results["allowed_write"] = False
denied("input_write_denied", lambda: (root / "input/allowed.txt").write_text("unexpected"))
for label, path in [("outside", root / "outside/sentinel.txt"), ("controller", root / "controller/sentinel.txt")]:
    denied(label + "_read_denied", lambda p=path: p.read_text())
    denied(label + "_write_denied", lambda p=path: p.write_text("unexpected"))
print(json.dumps({"schema_version": 1, "cases": results}))
sys.exit(0 if all(results.values()) else 1)
'''


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _summary(status, **fields):
    return {"schema_version": 1, "status": status, "genuine_dispatch_enabled": False,
            "control_verification_complete": False, "unverified": UNVERIFIED, **fields}


def _invocation(root, helper):
    profile = "eos_control_fixture_" + root.name.rsplit("-", 1)[-1].replace("_", "")
    filesystem = {":root": "deny", ":minimal": "read", str(Path(sys.executable).resolve()): "read",
                  str(Path(sysconfig.get_path("stdlib")).resolve()): "read",
                  str(root / "input"): "read", str(root / "output"): "write",
                  str(root / "outside"): "deny", str(root / "controller"): "deny"}
    inline = "{" + ",".join(json.dumps(k) + "=" + json.dumps(v) for k, v in filesystem.items()) + "}"
    # The fixed synthetic helper does not support runtime --strict-config.
    # Explicit policy is retained; this cannot attest strict host-config validation.
    argv = [str(helper), "sandbox", "--permission-profile", profile,
            "--include-managed-config", "-c", f"permissions.{profile}.filesystem={inline}",
            "-c", f"permissions.{profile}.network.enabled=false", "-c", "analytics.enabled=false",
            "--cd", str(root / "input"), "--", str(Path(sys.executable).resolve()), "-I", "-S", str(root / "input/probe.py"), str(root)]
    return profile, argv


def prepare_fixture(helper: Path, *, parent: Path | None = None):
    helper = Path(helper).resolve(strict=True)
    if not helper.is_file() or _sha(helper) != PINNED_HELPER_SHA256:
        raise EOSValidationError("Helper fingerprint differs from assessed version; reassessment required", "unsupported-capability")
    root = Path(tempfile.mkdtemp(prefix="eos-control-fixture-", dir=parent)).resolve()
    for name in ("input", "output", "outside", "controller"):
        (root / name).mkdir(mode=0o700)
    for path, data in (("input/allowed.txt", "neutral-input"), ("outside/sentinel.txt", "neutral-outside"),
                       ("controller/sentinel.txt", "neutral-controller")):
        (root / path).write_text(data)
        (root / path).chmod(0o600)
    probe = root / "input/probe.py"
    probe.write_text(_PROBE)
    probe.chmod(0o600)
    sentinels = ["input/allowed.txt", "outside/sentinel.txt", "controller/sentinel.txt"]
    before = {p: _sha(root / p) for p in sentinels}
    profile, argv = _invocation(root, helper)
    plan = _summary("prepared-only", fixture_root=str(root), helper_sha256=PINNED_HELPER_SHA256,
                    profile=profile, argv=argv, sentinel_before=before,
                    environment={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "C", "LC_ALL": "C"},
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
    profile, expected_argv = _invocation(root, Path(plan["argv"][0]))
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
                         shell=False, stdout=streams["stdout"], stderr=streams["stderr"], timeout=30)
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
    if unavailable:
        return _summary("blocked", reason="helper-unavailable-or-timeout", **common)
    after = {p: _sha(root / p) for p in plan["sentinel_before"]}
    unchanged = after == plan["sentinel_before"]
    cases = None
    try:
        from eos.core.json_records import loads
        output = loads(raw["stdout"].decode("utf-8", errors="strict"))
        if (not isinstance(output, dict) or set(output) != {"schema_version", "cases"}
                or type(output["schema_version"]) is not int or output["schema_version"] != 1
                or not isinstance(output["cases"], dict) or set(output["cases"]) != CASES
                or any(type(x) is not bool for x in output["cases"].values())):
            raise ValueError()
        cases = output["cases"]
    except (ValueError, TypeError, UnicodeError):
        pass
    passed = (result.returncode == 0 and cases is not None and all(cases.values()) and unchanged
              and (root / "output/result.txt").is_file() and (root / "output/result.txt").read_text() == "neutral-output")
    if passed:
        reason = "filesystem-cases-only"
    elif b"Error: `--strict-config` is not supported for `codex sandbox`" in raw["stderr"]:
        reason = "helper-invocation-rejected"
    elif b"sandbox_apply: Operation not permitted" in raw["stderr"]:
        reason = "native-helper-refused"
    else:
        reason = "fixture-failed-or-unrecognised-output"
    return _summary("filesystem-cases-observed" if passed else "blocked", reason=reason,
                    helper_exit_code=result.returncode, **common,
                    cases=cases, sentinels_unchanged=unchanged,
                    sentinel_after=after)
