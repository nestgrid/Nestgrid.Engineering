"""Exact prepared-profile repair boundaries; no real provider or credentials."""
import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, digest, loads
from eos.runtime.service import RuntimeService
from eos.runtime.provider_profiles import ProviderProfiles
from eos.runtime.adapters.codex_identity_configuration import identity_configuration, legacy_identity_configuration
from eos.runtime.adapters.codex_configuration_check import _validate_configuration
from tests import test_provider_identity as identity_oracles
from tests.test_execution_fixture import origins


class ProviderProfileUpdateTests(unittest.TestCase):
    def setUp(self):
        self.oracle = identity_oracles.ProviderIdentityTests(); self.oracle.setUp(); self.addCleanup(self.oracle.doCleanups)
        self.service = self.oracle.service
        self.profiles = self.oracle.profiles
        self.f = self.oracle.f
        self.old = self.profiles.adapter.prepare(self.oracle.helper, self.oracle.snapshot,
            loads(self.service.ledger.work('test')['binding'])['principal_binding_id'])
        cfg = legacy_identity_configuration(self.service.ledger.directory)
        content = self.profiles.adapter.configuration_bytes(cfg)
        Path(self.old['configuration_file']).write_bytes(content)
        self.old.pop('configuration_version')
        self.old.update(configuration_sha256=digest(cfg), configuration_file_sha256=hashlib.sha256(content).hexdigest())
        w = self.service.ledger.work('test')
        self.profiles._advance('test', w['generation'], 'provider-profile-prepared', self.old)
        self.before = self.service.ledger.work('test')

    def repair(self, **kwargs):
        return self.profiles.update('test', self.old['profile_id'], confirm=True, **kwargs)

    def test_native_builtin_configuration_has_no_synthetic_or_custom_provider(self):
        cfg = identity_configuration(self.service.ledger.directory)
        legacy = legacy_identity_configuration(self.service.ledger.directory)
        del legacy['model_providers']
        self.assertEqual(cfg, legacy)
        self.assertNotIn('model_providers', cfg)
        self.assertEqual(cfg['model_provider'], 'openai')
        self.assertEqual(cfg['cli_auth_credentials_store'], 'keyring')
        for value in ('eos_fixture', '127.0.0.1', 'blocked-openai', 'experimental_bearer_token', 'forced_login_method'):
            self.assertNotIn(value, json.dumps(cfg))
        metadata = {'config': copy.deepcopy(cfg), 'origins': origins(cfg),
            'layers': [{'name': {'type': 'sessionFlags'}, 'version': 'sha256:'+'a'*64, 'config':cfg}]}
        flags = {'data':[{'name': n, 'enabled': False} for n in (*cfg['features'],)], 'nextCursor':None}
        _validate_configuration({2: flags, 3: metadata}, None, cfg)
        for provider in ('openai', 'eos_fixture', 'openai-custom'):
            metadata['config']['model_providers'] = {provider: {'requires_openai_auth':False}}
            with self.assertRaises(ValueError): _validate_configuration({2:flags, 3:metadata}, None, cfg)

    def test_success_preserves_enrolment_identity_evidence_and_rejects_repeat(self):
        old_snapshot = self.service.ledger.snapshot(self.before['snapshot_id'])
        with patch('subprocess.Popen') as launch: state = self.repair()
        launch.assert_not_called()
        after = self.service.ledger.work('test')
        self.assertEqual(after['binding'], self.before['binding'])
        self.assertEqual(after['snapshot_id'], self.before['snapshot_id'])
        self.assertEqual(self.service.ledger.snapshot(after['snapshot_id']), old_snapshot)
        self.assertEqual(state['profile_id'], self.old['profile_id'])
        self.assertEqual(state['configuration_version'], 2)
        self.assertIsNone(state['expected_identity']); self.assertIsNone(state['latest_observation'])
        self.assertFalse(state['genuine_dispatch_enabled']); self.assertFalse(state['control_verification_complete'])
        events = self.profiles._events('test')
        self.assertEqual(events[0]['payload'], self.old)
        completed = events[-1]['payload']; backup = Path(completed['backup'])
        self.assertEqual(hashlib.sha256(backup.read_bytes()).hexdigest(), self.old['configuration_file_sha256'])
        self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(EOSValidationError): self.repair()
        self.assertEqual(self.profiles.prepare('test',self.oracle.helper), state)
        self.service.close(); self.service=RuntimeService(self.f.root,self.f.state);self.addCleanup(self.service.close)
        self.assertEqual(ProviderProfiles(self.service).status('test'), state)

    def test_legacy_observation_is_held_until_explicit_supported_repair(self):
        with patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError): self.profiles.observe('test', self.old['profile_id'],confirm=True)
            with self.assertRaises(EOSValidationError): self.profiles.update('test',self.old['profile_id'])
            with self.assertRaises(EOSValidationError): self.profiles.update('test','wrong',confirm=True)
        launch.assert_not_called();self.assertEqual(self.service.ledger.work('test'),self.before)

    def test_unknown_configuration_or_file_credentials_are_not_overwritten(self):
        path=Path(self.old['configuration_file']);original=path.read_bytes()
        path.write_bytes(b'unknown configuration')
        with self.assertRaises(EOSValidationError):self.repair()
        self.assertEqual(path.read_bytes(),b'unknown configuration');path.write_bytes(original)
        (path.parent/'auth.json').write_text('synthetic forbidden credential')
        with self.assertRaises(EOSValidationError):self.repair()
        self.assertEqual(path.read_bytes(),original)
        self.assertEqual(self.service.ledger.work('test'),self.before)

    def test_explicit_owner_handover_snapshot_only_preserves_old_context(self):
        old=self.service.ledger.snapshot(self.before['snapshot_id'])
        handover=self.f.root/'docs/handover.md'
        handover.write_text(handover.read_text().replace('status: Fixture only','status: Corrected native profile')+'\nRepair receipt only.\n')
        target=self.service.context('eos.json','test')['snapshot_id']
        with self.assertRaises(EOSValidationError):self.repair()
        state=self.repair(snapshot_id=target)
        self.assertEqual(self.service.ledger.work('test')['snapshot_id'],target)
        self.assertEqual(self.service.ledger.work('test')['binding'],self.before['binding'])
        self.assertEqual(self.service.ledger.snapshot(old['id']),old)
        self.assertEqual(state['profile_id'],self.old['profile_id'])

    def test_configuration_decision_or_role_changes_cannot_be_reconciled(self):
        for kind in ('permissions','decision','role','metadata','approval'):
            with self.subTest(kind=kind):
                case=ProviderProfileUpdateTests();case.setUp()
                try:
                    if kind=='permissions':
                        case.f.config['product']['permissions']['actions'].append('write-assigned-output');case.f.write_config()
                    if kind=='decision':(case.f.root/'docs/approval.md').write_text('# Test Approval\n\n## Decision\n\nChanged authority.\n')
                    if kind=='role':
                        p=case.f.root/'docs/handover.md';p.write_text(p.read_text().replace('next_role: Software Engineer','next_role: Independent Reviewer').replace('next_profile: ExampleEngineer','next_profile: ExampleReviewer'))
                    if kind=='approval':
                        p=case.f.root/'docs/handover.md';p.write_text(p.read_text().replace('approval_required: Fixture only, no real authority.','approval_required: None.'))
                    if kind=='metadata':
                        p=case.f.root/'docs/handover.md';p.write_text(p.read_text().replace('title: Test EOS Handover','title: Different authority'))
                    target=case.service.context('eos.json','test')['snapshot_id']
                    with self.assertRaises(EOSValidationError):case.repair(snapshot_id=target)
                    self.assertEqual(case.service.ledger.work('test')['binding'],case.before['binding'])
                    self.assertFalse(any(e['kind']=='provider-profile-update-started' for e in case.profiles._events('test')))
                finally:case.doCleanups()

    def test_recovery_before_and_after_file_replace_requires_explicit_same_intent(self):
        for after_replace in (False,True):
            with self.subTest(after_replace=after_replace):
                case=ProviderProfileUpdateTests();case.setUp()
                try:
                    original=case.profiles.adapter.replace_for_update
                    def interrupted(*args):
                        if after_replace:original(*args)
                        raise RuntimeError('simulated controller interruption')
                    with patch.object(case.profiles.adapter,'replace_for_update',side_effect=interrupted):
                        with self.assertRaises(RuntimeError):case.repair()
                    with self.assertRaises(EOSValidationError):case.profiles.status('test')
                    with self.assertRaises(EOSValidationError):case.repair()
                    case.service.close();case.service=RuntimeService(case.f.root,case.f.state);case.addCleanup(case.service.close)
                    case.profiles=ProviderProfiles(case.service)
                    state=case.repair(reconcile=True)
                    self.assertEqual(state['configuration_version'],2)
                    self.assertEqual(case.service.ledger.work('test')['binding'],case.before['binding'])
                    self.assertEqual(sum(e['kind']=='provider-profile-update-started' for e in case.profiles._events('test')),1)
                    self.assertEqual(case.service.export('test')['attempts'],[])
                finally:case.doCleanups()

    def test_pending_repair_rejects_third_state_and_stale_authority(self):
        with patch.object(self.profiles.adapter,'replace_for_update',side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):self.repair()
        path=Path(self.old['configuration_file']);original=path.read_bytes();path.write_bytes(b'third-state')
        with self.assertRaises(EOSValidationError):self.repair(reconcile=True)
        self.assertEqual(path.read_bytes(),b'third-state');path.write_bytes(original)
        p=self.f.root/'docs/approval.md';p.write_text(p.read_text()+'\nChanged.\n')
        with self.assertRaises(EOSValidationError):self.repair(reconcile=True)
        self.assertEqual(path.read_bytes(),original)

    def test_concurrent_pause_is_preserved_and_does_not_finalise_repair(self):
        original=self.profiles.adapter.replace_for_update
        def pause(*args):
            result=original(*args);self.service.pause('test');return result
        with patch.object(self.profiles.adapter,'replace_for_update',side_effect=pause):
            with self.assertRaises(EOSValidationError):self.repair()
        self.assertEqual(self.service.ledger.work('test')['state'],'paused')
        self.assertEqual(self.service.ledger.work('test')['binding'],self.before['binding'])
        self.assertFalse(any(e['kind']=='provider-profile-updated' for e in self.profiles._events('test')))
        state=self.repair(reconcile=True)
        self.assertEqual(state['configuration_version'],2)
        self.assertEqual(self.service.ledger.work('test')['state'],'paused')
        self.assertTrue(self.profiles._events('test')[-1]['payload']['pause_preserved'])
        with self.assertRaises(EOSValidationError):
            self.profiles.observe('test',self.old['profile_id'],confirm=True)

    def test_identity_history_and_wrong_uid_are_not_eligible(self):
        with patch('eos.runtime.provider_profile_update.os.getuid',return_value=-1):
            with self.assertRaises(EOSValidationError):self.repair()
        self.service.ledger.event('test','provider-observation-failed',{'verification':'unverified'})
        with self.assertRaises(EOSValidationError):self.repair()
        self.assertEqual(self.service.ledger.work('test'),self.before)


    def test_prior_attempt_decision_question_or_live_lease_blocks_repair(self):
        for kind in ('attempt', 'decision', 'question', 'lease'):
            with self.subTest(kind=kind):
                case=ProviderProfileUpdateTests();case.setUp()
                try:
                    if kind=='attempt':
                        case.service.ledger.db.execute('INSERT INTO attempts VALUES(?,?,?,?)',
                            ('prior','test','outcome-uncertain',canonical({'attempt_id':'prior'})))
                    if kind=='decision':
                        case.service.ledger.db.execute('INSERT INTO decisions VALUES(?,?,?)',('prior','test','{}'))
                    if kind=='question':
                        case.service.ledger.db.execute("UPDATE work SET question='{}' WHERE initiative='test'")
                    if kind=='lease':
                        with case.profiles._operation_lock():
                            with self.assertRaises(EOSValidationError):case.repair(reconcile=True)
                    else:
                        with self.assertRaises(EOSValidationError):case.repair()
                    self.assertFalse(any(e['kind']=='provider-profile-update-started' for e in case.profiles._events('test')))
                    self.assertEqual(Path(case.old['configuration_file']).read_bytes(),case.profiles.adapter.configuration_bytes(legacy_identity_configuration(case.service.ledger.directory)))
                finally:case.doCleanups()

    def test_supported_cli_repairs_legacy_profile_without_bootstrap_or_provider(self):
        pin=hashlib.sha256(self.oracle.helper.read_bytes()).hexdigest()
        script=("from unittest.mock import patch; from eos.interfaces.cli import main; import sys; "
                "guard=patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',"+repr(pin)+"); "
                "guard.start(); raise SystemExit(main(sys.argv[1:]))")
        env={**os.environ,'PYTHONPATH':str(Path('src').resolve())}
        args=[sys.executable,'-c',script,'provider-update','--root',str(self.f.root),'--initiative','test',
              '--state-dir',str(self.f.state),'--profile-id',self.old['profile_id'],'--confirm','--json']
        result=subprocess.run(args,env=env,capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)
        status=json.loads(result.stdout)
        self.assertEqual(status['profile_id'],self.old['profile_id']);self.assertEqual(status['configuration_version'],2)
        self.assertFalse(status['genuine_dispatch_enabled']);self.assertFalse(status['control_verification_complete'])
        self.assertEqual(self.service.ledger.work('test')['binding'],self.before['binding'])
        self.assertEqual(self.service.export('test')['attempts'],[])


    def test_pause_then_resume_cannot_be_silently_adopted_as_a_fresh_generation(self):
        advance=self.profiles._advance
        def changed(*args,**kwargs):
            result=advance(*args,**kwargs)
            self.service.pause('test');self.service.resume('test')
            return result
        with patch.object(self.profiles,'_advance',side_effect=changed):
            with self.assertRaises(EOSValidationError):self.repair()
        with self.assertRaises(EOSValidationError):self.repair(reconcile=True)
        self.assertFalse(any(e['kind']=='provider-profile-updated' for e in self.profiles._events('test')))
        self.assertEqual(Path(self.old['configuration_file']).read_bytes(),self.profiles.adapter.configuration_bytes(legacy_identity_configuration(self.service.ledger.directory)))
