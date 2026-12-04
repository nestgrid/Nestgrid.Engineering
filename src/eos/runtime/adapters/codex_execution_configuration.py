"""Pinned exec configuration checks that deliberately cannot submit a model prompt."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path

from eos.core.json_records import digest
from .codex_configuration import inline_arguments


def execution_argv(helper, root, configuration, *, prompt=None):
    argv = [str(helper), "exec", "--ignore-user-config", "--strict-config", "--ephemeral",
            "--skip-git-repo-check", "--json", "--color", "never", "--cd", str(root / "input"),
            *inline_arguments(configuration)]
    if prompt is not None:
        argv.extend(["--", prompt])
    return argv


def validate_local_binding(configuration, port, nonce):
    """Reject unintended destinations before any process or effectful tool call."""
    base = f"http://127.0.0.1:{port}/{nonce}"
    provider = configuration.get("model_providers", {}).get("eos_fixture", {})
    allowed_provider = {"name", "base_url", "wire_api", "requires_openai_auth", "supports_websockets",
                        "supports_standalone_web_search", "request_max_retries", "stream_max_retries", "stream_idle_timeout_ms"}
    if (type(port) is not int or not 0 < port < 65536 or
            len(nonce) != 32 or any(c not in "0123456789abcdef" for c in nonce) or
            configuration.get("model_provider") != "eos_fixture" or
            set(configuration.get("model_providers", {})) != {"eos_fixture"} or
            provider.get("base_url") != base + "/v1" or
            configuration.get("openai_base_url") != base + "/blocked-openai/v1" or
            set(provider) != allowed_provider or provider.get("wire_api") != "responses" or
            provider.get("requires_openai_auth") is not False or provider.get("supports_websockets") is not False or
            provider.get("supports_standalone_web_search") is not False or
            provider.get("request_max_retries") != 0 or provider.get("stream_max_retries") != 0 or
            configuration.get("cli_auth_credentials_store") != "file"):
        raise ValueError("Local-only provider configuration is not exactly bound")


def check_exec_configuration(helper, root, configuration, env, run, *, expected_helper_sha256, extra_args=()):
    """Read the actual exec config with no prompt; all cases must exit before a turn.

    In the pinned vendor source, empty stdin terminates before creating the
    in-process app-server client. Seeded invalid settings must instead fail in
    the configuration builder first. Never substitute an inference prompt.
    """
    missing_provider = deepcopy(configuration)
    missing_provider["model_provider"] = "eos_preflight_missing_provider"
    missing_permission = deepcopy(configuration)
    missing_permission["default_permissions"] = "eos_preflight_missing_permission"
    unknown_field = deepcopy(configuration)
    unknown_field["eos_fixture_unknown_control"] = True
    cases = (
        ("exec-config-provider", missing_provider, "Error: Model provider `eos_preflight_missing_provider` not found\n"),
        ("exec-config-permission", missing_permission, "Error: default_permissions refers to undefined profile `eos_preflight_missing_permission`\n"),
        ("exec-config-strict", unknown_field, "Error loading config.toml: unknown configuration field `eos_fixture_unknown_control` in -c/--config override\n"),
        ("exec-config-ready", configuration, "Reading prompt from stdin...\nNo prompt provided via stdin.\n"),
    )
    observed = {}
    for name, cfg, marker in cases:
        if hashlib.sha256(Path(helper).read_bytes()).hexdigest() != expected_helper_sha256:
            raise ValueError("Pinned CLI changed before configuration validation")
        argv = execution_argv(helper, root, cfg)
        argv.extend(extra_args)  # Trusted harness-owned schema flags, never request data.
        records = root / "controller/diagnostics"
        target = records / (name + ".invocation.json")
        with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), "w") as stream:
            json.dump({"argv": argv, "environment_keys": sorted(env), "stdin": "DEVNULL", "timeout_seconds": 15}, stream)
        code = run(argv, root, name, timeout=15, env=env)
        stdout = (records / (name + ".stdout")).read_bytes()
        stderr = (records / (name + ".stderr")).read_text(errors="strict")
        if code != 1 or stdout or stderr != marker:
            raise ValueError(f"Actual exec configuration check {name} failed or reached an unexpected stage")
        observed[name] = {"exit_code": code, "argv_sha256": digest(argv), "expected_pre_turn_failure": True}
    return {"exec_configuration_checks": observed, "exec_overrides_sha256": digest(inline_arguments(configuration)),
            "exec_configuration_scope": "Actual exec configuration validation only; no prompt, thread, turn, worker or native enforcement."}
