"""Recognition lifecycle with fixed local metadata oracles; no provider account."""
import copy
import hashlib
import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from eos.runtime.provider_recognition import recognise
from eos.runtime.adapters.codex_recognition_probe import CodexRecognitionProbe
from eos.interfaces.private_recognition_display import PrivateRecognitionDisplay
from eos.interfaces.cli import main
from tests import test_provider_identity as identity_tests


def recognition_fixture():
    fixture = identity_tests.ProviderIdentityTests()
    fixture.workspace_refresh_values = (False, True)
    return fixture


class ProviderRecognitionTests(unittest.TestCase):
    def setUp(self):
        self.f = recognition_fixture()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.state = self.f.observe(self.f.prepare())
        self.previous = copy.deepcopy(self.state['latest_observation'])
        self.generation = self.f.service.ledger.work('test')['generation']
        self.labels = []

    def run_recognition(self, **overrides):
        args = dict(expected_generation=self.generation, runtime_revision=self.state['runtime_revision'],
                    previous_observation_id=self.previous['observation_id'],
                    display=lambda labels, receipt: self.labels.append((labels, receipt)), confirm=True)
        args.update(overrides)
        return recognise(self.f.service, 'test', self.state['profile_id'], **args)

    def test_fresh_observation_and_private_labels_share_receipt_without_binding(self):
        output, error = io.StringIO(), io.StringIO()
        history = copy.deepcopy(self.f.service.export('test')['events'])
        with redirect_stdout(output), redirect_stderr(error):
            result = self.run_recognition()
        proposal = result['proposal']
        self.assertNotEqual(proposal['observation_id'], self.previous['observation_id'])
        self.assertEqual(proposal['expected_current_generation'], self.generation + 2)
        self.assertEqual(result['proposal_sha256'], digest(proposal))
        self.assertIn(result['proposal_sha256'], result['confirmation_text'])
        self.assertEqual(self.labels[0][0], {'account': 'never-export@example.invalid', 'workspace': 'display-only'})
        self.assertEqual(self.labels[0][1]['identity'], proposal['identity'])
        exported = self.f.service.export('test')
        self.assertEqual(exported['events'][:len(history)], history)
        self.assertEqual(len(exported['events']), len(history) + 2)
        self.assertEqual(exported['attempts'], [])
        self.assertIsNone(self.f.profiles.status('test')['expected_identity'])
        for text in (json.dumps(result), json.dumps(exported), output.getvalue(), error.getvalue()):
            for private in ('never-export', 'display-only', 'other-private-user', 'RAW_SECRET', 'RAW_STDERR'):
                self.assertNotIn(private, text)
        self.assertFalse(result['genuine_dispatch_enabled'])
        self.assertFalse(result['control_verification_complete'])
        self.assertFalse(proposal['apply_authorised'])
        self.assertFalse(proposal['confirmation_supplied'])

    def test_stale_prerequisites_and_unconfirmed_requests_refuse_before_intent(self):
        before = len(self.f.service.export('test')['events'])
        for args in ({'expected_generation': self.generation - 1}, {'expected_generation': True},
                     {'runtime_revision': 'changed'}, {'previous_observation_id': 'changed'}, {'confirm': False}):
            with self.subTest(args=args), patch('subprocess.Popen') as launch:
                with self.assertRaises(EOSValidationError):
                    self.run_recognition(**args)
                launch.assert_not_called()
                self.assertEqual(len(self.f.service.export('test')['events']), before)
        self.assertEqual(self.labels, [])

    def test_consumed_success_cannot_replay_prior_generation(self):
        self.run_recognition()
        with patch('subprocess.Popen') as launch:
            with self.assertRaisesRegex(EOSValidationError, 'prerequisites changed'):
                self.run_recognition()
            launch.assert_not_called()

    def test_display_failure_preserves_success_without_retry_or_binding(self):
        def fail(labels, receipt):
            raise EOSValidationError('Private display unavailable; do not retry', 'unavailable')
        with self.assertRaisesRegex(EOSValidationError, 'do not retry'):
            self.run_recognition(display=fail)
        state = self.f.profiles.status('test')
        self.assertNotEqual(state['latest_observation']['observation_id'], self.previous['observation_id'])
        self.assertIsNone(state['expected_identity'])
        self.assertEqual(state['latest_observation']['generation'], self.generation + 2)

    def test_probe_transient_labels_cannot_be_released_for_another_identity(self):
        probe = CodexRecognitionProbe()
        probe._recognition = (self.previous['identity'], {'account': 'private', 'workspace': 'private'})
        with self.assertRaises(EOSValidationError):
            probe.take_recognition({**self.previous['identity'], 'tenant_sha256': 'a' * 64})
        self.assertIsNone(probe._recognition)

    def test_observation_failure_and_interruption_are_journalled_without_display(self):
        with patch.object(CodexRecognitionProbe, 'observe', side_effect=EOSValidationError('closed failure', 'unavailable')):
            with self.assertRaises(EOSValidationError):
                self.run_recognition()
        state = self.f.profiles.status('test')
        self.assertEqual(state['state'], 'identity-unavailable')
        self.assertIsNone(state['expected_identity'])
        self.assertEqual(self.labels, [])
        with patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError):
                self.run_recognition()
            launch.assert_not_called()

    def test_interruption_records_failure_and_clears_transient_labels(self):
        probes = []
        def interrupt(probe, *args, **kwargs):
            probes.append(probe)
            probe._recognition = (self.previous['identity'], {'account': 'PRIVATE', 'workspace': 'PRIVATE'})
            raise KeyboardInterrupt()
        with patch.object(CodexRecognitionProbe, 'observe', interrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.run_recognition()
        self.assertIsNone(probes[0]._recognition)
        self.assertEqual(self.labels, [])
        self.assertEqual(self.f.profiles.status('test')['state'], 'identity-unavailable')
        self.assertNotIn('PRIVATE', json.dumps(self.f.service.export('test')))

    def test_new_account_is_not_forced_to_match_historical_opaque_tuple(self):
        def fresh(probe, profile, configuration, *, revalidate):
            revalidate()
            identity = {**self.previous['identity'], 'subject_sha256': 'a' * 64, 'tenant_sha256': 'b' * 64}
            probe._recognition = (identity, {'account': 'new@example.invalid', 'workspace': 'New workspace'})
            return {'identity': identity}
        with patch.object(CodexRecognitionProbe, 'observe', fresh):
            result = self.run_recognition()
        self.assertNotEqual(result['proposal']['identity'], self.previous['identity'])
        self.assertEqual(self.labels[0][0]['account'], 'new@example.invalid')
        self.assertEqual(self.previous, self.f.service.export('test')['events'][-3]['payload'])

    def test_additive_probe_retains_offline_qualification_refusal(self):
        from tests import test_provider_revisions as revision_tests
        f = revision_tests.ProviderRevisionTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        f.transition()
        f.profiles.probe = CodexRecognitionProbe()
        with patch('subprocess.Popen') as launch:
            with self.assertRaisesRegex(EOSValidationError, 'Offline qualification'):
                f.profiles.observe('test', f.profile['profile_id'], confirm=True)
            launch.assert_not_called()

    def test_recognition_transport_rejects_protocol_configuration_and_auth_failures(self):
        for mode in ('wrong-configuration', 'auth-change', 'malformed', 'error', 'late', 'missing-user'):
            with self.subTest(mode=mode):
                f = recognition_fixture()
                f.setUp()
                try:
                    f.mode = mode
                    f.write_helper()
                    sha = hashlib.sha256(f.helper.read_bytes()).hexdigest()
                    with patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256', sha):
                        state = f.prepare()
                        p, cfg = f.profiles._profile('test')
                        probe = CodexRecognitionProbe()
                        with self.assertRaises(EOSValidationError) as caught:
                            probe.observe(p, cfg, revalidate=lambda: None)
                        self.assertIsNone(probe._recognition)
                        for private in ('never-export', 'RAW_SECRET', 'RAW_STDERR'):
                            self.assertNotIn(private, str(caught.exception))
                finally:
                    f.doCleanups()

    def test_no_controlling_terminal_refuses_before_recognition(self):
        with patch('eos.interfaces.private_recognition_display.os.open', side_effect=OSError('PRIVATE')):
            with self.assertRaisesRegex(EOSValidationError, 'Private controlling terminal') as caught:
                with PrivateRecognitionDisplay():
                    self.fail('Must refuse')
            self.assertNotIn('PRIVATE', str(caught.exception))

    def test_private_display_uses_only_terminal_and_handles_partial_writes(self):
        chunks = []
        def write(fd, data):
            self.assertEqual(fd, 77)
            chunks.append(data[:7])
            return min(7, len(data))
        output, error = io.StringIO(), io.StringIO()
        with patch('eos.interfaces.private_recognition_display.os.open', return_value=77), \
                patch('eos.interfaces.private_recognition_display.os.isatty', return_value=True), \
                patch('eos.interfaces.private_recognition_display.os.close') as close, \
                patch('eos.interfaces.private_recognition_display.os.write', side_effect=write), \
                redirect_stdout(output), redirect_stderr(error):
            with PrivateRecognitionDisplay() as display:
                display({'account': 'local@example.invalid', 'workspace': 'Local private'}, self.previous)
            close.assert_called_once_with(77)
        self.assertIn(b'local@example.invalid', b''.join(chunks))
        self.assertEqual(output.getvalue() + error.getvalue(), '')

    def test_cli_captures_only_sanitised_proposal_and_opens_private_display_first(self):
        output, error = io.StringIO(), io.StringIO()
        args = ['provider-recognise', '--root', str(self.f.f.root), '--initiative', 'test',
                '--state-dir', str(self.f.f.state), '--profile-id', self.state['profile_id'],
                '--expected-generation', str(self.generation), '--runtime-revision', self.state['runtime_revision'],
                '--previous-observation-id', self.previous['observation_id'], '--confirm', '--json']
        with patch('eos.interfaces.private_recognition_display.PrivateRecognitionDisplay') as display, \
                redirect_stdout(output), redirect_stderr(error):
            display.return_value.__enter__.return_value = lambda labels, receipt: self.labels.append((labels, receipt))
            self.assertEqual(main(args), 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result['status'], 'recognition-observed-confirmation-pending')
        self.assertEqual(error.getvalue(), '')
        for private in ('never-export', 'display-only', 'RAW_STDERR'):
            self.assertNotIn(private, output.getvalue())
        self.assertEqual(len(self.labels), 1)

    def test_specific_label_limitation_is_closed_and_failed_observation_retained(self):
        def missing(probe, *args, **kwargs):
            probe.recognition_failure = 'insufficient-labels'
            error = EOSValidationError('PRIVATE RAW RESPONSE', 'unavailable')
            error.metadata_stage = 'identity'
            raise error
        with patch.object(CodexRecognitionProbe, 'observe', missing):
            with self.assertRaisesRegex(EOSValidationError, 'insufficient account/workspace') as caught:
                self.run_recognition()
        self.assertNotIn('PRIVATE', str(caught.exception))
        self.assertEqual(self.f.profiles.status('test')['state'], 'identity-unavailable')
        self.assertEqual(self.labels, [])
        self.assertNotIn('PRIVATE', json.dumps(self.f.service.export('test')))

    def test_existing_operation_lock_covers_preflight_and_native_observation(self):
        original = CodexRecognitionProbe.observe
        def checked(probe, *args, **kwargs):
            with self.assertRaisesRegex(EOSValidationError, 'Another provider operation'):
                with self.f.profiles._operation_lock():
                    self.fail('Lease must be exclusive')
            return original(probe, *args, **kwargs)
        with patch.object(CodexRecognitionProbe, 'observe', checked):
            self.run_recognition()

    def test_actual_nullable_response_shapes_reach_precise_sanitised_cli_diagnostics(self):
        for missing in ('account', 'workspace', 'both'):
            with self.subTest(missing=missing):
                f = recognition_fixture()
                original_account, original_sessions = f.account, f.sessions
                def account():
                    value = original_account()
                    if missing in ('account', 'both'):
                        value['account']['email'] = None
                    value['account']['workspaceName'] = None
                    return value
                def sessions():
                    value = original_sessions()
                    if missing in ('workspace', 'both'):
                        value['sessions'][1]['workspaces'][0]['name'] = None
                    return value
                f.account, f.sessions = account, sessions
                f.setUp()
                try:
                    state = f.observe(f.prepare())
                    previous = state['latest_observation']
                    generation = f.service.ledger.work('test')['generation']
                    args = ['provider-recognise', '--root', str(f.f.root), '--initiative', 'test',
                            '--state-dir', str(f.f.state), '--profile-id', state['profile_id'],
                            '--expected-generation', str(generation), '--runtime-revision', state['runtime_revision'],
                            '--previous-observation-id', previous['observation_id'], '--confirm', '--json']
                    out, err = io.StringIO(), io.StringIO()
                    with patch('eos.interfaces.private_recognition_display.PrivateRecognitionDisplay') as display, \
                            redirect_stdout(out), redirect_stderr(err):
                        self.assertEqual(main(args), 2)
                        display.return_value.__enter__.return_value.assert_not_called()
                    self.assertEqual(out.getvalue(), '')
                    error = json.loads(err.getvalue())
                    expected = 'account-and-workspace-labels' if missing == 'both' else missing + '-label'
                    self.assertEqual(error['recognition_diagnostic']['criterion'], expected)
                    self.assertEqual(error['recognition_diagnostic']['identity_reference_check'], 'passed-structural')
                    self.assertEqual(error['recognition_diagnostic']['historical_reference_comparison'], 'not-performed')
                    self.assertEqual(error['recognition_diagnostic']['local_display'], 'not-reached')
                    current = f.profiles.status('test')
                    self.assertEqual(current['latest_observation'], previous)
                    self.assertEqual(f.service.ledger.work('test')['generation'], generation + 1)
                    self.assertIsNone(current['expected_identity'])
                    for text in (err.getvalue(), json.dumps(f.service.export('test'))):
                        for private in ('never-export', 'display-only', 'RAW_STDERR'):
                            self.assertNotIn(private, text)
                finally:
                    f.doCleanups()
