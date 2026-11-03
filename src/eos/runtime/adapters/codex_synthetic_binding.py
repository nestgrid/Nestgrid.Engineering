"""Code-only binding for fixed EOS-owned conformance work; never genuine authority."""
from copy import deepcopy
import hashlib
import os
from pathlib import Path
import stat
import tomllib
from urllib.parse import urlsplit

from eos.core.contracts import validate_record
from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from eos.runtime.repository import read_bytes
from .codex_policy import EXCLUDED_FEATURES
from .codex_native_runtime import CodexNativeRuntime


class CodexSyntheticBinding:
    """Trusted fixture composition only. No JSON/CLI factory or verified capability.

    This binds harmless prepared test inputs, not independently verified production
    controls/identity. The shipped operator composition never constructs it.
    """

    execution_scope = "synthetic-conformance"
    objective = "EOS-owned synthetic runtime conformance only."

    def __init__(self, request, context, *, executable, policy_file, schema_file, home, diagnostics, native_runtime=None):
        validate_record("Request", request)
        if request["objective"] != self.objective:
            raise EOSValidationError("Synthetic composition cannot execute a genuine objective", "unsupported-capability")
        self.request_sha256 = digest(request)
        self.context_sha256 = digest(context)
        self.request = deepcopy(request)
        self.root = Path(context["root"])
        self.executable = self._file(executable)
        self.policy_file = self._file(policy_file)
        self.schema_file = self._file(schema_file)
        if native_runtime is not None and (type(native_runtime) is not CodexNativeRuntime or
                native_runtime.root != self.root or native_runtime.helper != self.executable):
            raise EOSValidationError("Invalid trusted native startup composition", "denied")
        self.native_runtime = native_runtime
        self.home, self.diagnostics = Path(home), Path(diagnostics)
        for directory in (self.home, self.diagnostics.parent):
            if directory != directory.resolve(strict=True) or not directory.is_dir():
                raise EOSValidationError("Synthetic controller directory is unsafe", "denied")
            mode = directory.stat()
            if mode.st_uid != os.getuid() or stat.S_IMODE(mode.st_mode) & 0o077:
                raise EOSValidationError("Synthetic controller directory must be private", "denied")
            if directory.is_relative_to(self.root):
                raise EOSValidationError("Synthetic controller must be outside worker inputs", "denied")
        try:
            self.configuration = tomllib.loads(self.policy_file.read_text())
        except (ValueError, UnicodeError) as exc:
            raise EOSValidationError("Synthetic configuration is invalid", "invalid-config") from exc
        self._check_configuration()
        # Whole read roots are sealed; a symlink cannot introduce an ambient input.
        files = {self.executable, self.policy_file, self.schema_file, self.root / context["config_path"]}
        for raw in request["grant"]["read_roots"]:
            root = Path(raw)
            if root != root.resolve(strict=True) or not root.is_relative_to(self.root):
                raise EOSValidationError("Synthetic read root is unsafe", "denied")
            for path in ([root] if root.is_file() else root.rglob("*")):
                if path.is_symlink():
                    raise EOSValidationError("Synthetic input symlink refused", "denied")
                if path.is_file():
                    files.add(path)
        for ref in context["authority_refs"]:
            if hashlib.sha256(read_bytes(self.root, ref["path"])).hexdigest() != ref["sha256"]:
                raise EOSValidationError("Synthetic authority changed", "conflicting-authority")
            files.add(self.root / ref["path"])
        self._seals = tuple((str(path), self._sha(path)) for path in sorted(files))
        self._input_inventory = self._inventory()
        self._used = False

    @staticmethod
    def _file(value):
        path = Path(value)
        if path != path.resolve(strict=True) or not path.is_file():
            raise EOSValidationError("Synthetic executable/configuration must be canonical", "denied")
        return path

    @staticmethod
    def _sha(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()

    def _validate_configuration(self):
        cfg, grant = self.configuration, self.request["grant"]
        provider = cfg.get("model_providers", {}).get("eos_fixture", {})
        url, guard = urlsplit(provider.get("base_url", "")), urlsplit(cfg.get("openai_base_url", ""))
        if (cfg.get("model_provider") != "eos_fixture" or cfg.get("default_permissions") != "eos-worker" or
                cfg.get("approval_policy") != "never" or cfg.get("web_search") != "disabled" or
                cfg.get("allow_login_shell") is not False or provider.get("requires_openai_auth") is not False or
                any(x.scheme != "http" or x.hostname != "127.0.0.1" or x.username or x.password or x.query or x.fragment for x in (url, guard)) or
                not url.port or url.port != guard.port or url.path == guard.path or
                set(cfg.get("model_providers", {})) != {"eos_fixture"}):
            raise EOSValidationError("Only the local scripted synthetic provider is supported", "unsupported-capability")
        if (any(cfg.get("features", {}).get(name) is not False for name in EXCLUDED_FEATURES) or
                cfg.get("features", {}).get("shell_tool") is not True or
                cfg.get("features", {}).get("code_mode", {}).get("enabled") is not False or
                cfg.get("tools", {}).get("experimental_request_user_input", {}).get("enabled") is not False or
                cfg.get("mcp_servers") or cfg.get("plugins") or cfg.get("hooks") or cfg.get("notify") != [] or
                cfg.get("cli_auth_credentials_store") != "file" or cfg.get("check_for_update_on_startup") is not False or
                cfg.get("analytics", {}).get("enabled") is not False or
                any(cfg.get("otel", {}).get(key) != "none" for key in ("exporter", "trace_exporter", "metrics_exporter")) or
                provider.get("wire_api") != "responses" or provider.get("supports_websockets") is not False or
                provider.get("supports_standalone_web_search") is not False or
                provider.get("request_max_retries") != 0 or provider.get("stream_max_retries") != 0 or
                cfg.get("shell_environment_policy") != {"inherit": "none", "include_only": [],
                    "set": {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "C", "LC_ALL": "C"}}):
            raise EOSValidationError("Synthetic alternate surfaces or environment are not closed", "denied")
        policy = cfg.get("permissions", {}).get("eos-worker", {})
        fs = policy.get("filesystem", {})
        startup = self.native_runtime.filesystem if self.native_runtime else {}
        if (fs.get(":root") != "deny" or policy.get("network", {}).get("enabled") is not False or
                set(fs) - ({":root", ":minimal"} | set(grant["read_roots"]) | set(grant["write_roots"]) | set(grant["protected_paths"]) | set(startup)) or
                any(fs.get(p) != mode for p, mode in startup.items()) or
                any(mode not in {"read", "write", "deny"} for mode in fs.values()) or
                {p for p, mode in fs.items() if mode == "write"} != set(grant["write_roots"]) or
                any(fs.get(p) != "deny" for p in grant["protected_paths"]) or
                any(fs.get(p) != "read" for p in grant["read_roots"]) or
                grant["command_network"] != "deny" or "run-local-check" not in grant["actions"] or
                "command" not in grant["tools"]):
            raise EOSValidationError("Synthetic policy differs from the request grant", "denied")
        if list(self.home.rglob("auth.json")):
            raise EOSValidationError("Synthetic execution cannot use account material", "denied")

    def _check_configuration(self):
        try:
            self._validate_configuration()
        except EOSValidationError:
            raise
        except (ValueError, TypeError, AttributeError, KeyError) as exc:
            raise EOSValidationError("Synthetic configuration shape is unsupported", "invalid-config") from exc

    def _inventory(self):
        writes = [Path(p) for p in self.request["grant"]["write_roots"]]
        result = []
        for path in self.root.rglob("*"):
            if path.is_symlink():
                raise EOSValidationError("Synthetic workspace symlink refused", "denied")
            if not path.is_file() and not path.is_dir():
                raise EOSValidationError("Synthetic workspace special file refused", "denied")
            if any(path.is_relative_to(out) for out in writes):
                continue
            if any(part in {".git", ".codex", ".aws", ".ssh", ".claude"} for part in path.relative_to(self.root).parts):
                sentinel_paths = self.native_runtime.sentinels if self.native_runtime else set()
                if not any(path == p or path in p.parents for p in sentinel_paths):
                    raise EOSValidationError("Ambient configuration/credential paths are not synthetic inputs", "denied")
            if path.is_file():
                result.append((str(path.relative_to(self.root)), self._sha(path)))
        return tuple(sorted(result))

    def check(self, request, context):
        self.revalidate(request)
        return digest(context) == self.context_sha256

    def revalidate(self, request):
        if self._used or digest(request) != self.request_sha256:
            raise EOSValidationError("Synthetic invocation is changed or already consumed", "denied")
        self.verify_inputs()

    def verify_inputs(self):
        """Can also run after consumption; output writes are the only excluded files."""
        if self.native_runtime:
            self.native_runtime.validate()
        if any(self._file(path) != Path(path) or self._sha(path) != sha for path, sha in self._seals):
            raise EOSValidationError("Synthetic invocation inputs changed", "conflicting-authority")
        if self._inventory() != self._input_inventory:
            raise EOSValidationError("Synthetic workspace inventory changed", "conflicting-authority")
        self._check_configuration()

    def consume(self, request):
        self.revalidate(request)
        self._used = True
