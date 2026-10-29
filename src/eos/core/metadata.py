"""Deliberately restricted current-metadata reader; not a general YAML parser."""
import re
from .errors import EOSValidationError


def _scalar(text):
    text = text.strip()
    if any(c in text for c in "\t\r") or text.startswith(("|", ">", "&", "*", "!", "[", "{")):
        raise EOSValidationError("Unsupported metadata scalar")
    if text.startswith(('"', "'")):
        quote = text[0]
        if len(text) < 2 or not text.endswith(quote) or quote in text[1:-1]:
            raise EOSValidationError("Unsupported quoted metadata scalar")
        return text[1:-1]
    if " #" in text:
        raise EOSValidationError("Inline metadata comments are unsupported")
    return text


def current_metadata(text: str) -> dict:
    lines = text.splitlines()
    if not lines or not re.fullmatch(r"# .+", lines[0]):
        raise EOSValidationError("Expected an artefact title")
    i = 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i >= len(lines) or lines[i] != "```yaml":
        raise EOSValidationError("Expected current metadata immediately after title")
    result, route, active = {}, {}, False
    for line in lines[i + 1:]:
        if line == "```":
            if "handover_routing" not in result or not route:
                raise EOSValidationError("Missing handover routing")
            return result
        if not line.strip():
            continue
        match = re.fullmatch(r"( {0}| {2})([a-z][a-z0-9_]*):(?: (.*))?", line)
        if not match:
            raise EOSValidationError("Unsupported metadata syntax")
        indent, key, raw = match.groups()
        if indent:
            if not active or key in route:
                raise EOSValidationError("Invalid or duplicate routing field")
            route[key] = _scalar(raw or "")
        else:
            active = False
            if key in result:
                raise EOSValidationError("Duplicate metadata field")
            if key == "handover_routing":
                if raw:
                    raise EOSValidationError("Routing must be a scalar mapping")
                result[key], active = route, True
            else:
                result[key] = _scalar(raw or "")
    raise EOSValidationError("Unterminated metadata block")


def require_section(text: str, section: str):
    headings = [re.sub(r"^#{1,6} ", "", line) for line in text.splitlines()
                if re.match(r"^#{1,6} ", line)]
    if headings.count(section) != 1:
        raise EOSValidationError("Authority section must exist exactly once", "conflicting-authority")
