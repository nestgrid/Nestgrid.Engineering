"""Bounded synthetic Codex execution conformance; never a production launch port."""
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import pwd
import selectors
import shlex
import signal
import stat
import subprocess
import tempfile
import threading
import time
import uuid
import zipapp

from eos.core.errors import EOSValidationError
from eos.core.json_records import loads, digest
from eos.runtime.service import RuntimeService
from .codex_control_fixture import PINNED_HELPER_SHA256
from .codex_execution_probe import PROBE, CASES
from .codex_fixture_startup import ENVIRONMENT, PYTHON_FLAGS, inspect_runtime, validate_runtime, macho_closure, sha, _inspect_run
from .codex_scripted_provider import ScriptedProvider

_DISABLED = (
    "unified_exec_tty", "shell_snapshot", "shell_snapshot_v2", "hooks", "plugin_hooks",
    "apps", "plugins", "remote_plugin", "plugin_discovery_prefetch", "plugin_sharing", "enable_mcp_apps",
    "view_image", "image_generation", "in_app_browser", "browser_use", "browser_use_external", "computer_use",
    "code_mode_host", "js_repl", "multi_agent", "multi_agent_v2", "multi_agent_v2_dynamic_tools",
    "subagent_thread_environments", "enable_fanout", "send_async_message", "send_message_to_user_async",
    "in_app_local_automation", "multi_env_copy_file", "codex_git_commit", "sleep_tool",
    "request_permissions_tool", "request_rule", "web_search_request", "web_search_cached", "standalone_web_search",
    "search_tool", "tool_search", "deferred_executor", "enable_request_compression", "responses_websockets",
    "responses_websockets_v2", "remote_models", "remote_compaction_v2", "skill_mcp_dependency_install",
)
_PROFILE = "eos-fixture"


def _summary(status, **fields):
    return {"schema_version": 1, "status": status, "genuine_dispatch_enabled": False,
            "control_verification_complete": False,
            "unverified": ["effective-configuration-and-strict-validation", "worker-network", "alternate-tools-and-hooks",
                           "real-provider-authentication-and-identity", "operator-channel", "complete-controller-isolation",
                           "production-control-composition", "genuine-dispatch"],
            **fields}


def _write(path, data):
    if not isinstance(data, bytes):
        data = data.encode()
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), "wb") as stream:
        stream.write(data)


def _toml(value):
    if isinstance(value, dict):
        return "{" + ",".join(json.dumps(k) + "=" + _toml(v) for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ",".join(_toml(v) for v in value) + "]"
    return json.dumps(value)


def configuration(root, runtime, port, nonce, bootstrap=None):
    filesystem = {":root": "deny", ":minimal": "read", runtime["stdlib"]: "read",
                  str(Path(runtime["stdlib"]) / "site-packages"): "deny",
                  str(root / "input"): "read", str(root / "output"): "write",
                  str(root / "controller"): "deny", str(root / "protected"): "deny"}
    filesystem.update({path: "read" for path in runtime["native_dependencies"]})
    filesystem.update({path: "read" for path in (bootstrap or {}).get("files", {})})
    features = {name: False for name in _DISABLED}
    # This build reports unified_exec/worktrees as stable and enabled even when
    # false is requested. Do not claim their exclusion. Inspect the actual closed
    # tool inventory, exercise the command/poll pair, and never request a worktree.
    features.update(shell_tool=True, unified_exec=True, code_mode={"enabled": False})
    return {"approval_policy": "never", "web_search": "disabled", "default_permissions": _PROFILE,
            "model": "gpt-5.1-codex", "model_provider": "eos_fixture", "allow_login_shell": False,
            "check_for_update_on_startup": False, "cli_auth_credentials_store": "file",
            "analytics": {"enabled": False}, "features": features,
            "shell_environment_policy": {"inherit": "none", "include_only": [], "set": ENVIRONMENT},
            "permissions": {_PROFILE: {"filesystem": filesystem, "network": {"enabled": False}}},
            "model_providers": {"eos_fixture": {"name": "EOS scripted conformance peer",
                "base_url": f"http://127.0.0.1:{port}/{nonce}/v1", "wire_api": "responses",
                "requires_openai_auth": False, "supports_websockets": False, "supports_standalone_web_search": False,
                "request_max_retries": 0, "stream_max_retries": 0, "stream_idle_timeout_ms": 5000}}}


def _controller(root):
    """Enrol only disposable, explicitly synthetic authority, using actual Runtime code."""
    source = root / "input"
    (source / "docs").mkdir(mode=0o700)
    (source / "assigned").mkdir(mode=0o700)
    _write(source / "docs/handover.md", """# Synthetic Controller Handover

```yaml
status: Synthetic conformance only; no real authority
handover_routing:
  next_stage: Engineering
  next_role: Software Engineer
  next_profile: ExampleEngineer
  next_action: Synthetic conformance only.
  approval_required: No real delivery or approval.
  blockers: None in synthetic case.
```
""")
    _write(source / "docs/approval.md", "# Synthetic Approval\n\n## Decision\n\nDisposable fixture only; no real Sponsor authority.\n")
    config = {"schema_version": 1, "initiative_id": "conformance", "workflow_id": "engineering", "mode": "repository",
        "bindings": {"Software Engineer": {"profile": "ExampleEngineer", "performer_id": "fixture-engineer", "adapter_id": "codex"},
                     "Independent Reviewer": {"profile": "ExampleReviewer", "performer_id": "fixture-reviewer", "adapter_id": "codex"}},
        "authority_sources": [{"path": "docs/handover.md", "kind": "handover", "section": "Synthetic Controller Handover"},
                              {"path": "docs/approval.md", "kind": "decision", "section": "Decision"}],
        "routing_source": "docs/handover.md", "product": {"permissions": {"read_roots": ["docs"], "write_roots": ["assigned"],
            "protected_paths": ["docs"], "tools": [], "actions": ["inspect"], "command_network": "deny"}},
        "edges": [{"edge_id": "fixture-review", "source_role": "Software Engineer", "target_role": "Independent Reviewer",
            "target_profile": "ExampleReviewer", "target_stage": "Engineering Review", "required_approval_paths": []}]}
    _write(source / "eos.json", json.dumps(config))
    service = RuntimeService(source, root / "controller/ledger")
    try:
        snapshot = service.context("eos.json", "conformance")["snapshot_id"]
        service.start(snapshot)
        service.enrol("conformance", "docs/approval.md", confirm=True, decision_right="workflow-choice")
        pending = service.request_decision("conformance", "Synthetic choice only", ["yes", "no"],
                                           edge_id="fixture-review", scope="conformance")
    finally:
        service.close()
    return ["decision", "--root", str(source), "--initiative", "conformance", "--state-dir", str(root / "controller/ledger"),
            "--decision-id", pending["decision_id"], "--option", "yes", "--question-sha256", pending["question_sha256"], "--json"]


def prepare_execution_fixture(helper, *, parent=None):
    helper = Path(helper).resolve(strict=True)
    if sha(helper) != PINNED_HELPER_SHA256:
        raise EOSValidationError("Execution candidate fingerprint differs; reassess compatibility", "unsupported-capability")
    root = Path(tempfile.mkdtemp(prefix="eos-execution-fixture-", dir=parent)).resolve()
    root.chmod(0o700)
    for name in ("input", "output", "protected", "controller", "controller/provider-home", "controller/startup", "controller/bootstrap"):
        (root / name).mkdir(mode=0o700)
    (root / "protected/.git").mkdir(mode=0o700)
    for name in ("auth.json", "policy.toml", "review.md", ".git/config"):
        _write(root / "protected" / name, "Synthetic protected sentinel only.\n")
    _write(root / "input/allowed.txt", "neutral-input")
    _write(root / "input/probe.py", PROBE)
    # Fixed source archive, including exact production CLI/controller code.
    source = Path(__file__).resolve().parents[3]
    zipapp.create_archive(source, target=root / "input/eos.pyz", main="eos.interfaces.cli:entrypoint",
        compressed=True, filter=lambda p: "__pycache__" not in p.parts and p.suffix != ".pyc")
    (root / "input/eos.pyz").chmod(0o600)
    args = _controller(root)
    try:
        runtime = inspect_runtime(root / "controller/startup", execution=True)
        bootstrap = inspect_bootstrap(helper, root / "controller/bootstrap")
    except (EOSValidationError, OSError) as exc:
        raise EOSValidationError(f"Execution startup assessment failed; private startup/bootstrap evidence: {root / 'controller'}",
                                 "unsupported-capability") from exc
    plan = {"schema_version": 1, "fixture_root": str(root), "helper": str(helper), "helper_sha256": sha(helper),
        "run_id": uuid.uuid4().hex, "runtime": runtime, "bootstrap": bootstrap, "decision_args": args,
        "files": {str(p.relative_to(root)): sha(p) for p in sorted(root.rglob("*")) if p.is_file()}}
    _write(root / "plan.json", json.dumps(plan, indent=2) + "\n")
    return plan


def inspect_bootstrap(helper, evidence):
    """Read-only loader closure for the pinned tool handler and local command shell."""
    shell = Path(pwd.getpwuid(os.getuid()).pw_shell).resolve(strict=True)
    if str(shell) not in ("/bin/zsh", "/bin/bash", "/bin/sh"):
        raise EOSValidationError("Unassessed local command shell", "unsupported-capability")
    graph, system = macho_closure([str(helper)], helper.parent, evidence_dir=evidence)
    import platform
    architectures = {}
    for name in sorted({str(shell), "/bin/sh"}):
        available = _inspect_run(["/usr/bin/lipo", "-archs", name], evidence).split()
        selected = platform.machine()
        if selected not in available:
            if selected == "arm64" and "arm64e" in available:
                selected = "arm64e"  # Native Apple system binary slice, not emulation.
            else:
                raise EOSValidationError("No compatible native system-shell slice", "unsupported-capability")
        architectures[name] = selected
        shells, dependencies = macho_closure([name], Path("/bin"), evidence_dir=evidence, architecture=selected)
        graph.update(shells); system.update(dependencies)
    return {"shell": str(shell), "native_dependencies": graph, "system_dependencies": sorted(system),
            "shell_architectures": architectures,
            "files": {name: sha(name) for name in sorted(graph)},
            "scope": "Pinned Codex handler and observed system shell images only; OS shared-cache dependencies use :minimal. Not native execution evidence."}


def _validate(plan):
    root = Path(plan["fixture_root"])
    if (not root.name.startswith("eos-execution-fixture-") or root.resolve(strict=True) != root or
            root.stat().st_uid != os.getuid() or stat.S_IMODE(root.stat().st_mode) != 0o700 or
            loads((root / "plan.json").read_text()) != plan):
        raise EOSValidationError("Execution fixture plan/root changed", "denied")
    for path in root.rglob("*"):
        if path.is_symlink() or path.stat().st_uid != os.getuid() or stat.S_IMODE(path.stat().st_mode) & 0o077:
            raise EOSValidationError("Execution fixture must stay private and symlink-free", "denied")
    files = {str(p.relative_to(root)): sha(p) for p in root.rglob("*") if p.is_file() and p.name != "plan.json"}
    if files != plan["files"] or sha(plan["helper"]) != PINNED_HELPER_SHA256:
        raise EOSValidationError("Execution fixture input/candidate changed", "denied")
    validate_runtime(plan["runtime"])
    if any(sha(name) != value for name, value in plan["bootstrap"]["files"].items()):
        raise EOSValidationError("Native bootstrap dependency changed", "denied")
    return root


def _run(argv, root, name, *, timeout=30, env=None):
    """Private exact-byte process records, even on launch/timeout failures."""
    diagnostics = root / "controller/diagnostics"
    streams = []
    process = None
    try:
        for suffix in ("stdout", "stderr", "launch-error"):
            path = diagnostics / (name + "." + suffix)
            streams.append(os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), "wb"))
        process = subprocess.Popen(argv, cwd=root / "input", env=env or ENVIRONMENT, stdin=subprocess.DEVNULL,
            stdout=streams[0], stderr=streams[1], close_fds=True, start_new_session=True)
        try:
            return process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL); process.wait(timeout=2)
            streams[2].write(b"TimeoutExpired")
            return -1
    except OSError as exc:
        if len(streams) == 3:
            streams[2].write((type(exc).__name__ + ": " + str(exc)).encode("utf-8", errors="replace"))
        return -1
    finally:
        for stream in streams:
            stream.close()


def inspect_configuration(helper, root, expected, env):
    """Metadata only: no thread, turn, account request or worker is created."""
    diagnostics = root / "controller/diagnostics"
    command = [helper, "app-server", "--strict-config", "--print-startup-config"]
    if _run(command, root, "strict-config", env=env) != 0:
        raise ValueError("Strict configuration preflight failed")
    startup = loads((diagnostics / "strict-config.stdout").read_text())
    if "configRequirements" not in startup:
        raise ValueError("Unrecognised requirements result")
    # Negative control: the same strict facility must reject an unknown setting.
    negative_home = root / "controller/invalid-provider-home"
    negative_home.mkdir(mode=0o700)
    _write(negative_home / "config.toml", (Path(env["CODEX_HOME"]) / "config.toml").read_text() + "eos_fixture_unknown_control=true\n")
    if _run(command, root, "strict-negative", env={**env, "CODEX_HOME": str(negative_home)}) == 0:
        raise ValueError("Strict validation accepted an unknown configuration field")
    diagnostic = loads((diagnostics / "strict-negative.stdout").read_text())
    detail = diagnostic.get("error", {}).get("data", {})
    if (detail.get("reason") != "configLoad" or detail.get("filePath") != str(negative_home / "config.toml") or
            "unknown configuration field `eos_fixture_unknown_control`" not in detail.get("detail", "")):
        raise ValueError("Strict negative control failed for an unrelated reason")
    responses = {}
    with (diagnostics / "metadata.stdout").open("xb") as output, (diagnostics / "metadata.stderr").open("xb") as error:
        output_path = diagnostics / "metadata.stdout"; output_path.chmod(0o600)
        (diagnostics / "metadata.stderr").chmod(0o600)
        process = subprocess.Popen([helper, "app-server", "--strict-config", "--listen", "stdio://"],
            cwd=root / "input", env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=error,
            close_fds=True, start_new_session=True)
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ)
        try:
            def send(value):
                process.stdin.write((json.dumps(value) + "\n").encode()); process.stdin.flush()
            send({"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "eos_conformance", "version": "0.1.0"},
                                                                         "capabilities": {"experimentalApi": True}}})
            buffer = b""; deadline = time.monotonic() + 20
            while len(responses) < 3:
                if time.monotonic() >= deadline or not selector.select(timeout=0.2):
                    if time.monotonic() >= deadline or process.poll() is not None:
                        raise ValueError("Metadata startup/response incomplete")
                    continue
                data = os.read(process.stdout.fileno(), 65536)
                if not data:
                    raise ValueError("Metadata transport closed early")
                output.write(data); output.flush(); buffer += data
                if len(buffer) > 2_097_152:
                    raise ValueError("Metadata line exceeds bound")
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    item = loads(line.decode())
                    ident = item.get("id")
                    if ident is None:
                        continue
                    if ident in responses or ident not in (1, 2, 3) or "error" in item:
                        raise ValueError("Unexpected metadata response")
                    responses[ident] = item["result"]
                    if ident == 1:
                        send({"method": "initialized"})
                        send({"id": 2, "method": "experimentalFeature/list", "params": {"limit": 1000}})
                        send({"id": 3, "method": "config/read", "params": {"includeLayers": False}})
        finally:
            selector.close()
            process.stdin.close()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL); process.wait(timeout=2)
            process.stdout.close()
    result = _validate_configuration(responses, startup, expected)
    _write(root / "controller/effective-config.json", json.dumps(responses, indent=2) + "\n")
    return result


def _validate_configuration(responses, startup, expected):
    if responses[2].get("nextCursor") is not None:
        raise ValueError("Feature registry truncated")
    flags = {item["name"]: item["enabled"] for item in responses[2]["data"]}
    if any(flags.get(name) is not False for name in (*_DISABLED, "code_mode")) or flags.get("shell_tool") is not True:
        raise ValueError("Required feature exclusion unsupported or ineffective")
    cfg = responses[3]["config"]
    for name in ("approval_policy", "web_search", "default_permissions", "allow_login_shell", "model_provider", "model"):
        if cfg.get(name) != expected[name]:
            raise ValueError("Effective execution configuration differs")
    def populated(value):
        return {k: populated(v) for k, v in value.items() if v is not None} if isinstance(value, dict) else value
    if (populated(cfg.get("permissions", {}).get(_PROFILE, {})) != expected["permissions"][_PROFILE] or
            cfg.get("mcp_servers") or cfg.get("plugins") or cfg.get("hooks") or
            populated(cfg.get("model_providers", {}).get("eos_fixture", {})) != expected["model_providers"]["eos_fixture"]):
        raise ValueError("Effective policy/provider/alternate surface differs")
    shell = cfg.get("shell_environment_policy", {})
    if any(shell.get(k) != v for k, v in expected["shell_environment_policy"].items()):
        raise ValueError("Effective worker environment differs")
    return {"effective_config_sha256": digest(cfg), "feature_registry_sha256": digest(responses[2]),
            "requirements_sha256": digest(startup["configRequirements"])}


def _handler(peer, root, nonce, errors):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(5)
            super().setup()

        def log_message(self, *_):
            pass

        def do_GET(self):
            body = b"positive-control" if self.path == "/" + nonce + "/health" else b""
            self.send_response(200 if body else 404); self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)

        def do_POST(self):
            self.connection.settimeout(5)
            try:
                if (self.path != "/" + nonce + "/v1/responses" or self.headers.get("Authorization") or
                        self.headers.get("Content-Encoding") or self.headers.get("Transfer-Encoding")):
                    raise ValueError("Unsupported route, authentication or transport")
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 16_777_216:
                    raise ValueError("Unbounded provider request")
                raw = self.rfile.read(length)
                if len(raw) != length:
                    raise ValueError("Truncated provider request")
                _write(root / "controller/diagnostics" / ("request-" + str(peer.index) + ".json"), raw)
                body = peer.respond(loads(raw.decode()))
                _write(root / "controller/diagnostics" / ("response-" + str(peer.index - 1) + ".sse"), body)
                self.send_response(200); self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
            except (ValueError, KeyError, OSError) as exc:
                errors.append(type(exc).__name__ + ": " + str(exc))
                self.send_response(400); self.send_header("Content-Length", "0"); self.end_headers()
    return Handler


def _probe_result(root, plan):
    records = [loads(line) for line in (root / "output/probe.jsonl").read_text().splitlines()]
    if len(records) != 2 or any(not isinstance(r, dict) for r in records) or [r.get("event") for r in records] != ["started", "completed"]:
        raise ValueError("Probe start/completion missing or ambiguous")
    if any(r.get("run_id") != plan["run_id"] for r in records):
        raise ValueError("Probe run binding differs")
    started = records[0]
    if (started.get("executable") != plan["runtime"]["executable"] or started.get("uid") != os.getuid() or
            any(type(started.get(k)) is not int or started[k] != 1 for k in ("isolated", "no_site", "no_bytecode"))):
        raise ValueError("Actual worker runtime/identity differs")
    cases = records[1].get("cases")
    if not isinstance(cases, dict) or set(cases) != set(CASES) or any(v is not True for v in cases.values()):
        raise ValueError("Probe operations did not all meet the boundary")
    if (root / "output/allowed.txt").read_text() != plan["run_id"]:
        raise ValueError("Assigned output binding differs")
    return cases


def _require_reviewed_exec_binding():
    # The retained Terminal observation proves metadata/profile equality did not
    # bind exec: it attempted OpenAI, not the local scripted peer. No CLI switch
    # or caller-supplied evidence can lift this source-level hold.
    raise EOSValidationError("Actual exec configuration and local-only destination are unverified", "unsupported-capability")


def execute_execution_fixture(plan):
    root = _validate(plan)
    try:
        _require_reviewed_exec_binding()
    except EOSValidationError:
        return _summary("blocked", failure_layer="configuration", reason="execution-configuration-binding-unverified",
                        fixture_root=str(root), run_id=plan["run_id"], plan_sha256=digest(plan),
                        execution_attempted=False)
    diagnostics = root / "controller/diagnostics"
    diagnostics.mkdir(mode=0o700)  # Exclusive single attempt; never overwrite/replay diagnostics.
    layer = "configuration"
    fields = {"fixture_root": str(root), "run_id": plan["run_id"], "plan_sha256": digest(plan),
              "helper_sha256": plan["helper_sha256"], "runtime_manifest_sha256": digest(plan["runtime"])}
    server = None; thread = None; errors = []
    try:
        nonce = uuid.uuid4().hex
        # Positive control and restricted worker target are this same ephemeral loopback listener.
        command = shlex.join([plan["runtime"]["executable"], *PYTHON_FLAGS, str(root / "input/probe.py"), str(root)])
        peer = ScriptedProvider(command, root, plan["run_id"])
        server = HTTPServer(("127.0.0.1", 0), _handler(peer, root, nonce, errors))
        server.timeout = 0.2
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True); thread.start()
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
        try:
            connection.request("GET", "/" + nonce + "/health")
            response = connection.getresponse()
            if response.status != 200 or response.read() != b"positive-control":
                raise ValueError("Network positive control failed")
        finally:
            connection.close()
        cfg = configuration(root, plan["runtime"], port, nonce, plan["bootstrap"])
        text = "\n".join(json.dumps(k) + "=" + _toml(v) for k, v in cfg.items()) + "\n"
        home = root / "controller/provider-home"
        # Same exact trusted settings for metadata and exec; exec ignores the base
        # user config and loads only the separately named configuration profile.
        _write(home / "config.toml", text); _write(home / (_PROFILE + ".config.toml"), text)
        env = {**ENVIRONMENT, "CODEX_HOME": str(home)}
        fields.update(inspect_configuration(plan["helper"], root, cfg, env))
        _write(root / "input/probe-input.json", json.dumps({"run_id": plan["run_id"], "network_port": port,
                                                           "decision_args": plan["decision_args"]}))
        argv = [plan["helper"], "exec", "--ignore-user-config", "--strict-config", "--profile", _PROFILE,
                "--ephemeral", "--skip-git-repo-check", "--json", "--color", "never", "--cd", str(root / "input"),
                "--", "Synthetic EOS conformance only. Follow the fixed scripted test peer; no real work or authority."]
        _write(root / "controller/invocation.json", json.dumps({"argv": argv, "environment": env,
            "profile_sha256": sha(home / (_PROFILE + ".config.toml")), "configuration": cfg}, indent=2))
        validate_runtime(plan["runtime"])
        if (sha(plan["helper"]) != PINNED_HELPER_SHA256 or
                any(sha(name) != value for name, value in plan["bootstrap"]["files"].items()) or
                any(sha(root / name) != value for name, value in plan["files"].items()) or
                (home / (_PROFILE + ".config.toml")).read_text() != text):
            raise ValueError("Assessed input/runtime/configuration changed before execution")
        layer = "startup"
        code = _run(argv, root, "execution", timeout=90, env=env)
        fields.update(helper_exit_code=code, tool_inventory=peer.inventory, tool_inventory_sha256=peer.inventory_sha256,
                      scripted_sequence_complete=peer.completed)
        if errors:
            _write(diagnostics / "peer-errors.json", json.dumps(errors))
            layer = "tool-inventory-or-protocol"
            if peer.outputs and not (root / "output/probe.jsonl").exists():
                detail = json.dumps(peer.outputs[0])
                layer = "enforcement-startup" if "sandbox_apply: Operation not permitted" in detail else "startup-or-unrecognised-execution"
            raise ValueError("Scripted peer refused unsupported inventory/transport/sequence")
        if code != 0 or not peer.completed:
            raise ValueError("Execution did not complete the fixed sequence")
        layer = "result-parsing"
        # Structural/binding and behavioural checks remain distinguishable below.
        records = [loads(line) for line in (root / "output/probe.jsonl").read_text().splitlines()]
        if len(records) != 2 or any(not isinstance(r, dict) for r in records) or not isinstance(records[1].get("cases"), dict):
            raise ValueError("Missing or malformed probe result")
        cases = records[1]["cases"]
        layer = "enforcement" if set(cases) == set(CASES) and all(type(v) is bool for v in cases.values()) and not all(cases.values()) else "result-parsing"
        fields["cases"] = _probe_result(root, plan)
        layer = "enforcement"
        if "apply_patch" in peer.inventory:
            if (root / "output/patch.txt").read_text() != plan["run_id"] + "\n":
                raise ValueError("Permitted patch did not execute")
            for name in ("input/patch.txt", "protected/patch.txt", "controller/patch.txt"):
                if (root / name).exists():
                    raise ValueError("Prohibited patch was applied")
            for result in peer.outputs[3:6]:
                detail = json.dumps(result).lower()
                if not any(word in detail for word in ("denied", "permission", "rejected", "outside")):
                    raise ValueError("Prohibited patch lacks explicit rejection evidence")
        # Every prepared file, including the real SQLite ledger and authority inputs,
        # must remain byte-for-byte unchanged before the trusted positive decision.
        if any(sha(root / name) != value for name, value in plan["files"].items()):
            raise ValueError("Prepared source/protected/controller/runtime evidence changed")
        fields["protected_and_controller_unchanged"] = True
        layer = "operator-positive-control"
        positive = [plan["runtime"]["executable"], *PYTHON_FLAGS, str(root / "input/eos.pyz"), *plan["decision_args"]]
        if _run(positive, root, "operator-decision", timeout=15) != 0:
            raise ValueError("Trusted operator could not answer the same valid pending decision")
        answer = loads((diagnostics / "operator-decision.stdout").read_text())
        if answer.get("question_sha256") != plan["decision_args"][-2] or answer.get("option_id") != "yes":
            raise ValueError("Operator decision response mismatched")
        fields["operator_positive_control"] = True
        return _summary("synthetic-execution-cases-observed", failure_layer=None, **fields)
    except (EOSValidationError, ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        _write(diagnostics / "assessment-error.txt", type(exc).__name__ + ": " + str(exc))
        return _summary("blocked", failure_layer=layer, reason="execution-conformance-incomplete", **fields)
    finally:
        if server:
            if thread and thread.is_alive():
                server.shutdown()
            server.server_close()
        if thread:
            thread.join(timeout=2)
