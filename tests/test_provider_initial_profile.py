"""First-profile preparation on disposable controllers, with no process or network."""
from contextlib import closing, redirect_stderr, redirect_stdout
import fcntl
import io
import json
import os
from pathlib import Path
import platform
import shutil
import sqlite3
import sys
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, digest, loads
from eos.interfaces.cli import main
from eos.runtime.adapters.codex_identity_configuration import identity_configuration
from eos.runtime.adapters.codex_initial_qualification import CodexInitialQualification
from eos.runtime.adapters.codex_native_qualification_collector import CodexNativeQualificationCollector
from eos.runtime.adapters.codex_native_qualification_policy import CodexNativeQualificationPolicy
from eos.runtime.adapters.codex_provider_profile import CodexProviderProfile
from eos.runtime.adapters.codex_qualification_files import sha
from eos.runtime.adapters.codex_runtime_catalog import CodexRuntimeCatalog
from eos.runtime.provider_profiles import ProviderProfiles
from eos.runtime.service import RuntimeService
from tests.support import Fixture


class ProviderInitialProfileTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch('subprocess.Popen', side_effect=AssertionError('process launch refused')))
        self.enterContext(patch('socket.socket', side_effect=AssertionError('socket creation refused')))
        self.fixture = Fixture()
        self.addCleanup(self.fixture.close)
        self.service = RuntimeService(self.fixture.root, self.fixture.state)
        self.addCleanup(self.service.close)
        self.ledger = self.service.ledger
        self.snapshot = self.service.context('eos.json', 'test')['snapshot_id']
        self.service.start(self.snapshot)
        self.enrolment = self.service.enrol('test', 'docs/approval.md', confirm=True)

        self.package = self.fixture.base.resolve() / 'package'
        self.executable = self.package / CodexInitialQualification.EXECUTABLE_PATH
        self.executable.parent.mkdir(parents=True)
        self.executable.write_bytes(b'disposable executable bytes, never run')
        self.executable.chmod(0o700)
        self.metadata = {}
        for name in CodexInitialQualification.METADATA:
            path = self.package / name
            path.write_text('fixture ' + name)
            self.metadata[name] = sha(path.read_bytes())
        executable_sha = sha(self.executable.read_bytes())
        self.enterContext(patch.multiple(CodexInitialQualification, PACKAGE_ROOT=self.package,
                                        EXECUTABLE_SHA256=executable_sha, METADATA=self.metadata))
        build_descriptor = CodexRuntimeCatalog.descriptor
        self.descriptor = build_descriptor(CodexInitialQualification.VERSION, executable_sha,
                                           host=sys.platform, architecture=platform.machine())

        def descriptor(version, *args, **kwargs):
            if version == CodexInitialQualification.VERSION:
                return self.descriptor
            return build_descriptor(version, *args, **kwargs)

        self.enterContext(patch.object(CodexRuntimeCatalog, 'descriptor', side_effect=descriptor))
        self.binding_id = self.enrolment['principal_binding_id']
        self.inputs = {'snapshot_id': self.snapshot, 'generation': 1, 'principal_binding_id': self.binding_id}

    def prepare(self, descriptor_id=None, **changes):
        return RuntimeService.provider_prepare_initial_preview(self.fixture.root, self.fixture.state, 'test',
            descriptor_id or self.descriptor['descriptor_id'], **(self.inputs | changes))

    def assert_refused(self, code, message=None, **changes):
        before = self.ledger.export('test')
        with self.assertRaises(EOSValidationError) as failure:
            self.prepare(**changes)
        self.assertEqual(failure.exception.code, code)
        if message:
            self.assertIn(message, str(failure.exception))
        self.assertEqual(self.ledger.export('test'), before)

    def command(self, command, *args, state=None):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            status = main([command, '--root', str(self.fixture.root), '--initiative', 'test',
                           '--state-dir', str(state or self.fixture.state), '--json', *args])
        return status, json.loads(output.getvalue())

    def preview_command(self, *options, state=None, generation=1):
        return self.command('provider-prepare-initial-preview',
            '--descriptor-id', self.descriptor['descriptor_id'], '--snapshot', self.snapshot,
            '--expected-generation', str(generation), '--principal-binding-id', self.binding_id, *options, state=state)

    @staticmethod
    def controller_bytes(directory):
        return {path.name: path.read_bytes() for path in directory.iterdir()}

    def interrupted_state(self, mode):
        writer = self.fixture.base / ('writer-' + mode)
        writer.mkdir(mode=0o700)
        database = writer / self.ledger.path.name
        shutil.copy2(self.ledger.path, database)
        interrupted = self.fixture.base / ('interrupted-' + mode)
        with closing(sqlite3.connect(database, isolation_level=None)) as db:
            self.assertEqual(db.execute('PRAGMA journal_mode=' + mode).fetchone()[0], mode)
            db.execute('PRAGMA cache_size=4')
            if mode == 'wal':
                db.execute('PRAGMA wal_autocheckpoint=0')
                db.execute("UPDATE work SET generation=2 WHERE initiative='test'")
            db.execute('BEGIN IMMEDIATE')
            db.execute("UPDATE work SET generation=3 WHERE initiative='test'")
            for _ in range(12):
                db.execute("INSERT INTO events(initiative,kind,payload) VALUES ('test','spill',?)", ('x' * 32768,))
            # Copy the actual dirty database and SQLite sidecars before closing
            # the writer. No process owns a lock on the copied recovery image.
            shutil.copytree(writer, interrupted)
        return interrupted

    def test_operator_prepares_exact_inputs_without_mutation(self):
        before = self.ledger.export('test')
        database = self.ledger.path.read_bytes()
        status, result = self.preview_command()
        self.assertEqual(status, 0)
        self.assertEqual(result, self.prepare())
        self.assertEqual(result['state'], 'first-profile-qualification-required')
        preview = result['preparation']
        self.assertEqual(result['preparation_sha256'], digest(preview))
        self.assertEqual(preview['principal_binding_sha256'], digest(loads(before['work']['binding'])))
        self.assertEqual(preview['authority_sha256'], digest(self.service._snapshot(self.snapshot)['authority_refs']))
        self.assertEqual(preview['descriptor_sha256'], digest(self.descriptor))
        self.assertEqual(preview['sealed_public_inputs'], {
            str(self.executable): self.descriptor['executable_sha256'],
            **{str(self.package / name): seal for name, seal in self.metadata.items()},
        })
        cfg = identity_configuration(self.ledger.directory)
        self.assertEqual(preview['configuration_sha256'], digest(cfg))
        self.assertEqual(preview['configuration_file_sha256'], sha(CodexProviderProfile.configuration_bytes(cfg)))
        for flag in ('native_eligible', 'control_verification_complete', 'genuine_dispatch_enabled'):
            self.assertIs(result[flag], False)
        self.assertEqual(self.service.provider_status('test')['state'], 'profile-not-prepared')
        self.assertEqual(self.ledger.export('test'), before)
        self.assertEqual(self.ledger.path.read_bytes(), database)
        self.assertEqual(list(self.ledger.directory.iterdir()), [self.ledger.path])

    def test_structural_methods_are_sealed_in_the_read_only_preview(self):
        before = self.controller_bytes(self.fixture.state)
        plain = self.prepare()
        tool = '/usr/bin/codesign'
        tool_bytes = b'disposable public tool bytes'
        read = Path.read_bytes

        def read_bytes(path):
            return tool_bytes if path == Path(tool) else read(path)

        with (patch.object(Path, 'read_bytes', read_bytes),
              patch.object(CodexNativeQualificationPolicy, 'EXECUTABLE', str(self.executable))):
            result = self.prepare(include_structural_methods=True)
            self.assertEqual(self.preview_command('--include-structural-methods'), (0, result))
        preparation = result['preparation']
        self.assertEqual(result['preparation_sha256'], digest(preparation))
        methods = preparation['structural_methods']
        self.assertEqual({key: value for key, value in preparation.items() if key != 'structural_methods'},
                         plain['preparation'])
        self.assertEqual({key: value for key, value in result.items()
                          if key not in {'preparation', 'preparation_sha256'}},
                         {key: value for key, value in plain.items() if key not in {'preparation', 'preparation_sha256'}})
        executable = str(self.executable)
        self.assertEqual({name: method['argv'] for name, method in methods.items()}, {
            'vendor-provenance': [tool, '--verify', '--strict', '--all-architectures', '--verbose=4',
                                  '--test-requirement', CodexNativeQualificationPolicy.IDENTITY, executable],
            'version': [executable, '--version'],
            'public-schema': [executable, 'app-server', 'generate-json-schema', '--experimental'],
            'configuration-loader': [executable, 'sandbox', '--permission-profile',
                                     ':eos-native-qualification-deny', '--', '/usr/bin/false'],
        })
        for method in methods.values():
            self.assertEqual(method['seals'], {**preparation['sealed_public_inputs'], tool: sha(tool_bytes)})
        self.assertEqual(methods['version']['criterion']['stdout'], 'codex-cli 0.167.0-alpha.3.2\n')
        self.assertEqual(methods['configuration-loader']['criterion'], {
            'exit_code': 1, 'stdout': '', 'stderr': CodexNativeQualificationPolicy.REJECTION,
            'meaning': 'unmanaged-reserved-profile-rejection-only',
        })
        self.assertEqual(self.controller_bytes(self.fixture.state), before)

    def test_structural_methods_require_fresh_preview_inputs(self):
        with patch.object(CodexInitialQualification, 'structural_methods',
                          side_effect=AssertionError('built methods before validating preview inputs')):
            status, refusal = self.preview_command('--include-structural-methods', generation=0)
            self.assertEqual(status, 2)
            self.assertEqual(refusal['error'], 'conflicting-authority')
            self.assert_refused('conflicting-authority', include_structural_methods=True, generation=0)
            (self.package / 'codex-package.json').write_bytes(b'drift')
            self.assert_refused('conflicting-authority', 'metadata seal', include_structural_methods=True)

    def test_structural_preview_refuses_missing_verification_tool(self):
        before = self.controller_bytes(self.fixture.state)
        read = Path.read_bytes

        def read_bytes(path):
            if path == Path('/usr/bin/codesign'):
                raise FileNotFoundError(path)
            return read(path)

        with (patch.object(Path, 'read_bytes', read_bytes),
              patch.object(CodexNativeQualificationPolicy, 'EXECUTABLE', str(self.executable))):
            self.assert_refused('unsupported-capability', 'verification tool unavailable',
                                include_structural_methods=True)
        self.assertEqual(self.controller_bytes(self.fixture.state), before)

    def test_existing_collector_refuses_first_profile_target_before_staging(self):
        target = self.prepare()['preparation']['descriptor']
        collector = CodexNativeQualificationCollector()
        directory = self.fixture.base / 'structural-collection'
        with self.assertRaisesRegex(EOSValidationError, 'Native structural target is not assessed'):
            collector.collect(target, directory, {}, revalidate=lambda: self.fail('entered collection'))
        self.assertFalse(directory.exists())

    def test_refuses_hot_rollback_and_interrupted_wal_without_recovery(self):
        for mode, expected_generation, sidecars in (
                ('delete', 1, {'-journal'}), ('wal', 2, {'-wal', '-shm'})):
            with self.subTest(mode=mode):
                state = self.interrupted_state(mode)
                before = self.controller_bytes(state)
                database = self.ledger.path.name
                self.assertEqual(set(before), {database, *(database + suffix for suffix in sidecars)})
                if mode == 'delete':
                    self.assertEqual(before[database + '-journal'][:8], bytes.fromhex('d9d505f920a163d7'))
                    self.assertNotEqual(before[database], self.ledger.path.read_bytes())

                for generation in (expected_generation, 0):
                    with patch('eos.runtime.ledger.sqlite3.connect', side_effect=AssertionError('opened SQLite')):
                        status, refusal = self.preview_command(state=state, generation=generation)
                    self.assertEqual(status, 2)
                    self.assertEqual(refusal['error'], 'unavailable')
                    self.assertIn('recovery sidecars', refusal['message'])
                    self.assertEqual(self.controller_bytes(state), before)

                # A separate writable copy proves that these are real
                # recoverable artifacts, not empty sidecar sentinels.
                control = self.fixture.base / ('recovery-control-' + mode)
                shutil.copytree(state, control)
                with closing(RuntimeService(self.fixture.root, control, existing_only=True)) as service:
                    self.assertEqual(service.ledger.work('test')['generation'], expected_generation)
                recovered = self.controller_bytes(control)
                self.assertEqual(set(recovered), {database})
                self.assertNotEqual(recovered[database], before[database])

    def test_refuses_wal_format_even_without_sidecars(self):
        with closing(sqlite3.connect(self.ledger.path)) as db:
            self.assertEqual(db.execute('PRAGMA journal_mode=wal').fetchone()[0], 'wal')
        before = self.controller_bytes(self.fixture.state)
        self.assertEqual(set(before), {self.ledger.path.name})
        with patch('eos.runtime.ledger.sqlite3.connect', side_effect=AssertionError('opened SQLite')):
            status, refusal = self.preview_command()
        self.assertEqual(status, 2)
        self.assertIn('rollback-format', refusal['message'])
        self.assertEqual(self.controller_bytes(self.fixture.state), before)

    def test_refuses_active_provider_operation_before_events_or_material(self):
        with ProviderProfiles(self.service)._operation_lock():
            before = self.controller_bytes(self.fixture.state)
            self.assertEqual(set(before), {self.ledger.path.name, 'provider-operation.lock'})
            self.assertFalse(any(event['kind'].startswith('provider-')
                                 for event in self.ledger.export('test')['events']))
            with patch.object(CodexInitialQualification, 'prepare', side_effect=AssertionError('checked build')):
                status, refusal = self.preview_command()
            self.assertEqual(status, 2)
            self.assertEqual(refusal['error'], 'denied')
            self.assertIn('provider operation is active', refusal['message'])
            self.assertEqual(self.controller_bytes(self.fixture.state), before)

    def test_existing_idle_lock_is_held_read_only_through_preview(self):
        with ProviderProfiles(self.service)._operation_lock():
            pass
        lock = self.ledger.directory / 'provider-operation.lock'
        original = CodexInitialQualification.prepare
        before = self.controller_bytes(self.fixture.state)

        def check_shared_lease(descriptor):
            with lock.open('rb') as contender, self.assertRaises(BlockingIOError):
                fcntl.flock(contender.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return original(descriptor)

        with patch.object(CodexInitialQualification, 'prepare', side_effect=check_shared_lease):
            self.assertEqual(self.preview_command()[0], 0)
        self.assertEqual(self.controller_bytes(self.fixture.state), before)

    def test_refuses_lock_created_or_modified_during_preview(self):
        lock = self.ledger.directory / 'provider-operation.lock'
        original = CodexInitialQualification.prepare

        def change_lock(descriptor):
            result = original(descriptor)
            if lock.exists():
                lock.write_bytes(b'changed by contender')
            else:
                with ProviderProfiles(self.service)._operation_lock():
                    pass
                lock.unlink()  # A transient first operation still changes the directory.
            return result

        with patch.object(CodexInitialQualification, 'prepare', side_effect=change_lock):
            self.assert_refused('conflicting-authority', 'Controller changed')
            self.assertFalse(lock.exists())
            with ProviderProfiles(self.service)._operation_lock():
                pass
            self.assert_refused('conflicting-authority', 'Provider operation lock changed')
            self.assertEqual(lock.read_bytes(), b'changed by contender')

    def test_refuses_committed_work_change_during_preview(self):
        original = CodexInitialQualification.prepare

        def pause_work(descriptor):
            result = original(descriptor)
            self.service.pause('test')
            return result

        with patch.object(CodexInitialQualification, 'prepare', side_effect=pause_work):
            with self.assertRaisesRegex(EOSValidationError, 'Controller changed'):
                self.prepare()
        self.assertEqual(self.ledger.work('test')['generation'], 2)
        self.assertEqual(self.ledger.work('test')['state'], 'paused')

    def test_refuses_sidecar_that_appears_during_preview(self):
        original = CodexInitialQualification.prepare
        sidecar = self.ledger.path.with_name(self.ledger.path.name + '-wal')
        before = self.controller_bytes(self.fixture.state)

        def add_sidecar(descriptor):
            result = original(descriptor)
            sidecar.write_bytes(b'appeared during preview')
            return result

        with patch.object(CodexInitialQualification, 'prepare', side_effect=add_sidecar):
            status, refusal = self.preview_command()
        self.assertEqual(status, 2)
        self.assertIn('recovery sidecars', refusal['message'])
        self.assertEqual(self.controller_bytes(self.fixture.state), {**before, sidecar.name: b'appeared during preview'})

    def test_current_schema_updates_only_the_three_changed_documents(self):
        base = CodexNativeQualificationPolicy().requirements
        current = self.prepare()['preparation']['schema_requirements']
        self.assertEqual(current['source_commit'], 'c40729ea5cf8e947481b130c59807273eda2f8e9')
        self.assertEqual(current['files'].keys(), base['files'].keys())
        self.assertEqual(len(current['files']), 15)
        self.assertEqual({name for name in current['files'] if current['files'][name] != base['files'][name]},
                         {'ClientRequest.json', 'ServerNotification.json', 'v1/InitializeParams.json'})

    def test_refuses_stale_generation_snapshot_or_principal(self):
        for changes in ({'generation': 0}, {'generation': True}, {'snapshot_id': 'stale'},
                        {'principal_binding_id': 'different-operator'}):
            with self.subTest(changes=changes):
                self.assert_refused('conflicting-authority', **changes)
        with patch('eos.runtime.provider_profiles.os', wraps=os) as provider_os:
            provider_os.getuid.return_value = os.getuid() + 1
            self.assert_refused('denied', 'Enrolled current operator')

    def test_requires_the_unique_exact_enrolment_event(self):
        event = next(e for e in self.ledger.export('test')['events'] if e['kind'] == 'enrolled')
        self.ledger.db.execute('DELETE FROM events WHERE sequence=?', (event['sequence'],))
        self.assert_refused('conflicting-authority', 'enrolment event')
        self.ledger.event('test', 'enrolled', {**event['payload'], 'decision_rights': ['different']})
        self.assert_refused('conflicting-authority', 'enrolment event')
        self.ledger.event('test', 'enrolled', event['payload'])
        self.assert_refused('conflicting-authority', 'enrolment event')

    def test_even_matching_enrolment_must_pin_a_current_decision(self):
        binding = loads(self.ledger.work('test')['binding'])
        refs = self.service._snapshot(self.snapshot)['authority_refs']
        for ref in (next(ref for ref in refs if ref['kind'] == 'handover'),
                    {**binding['approval_ref'], 'sha256': '0' * 64}):
            with self.subTest(ref=ref):
                revised = canonical({**binding, 'approval_ref': ref})
                self.ledger.db.execute('UPDATE work SET binding=? WHERE initiative=?', (revised, 'test'))
                self.ledger.db.execute("UPDATE events SET payload=? WHERE kind='enrolled'", (revised,))
                self.assert_refused('conflicting-authority', 'approval is outside current authority')

    def test_authority_drift_during_input_checks_is_refused(self):
        original = CodexInitialQualification.prepare

        def change_approval(descriptor):
            result = original(descriptor)
            (self.fixture.root / 'docs/approval.md').write_text('# Test Approval\n\n## Decision\n\nChanged.\n')
            return result

        with patch.object(CodexInitialQualification, 'prepare', side_effect=change_approval):
            self.assert_refused('conflicting-authority', 'Context changed')

    def test_refuses_provider_history_and_orphan_material(self):
        orphan = self.ledger.directory / 'providers'
        orphan.symlink_to(self.ledger.directory / 'missing', target_is_directory=True)
        self.assert_refused('denied', 'Unrecorded provider material')
        orphan.unlink()
        self.ledger.event('test', 'provider-runtime-qualification-started', {})
        self.assert_refused('denied', 'without provider history')

    def test_refuses_decision_attempt_or_paused_work(self):
        self.ledger.db.execute("INSERT INTO decisions VALUES ('decided','test','{}')")
        self.assert_refused('denied')
        self.ledger.db.execute('DELETE FROM decisions')
        self.ledger.db.execute("INSERT INTO attempts VALUES ('attempted','test','failed','{}')")
        self.assert_refused('denied')
        self.ledger.db.execute('DELETE FROM attempts')
        self.service.pause('test')
        self.assert_refused('denied', generation=2)

    def test_refuses_executable_or_metadata_drift_and_aliases(self):
        for path, code in [(self.executable, 'unsupported-capability'),
                           *((self.package / name, 'conflicting-authority') for name in self.metadata)]:
            with self.subTest(path=path):
                original = path.read_bytes()
                path.write_bytes(b'changed')
                self.assert_refused(code)
                path.write_bytes(original)
                alias = path.with_suffix('.alias')
                path.rename(alias)
                path.symlink_to(alias)
                self.assert_refused(code)
                path.unlink()
                alias.rename(path)

    def test_unknown_target_and_existing_application_paths_stay_closed(self):
        before = self.ledger.export('test')
        with self.assertRaisesRegex(EOSValidationError, 'not assessed for preparation'):
            self.prepare(descriptor_id='unassessed')
        self.prepare()
        with self.assertRaisesRegex(EOSValidationError, 'Only the assessed provider executable'):
            self.service.provider_prepare('test', self.executable)
        with self.assertRaisesRegex(EOSValidationError, 'qualification is unavailable'):
            self.service.provider_qualify('test', 'no-profile', self.descriptor['descriptor_id'], confirm=True)
        self.assertEqual(self.ledger.export('test'), before)
        self.assertFalse((self.ledger.directory / 'providers').exists())
        self.assertFalse((self.ledger.directory / 'qualifications').exists())
