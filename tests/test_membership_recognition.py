"""Hydrated selected-workspace recognition and explicit failure-bound continuation."""
import copy
import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.runtime.adapters.codex_recognition_probe import CodexRecognitionProbe
from eos.runtime.provider_recognition import recognise
from eos.interfaces.cli import main
from tests import test_provider_recognition as recognition_tests


class MembershipRecognitionTests(unittest.TestCase):
    def oracle(self, mode='complete'):
        f = recognition_tests.recognition_fixture()
        f.mode = mode
        f.setUp()
        self.addCleanup(f.doCleanups)
        state = f.observe(f.prepare())
        return f, state

    def seed_failure(self, f, state):
        with patch.object(f.profiles.probe, 'observe', side_effect=EOSValidationError('closed prior failure', 'unavailable')):
            with self.assertRaises(EOSValidationError):
                f.observe(state)
        return f.profiles.status('test')

    def invoke(self, f, original, failure=None, **kwargs):
        self.displayed = []
        args = dict(expected_generation=f.service.ledger.work('test')['generation'],
                    runtime_revision=original['runtime_revision'],
                    previous_observation_id=original['latest_observation']['observation_id'],
                    previous_failure_id=failure['latest_failure']['observation_id'] if failure else None,
                    display=lambda labels, receipt: self.displayed.append((labels, receipt)), confirm=True)
        args.update(kwargs)
        return recognise(f.service, 'test', original['profile_id'], **args)

    def test_exact_current_failure_is_new_admission_not_replay_or_reconciliation(self):
        f, state = self.oracle()
        failure = self.seed_failure(f, state)
        generation = f.service.ledger.work('test')['generation']
        prefix = copy.deepcopy(f.service.export('test')['events'])
        result = self.invoke(f, state, failure)
        self.assertEqual(result['previous_failure_id'], failure['latest_failure']['observation_id'])
        self.assertEqual(result['proposal']['expected_current_generation'], generation + 2)
        self.assertNotEqual(result['proposal']['observation_id'], failure['latest_failure']['observation_id'])
        self.assertEqual(f.service.export('test')['events'][:len(prefix)], prefix)
        self.assertIsNone(f.profiles.status('test')['expected_identity'])
        self.assertEqual(self.displayed[0][0]['workspace'], 'display-only')
        with patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError):
                self.invoke(f, state, failure, expected_generation=generation)
            launch.assert_not_called()

    def test_failure_id_and_generation_are_both_required_and_stale_values_refuse(self):
        f, state = self.oracle(); failure = self.seed_failure(f, state)
        generation = f.service.ledger.work('test')['generation']
        before = copy.deepcopy(f.service.export('test'))
        for args in ({'previous_failure_id':None}, {'previous_failure_id':'different'},
                     {'previous_failure_id':[]}, {'expected_generation':generation-1},
                     {'expected_generation':True}, {'expected_generation':None},
                     {'previous_observation_id':'different'}, {'runtime_revision':'different'}, {'confirm':False}):
            with self.subTest(args=args), patch('subprocess.Popen') as launch:
                with self.assertRaises(EOSValidationError): self.invoke(f, state, failure, **args)
                launch.assert_not_called()
                self.assertEqual(f.service.export('test'), before)

    def test_failure_predecessor_does_not_replace_successful_predecessor(self):
        f, state = self.oracle()
        with patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError): self.invoke(f, state, previous_failure_id='not-a-failure')
            launch.assert_not_called()

    def test_operation_lock_spans_failed_predecessor_admission_and_refresh(self):
        f, state = self.oracle(); failure = self.seed_failure(f, state)
        original = CodexRecognitionProbe.observe
        def check(probe, *args, **kwargs):
            with self.assertRaisesRegex(EOSValidationError, 'Another provider operation'):
                with f.profiles._operation_lock(): self.fail('Lease must be held')
            return original(probe, *args, **kwargs)
        with patch.object(CodexRecognitionProbe, 'observe', check): self.invoke(f, state, failure)

    def test_selected_membership_is_matched_by_id_not_position_or_another_name(self):
        f, state = self.oracle('membership-order'); failure = self.seed_failure(f, state)
        result = self.invoke(f, state, failure)
        self.assertEqual(self.displayed[0][0]['workspace'], 'Selected fixture workspace')
        self.assertNotIn('FOREIGN_NAME', json.dumps(result))
        self.assertEqual(result['proposal']['identity'], state['latest_observation']['identity'])

    def test_refresh_failures_are_closed_precise_and_do_not_retry(self):
        cases = {'membership-failed':'membership-lookup-failed', 'membership-timeout':'membership-lookup-timeout',
                 'membership-context-changed':'selected-context-changed',
                 'membership-unknown-error':'provider-rejected-refresh', 'membership-event':'auth-notification-refused'}
        for mode, reason in cases.items():
            with self.subTest(mode=mode):
                f, state = self.oracle(mode); failure = self.seed_failure(f, state)
                before = len(f.service.export('test')['events'])
                generation = f.service.ledger.work('test')['generation']
                with self.assertRaises(EOSValidationError) as caught: self.invoke(f, state, failure)
                self.assertEqual(caught.exception.recognition_diagnostic['criterion'], 'workspace-membership-refresh')
                self.assertEqual(caught.exception.recognition_diagnostic['reason'], reason)
                self.assertEqual(self.displayed, [])
                self.assertEqual(len(f.service.export('test')['events']), before+2)
                self.assertEqual(f.service.ledger.work('test')['generation'], generation+1)
                self.assertIsNone(f.profiles.status('test')['expected_identity'])
                with patch('subprocess.Popen') as launch:
                    with self.assertRaises(EOSValidationError):
                        self.invoke(f, state, failure, expected_generation=generation)
                    launch.assert_not_called()
                self.assertNotIn('RAW_SECRET', str(caught.exception))

    def test_missing_or_conflicting_selected_references_never_release_other_memberships(self):
        for mode, reason in (('membership-other-only','selected-membership-unavailable'),
                             ('membership-duplicate','selected-membership-unavailable'),
                             ('membership-drift','account-metadata-changed')):
            with self.subTest(mode=mode):
                f, state = self.oracle(mode); failure = self.seed_failure(f, state)
                with self.assertRaises(EOSValidationError) as caught: self.invoke(f, state, failure)
                self.assertEqual(caught.exception.recognition_diagnostic['criterion'], 'identity-references')
                self.assertEqual(caught.exception.recognition_diagnostic['reason'], reason)
                self.assertEqual(self.displayed, [])

    def test_hydration_does_not_invent_missing_labels_or_use_foreign_names(self):
        for mode, criterion in (('membership-missing-name','workspace-label'),
                                ('membership-foreign-name','workspace-label'),
                                ('membership-account-missing','account-label'),
                                ('membership-both-missing','account-and-workspace-labels')):
            with self.subTest(mode=mode):
                f, state = self.oracle(mode); failure = self.seed_failure(f, state)
                with self.assertRaises(EOSValidationError) as caught: self.invoke(f, state, failure)
                self.assertEqual(caught.exception.recognition_diagnostic['criterion'], criterion)
                self.assertEqual(self.displayed, [])
                self.assertNotIn('FOREIGN_NAME', json.dumps(f.service.export('test')))

    def test_direct_refresh_request_and_deadline_are_bound_without_fallback(self):
        f = recognition_tests.recognition_fixture();f.workspace_refresh_values=(True,);f.mode='membership-hang'
        f.setUp();self.addCleanup(f.doCleanups)
        state=f.prepare();profile,cfg=f.profiles._profile('test');probe=CodexRecognitionProbe()
        with self.assertRaises(EOSValidationError): probe.observe(profile,cfg,revalidate=lambda:None,timeout=.3)
        self.assertEqual(probe.recognition_diagnostic['criterion'], 'workspace-membership-refresh')
        self.assertEqual(probe.recognition_diagnostic['reason'], 'deadline')
        self.assertIsNone(probe._recognition)

    def test_cli_binds_failure_parameter_and_returns_no_personal_labels(self):
        f,state=self.oracle();failure=self.seed_failure(f,state)
        generation=f.service.ledger.work('test')['generation']
        args=['provider-recognise','--root',str(f.f.root),'--initiative','test','--state-dir',str(f.f.state),
              '--profile-id',state['profile_id'],'--expected-generation',str(generation),
              '--runtime-revision',state['runtime_revision'],
              '--previous-observation-id',state['latest_observation']['observation_id'],
              '--previous-failure-id',failure['latest_failure']['observation_id'],'--confirm','--json']
        out,err=io.StringIO(),io.StringIO()
        with patch('eos.interfaces.private_recognition_display.PrivateRecognitionDisplay'),redirect_stdout(out),redirect_stderr(err):
            self.assertEqual(main(args),0)
        result=json.loads(out.getvalue())
        self.assertEqual(result['previous_failure_id'],failure['latest_failure']['observation_id'])
        self.assertEqual(result['proposal']['expected_current_generation'],generation+2)
        self.assertFalse(result['proposal']['apply_authorised'])
        self.assertEqual(err.getvalue(),'')
        for label in ('never-export','display-only','RAW_STDERR'):
            self.assertNotIn(label,out.getvalue())

    def test_bound_or_uncertain_state_cannot_be_admitted_by_a_failure_id(self):
        f,state=self.oracle()
        f.profiles.bind('test',state['profile_id'],state['latest_observation']['observation_id'],confirm=True)
        failure=self.seed_failure(f,state)
        before=copy.deepcopy(f.service.export('test'))
        with patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError): self.invoke(f,state,failure)
            launch.assert_not_called()
        self.assertEqual(f.service.export('test'),before)
        f,state=self.oracle()
        generation=f.service.ledger.work('test')['generation']
        f.profiles._advance('test',generation,'provider-observation-started',
            {'observation_id':'uncertain-fixture-operation','profile_id':state['profile_id']})
        before=copy.deepcopy(f.service.export('test'))
        with patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError):
                self.invoke(f,state,previous_failure_id='uncertain-fixture-operation')
            launch.assert_not_called()
        self.assertEqual(f.service.export('test'),before)
