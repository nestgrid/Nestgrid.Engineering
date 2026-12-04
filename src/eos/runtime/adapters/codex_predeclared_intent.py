"""Transient, independently predeclared intent; never an expected identity baseline."""
import unicodedata

from eos.core.errors import EOSValidationError
from .codex_account_identity import observed_identity


ORIGIN = 'independently-known-provider-native-reference'
ACKNOWLEDGEMENT = 'I knew this workspace ID independently before this observation'


def refusal(reason):
    allowed = {'independent-prior-knowledge-not-acknowledged', 'intended-account-email-unavailable',
        'independently-known-native-workspace-id-unavailable', 'account-metadata-drift-or-unavailable',
        'selected-workspace-conflict', 'selected-membership-unavailable-or-ambiguous',
        'active-session-ambiguous', 'active-session-unavailable', 'identity-references-unavailable',
        'membership-references-unavailable-or-ambiguous', 'account-email-unavailable', 'account-email-conflict',
        'intended-account-email-mismatch', 'intended-workspace-reference-mismatch', 'workspace-presentation-unsafe',
        'workspace-presentation-conflict', 'explicit-private-observation-required', 'exact-terminal-failure-required',
        'observation-predecessor-already-claimed',
        'metadata-collection-unavailable', 'fresh-receipt-unavailable', 'private-display-incomplete-no-proposal'}
    if reason not in allowed:
        reason = 'metadata-collection-unavailable'
    error = EOSValidationError('Declared intent refused: ' + reason, 'denied')
    error.intent_reason = reason
    return error


def safe_text(value, maximum):
    return (type(value) is str and 0 < len(value) <= maximum and value == value.strip() and
            not any(unicodedata.category(c).startswith('C') or
                    unicodedata.category(c) in {'Zl', 'Zp'} for c in value))


class PredeclaredIntent:
    """Private local operator assertion, not proof of its external acquisition route."""

    __slots__ = ('_email', '_workspace', '_origin', '_acknowledged')

    def __init__(self, email, workspace_id, *, origin, acknowledged=False):
        self._email, self._workspace = email, workspace_id
        self._origin, self._acknowledged = origin, acknowledged
        self.validate()

    def validate(self):
        if self._origin != ORIGIN or self._acknowledged is not True:
            raise refusal('independent-prior-knowledge-not-acknowledged')
        if (not safe_text(self._email, 320) or self._email.count('@') != 1 or
                any(c.isspace() for c in self._email) or
                not all(self._email.split('@'))):
            raise refusal('intended-account-email-unavailable')
        if (not safe_text(self._workspace, 2048) or
                self._workspace.casefold() in {'unknown', 'unavailable', 'none', 'n/a', 'not known'} or
                self._workspace.startswith(('snapshot:', 'sha256:', 'proposal:'))):
            raise refusal('independently-known-native-workspace-id-unavailable')

    def discard(self):
        self._email = self._workspace = None
        self._origin = None
        self._acknowledged = False


def match_intent(before, sessions, after, profile_id, declaration):
    declaration.validate()
    try:
        identity = observed_identity(before, sessions, after, profile_id).as_dict()
    except EOSValidationError as exc:
        reasons = {
            'Account changed or authenticated provider unavailable': 'account-metadata-drift-or-unavailable',
            'Selected native workspace differs': 'selected-workspace-conflict',
            'Selected workspace membership unavailable': 'selected-membership-unavailable-or-ambiguous',
            'Ambiguous native session selection': 'active-session-ambiguous',
            'Native session selection unavailable': 'active-session-unavailable',
        }
        raise refusal(reasons.get(str(exc), 'identity-references-unavailable')) from None
    active = next(s for s in sessions['sessions'] if s['sessionId'] == sessions['activeSessionId'])
    tenant = before['workspaceRouting']['chatgptAccountId']
    memberships = active['workspaces']
    references = [w.get('accountId') if type(w) is dict else None for w in memberships]
    if (any(not safe_text(ref, 2048) for ref in references) or
            len(set(references)) != len(references)):
        raise refusal('membership-references-unavailable-or-ambiguous')
    emails = [value for value in (before['account'].get('email'), active.get('email')) if value is not None]
    if not emails or any(not safe_text(value, 320) or value.count('@') != 1 for value in emails):
        raise refusal('account-email-unavailable')
    if len(set(emails)) != 1:
        raise refusal('account-email-conflict')
    if emails[0] != declaration._email:
        raise refusal('intended-account-email-mismatch')
    if tenant != declaration._workspace:
        raise refusal('intended-workspace-reference-mismatch')
    workspace = next(w for w in memberships if w['accountId'] == tenant)
    names = [value for value in (before['account'].get('workspaceName'), workspace.get('name')) if value is not None]
    if any(not safe_text(value, 320) for value in names):
        raise refusal('workspace-presentation-unsafe')
    if len(set(names)) > 1:
        raise refusal('workspace-presentation-conflict')
    # These values only reach the controlling terminal and are explicitly discarded.
    return identity, {'account': emails[0], 'workspace_reference': tenant,
                      'workspace': names[0] if names else None}
