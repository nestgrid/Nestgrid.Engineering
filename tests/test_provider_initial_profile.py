"""First-profile preparation on disposable controllers, with no process or network."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
import platform
import sys
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, digest, loads
from eos.interfaces.cli import main
from eos.runtime.adapters.codex_identity_configuration import identity_configuration
from eos.runtime.adapters.codex_initial_qualification import CodexInitialQualification
from eos.runtime.adapters.codex_native_qualification_policy import CodexNativeQualificationPolicy
from eos.runtime.adapters.codex_provider_profile import CodexProviderProfile
from eos.runtime.adapters.codex_qualification_files import sha
from eos.runtime.adapters.codex_runtime_catalog import CodexRuntimeCatalog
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

    def prepare(self, **changes):
        return self.service.provider_prepare_initial_preview('test', self.descriptor['descriptor_id'],
                                                            **(self.inputs | changes))

    def assert_refused(self, code, message=None, **changes):
        before = self.ledger.export('test')
        with self.assertRaises(EOSValidationError) as failure:
            self.prepare(**changes)
        self.assertEqual(failure.exception.code, code)
        if message:
            self.assertIn(message, str(failure.exception))
        self.assertEqual(self.ledger.export('test'), before)

    def command(self, command, *args):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            status = main([command, '--root', str(self.fixture.root), '--initiative', 'test',
                           '--state-dir', str(self.fixture.state), '--json', *args])
        return status, json.loads(output.getvalue())

    def test_operator_prepares_exact_inputs_without_mutation(self):
        before = self.ledger.export('test')
        database = self.ledger.path.read_bytes()
        status, result = self.command('provider-prepare-initial-preview',
            '--descriptor-id', self.descriptor['descriptor_id'], '--snapshot', self.snapshot,
            '--expected-generation', '1', '--principal-binding-id', self.binding_id)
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
        with patch('eos.runtime.provider_profiles.os.getuid', return_value=os.getuid() + 1):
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
            self.service.provider_prepare_initial_preview('test', 'unassessed', **self.inputs)
        self.prepare()
        with self.assertRaisesRegex(EOSValidationError, 'Only the assessed provider executable'):
            self.service.provider_prepare('test', self.executable)
        with self.assertRaisesRegex(EOSValidationError, 'qualification is unavailable'):
            self.service.provider_qualify('test', 'no-profile', self.descriptor['descriptor_id'], confirm=True)
        self.assertEqual(self.ledger.export('test'), before)
        self.assertFalse((self.ledger.directory / 'providers').exists())
        self.assertFalse((self.ledger.directory / 'qualifications').exists())
