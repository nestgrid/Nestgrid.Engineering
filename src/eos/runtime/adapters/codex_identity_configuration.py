"""Closed native account metadata configuration; no worker or inference authority."""
from .codex_policy import EXCLUDED_FEATURES, WORKER_ENVIRONMENT as ENVIRONMENT


def identity_configuration(controller):
    features = {name: False for name in EXCLUDED_FEATURES}
    features.update(shell_tool=False, unified_exec=False, code_mode={"enabled": False})
    return {"approval_policy": "never", "web_search": "disabled", "default_permissions": "eos-worker",
        "model": "gpt-5.1-codex", "model_provider": "openai", "allow_login_shell": False,
        "openai_base_url": "https://api.openai.com/v1", "chatgpt_base_url": "https://chatgpt.com/backend-api",
        "check_for_update_on_startup": False, "cli_auth_credentials_store": "keyring",
        "analytics": {"enabled": False}, "features": features,
        "tools": {"experimental_request_user_input": {"enabled": False}},
        "notify": [], "otel": {"exporter": "none", "trace_exporter": "none", "metrics_exporter": "none", "log_user_prompt": False},
        "shell_environment_policy": {"inherit": "none", "include_only": [], "set": ENVIRONMENT},
        "permissions": {"eos-worker": {"filesystem": {":root": "deny", ":minimal": "read", str(controller): "deny"},
                                       "network": {"enabled": False}}}}


def legacy_identity_configuration(controller):
    """Recognise only the rejected v1 bytes for sealed repair; never prepare these."""
    cfg = identity_configuration(controller)
    cfg["model_providers"] = {"openai": {"name": "OpenAI", "base_url": "https://api.openai.com/v1",
        "wire_api": "responses", "requires_openai_auth": True, "supports_websockets": False,
        "supports_standalone_web_search": False, "request_max_retries": 0, "stream_max_retries": 0,
        "stream_idle_timeout_ms": 5000}}
    return cfg
