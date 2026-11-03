"""Small local output policy; semantic Role approval remains outside this check."""
import re
from pathlib import Path
from urllib.parse import unquote

from eos.core.errors import EOSValidationError
from eos.core.json_records import loads
from eos.core.metadata import current_metadata
from .repository import read_bytes, relative_parts


class AssignedOutputPolicy:
    """Check supported assigned Markdown/JSON structure and local link containment."""

    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)

    def __call__(self, context, result):
        if Path(context["root"]) != self.root or result.get("outcome") != "completed" or not result.get("evidence"):
            return False
        writes = context["configuration"]["effective"]["permissions"]["write_roots"]
        try:
            for evidence in result["evidence"]:
                path = evidence["path"]
                if not any(Path(path).is_relative_to(Path(out)) for out in writes):
                    return False
                text = read_bytes(self.root, path).decode("utf-8")
                if path.endswith(".json"):
                    if not isinstance(loads(text), (dict, list)):
                        return False
                elif path.endswith(".md"):
                    metadata = current_metadata(text)
                    if metadata.get("owner") != context["route"]["next_role"]:
                        return False
                    for link in re.findall(r"(?<!!)\[[^\]]+\]\(([^)]+)\)", text):
                        target = unquote(link.strip().strip("<>").split("#", 1)[0])
                        if not target or target.startswith(("https://", "http://", "mailto:")):
                            continue
                        # Resolve ordinary ../ documentation links while refusing
                        # root escapes and credential/Git paths. Never fetch links.
                        absolute = self.root / Path(path).parent / target
                        resolved = absolute.resolve(strict=True)
                        if not resolved.is_relative_to(self.root):
                            return False
                        relative_parts(str(resolved.relative_to(self.root)))
                        cursor = absolute
                        while cursor != self.root:
                            if cursor.is_symlink():
                                return False
                            cursor = cursor.parent
                else:
                    return False
        except (EOSValidationError, OSError, UnicodeError, ValueError, KeyError, RuntimeError):
            return False
        return True
