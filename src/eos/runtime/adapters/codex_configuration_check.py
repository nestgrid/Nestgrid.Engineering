"""Pure complete-setting, origin and raw-layer validation for pinned Codex metadata."""
from eos.core.json_records import digest
from .codex_policy import EXCLUDED_FEATURES as _DISABLED


def _validate_configuration(responses, startup, expected):
    if not all(isinstance(responses.get(i), dict) for i in (2, 3)):
        raise ValueError("Malformed configuration metadata response")
    if responses[2].get("nextCursor") is not None:
        raise ValueError("Feature registry truncated")
    data = responses[2].get("data")
    if not isinstance(data, list) or any(not isinstance(item, dict) or not isinstance(item.get("name"), str) or type(item.get("enabled")) is not bool for item in data):
        raise ValueError("Malformed feature registry")
    flags = {item["name"]: item["enabled"] for item in data}
    if len(flags) != len(data):
        raise ValueError("Ambiguous feature registry")
    if any(flags.get(name) is not False for name in (*_DISABLED, "code_mode")) or flags.get("shell_tool") is not expected["features"]["shell_tool"]:
        raise ValueError("Required feature exclusion unsupported or ineffective")
    cfg = responses[3].get("config")
    if not isinstance(cfg, dict):
        raise ValueError("Malformed effective configuration")
    for name in ("approval_policy", "web_search", "default_permissions", "allow_login_shell", "model_provider", "model",
                 "openai_base_url", "check_for_update_on_startup", "cli_auth_credentials_store", *(["chatgpt_base_url"] if "chatgpt_base_url" in expected else [])):
        if cfg.get(name) != expected[name]:
            raise ValueError("Effective execution configuration differs")
    def populated(value):
        return {k: populated(v) for k, v in value.items() if v is not None} if isinstance(value, dict) else value
    otel = cfg.get("otel")
    analytics = cfg.get("analytics")
    if not isinstance(otel, dict) or not isinstance(analytics, dict):
        raise ValueError("Telemetry exclusions are missing")
    profile = expected["default_permissions"]
    if (populated(cfg.get("permissions", {}).get(profile, {})) != expected["permissions"][profile] or
            cfg.get("mcp_servers") or cfg.get("plugins") or cfg.get("hooks") or
            cfg.get("notify") != [] or cfg.get("model_catalog_json") is not None or
            populated(cfg.get("tools", {})) not in ({}, expected["tools"]) or
            analytics.get("enabled") is not False or
            any(otel.get(k) != v for k,v in expected["otel"].items())):
        raise ValueError("Effective policy/provider/alternate surface differs")
    providers = expected.get("model_providers")
    if providers is None:
        # Native built-in selection is not a custom provider definition. No
        # synthetic endpoint/auth/fallback guard can be accepted on this path.
        if expected["model_provider"] != "openai" or cfg.get("model_providers") not in (None, {}):
            raise ValueError("Native built-in provider has an unexpected custom definition")
    elif populated(cfg.get("model_providers", {}).get(expected["model_provider"], {})) != providers[expected["model_provider"]]:
        raise ValueError("Effective custom provider differs")
    shell = cfg.get("shell_environment_policy", {})
    if populated(shell) != expected["shell_environment_policy"]:
        raise ValueError("Effective worker environment differs")
    def leaves(value, prefix=""):
        for key, item in value.items():
            name = prefix + key
            if isinstance(item, dict):
                yield from leaves(item, name + ".")
            elif isinstance(item, list) and not item:
                # The pinned API emits origins for leaves, not empty arrays.
                # Their effective values are checked separately above.
                continue
            else:
                yield name
    origins = responses[3].get("origins", {})
    if not isinstance(origins, dict):
        raise ValueError("Missing configuration origins")
    versions = set()
    for name in leaves(expected):
        origin = origins.get(name, {})
        if not origin and name.startswith("features."):
            # Boolean feature syntax is normalised to an enabled-field origin
            # for the pinned build's structured feature settings.
            origin = origins.get(name + ".enabled", {})
        if (not isinstance(origin, dict) or origin.get("name", {}).get("type") != "sessionFlags" or
                not isinstance(origin.get("version"), str) or not origin["version"].startswith("sha256:")):
            raise ValueError("Effective setting did not originate from explicit CLI overrides")
        versions.add(origin["version"])
    if len(versions) != 1:
        raise ValueError("Effective settings came from differing override layers")
    # This build's public ToolsConfig projects away experimental_request_user_input.
    # Require its actual raw session-flags value plus the origin above, rather than
    # inventing a typed API value. First-request inventory remains the effect check.
    layers = responses[3].get("layers")
    if not isinstance(layers, list) or any(not isinstance(layer, dict) or not isinstance(layer.get("name"), dict) for layer in layers):
        raise ValueError("Missing or malformed configuration layers")
    overrides = [layer for layer in layers if layer.get("name", {}).get("type") == "sessionFlags"]
    if (len(overrides) != 1 or overrides[0].get("version") not in versions or
            overrides[0].get("config") != expected):
        raise ValueError("Actual CLI override layer differs from complete requested configuration")
    result = {"effective_config_sha256": digest(cfg), "feature_registry_sha256": digest(responses[2])}
    if startup is not None:
        result["requirements_sha256"] = digest(startup["configRequirements"])
    return result
