"""Transient recognition labels from the exact metadata used for opaque references."""
import unicodedata

from eos.core.errors import EOSValidationError
from .codex_account_identity import observed_identity


def failure_details(value):
    """Closed diagnostic only: never labels, references, raw fields or auth claims."""
    fields = {'criterion', 'identity_reference_check', 'historical_reference_comparison', 'local_display'}
    if (type(value) is not dict or set(value) not in (fields, fields | {'reason'}) or
            any(type(item) is not str for item in value.values()) or
            value.get('historical_reference_comparison') != 'not-performed' or
            value.get('local_display') != 'not-reached'):
        return None
    if set(value) == fields:
        if (value['criterion'] not in {'account-label', 'workspace-label', 'account-and-workspace-labels'} or
                value['identity_reference_check'] != 'passed-structural'):
            return None
    else:
        reasons = {
            'workspace-membership-refresh': {'membership-lookup-failed', 'membership-lookup-timeout',
                'selected-context-changed', 'provider-rejected-refresh', 'deadline',
                'transport-or-protocol-error', 'auth-notification-refused'},
            'identity-references': {'account-metadata-changed', 'selected-workspace-mismatch',
                'selected-membership-unavailable', 'active-session-unavailable', 'native-reference-unavailable'},
        }
        if (value['criterion'] not in reasons or value['reason'] not in reasons[value['criterion']] or
                value['identity_reference_check'] != 'not-established'):
            return None
    return {key: value[key] for key in sorted(value)}


def issue_details(criterion, reason):
    return failure_details({'criterion': criterion, 'reason': reason,
        'identity_reference_check': 'not-established', 'historical_reference_comparison': 'not-performed',
        'local_display': 'not-reached'})


def label_details(criterion):
    return failure_details({'criterion': criterion, 'identity_reference_check': 'passed-structural',
        'historical_reference_comparison': 'not-performed', 'local_display': 'not-reached'})


def _unavailable(message, reason, code='unavailable', *, diagnostic=None):
    error = EOSValidationError(message, code)
    error.recognition_reason = reason
    if diagnostic is not None:
        error.recognition_diagnostic = failure_details(diagnostic)
    return error


def _label(value, criterion):
    if value is None:
        return None
    if (type(value) is not str or not value or len(value) > 320 or value != value.strip() or
            any(unicodedata.category(c).startswith('C') or
                unicodedata.category(c) in {'Zl', 'Zp'} for c in value)):
        raise _unavailable('Provider recognition label is unsafe or unsupported', 'unsafe-label',
                           diagnostic=label_details(criterion))
    return value


def recognition(before, sessions, after, profile_id):
    """Never infer a label from a reference, unrelated session, plan or account kind."""
    try:
        identity = observed_identity(before, sessions, after, profile_id).as_dict()
    except EOSValidationError as exc:
        # Compare only known source messages; no response/exception text is exported.
        reasons = {'Account changed or authenticated provider unavailable': 'account-metadata-changed',
                   'Selected native workspace differs': 'selected-workspace-mismatch',
                   'Selected workspace membership unavailable': 'selected-membership-unavailable',
                   'Ambiguous native session selection': 'active-session-unavailable',
                   'Native session selection unavailable': 'active-session-unavailable'}
        reason = reasons.get(str(exc), 'native-reference-unavailable')
        raise _unavailable('Fresh account/selected-workspace references could not be established',
            'identity-references', exc.code, diagnostic=issue_details('identity-references', reason)) from None
    active = next(s for s in sessions['sessions'] if s['sessionId'] == sessions['activeSessionId'])
    tenant = before['workspaceRouting']['chatgptAccountId']
    workspace = next(w for w in active['workspaces'] if isinstance(w, dict) and w.get('accountId') == tenant)
    account = before['account']
    account_email, session_email = _label(account.get('email'), 'account-label'), _label(active.get('email'), 'account-label')
    if account_email and session_email and account_email != session_email:
        raise _unavailable('Provider account recognition labels disagree', 'conflicting-labels', 'denied',
                           diagnostic=label_details('account-label'))
    account_label = account_email or session_email or _label(active.get('displayName'), 'account-label')
    account_workspace = _label(account.get('workspaceName'), 'workspace-label')
    session_workspace = _label(workspace.get('name'), 'workspace-label')
    if account_workspace and session_workspace and account_workspace != session_workspace:
        raise _unavailable('Provider workspace recognition labels disagree', 'conflicting-labels', 'denied',
                           diagnostic=label_details('workspace-label'))
    workspace_label = account_workspace or session_workspace
    if not account_label or not workspace_label:
        criterion = ('account-and-workspace-labels' if not account_label and not workspace_label else
                     'account-label' if not account_label else 'workspace-label')
        diagnostic = label_details(criterion)
        raise _unavailable('Provider did not supply sufficient account and workspace recognition labels',
                           'insufficient-labels', diagnostic=diagnostic)
    return identity, {'account': account_label, 'workspace': workspace_label}
