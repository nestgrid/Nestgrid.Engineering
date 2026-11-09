"""Offline evidence check for one privately recognised native Pro sign-in."""
from dataclasses import dataclass

from eos.core.errors import EOSValidationError
from .codex_account_identity import observed_identity
from .codex_predeclared_intent import safe_text


RECOGNITION_ACKNOWLEDGEMENT = (
    'I deliberately selected or affirmed the intended account and workspace in the native sign-in'
)
_UNAVAILABLE_WORKSPACE = {'unavailable', 'unknown', 'none', 'n/a', 'not known'}
_AMBIGUOUS_ROWS = 'Native session or membership rows are incomplete or ambiguous'


@dataclass(frozen=True, repr=False)
class ProLoginInput:
    """Transient input labelled by its trusted collector, outside the provider payload."""

    connection: object
    profile_id: str
    kind: str
    payload: dict


def _scoped_payload(entry, connection, profile_id):
    if (type(entry) is not ProLoginInput or entry.connection is not connection or
            entry.profile_id != profile_id or type(entry.payload) is not dict):
        raise EOSValidationError('Pro evidence is missing or outside the claimed connection and profile', 'denied')
    return entry.payload


def _index_rows(rows, reference_field):
    if type(rows) is not list:
        raise EOSValidationError(_AMBIGUOUS_ROWS, 'denied')
    indexed = {}
    for row in rows:
        reference = row.get(reference_field) if type(row) is dict else None
        if not safe_text(reference, 2048) or reference in indexed:
            raise EOSValidationError(_AMBIGUOUS_ROWS, 'denied')
        indexed[reference] = row
    return indexed


def _selection_rows(sessions):
    """Check all rows after the shared selector has established the active match."""
    active_id = sessions['activeSessionId']
    rows = _index_rows(sessions['sessions'], 'sessionId')
    if not safe_text(active_id, 2048):
        raise EOSValidationError(_AMBIGUOUS_ROWS, 'denied')
    memberships = {}
    for session_id, row in rows.items():
        if type(row.get('isActive')) is not bool or any(
                row.get(field) is not None and not safe_text(row[field], 2048)
                for field in ('userId', 'selectedWorkspaceAccountId')):
            raise EOSValidationError(_AMBIGUOUS_ROWS, 'denied')
        memberships[session_id] = _index_rows(row.get('workspaces'), 'accountId')
    active = rows[active_id]
    return active, memberships[active_id][active['selectedWorkspaceAccountId']]


def check_pro_login_evidence(*, connection, profile_id, operator_recognition, native_evidence):
    """Return opaque metadata evidence for one protected sign-in operation.

    The trusted caller supplies a fresh in-memory connection marker for the claimed
    profile and operation. It supplies the private pre-flow declaration and later
    operator acknowledgement separately from the ordered native evidence. The private
    statement reports workspace_recognition as recognised or unavailable. Unavailable
    always refuses. The native evidence is a complete, stable snapshot of the starts,
    completions and ensuing metadata reads, tagged by the matched RPC result or
    notification method. The caller owns acquisition, RPC correlation and exclusion
    of intervening authentication changes.
    """
    if type(connection) is not object or not safe_text(profile_id, 2048):
        raise EOSValidationError('Pro evidence requires a claimed connection and profile', 'denied')

    if type(operator_recognition) is not ProLoginInput or operator_recognition.kind != 'private-operator-recognition':
        raise EOSValidationError('Private operator recognition is required', 'denied')
    recognition = _scoped_payload(operator_recognition, connection, profile_id)
    workspace_recognition = recognition.get('workspace_recognition')
    intended_workspace = recognition.get('intended_workspace')
    if (workspace_recognition == 'unavailable' or not safe_text(intended_workspace, 320) or
            intended_workspace.casefold() in _UNAVAILABLE_WORKSPACE):
        raise EOSValidationError('Private workspace recognition is unavailable', 'denied')
    if (workspace_recognition != 'recognised' or
            recognition.get('acknowledgement') != RECOGNITION_ACKNOWLEDGEMENT):
        raise EOSValidationError('Deliberate native account and workspace recognition is required', 'denied')
    email = recognition.get('intended_email')
    if (not safe_text(email, 320) or email.count('@') != 1 or
            not all(email.split('@')) or any(c.isspace() for c in email)):
        raise EOSValidationError('Private intended account email is unavailable', 'denied')

    expected = ('account/login/start', 'account/login/completed',
                'account/read', 'accountSession/list', 'account/read')
    if (type(native_evidence) not in (tuple, list) or len(native_evidence) != len(expected) or
            any(type(entry) is not ProLoginInput or entry.kind != kind
                for entry, kind in zip(native_evidence, expected))):
        raise EOSValidationError('Pro login and metadata sequence is incomplete or ambiguous', 'denied')
    start, completion, before, sessions, after = (
        _scoped_payload(entry, connection, profile_id) for entry in native_evidence
    )
    login_id = start.get('loginId')
    if start.get('type') != 'chatgpt' or not safe_text(login_id, 2048):
        raise EOSValidationError('Native browser login identifier is unavailable', 'denied')
    completed_id = completion.get('loginId')
    if not safe_text(completed_id, 2048) or completed_id != login_id:
        raise EOSValidationError('Native login completion does not match the started login', 'denied')
    if completion.get('success') is not True or completion.get('error') is not None:
        raise EOSValidationError('Matched native login did not report an unambiguous success', 'denied')

    try:
        identity = observed_identity(before, sessions, after, profile_id)
    except EOSValidationError:
        identity = None
    if identity is None:
        raise EOSValidationError('Stable native account and workspace identity is unavailable', 'denied')
    active, membership = _selection_rows(sessions)
    account = before['account']
    emails = [value for value in (account.get('email'), active.get('email')) if value is not None]
    if not emails or any(type(value) is not str or value != email for value in emails):
        raise EOSValidationError('Native account evidence does not agree with the private intended email', 'denied')
    names = [value for value in (account.get('workspaceName'), membership.get('name')) if value is not None]
    if any(not safe_text(name, 320) for name in names) or len(set(names)) > 1:
        raise EOSValidationError('Supplied native workspace labels are unsafe or disagree', 'denied')

    return {
        'identity': identity.as_dict(),
        'evidence_scope': 'same-connection-login-and-metadata',
        'execution_credential_continuity': 'not-established',
        'control_verification_complete': False,
        'genuine_dispatch_enabled': False,
    }
