"""Transient recognition labels from the exact metadata used for opaque references."""
import unicodedata

from eos.core.errors import EOSValidationError
from .codex_account_identity import observed_identity


def failure_details(value):
    """Closed diagnostic only: never labels, references, raw fields or auth claims."""
    fields = {'criterion', 'identity_reference_check', 'historical_reference_comparison', 'local_display'}
    if (type(value) is not dict or set(value) != fields or
            any(type(value[key]) is not str for key in fields) or
            value.get('criterion') not in {'account-label', 'workspace-label', 'account-and-workspace-labels'} or
            value.get('identity_reference_check') != 'passed-structural' or
            value.get('historical_reference_comparison') != 'not-performed' or
            value.get('local_display') != 'not-reached'):
        return None
    return {key: value[key] for key in sorted(fields)}


def _unavailable(message, reason, code='unavailable', *, diagnostic=None):
    error = EOSValidationError(message, code)
    error.recognition_reason = reason
    if diagnostic is not None:
        error.recognition_diagnostic = failure_details(diagnostic)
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
        criterion = ('account-and-workspace-labels' if not account_label and not workspace_label else
                     'account-label' if not account_label else 'workspace-label')
        diagnostic = {'criterion': criterion, 'identity_reference_check': 'passed-structural',
                      'historical_reference_comparison': 'not-performed', 'local_display': 'not-reached'}
        raise _unavailable('Provider did not supply sufficient account and workspace recognition labels',
                           'insufficient-labels', diagnostic=diagnostic)
    return identity, {'account': account_label, 'workspace': workspace_label}
