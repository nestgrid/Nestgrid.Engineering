"""Select only the active native user/workspace; discard display and credential data."""
from urllib.parse import urlsplit
from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from eos.core.provider_identity import ProviderIdentity


def _reference(value):
    if (not isinstance(value, str) or not value or len(value) > 2048 or
            any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise EOSValidationError("Native identity reference unavailable", "unavailable")
    return value


def observed_identity(before, sessions, after, profile_id):
    """Native metadata claims only. Email/plan/display names confer no identity."""
    try:
        if before != after or before.get("requiresOpenaiAuth") is not True:
            raise EOSValidationError("Account changed or authenticated provider unavailable", "denied")
        account = before.get("account")
        if not isinstance(account, dict) or account.get("type") != "chatgpt":
            raise EOSValidationError("Only the selected native ChatGPT mode is supported", "unsupported-capability")
        routing = before.get("workspaceRouting")
        if not isinstance(routing, dict):
            raise EOSValidationError("Stable workspace routing unavailable", "unavailable")
        tenant = _reference(routing.get("chatgptAccountId"))
        origin = _reference(routing.get("backendOrigin"))
        url = urlsplit(origin)
        if (url.scheme != "https" or url.hostname not in {"chatgpt.com", "api.openai.com"} or
                url.username or url.password or url.query or url.fragment or url.port not in (None, 443)):
            raise EOSValidationError("Unexpected native backend origin", "denied")
        route = routing.get("accountRoutingOverride")
        if route not in {"NO_CONSTRAINT", "us", "us_cr"}:
            raise EOSValidationError("Unknown native routing policy", "unsupported-capability")
        active = _reference(sessions.get("activeSessionId"))
        entries = sessions.get("sessions")
        if not isinstance(entries, list) or not entries or len(entries) > 32 or any(not isinstance(s, dict) for s in entries):
            raise EOSValidationError("Native session selection unavailable", "unavailable")
        selected = [s for s in entries if s.get("sessionId") == active]
        if len(selected) != 1 or sum(s.get("isActive") is True for s in entries) != 1 or selected[0].get("isActive") is not True:
            raise EOSValidationError("Ambiguous native session selection", "denied")
        current = selected[0]
        subject = _reference(current.get("userId"))
        if current.get("selectedWorkspaceAccountId") != tenant:
            raise EOSValidationError("Selected native workspace differs", "denied")
        workspaces = current.get("workspaces")
        if not isinstance(workspaces, list) or len([w for w in workspaces if isinstance(w, dict) and w.get("accountId") == tenant]) != 1:
            raise EOSValidationError("Selected workspace membership unavailable", "denied")
        def opaque(kind, value):
            return digest({"profile_id": profile_id, "kind": kind, "native_reference": value})
        return ProviderIdentity("codex-chatgpt", opaque("user", subject), opaque("workspace", tenant),
                                opaque("backend", {"origin": origin, "routing": route}))
    except EOSValidationError:
        raise
    except (ValueError, TypeError, AttributeError, KeyError) as exc:
        raise EOSValidationError("Native identity response is unsupported", "protocol-error") from exc
