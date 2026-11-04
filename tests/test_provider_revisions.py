"""Disposable, credential-free revision oracles; never native qualification."""
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, digest, loads
from eos.runtime.adapters.codex_runtime_catalog import CodexRuntimeCatalog
from eos.runtime.provider_profiles import ProviderProfiles
from eos.runtime.service import RuntimeService
from tests import test_provider_identity as identity_tests


class FixedQualificationCollector:
    scope = 'offline-conformance'

    def __init__(self, service):
        self.service = service
        self.fault = None
        self.callback = None
        self.calls = 0

    def collect(self, target, directory, intent, *, revalidate):
        self.calls += 1
        row = self.service.ledger.db.execute("SELECT payload FROM events WHERE kind='provider-runtime-qualification-started' ORDER BY sequence DESC").fetchone()
        assert loads(row[0]) == intent  # Durable before the fixed process starts.
        if self.callback:
            self.callback()
        if self.fault == 'interrupt':
            raise RuntimeError('lost fixed-helper acknowledgement')
        revalidate()
        cfg_sha = hashlib.sha256((directory / 'config.toml').read_bytes()).hexdigest()
        # Actual isolated Python process, not the candidate executable. Its
        # synthetic proof must stay visibly offline and cannot admit Codex.
        program = "import json,sys; value=json.load(sys.stdin); print(json.dumps(value,sort_keys=True))"
        result = subprocess.run([sys.executable, '-I', '-c', program], input=json.dumps({'version': target['version']}),
                                capture_output=True, text=True, timeout=5, env={'PATH': '/usr/bin:/bin'})
        assert result.returncode == 0
        checks = []
        for name in target['required_checks']:
            proof = {'schema_version': 1, 'check_id': name, 'outcome': 'passed',
                     'descriptor_sha256': digest(target), 'adapter_source_sha256': intent['adapter_source_sha256'],
                     'fixture_configuration_sha256': cfg_sha, 'scope': self.scope}
            if self.fault == 'extra-proof':
                proof['unapproved'] = True
            path = directory / (name + '.json')
            with path.open('x') as stream:
                stream.write(canonical(proof))
            path.chmod(0o600)
            checks.append({'schema_version': 1, 'check_id': name, 'outcome': 'passed',
                           'path': path.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
        if self.fault == 'missing': checks.pop()
        if self.fault == 'duplicate': checks[-1] = checks[0]
        if self.fault == 'failed': checks[0]['outcome'] = 'failed'
        if self.fault == 'bad-digest': checks[0]['sha256'] = '0' * 64
        if self.fault == 'escape': checks[0]['path'] = '../outside.json'
        revalidate()
        return {'schema_version': 1, 'version': 'wrong' if self.fault == 'version' else json.loads(result.stdout)['version'],
                'checks': checks}


class RecordedIdentityProbe:
    def __init__(self, identity):
        self.identity = identity

    def observe(self, profile, configuration, *, revalidate):
        revalidate()
        return {'identity': self.identity}


class ProviderRevisionTests(unittest.TestCase):
    def setUp(self):
        self.oracle = identity_tests.ProviderIdentityTests()
        self.oracle.setUp()
        self.addCleanup(self.oracle.doCleanups)
        self.service = self.oracle.service
        self.f = self.oracle.f
        prepared = self.oracle.prepare()
        self.observation = self.oracle.observe(prepared)['latest_observation']
        self.profile = self.oracle.profiles._stored_profile('test')
        self.before = self.service.ledger.export('test')
        self.config_bytes = Path(self.profile['configuration_file']).read_bytes()
        self.old_bytes = self.oracle.helper.read_bytes()
        self.new_bytes = b'#!/bin/sh\n# Offline candidate: never executed.\nexit 91\n'
        self.old = CodexRuntimeCatalog.descriptor(self.profile['pinned_provider_version'], self.profile['executable_sha256'],
                                                 host=sys.platform, architecture=platform.machine())
        self.target = CodexRuntimeCatalog.descriptor('fixture-next', hashlib.sha256(self.new_bytes).hexdigest(),
                                                    host=sys.platform, architecture=platform.machine())
        self.catalog = CodexRuntimeCatalog([self.old, self.target])
        self.collector = FixedQualificationCollector(self.service)
        self.profiles = ProviderProfiles(self.service, catalog=self.catalog, qualifier=self.collector,
                                        probe=RecordedIdentityProbe(self.observation['identity']))
        self.oracle.helper.write_bytes(self.new_bytes)

    def qualify(self):
        return self.profiles.qualify('test', self.profile['profile_id'], self.target['descriptor_id'], confirm=True)

    def preview(self):
        q = self.qualify()
        backup = self.profiles.backup('test', self.profile['profile_id'], confirm=True)
        return self.profiles.transition_preview('test', self.profile['profile_id'], self.target['descriptor_id'],
                                                q['qualification_id'], backup['backup_path'])

    def transition(self):
        value = self.preview()
        return self.profiles.transition('test', value, confirm=True), value

    def test_changed_seal_status_is_read_only_and_historical_not_success(self):
        before = self.service.ledger.export('test')
        with patch('subprocess.Popen') as launch:
            status = self.profiles.status('test')
        launch.assert_not_called()
        self.assertEqual(status['state'], 'executable-changed')
        self.assertFalse(status['native_eligible'])
        self.assertEqual(status['historical_observation_count'], 1)
        self.assertIsNone(status['latest_observation'])
        self.assertEqual(before, self.service.ledger.export('test'))

    def test_shipped_qualifier_cannot_be_installed_by_data_or_cli(self):
        profiles = ProviderProfiles(self.service, catalog=self.catalog)
        before = self.service.ledger.export('test')
        with patch('subprocess.Popen') as launch:
            with self.assertRaisesRegex(EOSValidationError, 'unavailable'):
                profiles.qualify('test', self.profile['profile_id'], self.target['descriptor_id'], confirm=True)
        launch.assert_not_called()
        self.assertEqual(before, self.service.ledger.export('test'))
        self.assertFalse((self.service.ledger.directory / 'qualifications').exists())

    def test_qualified_transition_preserves_history_and_invalidates_old_observation(self):
        status, view = self.transition()
        after = self.service.ledger.export('test')
        self.assertEqual(after['events'][:len(self.before['events'])], self.before['events'])
        for field in ('binding', 'snapshot_id', 'state'):
            self.assertEqual(after['work'][field], self.before['work'][field])
        self.assertEqual(Path(self.profile['configuration_file']).read_bytes(), self.config_bytes)
        self.assertEqual(self.profiles._stored_profile('test'), self.profile)
        self.assertEqual(status['state'], 'identity-unobserved')
        self.assertEqual(status['runtime_revision'], view['preview']['transition_id'])
        self.assertIsNone(status['latest_observation']); self.assertIsNone(status['expected_identity'])
        self.assertEqual(status['historical_observation_count'], 1)
        self.assertEqual(status['runtime_qualification_scope'], 'offline-conformance')
        self.assertEqual(status['worker_eligibility'], 'unverified-and-disabled')
        self.assertFalse(status['genuine_dispatch_enabled']); self.assertFalse(status['control_verification_complete'])
        with self.assertRaises(EOSValidationError):
            self.profiles.bind('test', self.profile['profile_id'], self.observation['observation_id'], confirm=True)
        self.assertEqual(after, self.service.ledger.export('test'))

    def test_fresh_revision_receipt_is_required_for_separate_binding(self):
        status, _ = self.transition()
        state = self.profiles.observe('test', self.profile['profile_id'], confirm=True)
        receipt = state['latest_observation']
        self.assertEqual(receipt['runtime_revision'], status['runtime_revision'])
        bound = self.profiles.bind('test', self.profile['profile_id'], receipt['observation_id'], confirm=True)
        self.assertEqual(bound['state'], 'expected-bound-metadata-only')
        self.assertFalse(bound['genuine_dispatch_enabled'])

    def test_offline_proof_never_admits_actual_native_probe_or_default_transition(self):
        view = self.preview()
        default = ProviderProfiles(self.service, catalog=self.catalog)
        with self.assertRaises(EOSValidationError): default.transition('test', view, confirm=True)
        self.profiles.transition('test', view, confirm=True)
        self.profiles.probe = self.profiles.adapter.probe
        with patch('subprocess.Popen') as launch:
            with self.assertRaisesRegex(EOSValidationError, 'Offline qualification'):
                self.profiles.observe('test', self.profile['profile_id'], confirm=True)
        launch.assert_not_called()

    def test_preview_is_exact_read_only_and_confirmation_does_not_retype_values(self):
        view = self.preview(); before = self.service.ledger.export('test')
        self.assertEqual(view['preview_sha256'], digest(view['preview']))
        for key in ('predecessor_sha256', 'target_descriptor_sha256', 'qualification_sha256', 'generation'):
            self.assertIn(key, view['preview'])
        with self.assertRaises(EOSValidationError): self.profiles.transition('test', view)
        changed = copy.deepcopy(view); changed['preview']['generation'] = True
        changed['preview_sha256'] = digest(changed['preview'])
        with self.assertRaises(EOSValidationError): self.profiles.transition('test', changed, confirm=True)
        self.assertEqual(before, self.service.ledger.export('test'))
        directory = self.service.ledger.directory / 'previews'; directory.mkdir(mode=0o700)
        file = directory / (view['preview']['transition_id'] + '.json')
        file.write_text(json.dumps(view)); file.chmod(0o600)
        with patch('subprocess.Popen') as launch:
            status = self.profiles.transition_file('test', file, confirm=True)
        launch.assert_not_called()
        self.assertEqual(status['last_transition']['transition_id'], view['preview']['transition_id'])

    def test_restart_and_lost_output_find_committed_id_without_replay(self):
        status, view = self.transition()
        self.service.close()
        service = RuntimeService(self.f.root, self.f.state); self.addCleanup(service.close)
        profiles = ProviderProfiles(service, catalog=self.catalog, qualifier=FixedQualificationCollector(service))
        before = service.ledger.export('test')
        recovered = profiles.status('test')
        self.assertEqual(recovered['runtime_revision'], status['runtime_revision'])
        self.assertEqual(recovered['last_transition']['transition_id'], view['preview']['transition_id'])
        with self.assertRaises(EOSValidationError): profiles.transition('test', view, confirm=True)
        self.assertEqual(before, service.ledger.export('test'))

    def test_atomic_rollback_has_no_partial_publication_and_same_preview_can_retry_explicitly(self):
        view = self.preview(); before = self.service.ledger.export('test')
        original = self.service.ledger.event
        def interrupted(initiative, kind, payload):
            if kind == 'provider-runtime-transition-completed': raise RuntimeError('precommit interruption')
            return original(initiative, kind, payload)
        with patch.object(self.service.ledger, 'event', side_effect=interrupted):
            with self.assertRaises(RuntimeError): self.profiles.transition('test', view, confirm=True)
        self.assertEqual(before, self.service.ledger.export('test'))
        self.assertIsNone(self.profiles.status('test')['last_transition'])
        self.profiles.transition('test', view, confirm=True)

    def test_pause_before_and_after_transition_never_resumes(self):
        view = self.preview(); self.service.pause('test')
        before = self.service.ledger.export('test')
        with self.assertRaises(EOSValidationError): self.profiles.transition('test', view, confirm=True)
        self.assertEqual(before, self.service.ledger.export('test'))
        self.assertEqual(self.service.ledger.work('test')['state'], 'paused')

    def test_pause_after_committed_transition_preserves_revision(self):
        state, _ = self.transition(); self.service.pause('test')
        self.assertEqual(self.profiles.status('test')['runtime_revision'], state['runtime_revision'])
        self.assertEqual(self.service.ledger.work('test')['state'], 'paused')

    def test_pending_lease_stale_generation_and_unknown_preview_fields_refuse(self):
        view = self.preview(); before = self.service.ledger.export('test')
        with self.profiles._operation_lock():
            with self.assertRaises(EOSValidationError): self.profiles.transition('test', view, confirm=True)
        for key, val in (('generation', view['preview']['generation'] - 1), ('profile_id', 'wrong'),
                         ('qualification_id', 'wrong'), ('unapproved', 'value')):
            modified = copy.deepcopy(view); modified['preview'][key] = val
            modified['preview_sha256'] = digest(modified['preview'])
            with self.subTest(key=key), self.assertRaises(EOSValidationError):
                self.profiles.transition('test', modified, confirm=True)
        self.assertEqual(before, self.service.ledger.export('test'))

    def test_changed_target_config_authority_backup_or_proof_prevents_commit(self):
        for kind in ('target', 'configuration', 'authority', 'backup', 'proof', 'source'):
            case = ProviderRevisionTests(); case.setUp()
            try:
                view = case.preview()
                before = case.service.ledger.export('test')
                if kind == 'target': case.oracle.helper.write_bytes(b'changed')
                if kind == 'configuration': Path(case.profile['configuration_file']).write_bytes(b'changed')
                if kind == 'authority': (case.f.root / 'docs/approval.md').write_text('changed')
                if kind == 'backup': Path(view['preview']['backup_path']).write_bytes(b'changed')
                if kind == 'proof':
                    (case.service.ledger.directory/'qualifications'/view['preview']['qualification_id']/'version.json').write_text('changed')
                source = patch.object(case.catalog, 'source_sha256', return_value='0'*64) if kind == 'source' else patch.dict(os.environ, {})
                with source, self.subTest(kind=kind), self.assertRaises(EOSValidationError):
                    case.profiles.transition('test', view, confirm=True)
                self.assertEqual(before, case.service.ledger.export('test'))
            finally: case.doCleanups()

    def test_post_transition_executable_drift_is_structured_and_never_native(self):
        self.transition(); self.oracle.helper.write_bytes(b'changed again')
        with patch('subprocess.Popen') as launch:
            state = self.profiles.status('test')
            with self.assertRaises(EOSValidationError):
                self.profiles.observe('test', self.profile['profile_id'], confirm=True)
        launch.assert_not_called(); self.assertEqual(state['state'], 'executable-changed')
        self.assertIsNotNone(state['last_transition'])

    def test_qualification_evidence_failures_are_terminal_and_not_passes(self):
        for kind in ('missing', 'duplicate', 'failed', 'bad-digest', 'escape', 'extra-proof', 'version'):
            case = ProviderRevisionTests(); case.setUp()
            try:
                case.collector.fault = kind
                with self.subTest(kind=kind), self.assertRaises(EOSValidationError): case.qualify()
                events = case.profiles._events('test')
                self.assertEqual(events[-1]['kind'], 'provider-runtime-qualification-failed')
                self.assertFalse(any(e['kind'] == 'provider-runtime-qualified' for e in events))
                self.assertEqual(case.profiles._stored_profile('test'), case.profile)
            finally: case.doCleanups()

    def test_qualification_interruption_is_durable_uncertain_and_not_replayed(self):
        self.collector.fault = 'interrupt'
        with self.assertRaises(RuntimeError): self.qualify()
        self.assertEqual(self.profiles._events('test')[-1]['kind'], 'provider-runtime-qualification-uncertain')
        with self.assertRaises(EOSValidationError): self.qualify()
        self.assertEqual(self.collector.calls, 1)
        self.assertEqual(self.service.ledger.work('test')['state'], 'blocked')

    def test_qualification_pause_retains_pause_and_uncertainty(self):
        self.collector.callback = lambda: self.service.pause('test')
        with self.assertRaises(EOSValidationError): self.qualify()
        self.assertEqual(self.service.ledger.work('test')['state'], 'paused')
        self.assertEqual(self.profiles._events('test')[-1]['kind'], 'provider-runtime-qualification-uncertain')

    def test_bound_drift_pending_question_decision_and_attempt_refuse_before_helper(self):
        for kind in ('bound', 'drift', 'pending', 'question', 'decision', 'attempt'):
            case = ProviderRevisionTests(); case.setUp()
            try:
                ledger = case.service.ledger
                if kind in ('bound', 'drift'):
                    ledger.event('test', 'provider-identity-' + ('bound' if kind == 'bound' else 'drifted'), {})
                if kind == 'pending': ledger.event('test', 'provider-observation-started', {})
                if kind == 'question': ledger.db.execute("UPDATE work SET question='{}' WHERE initiative='test'")
                if kind == 'decision': ledger.db.execute("INSERT INTO decisions VALUES('x','test','{}')")
                if kind == 'attempt': ledger.db.execute("INSERT INTO attempts VALUES('x','test','outcome-uncertain','{}')")
                before = ledger.export('test')
                with self.subTest(kind=kind), self.assertRaises(EOSValidationError): case.qualify()
                self.assertEqual(case.collector.calls, 0)
                self.assertEqual(before, ledger.export('test'))
            finally: case.doCleanups()

    def test_wrong_actor_confirmation_and_descriptor_are_read_only(self):
        before = self.service.ledger.export('test')
        with self.assertRaises(EOSValidationError):
            self.profiles.qualify('test', self.profile['profile_id'], self.target['descriptor_id'])
        with self.assertRaises(EOSValidationError):
            self.profiles.qualify('test', 'wrong', self.target['descriptor_id'], confirm=True)
        with self.assertRaises(EOSValidationError):
            self.profiles.qualify('test', self.profile['profile_id'], 'unreviewed', confirm=True)
        with patch('eos.runtime.provider_profiles.os.getuid', return_value=-1):
            with self.assertRaises(EOSValidationError): self.qualify()
        self.assertEqual(before, self.service.ledger.export('test'))

    def test_partial_unknown_and_mutated_transition_records_fail_closed(self):
        view = self.preview()
        self.service.ledger.event('test', 'provider-runtime-transition-intent',
                                  {'schema_version': 1, 'preview': view['preview'], 'preview_sha256': view['preview_sha256']})
        with self.assertRaises(EOSValidationError): self.profiles.status('test')

    def test_mutated_committed_profile_is_not_reinterpreted_as_a_new_revision(self):
        self.transition()
        row = self.service.ledger.db.execute("SELECT sequence,payload FROM events WHERE kind='provider-runtime-transition-completed'").fetchone()
        value = loads(row['payload']); value['profile']['principal_binding_id'] = 'other'
        self.service.ledger.db.execute('UPDATE events SET payload=? WHERE sequence=?', (canonical(value), row['sequence']))
        with self.assertRaises(EOSValidationError): self.profiles.status('test')

    def test_backup_is_separate_private_and_required_without_changing_state(self):
        self.qualify(); before = self.service.ledger.export('test')
        with self.assertRaises(EOSValidationError): self.profiles.backup('test', self.profile['profile_id'])
        backup = self.profiles.backup('test', self.profile['profile_id'], confirm=True)
        self.assertEqual(Path(backup['backup_path']).stat().st_mode & 0o777, 0o600)
        self.assertEqual(Path(backup['backup_path']).read_bytes(), self.service.ledger.path.read_bytes())
        self.assertEqual(before, self.service.ledger.export('test'))

    def test_legacy_configuration_repair_does_not_become_general_repin(self):
        with self.assertRaises(EOSValidationError):
            self.profiles.update('test', self.profile['profile_id'], confirm=True)
        self.assertEqual(self.before, self.service.ledger.export('test'))

    def test_catalog_unknown_keys_types_and_platform_are_not_version_ranges(self):
        for key, value in (('schema_version', True), ('required_checks', []), ('provenance_policy', 'trust-installed'), ('unknown', 'x')):
            target = copy.deepcopy(self.target); target[key] = value
            with self.subTest(key=key), self.assertRaises(EOSValidationError): CodexRuntimeCatalog([target])
        with patch('eos.runtime.adapters.codex_runtime_catalog.platform.machine', return_value='wrong'):
            with self.assertRaises(EOSValidationError): self.qualify()

    def test_reusable_second_revision_uses_new_build_data_not_pair_code(self):
        first, _ = self.transition()
        self.profiles.observe('test', self.profile['profile_id'], confirm=True)
        third_bytes = b'#!/bin/sh\n# Another offline build, not executed.\nexit 92\n'
        third = CodexRuntimeCatalog.descriptor('fixture-third', hashlib.sha256(third_bytes).hexdigest(),
                                               host=sys.platform, architecture=platform.machine())
        self.profiles.revisions.catalog = CodexRuntimeCatalog([self.old, self.target, third])
        self.oracle.helper.write_bytes(third_bytes)
        q = self.profiles.qualify('test', self.profile['profile_id'], third['descriptor_id'], confirm=True)
        backup = self.profiles.backup('test', self.profile['profile_id'], confirm=True)
        preview = self.profiles.transition_preview('test', self.profile['profile_id'], third['descriptor_id'],
                                                   q['qualification_id'], backup['backup_path'])
        result = self.profiles.transition('test', preview, confirm=True)
        self.assertNotEqual(first['runtime_revision'], result['runtime_revision'])
        self.assertEqual(result['runtime_executable_sha256'], third['executable_sha256'])
        self.assertEqual(result['historical_observation_count'], 2)
        self.assertEqual(result['profile_id'], self.profile['profile_id'])

    def test_stale_qualification_or_backup_does_not_refresh_itself(self):
        view = self.preview()
        self.service.ledger.db.execute("UPDATE work SET generation=generation+1 WHERE initiative='test'")
        before = self.service.ledger.export('test')
        with self.assertRaises(EOSValidationError): self.profiles.transition('test', view, confirm=True)
        self.assertEqual(before, self.service.ledger.export('test'))

    def test_unknown_runtime_event_and_unhashable_scope_fail_with_domain_error(self):
        q = self.qualify()
        row = self.service.ledger.db.execute("SELECT sequence,payload FROM events WHERE kind='provider-runtime-qualified'").fetchone()
        value = loads(row['payload']); value['scope'] = []
        self.service.ledger.db.execute('UPDATE events SET payload=? WHERE sequence=?', (canonical(value), row['sequence']))
        with self.assertRaises(EOSValidationError):
            self.profiles.revisions._qualification('test', q['qualification_id'], self.profile,
                                                   self.profiles.revisions.legacy_revision(self.profile))
        self.service.ledger.event('test', 'provider-runtime-unknown', {})
        with self.assertRaises(EOSValidationError): self.profiles.status('test')

    def test_evidence_symlink_and_group_readable_file_cannot_qualify(self):
        view = self.preview()
        proof = self.service.ledger.directory/'qualifications'/view['preview']['qualification_id']/'version.json'
        content = proof.read_bytes()
        proof.chmod(0o644)
        with self.assertRaises(EOSValidationError): self.profiles.transition('test', view, confirm=True)
        proof.unlink(); outside = self.f.base/'outside-proof.json'; outside.write_bytes(content)
        proof.symlink_to(outside)
        with self.assertRaises(EOSValidationError): self.profiles.transition('test', view, confirm=True)

    def test_old_revision_receipt_cannot_be_relabelled_by_matching_generation(self):
        self.transition()
        self.profiles.observe('test', self.profile['profile_id'], confirm=True)
        row = self.service.ledger.db.execute("SELECT sequence,payload FROM events WHERE kind='provider-identity-observed' ORDER BY sequence DESC").fetchone()
        receipt = loads(row['payload']); receipt['runtime_revision'] = 'old-runtime'
        self.service.ledger.db.execute('UPDATE events SET payload=? WHERE sequence=?', (canonical(receipt), row['sequence']))
        with self.assertRaises(EOSValidationError):
            self.profiles.bind('test', self.profile['profile_id'], receipt['observation_id'], confirm=True)

    def test_transition_qualification_never_supplies_execution_controls(self):
        self.transition(); before = self.service.ledger.export('test')
        with patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError): self.service.execute('test', self.f.request(self.service))
        launch.assert_not_called()
        after = self.service.ledger.export('test')
        self.assertEqual(before['work'], after['work'])
        self.assertEqual(after['attempts'], [])
        self.assertEqual(after['events'][:-1], before['events'])
        self.assertEqual(after['events'][-1]['kind'], 'dispatch-blocked')

    def test_missing_executable_is_structured_without_profile_or_configuration_repair(self):
        self.oracle.helper.unlink()
        with patch('subprocess.Popen') as launch:
            state = self.profiles.status('test')
        launch.assert_not_called()
        self.assertEqual(state['state'], 'executable-changed')
        self.assertIsNone(state['observed_changed_executable_sha256'])
        self.assertEqual(Path(self.profile['configuration_file']).read_bytes(), self.config_bytes)

    def test_cli_reports_closed_qualifier_without_native_launch_or_state_change(self):
        from eos.interfaces.cli import main
        before = self.service.ledger.export('test')
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch('sys.stdout', stdout), patch('sys.stderr', stderr), patch('subprocess.Popen') as launch:
            result = main(['provider-qualify', '--root', str(self.f.root), '--initiative', 'test',
                           '--state-dir', str(self.f.state), '--profile-id', self.profile['profile_id'],
                           '--descriptor-id', self.target['descriptor_id'], '--confirm', '--json'])
        launch.assert_not_called()
        self.assertEqual(result, 2); self.assertEqual(stdout.getvalue(), '')
        self.assertEqual(json.loads(stderr.getvalue())['error'], 'unsupported-capability')
        self.assertEqual(before, self.service.ledger.export('test'))

    def test_package_and_source_use_identical_qualification_code_fingerprint(self):
        archive = self.f.base/'eos.pyz'
        subprocess.run([sys.executable, 'scripts/build-eos.py', '--output', str(archive)], check=True,
                       capture_output=True, timeout=10)
        program = ('import sys; sys.path.insert(0,sys.argv[1]); '
                   'from eos.runtime.adapters.codex_runtime_catalog import CodexRuntimeCatalog; '
                   'print(CodexRuntimeCatalog.source_sha256())')
        result = subprocess.run([sys.executable, '-I', '-c', program, str(archive)], capture_output=True,
                                text=True, timeout=10, env={'PATH':'/usr/bin:/bin'})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), self.catalog.source_sha256())

    def test_preview_file_refuses_foreign_actor_before_reading_body(self):
        with patch('eos.runtime.provider_profiles.os.getuid', return_value=-1), patch.object(Path, 'read_text') as read:
            with self.assertRaises(EOSValidationError):
                self.profiles.transition_file('test', self.service.ledger.directory/'previews/foreign.json', confirm=True)
        # Authority revalidation reads repository bytes, never this private body.
        read.assert_not_called()

    def test_invalid_intent_generation_is_not_a_reconcilable_uncertainty(self):
        self.collector.fault = 'interrupt'
        with self.assertRaises(RuntimeError): self.qualify()
        row = self.service.ledger.db.execute("SELECT sequence,payload FROM events WHERE kind='provider-runtime-qualification-started'").fetchone()
        value = loads(row['payload']); value['generation'] = True
        self.service.ledger.db.execute('UPDATE events SET payload=? WHERE sequence=?', (canonical(value), row['sequence']))
        with self.assertRaises(EOSValidationError): self.profiles.status('test')
