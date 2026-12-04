"""Prepare-only packaging and private-input refusal, using disposable ledgers only."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, redirect_stdout
from threading import Barrier, Event, local
from types import SimpleNamespace
from unittest.mock import patch
import zipfile

from eos.core.json_records import canonical
from eos.runtime.provider_profiles import ProviderProfiles
from eos.runtime.service import RuntimeService
from eos.runtime.adapters.codex_runtime_catalog import CodexRuntimeCatalog
from eos.runtime.adapters.codex_predeclared_intent import ORIGIN, PredeclaredIntent, refusal
from tests.support import Fixture


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


class IntentCapsuleTests(unittest.TestCase):
    def setUp(self):
        self.f=Fixture();self.addCleanup(self.f.close)
        self.root = self.f.root.resolve()
        self.home = self.f.base.resolve() / 'operator-home'
        self.state = self.home / '.local/state/eos/fixture-instance'
        self.handovers = self.state / 'operator-handovers'
        self.repo=Path(__file__).resolve().parents[1]
        shutil.copytree(self.repo/'src',self.root/'src',ignore=shutil.ignore_patterns('__pycache__'))
        service=RuntimeService(self.root,self.state)
        snapshot=service.context('eos.json','test')['snapshot_id'];service.start(snapshot)
        service.enrol('test','docs/approval.md',confirm=True)
        failure={'observation_id':'fixture-failure','profile_id':'fixture-profile','failure':'unavailable',
                 'stage':'identity','verification':'unverified'}
        service.ledger.event('test','provider-observation-failed',failure)
        service.ledger.db.execute("UPDATE work SET generation=7,state='blocked'")
        service.close()
        self.before=hashlib.sha256((self.state/'state.sqlite3').read_bytes()).hexdigest()
        self.handovers.mkdir(mode=0o700)
        previous = self.previous = self.handovers / 'previous'
        previous.mkdir(mode=0o700)
        old={'repository':str(self.root),'state_directory':str(self.state),'initiative_id':'test',
             'generation':6,'adapter_source_sha256':CodexRuntimeCatalog.source_sha256(),
             'expected_files':{str(self.state/'state.sqlite3'):self.before},'python_executable':sys.executable}
        (previous/'recognition-manifest.json').write_text(json.dumps(old))
        (previous/'observation-started.json').write_text(json.dumps({'manifest_sha256':hashlib.sha256(
            (previous/'recognition-manifest.json').read_bytes()).hexdigest()}))
        receipt={'status':'blocked','observation_attempted':True,'identity_binding_performed':False,'generation':7,
                 'provider_status':{'latest_failure':failure,'profile_id':'fixture-profile',
                   'runtime_revision':'fixture-runtime','latest_observation':{'observation_id':'fixture-history'}}}
        (previous/'observation-receipt.json').write_text(json.dumps(receipt))
        self.builder=module(self.repo/'scripts/prepare-declared-intent.py','intent_builder_test')
        self.output = self.handovers / 'candidate'
        self.result = self.prepare(self.output)
        self.output=Path(self.result['capsule'])
        self.driver=module(self.repo/'scripts/declared_intent_driver.py','intent_driver_test')
        self.driver.BASE=self.output
        self.path_before=list(sys.path);self.addCleanup(lambda:sys.path.__setitem__(slice(None),self.path_before))

    def prepare(self, output):
        with patch('pwd.getpwuid', return_value=SimpleNamespace(pw_dir=str(self.home))), patch.dict(os.environ, clear=True):
            return self.builder.prepare(self.previous, output)

    def execute_args(self, directory=None):
        index = (directory or self.output) / 'candidate-seals.json'
        return ['--execute', '--confirm-one-observation', '--expected-seals-sha256',
                hashlib.sha256(index.read_bytes()).hexdigest()]

    def test_default_is_pure_immutable_prepare_only_with_complete_source_bundle(self):
        output=io.StringIO()
        with patch('subprocess.Popen') as launch,patch('socket.socket') as network, \
                patch('eos.runtime.service.RuntimeService') as runtime,redirect_stdout(output):
            self.assertEqual(self.driver.main([]),0)
            launch.assert_not_called();network.assert_not_called();runtime.assert_not_called()
        self.assertEqual(json.loads(output.getvalue())['status'],'prepared-only-not-issued')
        self.assertFalse((self.output/'observation-started.json').exists())
        self.assertEqual(hashlib.sha256((self.state/'state.sqlite3').read_bytes()).hexdigest(),self.before)
        manifest=json.loads((self.output/'intent-manifest.json').read_text())
        self.assertEqual(manifest['qualified_selected25'],CodexRuntimeCatalog.source_sha256())
        self.assertEqual(len(manifest['selected25_records']),25)
        with zipfile.ZipFile(self.output/'reviewed-runtime.zip') as bundle:
            self.assertEqual(len(bundle.namelist()),len(manifest['repository_source_files']))
            for path,sealed in manifest['repository_source_files'].items():
                self.assertEqual(hashlib.sha256(bundle.read(str(Path(path).relative_to(self.root/'src')))).hexdigest(),sealed)
        instruction = (self.output/'Operator Next Actions.txt').read_text()
        self.assertIn('NOT ISSUED. DO NOT RUN', instruction)
        self.assertIn('--expected-seals-sha256 ' + self.result['seal_index_sha256'], instruction)

    def test_unknown_independent_anchor_is_clean_no_marker_no_runtime_no_child(self):
        output=io.StringIO()
        with patch('eos.interfaces.private_intent_ui.PrivateIntentUI') as private, \
                patch('eos.runtime.service.RuntimeService') as runtime,patch('subprocess.Popen') as launch,redirect_stdout(output):
            private.return_value.__enter__.return_value.declaration.side_effect=refusal(
                'independently-known-native-workspace-id-unavailable')
            self.assertEqual(self.driver.main(self.execute_args()),2)
            runtime.assert_not_called();launch.assert_not_called()
        result=json.loads(output.getvalue())
        self.assertEqual(result['status'],'pre-observation-limitation')
        self.assertEqual(result['reason'],'independently-known-native-workspace-id-unavailable')
        self.assertFalse(result['observation_attempted'])
        self.assertFalse(result['claim_ownership_confirmed'])
        self.assertIsNone(result['instruction_consumed'])
        self.assertFalse((self.output/'observation-started.json').exists())
        self.assertFalse((self.output/'observation-receipt.json').exists())
        self.assertEqual(hashlib.sha256((self.state/'state.sqlite3').read_bytes()).hexdigest(),self.before)

    def test_no_execution_without_confirmation_and_exact_issued_seal(self):
        args = self.execute_args()
        with patch('eos.interfaces.private_intent_ui.PrivateIntentUI') as private, redirect_stdout(io.StringIO()):
            self.assertEqual(self.driver.main([args[0], *args[2:]]), 2)
            self.assertEqual(self.driver.main(args[:2]), 2)
            self.assertEqual(self.driver.main([*args[:-1], '0' * 64]), 2)
            private.assert_not_called()
        self.assertFalse((self.output/'observation-started.json').exists())

    def test_changed_shared_source_or_new_source_invalidates_prepared_binding(self):
        target=self.root/'src/eos/runtime/service.py';original=target.read_bytes()
        for kind in ('changed','added'):
            extra=self.root/'src/eos/runtime/new_source.py'
            if kind=='changed': target.write_bytes(original+b'\n# changed fixture source\n')
            else: extra.write_text('# added fixture source\n')
            with self.subTest(kind=kind),patch('subprocess.Popen') as launch,redirect_stdout(io.StringIO()):
                self.assertEqual(self.driver.main([]),2)
                launch.assert_not_called()
            target.write_bytes(original)
            if extra.exists(): extra.unlink()

    def test_consumed_marker_is_never_reset_or_replayed(self):
        marker=self.output/'observation-started.json';marker.write_text('fixture-consumed')
        with patch('subprocess.Popen') as launch,redirect_stdout(io.StringIO()):
            self.assertEqual(self.driver.main(self.execute_args()),2)
            launch.assert_not_called()
        self.assertEqual(marker.read_text(),'fixture-consumed')

    def test_controller_and_packet_survive_restart_and_disposable_cleanup(self):
        disposable = self.f.base / 'disposable'
        disposable.mkdir()
        (disposable / 'scratch').write_text('fixture only')
        shutil.rmtree(disposable)
        run = subprocess.run([sys.executable, '-I', '-S', '-B', str(self.output / 'recognise_intent_once.py')],
                             capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(run.stdout)['generation'], 7)
        self.assertTrue((self.output / 'Operator Next Actions.txt').is_file())
        self.assertEqual(hashlib.sha256((self.state / 'state.sqlite3').read_bytes()).hexdigest(), self.before)

    def test_refuses_temporary_output_and_relocated_packet(self):
        with self.assertRaisesRegex(ValueError, 'persistent controller'):
            self.prepare(self.f.base / 'disposable-packet')
        relocated = self.handovers / 'relocated'
        shutil.copytree(self.output, relocated)
        with patch.object(self.driver, 'BASE', relocated), self.assertRaisesRegex(ValueError, 'location-changed'):
            self.driver.preflight()

    def test_environment_cannot_define_a_temporary_operator_home(self):
        with patch.dict(os.environ, {'HOME': str(self.home), 'XDG_STATE_HOME': str(self.home / '.local/state')}):
            with self.assertRaisesRegex(ValueError, 'persistent controller'):
                self.builder.prepare(self.previous, self.handovers / 'bad-home')

    def test_missing_ledger_or_predecessor_stops_without_recreating_state(self):
        marker = self.previous / 'observation-started.json'
        marker.unlink()
        with self.assertRaises(FileNotFoundError):
            self.driver.preflight()
        with self.assertRaises(FileNotFoundError):
            self.prepare(self.handovers / 'replacement')
        ledger = self.state / 'state.sqlite3'
        ledger.unlink()
        with self.assertRaises(FileNotFoundError):
            RuntimeService(self.root, self.state, existing_only=True)
        self.assertFalse(ledger.exists())

    def test_interruption_claim_blocks_replay_even_when_packet_is_lost(self):
        duplicate = self.handovers / 'duplicate-draft'
        self.prepare(duplicate)
        declaration = PredeclaredIntent('fixture@example.invalid', 'fixture-workspace', origin=ORIGIN, acknowledged=True)
        output = io.StringIO()
        with patch('eos.interfaces.private_intent_ui.PrivateIntentUI') as private, \
                patch('eos.runtime.provider_intent_confirmation.admit_recognition', return_value={'latest_observation': {}}), \
                patch('eos.runtime.provider_profiles.ProviderProfiles._observe', side_effect=KeyboardInterrupt), \
                patch('subprocess.Popen') as launch, redirect_stdout(output):
            private.return_value.__enter__.return_value.declaration.return_value = declaration
            self.assertEqual(self.driver.main(self.execute_args()), 2)
            launch.assert_not_called()
        receipt = json.loads(output.getvalue())
        self.assertTrue(receipt['instruction_consumed'])
        self.assertFalse(receipt['observation_attempted'])
        shutil.rmtree(self.output)
        with patch.object(self.driver, 'BASE', duplicate), self.assertRaisesRegex(ValueError, 'prerequisite-changed'):
            self.driver.preflight()
        with self.assertRaisesRegex(ValueError, 'terminal failure changed'):
            self.prepare(self.handovers / 'replacement')
        service = RuntimeService(self.root, self.state, existing_only=True)
        self.addCleanup(service.close)
        self.assertEqual(service.ledger.work('test')['generation'], 7)
        events = service.ledger.export('test')['events']
        self.assertEqual([event['kind'] for event in events].count('intent-confirmation-required'), 1)

    def test_competing_drafts_share_one_controller_claim(self):
        duplicate = self.handovers / 'competing-draft'
        self.prepare(duplicate)
        other = module(self.repo / 'scripts/declared_intent_driver.py', 'competing_intent_driver_test')
        other.BASE = duplicate
        ready = Barrier(2, timeout=5)

        def run(driver):
            ready.wait()
            return driver.main(self.execute_args(driver.BASE))

        def declare():
            return PredeclaredIntent('fixture@example.invalid', 'fixture-workspace', origin=ORIGIN, acknowledged=True)

        with patch('eos.interfaces.private_intent_ui.PrivateIntentUI') as private, \
                patch('eos.runtime.provider_intent_confirmation.admit_recognition', return_value={'latest_observation': {}}), \
                patch('eos.runtime.provider_profiles.ProviderProfiles._observe', side_effect=KeyboardInterrupt) as collect, \
                patch('builtins.print'), ThreadPoolExecutor(max_workers=2) as workers:
            private.return_value.__enter__.return_value.declaration.side_effect = declare
            self.assertEqual(list(workers.map(run, (self.driver, other))), [2, 2])
            collect.assert_called_once()
        service = RuntimeService(self.root, self.state, existing_only=True)
        self.addCleanup(service.close)
        kinds = [event['kind'] for event in service.ledger.export('test')['events']]
        self.assertEqual(kinds.count('intent-confirmation-required'), 1)
        self.assertNotIn('provider-observation-started', kinds)

    def assert_late_change_refused(self, change):
        original_lock = ProviderProfiles._operation_lock

        @contextmanager
        def acquire(profiles):
            with original_lock(profiles):
                change()
                yield

        declaration = PredeclaredIntent('fixture@example.invalid', 'fixture-workspace', origin=ORIGIN, acknowledged=True)
        with patch('eos.interfaces.private_intent_ui.PrivateIntentUI') as private, \
                patch.object(ProviderProfiles, '_operation_lock', acquire), \
                patch.object(ProviderProfiles, '_observe') as collect, redirect_stdout(io.StringIO()):
            private.return_value.__enter__.return_value.declaration.return_value = declaration
            self.assertEqual(self.driver.main(self.execute_args()), 2)
            collect.assert_not_called()
        self.assertFalse((self.output / 'observation-receipt.json').exists())
        self.assertEqual(hashlib.sha256((self.state / 'state.sqlite3').read_bytes()).hexdigest(), self.before)

    def test_predecessor_loss_at_lease_prevents_claim_and_collection(self):
        self.assert_late_change_refused((self.previous / 'observation-started.json').unlink)

    def test_resealed_archive_at_lease_cannot_replace_issued_index(self):
        def replace_archive():
            archive = self.output / 'reviewed-runtime.zip'
            archive.write_bytes(archive.read_bytes() + b'changed')
            index = self.output / 'candidate-seals.json'
            records = json.loads(index.read_text())
            records['files'][archive.name] = hashlib.sha256(archive.read_bytes()).hexdigest()
            index.write_text(json.dumps(records))

        self.assert_late_change_refused(replace_archive)

    def test_losing_same_packet_invocation_cannot_publish_the_outcome(self):
        loser_ready, winner_collecting, finish = Event(), Event(), Event()
        caller = local()

        def open_controller(*args, **kwargs):
            if caller.loses:
                loser_ready.set()
                self.assertTrue(winner_collecting.wait(5))
            return RuntimeService(*args, **kwargs)

        def collect(profiles, initiative, profile_id, *, confirm):
            profiles._advance(initiative, 7, 'provider-observation-started',
                              {'observation_id': 'fixture-in-flight', 'profile_id': profile_id})
            winner_collecting.set()
            self.assertTrue(finish.wait(5))
            raise KeyboardInterrupt

        def run(loses):
            caller.loses = loses
            return self.driver.main(self.execute_args())

        def declare():
            return PredeclaredIntent('fixture@example.invalid', 'fixture-workspace', origin=ORIGIN, acknowledged=True)

        receipt = self.output / 'observation-receipt.json'
        with patch('eos.interfaces.private_intent_ui.PrivateIntentUI') as private, \
                patch('eos.runtime.service.RuntimeService', side_effect=open_controller), \
                patch('eos.runtime.provider_intent_confirmation.admit_recognition', return_value={'latest_observation': {}}), \
                patch.object(ProviderProfiles, '_observe', collect), \
                patch('builtins.print'), ThreadPoolExecutor(max_workers=2) as workers:
            private.return_value.__enter__.return_value.declaration.side_effect = declare
            loser = workers.submit(run, True)
            try:
                self.assertTrue(loser_ready.wait(5))
                winner = workers.submit(run, False)
                self.assertEqual(loser.result(timeout=5), 2)
                self.assertFalse(receipt.exists())
            finally:
                finish.set()
            self.assertEqual(winner.result(timeout=5), 2)
        outcome = json.loads(receipt.read_text())
        self.assertTrue(outcome['instruction_consumed'])
        self.assertTrue(outcome['observation_attempted'])

    def test_competing_claim_during_private_input_does_not_report_unused(self):
        args = self.execute_args()
        other_started = False

        def declare():
            nonlocal other_started
            if not other_started:
                other_started = True
                self.assertEqual(self.driver.main(args), 2)
            return PredeclaredIntent('fixture@example.invalid', 'fixture-workspace', origin=ORIGIN, acknowledged=True)

        output = io.StringIO()
        with patch('eos.interfaces.private_intent_ui.PrivateIntentUI') as private, \
                patch('eos.runtime.provider_intent_confirmation.admit_recognition', return_value={'latest_observation': {}}), \
                patch.object(ProviderProfiles, '_observe', side_effect=KeyboardInterrupt) as collect, \
                redirect_stdout(output):
            private.return_value.__enter__.return_value.declaration.side_effect = declare
            self.assertEqual(self.driver.main(args), 2)
            collect.assert_called_once()
        winner, loser = map(json.loads, output.getvalue().splitlines())
        self.assertTrue(winner['claim_ownership_confirmed'])
        self.assertEqual(loser['status'], 'blocked')
        self.assertIsNone(loser['instruction_consumed'])
        self.assertFalse(loser['claim_ownership_confirmed'])
        self.assertEqual(json.loads((self.output / 'observation-receipt.json').read_text()), winner)

    def test_changed_proposal_driver_or_bundle_is_rejected_before_import(self):
        for name in ('recognise_intent_once.py','reviewed-runtime.zip','intent-manifest.json'):
            path=self.output/name;original=path.read_bytes();path.write_bytes(original+b'\nchanged')
            with self.subTest(name=name),patch('subprocess.Popen') as launch,redirect_stdout(io.StringIO()):
                self.assertEqual(self.driver.main([]),2)
                launch.assert_not_called()
            path.write_bytes(original)
