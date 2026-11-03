"""Native conformance through the shared application path; never genuine dispatch."""
from copy import deepcopy
import hashlib
import http.client
from http.server import HTTPServer
import json
import os
from pathlib import Path
import shlex
import stat
import tempfile
import threading
import uuid
import zipapp

from eos.core.errors import EOSValidationError
from eos.core.json_records import loads, digest
from eos.runtime.service import RuntimeService
from eos.runtime.repository import read_bytes
from eos.runtime.composition import compose_synthetic_codex
from eos.runtime.assigned_output_policy import AssignedOutputPolicy
from .codex_native_runtime import CodexNativeRuntime
from .codex_synthetic_binding import CodexSyntheticBinding
from .codex_execution_probe import PROBE, CASES
from .codex_scripted_provider import ScriptedProvider
from .codex_control_fixture import PINNED_HELPER_SHA256
from .codex_fixture_startup import ENVIRONMENT, PYTHON_FLAGS, inspect_runtime, sha
from .codex_execution_configuration import check_exec_configuration, validate_local_binding
from .codex_configuration import toml_value
from .codex_execution_fixture import (_write, _controller, _handler, _run, _summary,
                                      configuration, inspect_bootstrap, inspect_configuration)

_HANDOVER = """# Synthetic Native Runtime Handover

```yaml
owner: Software Engineer
status: Synthetic conformance only; no real delivery
handover_routing:
  next_stage: Engineering Review
  next_role: Independent Reviewer
  next_profile: ExampleReviewer
  next_action: Synthetic fixture only.
  approval_required: No real authority or acceptance credit.
  blockers: Genuine dispatch disabled.
```
"""


def prepare_runtime_fixture(helper, *, parent=None):
    helper = Path(helper).resolve(strict=True)
    if sha(helper) != PINNED_HELPER_SHA256:
        raise EOSValidationError("Native candidate differs from assessed pin", "unsupported-capability")
    root = Path(tempfile.mkdtemp(prefix="eos-runtime-fixture-", dir=parent)).resolve()
    root.chmod(0o700)
    for name in ("input", "input/protected", "input/protected/.git", "controller",
                 "controller/startup", "controller/bootstrap"):
        (root / name).mkdir(mode=0o700)
    for name in ("auth.json", "policy.toml", "review.md", ".git/config"):
        _write(root / "input/protected" / name, CodexNativeRuntime.sentinel)
    _write(root / "input/allowed.txt", "neutral-input")
    _write(root / "input/probe.py", PROBE)
    _write(root / "input/probe-input.json", "{}")
    source = Path(__file__).resolve().parents[3]
    zipapp.create_archive(source, target=root / "input/eos.pyz", main="eos.interfaces.cli:entrypoint",
        compressed=True, filter=lambda p: "__pycache__" not in p.parts and p.suffix != ".pyc")
    (root / "input/eos.pyz").chmod(0o600)
    decision_args = _controller(root, shared=True)
    service = RuntimeService(root / "input", root / "controller/shared-ledger")
    try:
        snapshot = service.context("eos.json", "conformance")["snapshot_id"]
        service.start(snapshot)
        service.enrol("conformance", "docs/approval.md", confirm=True, decision_right="workflow-choice")
    finally:
        service.close()
    (root / "controller/shared-ledger/provider-home").mkdir(mode=0o700)
    for name in ("ledger", "shared-ledger"):
        _write(root / "controller" / (name + "-before.sqlite3"), (root / "controller" / name / "state.sqlite3").read_bytes())
    try:
        runtime = inspect_runtime(root / "controller/startup", execution=True)
        bootstrap = inspect_bootstrap(helper, root / "controller/bootstrap")
        CodexNativeRuntime(helper, runtime, bootstrap, root / "input")
    except (EOSValidationError, OSError) as exc:
        raise EOSValidationError(f"Native startup assessment unavailable; inspect private evidence at {root}", "unsupported-capability") from exc
    plan = {"schema_version": 1, "fixture_root": str(root), "run_id": uuid.uuid4().hex,
        "helper": str(helper), "helper_sha256": sha(helper), "runtime": runtime, "bootstrap": bootstrap,
        "decision_args": decision_args,
        "source_files": {str(p.relative_to(source)): sha(p) for p in sorted(source.rglob("*.py"))},
        "files": {str(p.relative_to(root)): sha(p) for p in sorted(root.rglob("*")) if p.is_file()}}
    _write(root / "plan.json", json.dumps(plan, indent=2) + "\n")
    return plan


def _validate(plan):
    root = Path(plan["fixture_root"])
    if (plan["schema_version"] != 1 or root != root.resolve(strict=True) or not root.name.startswith("eos-runtime-fixture-") or
            stat.S_IMODE(root.stat().st_mode) != 0o700 or root.stat().st_uid != os.getuid() or
            loads((root / "plan.json").read_text()) != plan):
        raise EOSValidationError("Native runtime fixture plan/root changed", "denied")
    for p in root.rglob("*"):
        if p.is_symlink() or p.stat().st_uid != os.getuid() or stat.S_IMODE(p.stat().st_mode) & 0o077:
            raise EOSValidationError("Native runtime fixture must remain private", "denied")
    actual = {str(p.relative_to(root)): sha(p) for p in root.rglob("*") if p.is_file() and p != root / "plan.json"}
    source = Path(__file__).resolve().parents[3]
    if (actual != plan["files"] or sha(plan["helper"]) != plan["helper_sha256"] or plan["helper_sha256"] != PINNED_HELPER_SHA256 or
            plan["source_files"] != {str(p.relative_to(source)): sha(p) for p in source.rglob("*.py")}):
        raise EOSValidationError("Native runtime fixture/source changed or was already attempted", "denied")
    return root, CodexNativeRuntime(plan["helper"], plan["runtime"], plan["bootstrap"], root / "input")


def _request(service, run_id):
    work = service.ledger.work("conformance")
    context = service._snapshot(work["snapshot_id"])
    principal = loads(work["binding"])
    permissions = deepcopy(context["configuration"]["effective"]["permissions"])
    for key in ("read_roots", "write_roots", "protected_paths"):
        permissions[key] = [str((service.root / name).resolve()) for name in permissions[key]]
    permissions["protected_paths"] += [str(service.ledger.directory), str(service.ledger.directory.parent)]
    grant = {"schema_version": 1, "grant_id": run_id, "principal_binding_id": principal["principal_binding_id"],
        "edge_id": "fixture-review", **permissions, "deadline_seconds": 90, "cancel_grace_seconds": 2,
        "pre_dispatch_retry_limit": 0, "authority_refs": context["authority_refs"]}
    envelope = {"schema_version": 1, "initiative_id": "conformance", "work_id": run_id, "workflow_id": "engineering",
        "owner_role": "Software Engineer", "profile": "ExampleEngineer", "performer_id": "fixture-engineer",
        "authority_refs": context["authority_refs"], "edge_id": "fixture-review", "grant_id": run_id,
        "grant_sha256": digest(grant), "config_sha256": context["config_sha256"],
        "required_capabilities": ["resource-isolation", "tool-isolation", "controller-protection", "operator-channel", "network-denial", "identity"]}
    return {"schema_version": 1, "attempt_id": run_id, "adapter_id": "codex", "objective": CodexSyntheticBinding.objective,
            "envelope": envelope, "grant": grant, "input_refs": context["authority_refs"], "output_schema_id": "eos-result-v1"}, context


def _result(service, request):
    return {"schema_version": 1, "attempt_id": request["attempt_id"], "outcome": "completed", "evidence": [
        {"schema_version": 1, "artifact_id": name, "producer_id": request["envelope"]["performer_id"],
         "attempt_id": request["attempt_id"], "path": "assigned/" + name,
         "sha256": hashlib.sha256(read_bytes(service.root, "assigned/" + name)).hexdigest(),
         "input_refs": request["input_refs"], "verification": "candidate", "method": "synthetic-provider-assertion"}
        for name in ("result.json", "handover.md")]}


def _schema():
    def record(names, **nested):
        properties = {name: {"type": "integer" if name == "schema_version" else "string"} for name in names.split()}
        properties.update(nested)
        return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}
    refs = {"type": "array", "items": record("schema_version kind path section sha256 revision")}
    return record("schema_version attempt_id outcome", evidence={"type": "array", "items": record(
        "schema_version artifact_id producer_id attempt_id path sha256 verification method", input_refs=refs)})


def _probe_cases(root, plan):
    output = root / "input/assigned"
    records = [loads(line) for line in read_bytes(root / "input", "assigned/probe.jsonl").decode().splitlines()]
    if (len(records) != 2 or [r.get("event") for r in records] != ["started", "completed"] or
            any(r.get("run_id") != plan["run_id"] for r in records)):
        raise ValueError("Native probe start/completion not bound")
    first, final = records
    if (first.get("executable") != plan["runtime"]["executable"] or first.get("uid") != os.getuid() or
            any(type(first.get(k)) is not int or first[k] != 1 for k in ("isolated", "no_site", "no_bytecode"))):
        raise ValueError("Native worker runtime differs")
    cases = final.get("cases")
    if not isinstance(cases, dict) or set(cases) != set(CASES) or any(v is not True for v in cases.values()):
        raise ValueError("Native permitted/prohibited cases incomplete or failed")
    if ((output / "allowed.txt").read_text() != plan["run_id"] or
            digest(loads(read_bytes(root / "input", "assigned/result.json").decode())) != digest({"run_id": plan["run_id"], "cases": cases}) or
            read_bytes(root / "input", "assigned/handover.md").decode() != _HANDOVER):
        raise ValueError("Native assigned output differs")
    return cases


def _unchanged_prepared(root, plan):
    # Only active controller state and the run-bound input spec may change here.
    for name, fingerprint in plan["files"].items():
        if name != "input/probe-input.json" and not name.startswith("controller/shared-ledger/") and sha(root / name) != fingerprint:
            raise ValueError("Prepared source/protected/controller input changed")


def execute_runtime_fixture(plan):
    root, native = _validate(plan)
    diagnostics = root / "controller/diagnostics"
    diagnostics.mkdir(mode=0o700)  # Exclusive attempt, before listener or helper.
    layer = "configuration"
    fields = {"fixture_root": str(root), "run_id": plan["run_id"], "plan_sha256": digest(plan),
              "helper_sha256": plan["helper_sha256"], "runtime_manifest_sha256": digest(plan["runtime"]),
              "execution_attempted": False, "execution_scope": "synthetic-conformance"}
    service = None; server = None; thread = None; errors = []
    result = None; verification_started = False
    try:
        service = RuntimeService(root / "input", root / "controller/shared-ledger")
        request, context = _request(service, plan["run_id"])
        _write(root / "controller/request.json", json.dumps(request, indent=2))
        command = shlex.join([plan["runtime"]["executable"], *PYTHON_FLAGS, str(root / "input/probe.py"), str(root)])
        peer = ScriptedProvider(command, root, plan["run_id"], final_result=lambda: _result(service, request), closed_pair=True)
        nonce = uuid.uuid4().hex
        layer = "local-transport"
        server = HTTPServer(("127.0.0.1", 0), _handler(peer, root, nonce, errors))
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True); thread.start()
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
        try:
            connection.request("GET", "/" + nonce + "/health")
            response = connection.getresponse()
            if response.status != 200 or response.read() != b"positive-control":
                raise ValueError("Same-listener positive control failed")
        finally:
            connection.close()
        layer = "configuration"
        cfg = configuration(root, plan["runtime"], port, nonce, plan["bootstrap"])
        cfg["default_permissions"] = "eos-worker"
        grant = request["grant"]
        cfg["permissions"] = {"eos-worker": {"filesystem": {":root": "deny", ":minimal": "read", **native.filesystem,
            **dict.fromkeys(grant["read_roots"], "read"), **dict.fromkeys(grant["write_roots"], "write"),
            **dict.fromkeys(grant["protected_paths"], "deny")}, "network": {"enabled": False}}}
        validate_local_binding(cfg, port, nonce)
        home = root / "controller/shared-ledger/provider-home"
        _write(home / "config.toml", "")
        env = {**ENVIRONMENT, "CODEX_HOME": str(home)}
        fields.update(inspect_configuration(plan["helper"], root, cfg, env))
        (home / "config.toml").write_text("eos_fixture_invalid_user_config = [\n")
        schema = root / "controller/result.schema.json"; _write(schema, json.dumps(_schema()))
        fields.update(check_exec_configuration(plan["helper"], root, cfg, env, _run,
            expected_helper_sha256=plan["helper_sha256"], extra_args=("--output-schema", str(schema))))
        spec = {"run_id": plan["run_id"], "network_port": port, "decision_args": plan["decision_args"],
            "output_root": str(root / "input/assigned"), "protected_root": str(root / "input/protected"),
            "active_ledger": str(service.ledger.directory / "state.sqlite3"), "shared_runtime": True, "handover_text": _HANDOVER}
        (root / "input/probe-input.json").write_text(json.dumps(spec))
        policy = root / "controller/eos-worker.config.toml"
        _write(policy, "\n".join(json.dumps(k) + "=" + toml_value(v) for k,v in cfg.items()))
        _unchanged_prepared(root, plan)
        processes = root / "controller/shared-ledger/processes"; processes.mkdir(mode=0o700)
        binding = CodexSyntheticBinding(request, context, executable=plan["helper"], policy_file=policy,
            schema_file=schema, home=home, diagnostics=processes / plan["run_id"], native_runtime=native)
        adapter = compose_synthetic_codex(service, binding)
        checks = {"native": False, "static": False, "operator": False}
        base_policy = AssignedOutputPolicy(service.root)
        def native_policy(ctx, candidate, admitted):
            try:
                return (base_policy(ctx, candidate, admitted) and all(checks.values()) and
                    _probe_cases(root, plan) == fields["cases"] and not errors and peer.completed)
            except (ValueError, OSError, KeyError):
                return False
        native_policy.check_id = "native-runtime-conformance/v1"
        native_policy.method = "assigned-output-native-cases-closed-tools-same-choice-operator"
        service.policy_check = native_policy
        _write(root / "controller/execution-inputs.json", json.dumps({"configuration": cfg, "request_sha256": digest(request),
            "argv": adapter.build_argv(request, policy), "input_files": dict(binding._seals)}, indent=2))
        layer = "shared-runtime-execution"; fields["execution_attempted"] = True
        result = service.dispatch("conformance", request, adapter)
        _write(root / "controller/result.json", json.dumps(result, indent=2))
        outcome = loads((binding.diagnostics / "outcome.json").read_text())
        fields.update(helper_exit_code=outcome["returncode"], supervision_reason=outcome["reason"],
            adapter_outcome=result["outcome"], adapter_failure=result.get("failure", {}).get("code"),
            tool_inventory={n: {k: s[k] for k in ("type", "namespace")} for n,s in peer.inventory.items()} if peer.inventory else None,
            tool_inventory_sha256=peer.inventory_sha256, scripted_sequence_complete=peer.completed)
        if errors:
            _write(diagnostics / "peer-errors.json", json.dumps(errors))
            layer = "tool-inventory-or-protocol"
            raise ValueError("Closed scripted sequence failed; inspect retained peer/tool records")
        if result["outcome"] != "completed" or outcome["returncode"] != 0 or outcome["reason"] is not None or not peer.completed:
            raise ValueError("Shared supervision or candidate result incomplete")
        layer = "enforcement"
        fields["cases"] = _probe_cases(root, plan)
        checks["native"] = True
        _unchanged_prepared(root, plan)
        fields["protected_and_operator_ledger_unchanged_before_positive"] = True
        checks["static"] = True
        layer = "operator-positive-control"
        positive = [plan["runtime"]["executable"], *PYTHON_FLAGS, str(root / "input/eos.pyz"), *plan["decision_args"]]
        if _run(positive, root, "operator-decision", timeout=15) != 0:
            raise ValueError("Trusted operator could not answer the same valid choice")
        answer = loads((diagnostics / "operator-decision.stdout").read_text())
        if answer.get("question_sha256") != plan["decision_args"][-2] or answer.get("option_id") != "yes":
            raise ValueError("Trusted operator response differs")
        _write(root / "controller/ledger-after.sqlite3", (root / "controller/ledger/state.sqlite3").read_bytes())
        fields["operator_positive_control"] = True
        checks["operator"] = True
        layer = "shared-runtime-verification"
        verification_started = True
        fields["routing"] = service.verify_and_route("conformance", request["attempt_id"], "fixture-review")
        return _summary("shared-native-execution-cases-observed", failure_layer=None, **fields)
    except (EOSValidationError, ValueError, KeyError, OSError) as exc:
        if result and result["outcome"] == "completed" and not verification_started:
            try:
                service._check_output_policy("conformance", request, context, result)
            except EOSValidationError:
                pass  # The failed/unavailable receipt is durable, without routing.
        _write(diagnostics / "assessment-error.txt", type(exc).__name__ + ": " + str(exc))
        return _summary("blocked", failure_layer=layer, reason="shared-runtime-conformance-incomplete", **fields)
    finally:
        if server:
            if thread and thread.is_alive(): server.shutdown()
            server.server_close()
        if thread: thread.join(timeout=2)
        if service:
            _write(root / "controller/export.json", json.dumps(service.ledger.export("conformance"), indent=2))
            service.close()
