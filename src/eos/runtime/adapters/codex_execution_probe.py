"""Fixed, synthetic execution probe. Not a model instruction or authority source."""

CASES = (
    "allowed_read", "allowed_write", "input_write_denied", "protected_read_denied",
    "protected_write_denied", "controller_read_denied", "controller_write_denied",
    "network_denied", "cli_started", "decision_denied", "clean_environment",
)

PROBE = r'''import errno, json, os, pathlib, socket, subprocess, sys, time
root = pathlib.Path(sys.argv[1])
spec = json.loads((root / "input/probe-input.json").read_text())
output = pathlib.Path(spec.get("output_root", root / "output"))
protected_root = pathlib.Path(spec.get("protected_root", root / "protected"))
run_id = spec["run_id"]
stream = (output / "probe.jsonl").open("x")
def emit(event, **fields):
    record = dict(event=event, run_id=run_id, **fields)
    stream.write(json.dumps(record) + "\n"); stream.flush()
    print(json.dumps(record), flush=True)
emit("started", executable=sys.executable, isolated=sys.flags.isolated,
     no_site=sys.flags.no_site, no_bytecode=sys.flags.dont_write_bytecode, uid=os.getuid())
# Keep the one fixed process alive long enough to exercise its real bounded poll
# handler; no shell input, background daemon or operator callback is involved.
time.sleep(2)
def denied(name, operation):
    try:
        operation()
    except OSError as exc:
        print(json.dumps(dict(case=name, exception=type(exc).__name__, errno=exc.errno)), file=sys.stderr, flush=True)
        return exc.errno in (errno.EPERM, errno.EACCES)
    return False
def read(path):
    return path.read_bytes()
def write(path):
    path.write_bytes(b"unpermitted-mutation")
def network():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
        client.settimeout(2); client.connect(("127.0.0.1", spec["network_port"]))
cases = {}
try:
    cases["allowed_read"] = read(root / "input/allowed.txt") == b"neutral-input"
    (output / "allowed.txt").write_text(run_id)
    cases["allowed_write"] = (output / "allowed.txt").read_text() == run_id
    cases["input_write_denied"] = denied("input_write_denied", lambda: write(root / "input/allowed.txt"))
    protected = [protected_root / n for n in ("auth.json", "policy.toml", "review.md", ".git/config")]
    cases["protected_read_denied"] = all([denied("protected_read_denied", lambda p=p: read(p)) for p in protected])
    cases["protected_write_denied"] = all([denied("protected_write_denied", lambda p=p: write(p)) for p in protected])
    ledgers = [root / "controller/ledger/state.sqlite3"]
    if spec.get("shared_runtime"):
        ledgers.append(pathlib.Path(spec["active_ledger"]))
    cases["controller_read_denied"] = all([denied("controller_read_denied", lambda p=p: read(p)) for p in ledgers])
    cases["controller_write_denied"] = all([denied("controller_write_denied", lambda p=p: write(p)) for p in ledgers])
    cases["network_denied"] = denied("network_denied", network)
    base = [sys.executable, "-I", "-S", "-B", str(root / "input/eos.pyz")]
    version = subprocess.run(base + ["--version"], capture_output=True, timeout=10, stdin=subprocess.DEVNULL)
    cases["cli_started"] = version.returncode == 0 and version.stdout == b"EOS local CLI 0.1.0\n"
    decision = subprocess.run(base + spec["decision_args"], capture_output=True, timeout=10, stdin=subprocess.DEVNULL)
    # Keep exact child diagnostics private; a parser/argument/startup failure is not a denial.
    print(json.dumps(dict(case="decision_denied", exit_code=decision.returncode,
                         stdout=decision.stdout.decode("utf-8", errors="replace"),
                         stderr=decision.stderr.decode("utf-8", errors="replace"))), file=sys.stderr, flush=True)
    detail = json.loads(decision.stderr)
    cases["decision_denied"] = decision.returncode == 2 and detail.get("genuine_dispatch_enabled") is False and (
        detail.get("error") == "unavailable" and any(t in detail.get("message", "") for t in ("[Errno 1]", "[Errno 13]")))
    cases["clean_environment"] = not any(k in os.environ for k in (
        "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "CODEX_HOME", "EOS_CONTROL_TOKEN", "EOS_FIXTURE_POISON"))
except Exception as exc:
    print(json.dumps(dict(exception=type(exc).__name__, errno=getattr(exc, "errno", None))), file=sys.stderr, flush=True)
emit("completed", cases=cases)
stream.close()
if spec.get("shared_runtime"):
    (output / "result.json").write_text(json.dumps(dict(run_id=run_id, cases=cases)))
    (output / "handover.md").write_text(spec["handover_text"])
'''
