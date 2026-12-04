"""Trusted Codex configuration as explicit argv values, independent of user files."""
import json
import re

from eos.core.errors import EOSValidationError

_SECRET_FIELDS = {"api_key", "token", "secret", "password", "experimental_bearer_token",
                  "http_headers", "env_http_headers", "auth", "gateway_oauth", "credential_file"}


def toml_value(value):
    if isinstance(value, dict):
        if any(not isinstance(k, str) or not k or any(ord(c) < 32 for c in k) for k in value):
            raise EOSValidationError("Invalid trusted configuration key")
        if _SECRET_FIELDS & value.keys():
            raise EOSValidationError("Authentication material must not be serialised into argv", "denied")
        return "{" + ",".join(json.dumps(k) + "=" + toml_value(v) for k, v in sorted(value.items())) + "}"
    if isinstance(value, list):
        return "[" + ",".join(toml_value(v) for v in value) + "]"
    if type(value) in (str, bool, int):
        return json.dumps(value)
    raise EOSValidationError("Unsupported trusted configuration value")


def inline_arguments(configuration):
    """No shell, profile selector, user-file lookup or request-supplied flag list."""
    if not isinstance(configuration, dict) or not configuration:
        raise EOSValidationError("Complete trusted configuration is required")
    if any(not isinstance(k, str) or re.fullmatch(r"[a-z][a-z0-9_]*", k) is None for k in configuration):
        raise EOSValidationError("Invalid trusted configuration root")
    if _SECRET_FIELDS & configuration.keys():
        raise EOSValidationError("Authentication material must not be serialised into argv", "denied")
    argv = []
    for key, value in sorted(configuration.items()):
        argv.extend(["-c", key + "=" + toml_value(value)])
    return argv
