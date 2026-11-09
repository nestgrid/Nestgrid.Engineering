"""Provider-free Pro evidence fixtures using only synthetic private values."""
from copy import deepcopy
from dataclasses import replace
import json
import traceback
import unittest

from eos.core.errors import EOSValidationError
from eos.runtime.adapters.codex_account_identity import observed_identity
from eos.runtime.adapters.codex_pro_login_evidence import (
    ProLoginInput, RECOGNITION_ACKNOWLEDGEMENT, check_pro_login_evidence,
)


class ProLoginEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.connection = object()
        self.profile_id = 'private-profile'
        self.email = 'private-account@example.invalid'
        self.workspace_label = 'Private workspace label'
        self.login_id = 'private-login'
        self.url = 'https://example.invalid/private-login-url'
        self.token = 'private-token'
        self.recognition = self.record('private-operator-recognition', {
            'intended_email': self.email,
            'intended_workspace': self.workspace_label,
            'acknowledgement': RECOGNITION_ACKNOWLEDGEMENT,
        })
        self.before = {'requiresOpenaiAuth': True, 'account': {'type': 'chatgpt', 'email': self.email},
                       'workspaceRouting': {'chatgptAccountId': 'private-workspace-id',
                                            'backendOrigin': 'https://chatgpt.com',
                                            'accountRoutingOverride': 'NO_CONSTRAINT'}}
        self.active = {'sessionId': 'private-session', 'isActive': True, 'userId': 'private-user',
                       'email': self.email, 'selectedWorkspaceAccountId': 'private-workspace-id',
                       'workspaces': [{'accountId': 'private-workspace-id'}, {'accountId': 'other-workspace'}]}
        self.sessions = {'activeSessionId': 'private-session', 'sessions': [self.active]}
        self.after = deepcopy(self.before)
        self.start = {'type': 'chatgpt', 'loginId': self.login_id, 'authUrl': self.url}
        self.completion = {'loginId': self.login_id, 'success': True, 'error': None}
        self.native = [self.record(kind, payload) for kind, payload in (
            ('account/login/start', self.start), ('account/login/completed', self.completion),
            ('account/read', self.before), ('accountSession/list', self.sessions), ('account/read', self.after),
        )]

    def record(self, kind, payload):
        return ProLoginInput(self.connection, self.profile_id, kind, payload)

    def check(self, **overrides):
        return check_pro_login_evidence(**{
            'connection': self.connection, 'profile_id': self.profile_id,
            'operator_recognition': self.recognition, 'native_evidence': self.native, **overrides,
        })

    def assert_private(self, text):
        for value in (self.profile_id, self.email, self.workspace_label, self.login_id,
                      self.url, self.token, 'private-workspace-id', 'private-user', 'private-session'):
            self.assertNotIn(value, text)

    def test_matches_opaque_same_profile_identity_with_optional_labels_absent(self):
        self.assertEqual(self.check(), {
            'identity': observed_identity(self.before, self.sessions, self.after, self.profile_id).as_dict(),
            'evidence_scope': 'same-connection-login-and-metadata',
            'execution_credential_continuity': 'not-established',
            'control_verification_complete': False,
            'genuine_dispatch_enabled': False,
        })

    def test_raw_details_and_claimed_capabilities_are_excluded(self):
        self.start.update(token=self.token, genuine_dispatch_enabled=True)
        self.completion.update(control_verification_complete=True, execution_credential_continuity='established')
        self.active['workspaces'][0]['name'] = self.workspace_label
        result = self.check()
        self.assertIs(result['genuine_dispatch_enabled'], False)
        self.assertIs(result['control_verification_complete'], False)
        self.assertEqual(result['execution_credential_continuity'], 'not-established')
        self.assert_private(json.dumps(result) + repr(self.recognition) + repr(self.native))

    def test_recognition_cannot_be_inferred_from_provider_or_boolean(self):
        self.start.update(self.recognition.payload)
        for recognition in (None, True, self.recognition.payload, self.native[0]):
            with self.subTest(kind=type(recognition)), self.assertRaisesRegex(EOSValidationError, 'recognition is required'):
                self.check(operator_recognition=recognition)

    def test_private_declaration_requires_email_workspace_and_deliberate_acknowledgement(self):
        for field, value in (('intended_email', '@example.invalid'), ('intended_email', ''),
                             ('intended_workspace', None), ('intended_workspace', ' '),
                             ('acknowledgement', None), ('acknowledgement', True)):
            with self.subTest(field=field, value=value), self.assertRaises(EOSValidationError):
                self.check(operator_recognition=replace(self.recognition, payload={
                    **self.recognition.payload, field: value,
                }))

    def test_all_inputs_must_share_the_claimed_connection_and_profile(self):
        for changes in ({'connection': object()}, {'profile_id': 'other-profile'}):
            with self.assertRaisesRegex(EOSValidationError, 'outside the claimed connection and profile'):
                self.check(operator_recognition=replace(self.recognition, **changes))
            for index in range(len(self.native)):
                inputs = self.native.copy()
                inputs[index] = replace(inputs[index], **changes)
                with self.subTest(index=index, field=next(iter(changes))), self.assertRaisesRegex(
                        EOSValidationError, 'outside the claimed connection and profile'):
                    self.check(native_evidence=inputs)

    def test_missing_invalid_or_unclaimed_scope_is_refused(self):
        for scope in ({'connection': None}, {'connection': 'private-connection'}, {'profile_id': ''}):
            with self.subTest(scope=scope), self.assertRaisesRegex(EOSValidationError, 'claimed connection and profile'):
                self.check(**scope)

    def test_missing_duplicate_reordered_and_wrong_method_evidence_is_refused(self):
        start, completion, before, sessions, after = self.native
        for inputs in ([start, before, sessions, after], [start, start, completion, before, sessions, after],
                       [start, completion, completion, before, sessions, after],
                       [start, completion, before, sessions, after, replace(completion, payload={'loginId': 'other'})],
                       [completion, start, before, sessions, after], [start, before, sessions, after, completion],
                       [start, replace(completion, kind='account/updated'), before, sessions, after]):
            with self.assertRaisesRegex(EOSValidationError, 'sequence is incomplete or ambiguous'):
                self.check(native_evidence=inputs)

    def test_start_requires_browser_mode_and_nonempty_native_id(self):
        invalid = [{'type': 'chatgpt'}]
        invalid.extend({**self.start, 'loginId': value} for value in (None, '', ' ', 1, 'line\nbreak'))
        invalid.extend({**self.start, 'type': mode} for mode in ('chatgptDeviceCode', 'chatgptAuthTokens'))
        for payload in invalid:
            with self.subTest(payload=payload), self.assertRaisesRegex(
                    EOSValidationError, 'login identifier is unavailable'):
                self.check(native_evidence=[replace(self.native[0], payload=payload), *self.native[1:]])

    def test_completion_requires_exact_nonempty_id(self):
        invalid = [{'success': True}]
        invalid.extend({**self.completion, 'loginId': value}
                       for value in (None, '', 1, 'other', self.login_id.upper(), self.login_id + ' '))
        for completion in invalid:
            with self.subTest(completion=completion), self.assertRaisesRegex(EOSValidationError, 'does not match'):
                self.native[1] = self.record('account/login/completed', completion)
                self.check()

    def test_matching_id_without_unambiguous_success_is_refused(self):
        for fields in ({}, {'success': False}, {'success': 1}, {'success': 'true'},
                       {'success': True, 'error': self.token}):
            with self.subTest(fields=fields), self.assertRaisesRegex(EOSValidationError, 'unambiguous success') as caught:
                self.native[1] = self.record('account/login/completed', {'loginId': self.login_id, **fields})
                self.check()
            self.assert_private(str(caught.exception))

    def test_accepts_email_from_either_supported_source(self):
        self.active.pop('email')
        self.check()
        self.active['email'] = self.email
        self.before['account'].pop('email')
        self.after['account'].pop('email')
        self.check()

    def test_missing_conflicting_and_different_email_refused(self):
        for account_email, session_email in ((None, None), (self.email, 'other@example.invalid'),
                                             ('other@example.invalid', 'other@example.invalid'),
                                             (self.email, ''), (self.email, 1), (self.email.upper(), None)):
            with self.subTest(account_email=account_email, session_email=session_email), self.assertRaisesRegex(
                    EOSValidationError, 'does not agree with the private intended email'):
                self.before['account']['email'] = self.after['account']['email'] = account_email
                self.active['email'] = session_email
                self.check()

    def test_unstable_or_unsupported_metadata_is_refused(self):
        for change in ('account-drift', 'wrong-mode', 'wrong-backend', 'wrong-routing', 'inactive', 'two-active',
                       'missing-user', 'wrong-workspace', 'missing-membership', 'duplicate-membership'):
            with self.subTest(change=change):
                self.setUp()
                if change == 'account-drift':
                    self.after['account']['email'] = 'changed@example.invalid'
                elif change == 'wrong-mode':
                    self.before['account']['type'] = self.after['account']['type'] = 'apiKey'
                elif change == 'wrong-backend':
                    for read in (self.before, self.after):
                        read['workspaceRouting']['backendOrigin'] = 'https://chatgpt.com:' + self.token
                elif change == 'wrong-routing':
                    for read in (self.before, self.after):
                        read['workspaceRouting']['accountRoutingOverride'] = 'unsupported'
                elif change == 'inactive':
                    self.active['isActive'] = False
                elif change == 'two-active':
                    self.sessions['sessions'].append({**self.active, 'sessionId': 'other-session'})
                elif change == 'missing-user':
                    self.active.pop('userId')
                elif change == 'wrong-workspace':
                    self.active['selectedWorkspaceAccountId'] = 'other-workspace'
                elif change == 'missing-membership':
                    self.active['workspaces'].pop(0)
                else:
                    self.active['workspaces'].append({'accountId': 'private-workspace-id'})
                with self.assertRaisesRegex(EOSValidationError, 'Stable native account and workspace identity') as caught:
                    self.check()
                self.assertIsNone(caught.exception.__context__)
                self.assert_private(''.join(traceback.format_exception(caught.exception)))
