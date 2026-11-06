"""Disposable account labels only; never a real account or credential."""
import copy
import json
import unittest

from eos.core.errors import EOSValidationError
from eos.runtime.adapters.codex_account_identity import observed_identity
from eos.runtime.adapters.codex_account_recognition import recognition


class AccountRecognitionTests(unittest.TestCase):
    def metadata(self):
        account = {'requiresOpenaiAuth': True,
                   'account': {'type': 'chatgpt', 'email': 'selected@example.invalid', 'workspaceName': 'Selected workspace'},
                   'workspaceRouting': {'chatgptAccountId': 'workspace-a', 'backendOrigin': 'https://chatgpt.com',
                                        'accountRoutingOverride': 'NO_CONSTRAINT'}}
        sessions = {'activeSessionId': 'selected', 'sessions': [
            {'sessionId': 'other', 'isActive': False, 'userId': 'other-user',
             'email': 'other@example.invalid', 'workspaces': []},
            {'sessionId': 'selected', 'isActive': True, 'userId': 'user-a', 'email': 'selected@example.invalid',
             'displayName': 'Not required', 'selectedWorkspaceAccountId': 'workspace-a',
             'workspaces': [{'accountId': 'other', 'name': 'Other workspace'},
                            {'accountId': 'workspace-a', 'name': 'Selected workspace'}]}]}
        return account, sessions, copy.deepcopy(account)

    def test_labels_and_references_come_from_same_selected_metadata(self):
        before, sessions, after = self.metadata()
        identity, labels = recognition(before, sessions, after, 'profile')
        self.assertEqual(identity, observed_identity(before, sessions, after, 'profile').as_dict())
        self.assertEqual(labels, {'account': 'selected@example.invalid', 'workspace': 'Selected workspace'})
        self.assertNotIn('other@example', json.dumps(labels))
        self.assertNotIn('Not required', json.dumps(labels))

    def test_only_supported_available_labels_are_used(self):
        before, sessions, after = self.metadata()
        before['account']['email'] = after['account']['email'] = None
        before['account']['workspaceName'] = after['account']['workspaceName'] = None
        self.assertEqual(recognition(before, sessions, after, 'p')[1]['account'], 'selected@example.invalid')
        sessions['sessions'][1]['email'] = None
        self.assertEqual(recognition(before, sessions, after, 'p')[1]['account'], 'Not required')

    def test_missing_labels_are_explicit_limitation_not_invented_correspondence(self):
        for field in ('account', 'workspace'):
            before, sessions, after = self.metadata()
            if field == 'account':
                before['account']['email'] = after['account']['email'] = None
                sessions['sessions'][1].update(email=None, displayName=None)
            else:
                before['account']['workspaceName'] = after['account']['workspaceName'] = None
                sessions['sessions'][1]['workspaces'][1].update(name=None, kind='personal')
            with self.assertRaisesRegex(EOSValidationError, 'did not supply sufficient'):
                recognition(before, sessions, after, 'p')

    def test_conflicting_or_unsafe_labels_never_appear_in_errors(self):
        for value in ('OTHER_PRIVATE', 'PRIVATE\nLABEL', '\x1b[2JPRIVATE', 'PRIVATE\u202eLABEL', 'x' * 321, 3):
            before, sessions, after = self.metadata()
            sessions['sessions'][1]['email'] = value
            with self.assertRaises(EOSValidationError) as caught:
                recognition(before, sessions, after, 'p')
            self.assertNotIn('PRIVATE', str(caught.exception))
        before, sessions, after = self.metadata()
        sessions['sessions'][1]['workspaces'][1]['name'] = 'PRIVATE_OTHER_WORKSPACE'
        with self.assertRaisesRegex(EOSValidationError, 'workspace recognition labels disagree') as caught:
            recognition(before, sessions, after, 'p')
        self.assertNotIn('PRIVATE', str(caught.exception))

    def test_identity_selection_checks_precede_labels(self):
        for kind in ('drift', 'ambiguous', 'workspace'):
            before, sessions, after = self.metadata()
            if kind == 'drift':
                after['account']['email'] = 'drift@example.invalid'
            elif kind == 'ambiguous':
                sessions['sessions'][0]['isActive'] = True
            else:
                sessions['sessions'][1]['selectedWorkspaceAccountId'] = 'other'
            with self.assertRaises(EOSValidationError):
                recognition(before, sessions, after, 'p')
