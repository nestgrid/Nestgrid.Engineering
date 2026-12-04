"""Disposable account labels only; never a real account or credential."""
import copy
import json
import unittest

from eos.core.errors import EOSValidationError
from eos.runtime.adapters.codex_account_identity import observed_identity
from eos.runtime.adapters.codex_account_recognition import recognition, failure_details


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
        for field in ('account', 'workspace', 'both'):
            for absent in (False, True):
                with self.subTest(field=field, omitted=absent):
                    before, sessions, after = self.metadata()
                    if field in ('account', 'both'):
                        before['account']['email'] = after['account']['email'] = None
                        sessions['sessions'][1].update(email=None, displayName=None)
                        if absent:
                            sessions['sessions'][1].pop('email'); sessions['sessions'][1].pop('displayName')
                    if field in ('workspace', 'both'):
                        before['account']['workspaceName'] = after['account']['workspaceName'] = None
                        sessions['sessions'][1]['workspaces'][1].update(name=None, kind='personal')
                        if absent:
                            before['account'].pop('workspaceName'); after['account'].pop('workspaceName')
                            sessions['sessions'][1]['workspaces'][1].pop('name')
                    with self.assertRaisesRegex(EOSValidationError, 'did not supply sufficient') as caught:
                        recognition(before, sessions, after, 'p')
                    expected = 'account-and-workspace-labels' if field == 'both' else field + '-label'
                    diagnostic = caught.exception.recognition_diagnostic
                    self.assertEqual(diagnostic, {'criterion': expected, 'identity_reference_check': 'passed-structural',
                        'historical_reference_comparison': 'not-performed', 'local_display': 'not-reached'})
                    self.assertNotIn('selected@example', json.dumps(diagnostic))

    def test_supported_single_label_sources_work_without_other_optional_display_fields(self):
        for account_source in ('account-email', 'session-email', 'session-name'):
            for workspace_source in ('account-name', 'membership-name'):
                before, sessions, after = self.metadata()
                before['account']['email'] = after['account']['email'] = None
                before['account'].pop('workspaceName'); after['account'].pop('workspaceName')
                active = sessions['sessions'][1]
                active.pop('email'); active.pop('displayName')
                active['workspaces'][1].pop('name')
                if account_source == 'account-email':
                    before['account']['email'] = after['account']['email'] = 'source@example.invalid'
                elif account_source == 'session-email':
                    active['email'] = 'source@example.invalid'
                else:
                    active['displayName'] = 'Source name'
                if workspace_source == 'account-name':
                    before['account']['workspaceName'] = after['account']['workspaceName'] = 'Workspace source'
                else:
                    active['workspaces'][1]['name'] = 'Workspace source'
                identity, labels = recognition(before, sessions, after, 'p')
                self.assertEqual(labels['workspace'], 'Workspace source')
                self.assertEqual(labels['account'], 'Source name' if account_source == 'session-name' else 'source@example.invalid')
                self.assertEqual(identity, observed_identity(before, sessions, after, 'p').as_dict())

    def test_failure_details_refuse_extra_raw_values_wrong_types_and_false_auth_claims(self):
        good = {'criterion': 'workspace-label', 'identity_reference_check': 'passed-structural',
                'historical_reference_comparison': 'not-performed', 'local_display': 'not-reached'}
        self.assertEqual(failure_details(good), good)
        for value in (None, [], {**good, 'raw': 'PRIVATE'}, {**good, 'criterion': {}},
                      {**good, 'criterion': 'PRIVATE'}, {**good, 'identity_reference_check': 'authenticated'},
                      {**good, 'historical_reference_comparison': 'matched'}, {**good, 'local_display': True}):
            self.assertIsNone(failure_details(value))

    def test_pinned_cached_session_list_does_not_supply_workspace_or_display_name(self):
        before, sessions, after = self.metadata()
        active = sessions['sessions'][1]
        active.update(email='selected@example.invalid', displayName=None)
        active['workspaces'][1].update(name=None, kind=None)
        # The separate account/read routing-name source can still suffice.
        self.assertEqual(recognition(before, sessions, after, 'p')[1],
                         {'account': 'selected@example.invalid', 'workspace': 'Selected workspace'})
        # Valid references plus absent routing name are a presentation limitation.
        before['account']['workspaceName'] = after['account']['workspaceName'] = None
        with self.assertRaises(EOSValidationError) as caught:
            recognition(before, sessions, after, 'p')
        self.assertEqual(caught.exception.recognition_diagnostic['criterion'], 'workspace-label')
        self.assertEqual(caught.exception.recognition_diagnostic['identity_reference_check'], 'passed-structural')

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
            with self.assertRaises(EOSValidationError) as caught:
                recognition(before, sessions, after, 'p')
            self.assertEqual(caught.exception.recognition_diagnostic['criterion'], 'identity-references')
            self.assertEqual(caught.exception.recognition_diagnostic['identity_reference_check'], 'not-established')
