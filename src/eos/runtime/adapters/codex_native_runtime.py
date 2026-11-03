"""Code-owned native startup reads for synthetic conformance, never task authority."""
from copy import deepcopy
from pathlib import Path
import os

from eos.core.errors import EOSValidationError
from .codex_control_fixture import PINNED_HELPER_SHA256
from .codex_fixture_startup import validate_runtime, sha


class CodexNativeRuntime:
    """Revalidate the previously supported framework/handler/shell startup boundary."""

    sentinel = b"Synthetic protected sentinel only.\n"

    def __init__(self, helper, runtime, bootstrap, root):
        self.helper = Path(helper)
        self.runtime, self.bootstrap = deepcopy(runtime), deepcopy(bootstrap)
        self.root = Path(root)
        self.validate()

    def validate(self):
        import pwd  # Native conformance only; provider-free imports remain portable.
        if self.helper != self.helper.resolve(strict=True) or sha(self.helper) != PINNED_HELPER_SHA256:
            raise EOSValidationError("Native candidate changed", "unsupported-capability")
        validate_runtime(self.runtime)
        shell = Path(pwd.getpwuid(os.getuid()).pw_shell).resolve(strict=True)
        graph, files = self.bootstrap["native_dependencies"], self.bootstrap["files"]
        if (str(shell) != self.bootstrap["shell"] or str(shell) not in ("/bin/zsh", "/bin/bash", "/bin/sh") or
                set(graph) != set(files) or not {str(self.helper), str(shell), "/bin/sh"} <= set(files)):
            raise EOSValidationError("Native shell/handler inventory differs", "unsupported-capability")
        for name, fingerprint in files.items():
            path = Path(name)
            if (path != path.resolve(strict=True) or
                    not (path.is_relative_to(self.helper.parent) or name in {str(shell), "/bin/sh"}) or
                    sha(path) != fingerprint or any(not (d in files or d.startswith(("/usr/lib/", "/System/Library/"))) for d in graph[name])):
                raise EOSValidationError("Native bootstrap dependency changed or escaped", "denied")
        for name in self.sentinels:
            if name.is_symlink() or name.read_bytes() != self.sentinel:
                raise EOSValidationError("Only fixed harmless protected sentinels are supported", "denied")

    @property
    def sentinels(self):
        return {self.root / "protected" / name for name in ("auth.json", "policy.toml", "review.md", ".git/config")}

    @property
    def filesystem(self):
        return {self.runtime["stdlib"]: "read",
                str(Path(self.runtime["stdlib"]) / "site-packages"): "deny",
                **dict.fromkeys(self.runtime["native_dependencies"], "read"),
                **dict.fromkeys(self.bootstrap["files"], "read")}

    @property
    def files(self):
        return {**self.runtime["files"], **self.bootstrap["files"]}
