"""Transient recognition labels from the exact metadata used for opaque references."""
import unicodedata

from eos.core.errors import EOSValidationError
from .codex_account_identity import observed_identity


def _unavailable(message, reason, code='unavailable'):
    error = EOSValidationError(message, code)
    error.recognition_reason = reason
    return error


def _label(value):
    if value is None:
        return None
    if (type(value) is not str or not value or len(value) > 320 or value != value.strip() or
            any(unicodedata.category(c).startswith('C') or
                unicodedata.category(c) in {'Zl', 'Zp'} for c in value)):
        raise _unavailable('Provider recognition label is unsafe or unsupported', 'unsafe-label')
    return value


def recognition(before, sessions, after, profile_id):
    """Never infer a label from a reference, unrelated session, plan or account kind."""
    identity = observed_identity(before, sessions, after, profile_id).as_dict()
    active = next(s for s in sessions['sessions'] if s['sessionId'] == sessions['activeSessionId'])
    tenant = before['workspaceRouting']['chatgptAccountId']
    workspace = next(w for w in active['workspaces'] if isinstance(w, dict) and w.get('accountId') == tenant)
    account = before['account']
    account_email, session_email = _label(account.get('email')), _label(active.get('email'))
    if account_email and session_email and account_email != session_email:
        raise _unavailable('Provider account recognition labels disagree', 'conflicting-labels', 'denied')
    account_label = account_email or session_email or _label(active.get('displayName'))
    account_workspace, session_workspace = _label(account.get('workspaceName')), _label(workspace.get('name'))
    if account_workspace and session_workspace and account_workspace != session_workspace:
        raise _unavailable('Provider workspace recognition labels disagree', 'conflicting-labels', 'denied')
    workspace_label = account_workspace or session_workspace
    if not account_label or not workspace_label:
        raise _unavailable('Provider did not supply sufficient account and workspace recognition labels', 'insufficient-labels')
    return identity, {'account': account_label, 'workspace': workspace_label}
