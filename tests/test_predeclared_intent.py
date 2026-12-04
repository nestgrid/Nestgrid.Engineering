"""Supported nullable cache shapes and explicit operator-asserted intent, offline."""
import copy
import unittest

from eos.core.errors import EOSValidationError
from eos.runtime.adapters.codex_predeclared_intent import PredeclaredIntent, ORIGIN, match_intent
from eos.runtime.provider_intent_confirmation import historical_comparison
from tests import test_provider_identity as identity_tests


class PredeclaredIntentTests(unittest.TestCase):
    def setUp(self):
        source = identity_tests.ProviderIdentityTests()
        source.subject = 'native-user-a'
        self.before = source.account()
        self.sessions = source.sessions()
        # Exact supported cache-only projection: names/kinds/displayName nullable.
        for session in self.sessions['sessions']:
            session['displayName'] = None
            for workspace in session['workspaces']:
                workspace.update(name=None, kind=None)

    def declaration(self, email='never-export@example.invalid', workspace='workspace-a', **changes):
        return PredeclaredIntent(email, workspace, origin=changes.get('origin', ORIGIN),
                                 acknowledged=changes.get('acknowledged', True))

    def match(self, before=None, sessions=None, after=None, declaration=None):
        before = self.before if before is None else before
        return match_intent(before, self.sessions if sessions is None else sessions,
                            copy.deepcopy(before) if after is None else after, 'profile',
                            declaration or self.declaration())

    def test_nullable_and_omitted_optional_names_pass_with_exact_intent(self):
        for omit in (False, True):
            sessions = copy.deepcopy(self.sessions)
            if omit:
                sessions['sessions'][1].pop('displayName')
                sessions['sessions'][1]['workspaces'][0].pop('name')
            identity, private = self.match(sessions=sessions)
            self.assertIsNone(private['workspace'])
            self.assertEqual(private['workspace_reference'], 'workspace-a')
            self.assertNotIn('workspace-a', str(identity))

    def test_pure_hex_native_references_are_valid_strings(self):
        for size in (32, 40, 64):
            ref = 'a' * size
            before, sessions = copy.deepcopy(self.before), copy.deepcopy(self.sessions)
            before['workspaceRouting']['chatgptAccountId'] = ref
            sessions['sessions'][1]['selectedWorkspaceAccountId'] = ref
            sessions['sessions'][1]['workspaces'][0]['accountId'] = ref
            self.match(before, sessions, declaration=self.declaration(workspace=ref))

    def test_absent_unknown_eos_prefixed_or_untrusted_anchor_refuses(self):
        for workspace in ('', None, 'unknown', 'unavailable', 'sha256:' + 'a'*64, 'snapshot:old', 'proposal:old'):
            with self.subTest(workspace=workspace), self.assertRaises(EOSValidationError):
                self.declaration(workspace=workspace)
        for changes in ({'origin':'newly-displayed'}, {'origin':'unknown'}, {'acknowledged':False}, {'acknowledged':1}):
            with self.subTest(changes=changes), self.assertRaises(EOSValidationError):
                self.declaration(**changes)
        for email in ('', None, 'unknown', 'someone@', ' @example.invalid', 'raw\nvalue@example.invalid'):
            with self.assertRaises(EOSValidationError):
                self.declaration(email=email)

    def test_missing_conflicting_and_mismatched_email_refuse(self):
        for case in ('missing','conflict','mismatch','display-only'):
            before, sessions = copy.deepcopy(self.before), copy.deepcopy(self.sessions)
            if case in {'missing','display-only'}:
                before['account']['email'] = None
            if case == 'display-only': sessions['sessions'][1]['displayName'] = 'never-export@example.invalid'
            if case == 'conflict': sessions['sessions'][1]['email'] = 'other@example.invalid'
            declaration = self.declaration(email='other@example.invalid') if case == 'mismatch' else self.declaration()
            with self.subTest(case=case), self.assertRaises(EOSValidationError) as caught:
                self.match(before, sessions, declaration=declaration)
            self.assertNotIn('@example.invalid', str(caught.exception))

    def test_session_email_can_supply_exact_match_without_display_name(self):
        self.before['account']['email'] = None
        self.sessions['sessions'][1]['email'] = 'never-export@example.invalid'
        self.match()

    def test_structural_guards_and_selected_membership_ambiguity(self):
        for case in ('missing-user','missing-routing','selection','active','duplicate-session','duplicate-membership',
                     'missing-membership-id','other-only','missing-active','wrong-declaration'):
            before, sessions = copy.deepcopy(self.before), copy.deepcopy(self.sessions)
            current = sessions['sessions'][1]
            if case == 'missing-user': current['userId'] = None
            if case == 'missing-routing': before['workspaceRouting']['chatgptAccountId'] = None
            if case == 'selection': current['selectedWorkspaceAccountId'] = 'other'
            if case == 'active': sessions['sessions'][0]['isActive'] = True
            if case == 'duplicate-session': sessions['sessions'].append(copy.deepcopy(current))
            if case == 'duplicate-membership': current['workspaces'].append(copy.deepcopy(current['workspaces'][0]))
            if case == 'missing-membership-id': current['workspaces'].append({'name':'not identity'})
            if case == 'other-only': current['workspaces'] = [{'accountId':'other','kind':'personal'}]
            if case == 'missing-active': sessions['activeSessionId'] = None
            declaration = self.declaration(workspace='other') if case == 'wrong-declaration' else self.declaration()
            with self.subTest(case=case), self.assertRaises(EOSValidationError):
                self.match(before, sessions, declaration=declaration)

    def test_account_drift_refuses_and_does_not_infer_authentication_failure(self):
        after = copy.deepcopy(self.before)
        after['account']['email'] = 'changed@example.invalid'
        with self.assertRaises(EOSValidationError) as caught:
            self.match(after=after)
        self.assertEqual(caught.exception.intent_reason, 'account-metadata-drift-or-unavailable')

    def test_present_unsafe_or_conflicting_names_cannot_imply_recognition(self):
        for name in ('unsafe\x1bname', '', 'Different name'):
            before, sessions = copy.deepcopy(self.before), copy.deepcopy(self.sessions)
            before['account']['workspaceName'] = 'Expected name'
            sessions['sessions'][1]['workspaces'][0]['name'] = name
            with self.assertRaises(EOSValidationError): self.match(before, sessions)

    def test_historical_comparison_is_sanitised_and_never_an_intent_baseline(self):
        identity, _ = self.match()
        changed = {**identity, 'subject_sha256':'0'*64}
        self.assertEqual(historical_comparison(identity, identity), 'matched')
        self.assertEqual(historical_comparison(changed, identity), 'different')
        for absent in (None, {}, {'private':'unretained'}):
            self.assertEqual(historical_comparison(absent, identity), 'not-available')
        self.assertNotIn('never-export', repr(self.declaration()))
