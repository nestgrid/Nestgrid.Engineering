"""Codex-specific exclusions shared by controlled execution compositions."""

EXCLUDED_FEATURES = (
    "unified_exec_tty", "shell_snapshot", "shell_snapshot_v2", "hooks", "plugin_hooks",
    "apps", "plugins", "remote_plugin", "plugin_discovery_prefetch", "plugin_sharing", "enable_mcp_apps",
    "view_image", "image_generation", "in_app_browser", "browser_use", "browser_use_external", "computer_use",
    "code_mode_host", "js_repl", "multi_agent", "multi_agent_v2", "multi_agent_v2_dynamic_tools",
    "subagent_thread_environments", "enable_fanout", "send_async_message", "send_message_to_user_async",
    "in_app_local_automation", "multi_env_copy_file", "codex_git_commit", "sleep_tool",
    "request_permissions_tool", "request_rule", "web_search_request", "web_search_cached", "standalone_web_search",
    "search_tool", "tool_search", "deferred_executor", "enable_request_compression", "responses_websockets",
    "responses_websockets_v2", "remote_models", "remote_compaction_v2", "skill_mcp_dependency_install",
    "goals", "default_mode_request_user_input",
)

WORKER_ENVIRONMENT = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "C", "LC_ALL": "C"}

PINNED_HELPER_SHA256 = "58a91f6ea19bea477ae3a2ec48d619f0039afe75d3476260747e11d201fa7cea"
PINNED_PROVIDER_VERSION = "0.166.0-alpha.5.1"
