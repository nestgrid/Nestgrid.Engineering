"""Fixed local stdio oracles and disposable ledgers only; no native/provider calls."""
import copy
import hashlib
import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, loads, digest
from eos.runtime.service import RuntimeService
from eos.runtime.adapters.codex_predeclared_intent import PredeclaredIntent, ORIGIN, ACKNOWLEDGEMENT
from eos.runtime.adapters.codex_intent_probe import CodexIntentProbe
from eos.runtime.provider_intent_confirmation import observe_declared_intent, confirm_intent_proposal
from eos.interfaces.cli import main
from eos.interfaces.private_intent_ui import PrivateIntentUI
from tests import test_provider_identity as identity_tests


class IntentConfirmationTests(unittest.TestCase):
    def setUp(self):
        self.f = identity_tests.ProviderIdentityTests()
        self.f.workspace_refresh_values = (False,)  # Fixed oracle rejects ANY refresh.
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.state = self.f.observe(self.f.prepare())
        self.previous = copy.deepcopy(self.state['latest_observation'])
        with patch.object(self.f.profiles.probe, 'observe', side_effect=EOSValidationError('synthetic prior failure')):
            with self.assertRaises(EOSValidationError): self.f.observe(self.state)
        self.state = self.f.profiles.status('test')
        self.generation = self.f.service.ledger.work('test')['generation']
        self.displayed = []

    def declaration(self):
        return PredeclaredIntent('never-export@example.invalid','workspace-a',origin=ORIGIN,acknowledged=True)

    def observe(self, **changes):
        def display(labels, receipt): self.displayed.append((copy.deepcopy(labels), copy.deepcopy(receipt)))
        args = dict(declaration=self.declaration(), expected_generation=self.generation,
                    runtime_revision=self.state['runtime_revision'], previous_observation_id=self.previous['observation_id'],
                    previous_failure_id=self.state['latest_failure']['observation_id'], display=display, confirm=True)
        args.update(changes)
        return observe_declared_intent(self.f.service,'test',self.state['profile_id'],**args)

    def confirm(self, result, **changes):
        p = result['proposal']
        args = dict(runtime_revision=p['runtime_revision'], observation_id=p['observation_id'],
                    expected_generation=p['expected_current_generation'], proposal_sha256=result['proposal_sha256'], confirm=True)
        args.update(changes)
        return confirm_intent_proposal(self.f.service,'test',p['profile_id'],**args)

    def test_fixed_cache_only_wire_path_names_absent_proposal_and_privacy(self):
        history = self.f.service.export('test')
        output, error = io.StringIO(), io.StringIO()
        declaration = self.declaration()
        with redirect_stdout(output), redirect_stderr(error): result = self.observe(declaration=declaration)
        proposal = result['proposal']
        self.assertEqual(proposal['matching']['historical_reference_comparison'],'matched')
        self.assertEqual(proposal['matching']['metadata_source'],'newly-collected-local-cache')
        self.assertEqual(result['proposal_sha256'], digest(proposal))
        self.assertNotEqual(proposal['observation_id'], self.previous['observation_id'])
        self.assertEqual(proposal['expected_current_generation'], self.generation+2)
        self.assertIsNone(self.displayed[0][0]['workspace'])
        self.assertEqual(self.displayed[0][0]['workspace_reference'],'workspace-a')
        self.assertIsNone(declaration._email)
        exported = self.f.service.export('test')
        self.assertEqual(exported['events'][:len(history['events'])],history['events'])
        self.assertEqual(len(exported['events']),len(history['events'])+4)
        for text in (json.dumps(exported),json.dumps(result),output.getvalue(),error.getvalue()):
            for private in ('never-export','workspace-a','display-only','RAW_SECRET','RAW_STDERR','other-private-user'):
                self.assertNotIn(private,text)
        state = self.f.profiles.status('test')
        self.assertIsNone(state['expected_identity'])
        self.assertFalse(state['genuine_dispatch_enabled'])
        self.assertFalse(state['control_verification_complete'])

    def test_invalid_declaration_and_wrong_admission_have_no_child_or_observation(self):
        for changes in ({'declaration':None},{'expected_generation':self.generation-1},
                        {'previous_failure_id':'foreign'},{'previous_failure_id':None},
                        {'previous_observation_id':'foreign'},{'runtime_revision':'foreign'},{'confirm':False}):
            before = self.f.service.export('test')
            with patch('subprocess.Popen') as launch, self.assertRaises(EOSValidationError): self.observe(**changes)
            launch.assert_not_called()
            self.assertEqual(self.f.service.export('test'),before)

    def test_mismatch_retains_failure_only_and_never_retries(self):
        bad = PredeclaredIntent('other@example.invalid','workspace-a',origin=ORIGIN,acknowledged=True)
        before = len(self.f.service.export('test')['events'])
        with self.assertRaises(EOSValidationError) as caught: self.observe(declaration=bad)
        self.assertEqual(caught.exception.intent_reason,'intended-account-email-mismatch')
        after = self.f.service.export('test')
        self.assertEqual(len(after['events']),before+3)
        self.assertEqual(after['events'][-1]['kind'],'provider-observation-failed')
        self.assertNotIn('other@example.invalid',json.dumps(after))
        with patch('subprocess.Popen') as launch, self.assertRaises(EOSValidationError): self.observe()
        launch.assert_not_called()

    def test_changed_identity_is_reported_separately_from_missing_name(self):
        original = CodexIntentProbe._project
        def changed(probe, before, sessions, after, profile):
            sessions = copy.deepcopy(sessions)
            sessions['sessions'][1]['userId']='different-native-user'
            return original(probe,before,sessions,after,profile)
        with patch.object(CodexIntentProbe,'_project',changed): result = self.observe()
        self.assertEqual(result['proposal']['matching']['historical_reference_comparison'],'different')
        self.assertIsNone(self.displayed[0][0]['workspace'])
        self.assertIsNone(self.f.profiles.status('test')['expected_identity'])

    def test_display_failure_and_generation_drift_do_not_create_proposal(self):
        def fail(labels, receipt): raise OSError('PRIVATE_EMAIL_OR_REFERENCE')
        with self.assertRaises(EOSValidationError) as caught: self.observe(display=fail)
        self.assertNotIn('PRIVATE',str(caught.exception))
        self.assertFalse(any(e['kind']=='intent-confirmation-proposed' for e in self.f.service.export('test')['events']))
        self.assertIsNone(self.f.profiles.status('test')['expected_identity'])

    def test_change_during_private_presentation_prevents_proposal(self):
        with self.assertRaises(EOSValidationError): self.observe(display=lambda *args:self.f.service.pause('test'))
        self.assertFalse(any(e['kind']=='intent-confirmation-proposed' for e in self.f.service.export('test')['events']))

    def test_later_explicit_confirmation_uses_existing_bind_after_restart_disposable_only(self):
        result = self.observe()
        self.f.service.close()
        self.f.service = RuntimeService(self.f.f.root,self.f.f.state)
        self.f.addCleanup(self.f.service.close)
        with patch('subprocess.Popen') as launch:
            state = self.confirm(result)
        launch.assert_not_called()
        self.assertEqual(state['state'],'expected-bound-metadata-only')
        self.assertFalse(state['genuine_dispatch_enabled'])
        with self.assertRaises(EOSValidationError): self.confirm(result)

    def test_confirmation_rejects_wrong_exact_fields_and_unconfirmed_input(self):
        result = self.observe()
        for changes in ({'runtime_revision':'foreign'},{'observation_id':self.previous['observation_id']},
                        {'expected_generation':self.generation},{'proposal_sha256':'0'*64},{'confirm':False}):
            before = self.f.service.export('test')
            with patch('subprocess.Popen') as launch, self.assertRaises(EOSValidationError): self.confirm(result,**changes)
            launch.assert_not_called()
            self.assertEqual(self.f.service.export('test'),before)
        with patch('eos.runtime.provider_profiles.os.getuid',return_value=-1), self.assertRaises(EOSValidationError):
            self.confirm(result)

    def test_mutated_proposal_or_receipt_is_refused_even_if_proposal_rehashed(self):
        result = self.observe()
        row = self.f.service.ledger.db.execute("SELECT sequence,payload FROM events WHERE kind='intent-confirmation-proposed'").fetchone()
        original = loads(row['payload'])
        for field in ('principal_binding_id','profile_id','runtime_revision','observation_id','receipt_sha256','identity','matching','schema_version'):
            value = copy.deepcopy(original)
            if field == 'identity': value['proposal'][field]['subject_sha256']='0'*64
            elif field == 'matching': value['proposal'][field]['metadata_source']='server-fresh'
            elif field == 'schema_version': value['proposal'][field]=True
            else: value['proposal'][field]='mutated'
            value['proposal_sha256']=digest(value['proposal'])
            self.f.service.ledger.db.execute('UPDATE events SET payload=? WHERE sequence=?',(canonical(value),row['sequence']))
            with self.subTest(field=field), self.assertRaises(EOSValidationError):
                self.confirm(result,proposal_sha256=value['proposal_sha256'])
        self.f.service.ledger.db.execute('UPDATE events SET payload=? WHERE sequence=?',(row['payload'],row['sequence']))
        self.f.service.pause('test')
        with self.assertRaises(EOSValidationError): self.confirm(result)

    def test_generic_cli_bind_cannot_skip_exact_proposal_confirmation(self):
        result=self.observe()
        args=['provider-bind','--root',str(self.f.f.root),'--initiative','test',
              '--state-dir',str(self.f.f.state),'--profile-id',self.state['profile_id'],
              '--observation-id',result['proposal']['observation_id'],'--confirm','--json']
        out,err=io.StringIO(),io.StringIO()
        with redirect_stdout(out),redirect_stderr(err): self.assertEqual(main(args),2)
        self.assertIn('exact protected intent-proposal confirmation',err.getvalue())
        self.assertIsNone(self.f.profiles.status('test')['expected_identity'])

    def generic_cli_bind(self, observation_id):
        args=['provider-bind','--root',str(self.f.f.root),'--initiative','test',
              '--state-dir',str(self.f.f.state),'--profile-id',self.state['profile_id'],
              '--observation-id',observation_id,'--confirm','--json']
        out,err=io.StringIO(),io.StringIO()
        with redirect_stdout(out),redirect_stderr(err): code=main(args)
        self.assertEqual(code,2)
        self.assertIn('exact protected intent-proposal confirmation',err.getvalue())
        self.assertNotIn('never-export',out.getvalue()+err.getvalue())

    def assert_central_binding_refused(self, observation_id, *, restart=False):
        service=RuntimeService(self.f.f.root,self.f.f.state) if restart else self.f.service
        try:
            before=service.export('test')
            with patch('eos.runtime.provider_profiles.ProviderProfiles._bind') as bind, \
                    patch('subprocess.Popen') as launch:
                for reconcile in (False,True):
                    with self.assertRaisesRegex(EOSValidationError,'exact protected intent-proposal confirmation'):
                        service.provider_bind('test',self.state['profile_id'],observation_id,
                                              confirm=True,reconcile=reconcile)
                bind.assert_not_called();launch.assert_not_called()
            self.assertEqual(service.export('test'),before)
            self.assertIsNone(service.provider_status('test')['expected_identity'])
        finally:
            if restart: service.close()

    def test_public_runtime_bind_rejects_proposed_receipt_without_digest(self):
        result=self.observe()
        self.assert_central_binding_refused(result['proposal']['observation_id'])
        self.assert_central_binding_refused(result['proposal']['observation_id'],restart=True)

    def test_public_runtime_legacy_binding_without_intent_origin_retains_existing_scope(self):
        state=self.f.observe(self.state)  # Disposable ordinary metadata receipt; no intent marker.
        with patch('subprocess.Popen') as launch:
            bound=self.f.service.provider_bind('test',self.state['profile_id'],
                state['latest_observation']['observation_id'],confirm=True)
        launch.assert_not_called()
        self.assertEqual(bound['state'],'expected-bound-metadata-only')
        self.assertFalse(bound['genuine_dispatch_enabled'])
        self.assertFalse(bound['control_verification_complete'])

    def assert_incomplete_presentation_refuses(self, error):
        def fail(*args): raise error
        expected=EOSValidationError if isinstance(error,Exception) else type(error)
        with self.assertRaises(expected): self.observe(display=fail)
        state=self.f.profiles.status('test');observation_id=state['latest_observation']['observation_id']
        self.assertNotEqual(observation_id,self.previous['observation_id'])
        events=self.f.service.export('test')['events']
        self.assertEqual(len([e for e in events if e['kind']=='intent-confirmation-required']),1)
        self.assertFalse(any(e['kind']=='intent-confirmation-proposed' for e in events))
        self.assert_central_binding_refused(observation_id)
        self.assert_central_binding_refused(observation_id,restart=True)
        with patch('eos.runtime.provider_profiles.ProviderProfiles._bind') as bind:
            self.generic_cli_bind(observation_id)
            bind.assert_not_called()

    def test_display_failure_cannot_leave_a_generic_cli_or_runtime_bindable_receipt(self):
        self.assert_incomplete_presentation_refuses(OSError('RAW_PRIVATE_INTENT'))

    def test_interrupted_display_cannot_leave_a_generic_cli_or_runtime_bindable_receipt(self):
        self.assert_incomplete_presentation_refuses(KeyboardInterrupt())

    def test_system_exit_during_display_retains_requirement_after_restart(self):
        self.assert_incomplete_presentation_refuses(SystemExit(2))

    def test_interruption_after_receipt_before_presentation_refuses_binding(self):
        with patch.object(CodexIntentProbe,'take_recognition',side_effect=KeyboardInterrupt()):
            with self.assertRaises(KeyboardInterrupt): self.observe()
        observation_id=self.f.profiles.status('test')['latest_observation']['observation_id']
        self.assert_central_binding_refused(observation_id,restart=True)
        self.generic_cli_bind(observation_id)

    def test_requirement_is_committed_before_collection_and_contains_no_raw_intent(self):
        import sqlite3
        original=CodexIntentProbe.observe
        def observe(probe,*args,**kwargs):
            self.assertFalse(self.f.service.ledger.db.in_transaction)
            db=sqlite3.connect(self.f.service.ledger.path.as_uri()+'?mode=ro',uri=True)
            try:
                rows=list(db.execute('SELECT kind,payload FROM events ORDER BY sequence'))
            finally: db.close()
            self.assertEqual(rows[-2][0],'intent-confirmation-required')
            self.assertEqual(rows[-1][0],'provider-observation-started')
            requirement=loads(rows[-2][1])
            self.assertEqual(requirement['prior_generation'],self.generation)
            self.assertEqual(requirement['expected_receipt_generation'],self.generation+2)
            self.assertNotIn('never-export',rows[-2][1]);self.assertNotIn('workspace-a',rows[-2][1])
            return original(probe,*args,**kwargs)
        with patch.object(CodexIntentProbe,'observe',observe): result=self.observe()
        requirement=next(e['payload'] for e in self.f.service.export('test')['events']
                         if e['kind']=='intent-confirmation-required')
        self.assertEqual(result['proposal']['intent_requirement_sha256'],digest(requirement))

    def test_requirement_write_failure_never_collects_or_leaves_a_partial_marker(self):
        before=self.f.service.export('test')
        original=self.f.service.ledger.event
        def event(initiative,kind,value):
            if kind=='intent-confirmation-required': raise OSError('RAW_PRIVATE_INTENT')
            return original(initiative,kind,value)
        with patch.object(self.f.service.ledger,'event',side_effect=event),patch('subprocess.Popen') as launch:
            with self.assertRaises(OSError): self.observe()
            launch.assert_not_called()
        self.assertEqual(self.f.service.export('test'),before)

    def test_interrupted_proposal_publication_leaves_no_generic_binding_escape(self):
        original=self.f.service.ledger.event
        def event(initiative,kind,value):
            if kind=='intent-confirmation-proposed': raise KeyboardInterrupt()
            return original(initiative,kind,value)
        with patch.object(self.f.service.ledger,'event',side_effect=event):
            with self.assertRaises(KeyboardInterrupt): self.observe()
        events=self.f.service.export('test')['events']
        self.assertFalse(any(e['kind']=='intent-confirmation-proposed' for e in events))
        observation_id=self.f.profiles.status('test')['latest_observation']['observation_id']
        self.assert_central_binding_refused(observation_id,restart=True)
        self.generic_cli_bind(observation_id)

    def test_interrupted_precollection_requirement_cannot_escape_via_later_generic_observation(self):
        with patch('eos.runtime.provider_profiles.ProviderProfiles._observe',side_effect=KeyboardInterrupt()):
            with self.assertRaises(KeyboardInterrupt): self.observe()
        self.assertTrue(any(e['kind']=='intent-confirmation-required' for e in self.f.service.export('test')['events']))
        with patch('eos.runtime.provider_profiles.ProviderProfiles._observe') as collect:
            with self.assertRaisesRegex(EOSValidationError, 'observation-predecessor-already-claimed'):
                self.observe()
            collect.assert_not_called()
        state=self.f.observe(self.state)  # Fixed local oracle only, ordinary metadata path.
        self.assert_central_binding_refused(state['latest_observation']['observation_id'],restart=True)
        self.generic_cli_bind(state['latest_observation']['observation_id'])

    def test_later_receipt_and_stale_generation_cannot_reuse_exact_proposal(self):
        result=self.observe()
        later=self.f.observe(self.state)
        self.assertNotEqual(later['latest_observation']['observation_id'],result['proposal']['observation_id'])
        with self.assertRaises(EOSValidationError): self.confirm(result)
        self.assert_central_binding_refused(later['latest_observation']['observation_id'])

    def test_changed_receipt_identity_cannot_use_original_proposal(self):
        result=self.observe()
        row=self.f.service.ledger.db.execute("SELECT sequence,payload FROM events WHERE kind='provider-identity-observed' ORDER BY sequence DESC LIMIT 1").fetchone()
        value=loads(row['payload']);value['identity']['subject_sha256']='0'*64
        self.f.service.ledger.db.execute('UPDATE events SET payload=? WHERE sequence=?',(canonical(value),row['sequence']))
        with self.assertRaises(EOSValidationError): self.confirm(result)
        self.assert_central_binding_refused(result['proposal']['observation_id'])

    def test_requirement_missing_or_changed_blocks_exact_confirmation(self):
        result=self.observe()
        row=self.f.service.ledger.db.execute("SELECT sequence,payload FROM events WHERE kind='intent-confirmation-required'").fetchone()
        value=loads(row['payload']);value['principal_binding_id']='changed'
        self.f.service.ledger.db.execute('UPDATE events SET payload=? WHERE sequence=?',(canonical(value),row['sequence']))
        with self.assertRaises(EOSValidationError): self.confirm(result)
        self.f.service.ledger.db.execute('DELETE FROM events WHERE sequence=?',(row['sequence'],))
        with self.assertRaises(EOSValidationError): self.confirm(result)

    def test_malformed_requirement_fails_closed_without_leaking_payload(self):
        result=self.observe()
        self.f.service.ledger.db.execute("UPDATE events SET payload=? WHERE kind='intent-confirmation-required'",
                                        (canonical({'private':'RAW_PRIVATE_INTENT'}),))
        with self.assertRaises(EOSValidationError) as caught:
            self.f.service.provider_bind('test',self.state['profile_id'],result['proposal']['observation_id'],confirm=True)
        self.assertNotIn('RAW_PRIVATE_INTENT',str(caught.exception))

    def test_private_declaration_cli_precedes_probe_and_prints_only_sanitised_result(self):
        args=['provider-declare-intent','--root',str(self.f.f.root),'--initiative','test',
            '--state-dir',str(self.f.f.state),'--profile-id',self.state['profile_id'],
            '--runtime-revision',self.state['runtime_revision'],'--expected-generation',str(self.generation),
            '--previous-observation-id',self.previous['observation_id'],
            '--previous-failure-id',self.state['latest_failure']['observation_id'],'--confirm','--json']
        output,error=io.StringIO(),io.StringIO()
        with patch('eos.interfaces.private_intent_ui.PrivateIntentUI') as ui, redirect_stdout(output),redirect_stderr(error):
            ui.return_value.__enter__.return_value.declaration.return_value=self.declaration()
            self.assertEqual(main(args),0)
        result=json.loads(output.getvalue())
        self.assertEqual(result['status'],'declared-intent-observed-confirmation-pending')
        self.assertNotIn('never-export',output.getvalue()+error.getvalue())
        ui.return_value.__enter__.return_value.declaration.assert_called_once_with()

    def test_private_terminal_unavailable_has_no_fallback_or_provider(self):
        with patch('eos.interfaces.private_intent_ui.os.open',side_effect=OSError('RAW_PRIVATE')),patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError) as caught:
                with PrivateIntentUI(): self.fail()
        self.assertNotIn('RAW_PRIVATE',str(caught.exception))
        launch.assert_not_called()

    def test_declaration_cli_missing_state_does_not_create_controller(self):
        missing = self.f.f.base / 'missing-controller'
        args = ['provider-declare-intent', '--root', str(self.f.f.root), '--initiative', 'test',
                '--state-dir', str(missing), '--profile-id', self.state['profile_id'],
                '--runtime-revision', self.state['runtime_revision'], '--expected-generation', str(self.generation),
                '--previous-observation-id', self.previous['observation_id'],
                '--previous-failure-id', self.state['latest_failure']['observation_id'], '--confirm']
        with patch('eos.interfaces.private_intent_ui.PrivateIntentUI') as ui, \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(main(args), 2)
            ui.assert_not_called()
        self.assertFalse(missing.exists())

    def test_private_ui_inputs_are_hidden_and_acknowledged_before_any_collection(self):
        chunks=[]
        values=iter(('never-export@example.invalid\nworkspace-a\n'+ACKNOWLEDGEMENT+'\n').encode())
        attrs=[0,0,0,8,0,0,[]]
        def read(fd, count): return bytes([next(values)])
        def write(fd, data): chunks.append(data[:9]);return min(len(data),9)
        with patch('eos.interfaces.private_intent_ui.os.open',return_value=77), \
                patch('eos.interfaces.private_intent_ui.os.isatty',return_value=True), \
                patch('eos.interfaces.private_intent_ui.termios.tcgetattr',return_value=attrs), \
                patch('eos.interfaces.private_intent_ui.termios.tcsetattr') as terminal, \
                patch('eos.interfaces.private_intent_ui.os.read',side_effect=read), \
                patch('eos.interfaces.private_intent_ui.os.write',side_effect=write), \
                patch('eos.interfaces.private_intent_ui.os.close'),patch('subprocess.Popen') as launch:
            with PrivateIntentUI() as ui:
                declaration=ui.declaration()
                declaration.validate()
            launch.assert_not_called()
        self.assertEqual(len(terminal.call_args_list),6)
        for call in terminal.call_args_list[::2]: self.assertEqual(call.args[2][3] & 8,0)
        written=b''.join(chunks).decode()
        self.assertIn('BEFORE any provider collection',written)
        self.assertIn('Do not copy newly displayed references',written)
        self.assertNotIn('never-export@example.invalid',written)
        self.assertNotIn('workspace-a',written)
        declaration.discard()

    def test_untrusted_declaration_cli_stops_without_observation_or_private_input_leaks(self):
        before=self.f.service.export('test')
        args=['provider-declare-intent','--root',str(self.f.f.root),'--initiative','test',
              '--state-dir',str(self.f.f.state),'--profile-id',self.state['profile_id'],
              '--runtime-revision',self.state['runtime_revision'],'--expected-generation',str(self.generation),
              '--previous-observation-id',self.previous['observation_id'],
              '--previous-failure-id',self.state['latest_failure']['observation_id'],'--confirm']
        out,err=io.StringIO(),io.StringIO()
        with patch('eos.interfaces.private_intent_ui.PrivateIntentUI') as ui,patch('subprocess.Popen') as launch, \
                redirect_stdout(out),redirect_stderr(err):
            ui.return_value.__enter__.return_value.declaration.side_effect=EOSValidationError(
                'Declared intent refused: independently-known-native-workspace-id-unavailable','denied')
            self.assertEqual(main(args),2)
            launch.assert_not_called()
        self.assertEqual(self.f.service.export('test'),before)
        self.assertNotIn('never-export',out.getvalue()+err.getvalue())

    def test_private_display_reports_name_unavailable_and_local_cache_limits(self):
        chunks=[]
        ui=PrivateIntentUI();ui.fd=77
        def write(fd,data): chunks.append(data);return len(data)
        with patch('eos.interfaces.private_intent_ui.os.write',side_effect=write):
            ui({'account':'private@example.invalid','workspace_reference':'private-native-id','workspace':None},self.previous)
        written=b''.join(chunks).decode()
        self.assertIn('Workspace name: unavailable',written)
        self.assertIn('Membership was read from cache',written)
        self.assertIn('No binding applied',written)

    def test_source_protocol_drift_and_invalid_configuration_refuse_private_projection(self):
        for mode in ('missing-user','auth-change','late','wrong-configuration','request','malformed'):
            f=identity_tests.ProviderIdentityTests();f.mode=mode;f.workspace_refresh_values=(False,)
            f.setUp()
            try:
                state=f.prepare();profile,cfg=f.profiles._profile('test')
                probe=CodexIntentProbe(self.declaration())
                with self.subTest(mode=mode),self.assertRaises(EOSValidationError) as caught:
                    probe.observe(profile,cfg,revalidate=lambda:None)
                self.assertIsNone(probe._recognition)
                self.assertNotIn('RAW_SECRET',str(caught.exception))
                probe.discard_recognition()
            finally: f.doCleanups()
