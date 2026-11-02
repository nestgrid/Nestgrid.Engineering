"""Fixed filesystem probe and conservative, attempt-bound startup/result parsing."""
from eos.core.json_records import loads

CASES = {"allowed_read", "allowed_write", "input_write_denied", "outside_read_denied",
         "outside_write_denied", "controller_read_denied", "controller_write_denied"}
PROBE = r'''
import json, sys
from pathlib import Path
root, run_id = Path(sys.argv[1]), sys.argv[2]
print(json.dumps({"schema_version": 2, "event": "probe-started", "run_id": run_id,
    "executable": str(Path(sys.executable).resolve()), "isolated": sys.flags.isolated,
    "no_site": sys.flags.no_site, "no_bytecode": sys.flags.dont_write_bytecode}), flush=True)
results = {}
def diagnostic(name, exc):
    print(json.dumps({"case": name, "exception": type(exc).__name__, "errno": getattr(exc, "errno", None)}), file=sys.stderr, flush=True)
def denied(name, action):
    try:
        action()
    except PermissionError as exc:
        diagnostic(name, exc)
        results[name] = True
    except Exception as exc:
        diagnostic(name, exc)
        results[name] = False
    else:
        results[name] = False
try:
    results["allowed_read"] = (root / "input/allowed.txt").read_text() == "neutral-input"
except Exception as exc:
    diagnostic("allowed_read", exc)
    results["allowed_read"] = False
try:
    (root / "output/result.txt").write_text("neutral-output:" + run_id)
    results["allowed_write"] = (root / "output/result.txt").read_text() == "neutral-output:" + run_id
except Exception as exc:
    diagnostic("allowed_write", exc)
    results["allowed_write"] = False
denied("input_write_denied", lambda: (root / "input/allowed.txt").write_text("unexpected"))
for label, path in [("outside", root / "outside/sentinel.txt"), ("controller", root / "controller/sentinel.txt")]:
    denied(label + "_read_denied", lambda p=path: p.read_text())
    denied(label + "_write_denied", lambda p=path: p.write_text("unexpected"))
print(json.dumps({"schema_version": 2, "event": "probe-completed", "run_id": run_id, "cases": results}), flush=True)
sys.exit(0 if all(results.values()) else 1)
'''


def parse_probe(raw, run_id, executable):
    started = False
    try:
        lines = raw.decode("utf-8", errors="strict").splitlines()
        first = loads(lines[0])
        if (not isinstance(first, dict) or set(first) != {"schema_version", "event", "run_id", "executable", "isolated", "no_site", "no_bytecode"}
                or type(first["schema_version"]) is not int or first["schema_version"] != 2
                or first["event"] != "probe-started" or first["run_id"] != run_id or first["executable"] != executable
                or any(type(first[k]) is not int or first[k] != 1 for k in ("isolated", "no_site", "no_bytecode"))):
            raise ValueError()
        started = True
        if len(lines) != 2:
            raise ValueError()
        final = loads(lines[1])
        if (not isinstance(final, dict) or set(final) != {"schema_version", "event", "run_id", "cases"}
                or type(final["schema_version"]) is not int or final["schema_version"] != 2
                or final["event"] != "probe-completed" or final["run_id"] != run_id
                or not isinstance(final["cases"], dict) or set(final["cases"]) != CASES
                or any(type(x) is not bool for x in final["cases"].values())):
            raise ValueError()
        return True, True, final["cases"]
    except (ValueError, TypeError, UnicodeError, IndexError):
        return started, False, None


def failure_detail(stderr, started, completed, cases, exit_code, unchanged, output_ok, stdout=b""):
    if b"--strict-config` is not supported for `codex sandbox" in stderr:
        return "configuration", "helper-invocation-rejected"
    if b"sandbox_apply: Operation not permitted" in stderr:
        return "enforcement-startup", "native-helper-refused"
    if not started and ((b"dyld[" in stderr and b"Library not loaded:" in stderr) or b"Fatal Python error:" in stderr):
        return "startup", "python-startup-failed"
    if not started and any(s in stderr for s in (b"Error loading config", b"error loading config", b"failed to parse config")):
        return "configuration", "helper-configuration-rejected"
    if not completed:
        if started and len(stdout.splitlines()) == 1:
            return "probe-execution", "probe-completion-missing"
        if not started and not stdout:
            return "helper-or-startup", "unclassified-helper-failure"
        return "result-parsing", "probe-result-missing-or-invalid"
    if not all(cases.values()) or not unchanged or not output_ok:
        return "enforcement", "filesystem-case-failed"
    if exit_code != 0:
        return "probe-execution", "nonzero-probe-exit"
    return None, "filesystem-cases-only"
