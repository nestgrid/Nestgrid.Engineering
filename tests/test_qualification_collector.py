"""Real collector/verifier oracles using fixed non-provider Python helpers only."""
import copy
import hashlib
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, loads
from eos.runtime.adapters.codex_qualification_collector import CodexQualificationCollector
from eos.runtime.adapters.codex_qualification_policy import CodexQualificationPolicy
from eos.runtime.adapters.codex_schema_contract import CodexSchemaContract
from eos.runtime.provider_profiles import ProviderProfiles
from eos.runtime.service import RuntimeService
from tests import test_provider_revisions as revisions


def schema_fixture():
    shapes = {
        'Initialize': {'clientInfo': {'type': 'object'}, 'experimentalApi': {'type': 'boolean'}},
        'Startup': {'authMode': {'enum': ['chatgpt']}, 'planType': {'type': 'string'}},
        'Config': {'includeLayers': {'type': 'boolean'}, 'config': {'type': 'object'},
                   'origins': {'type': 'object'}, 'layers': {'type': 'array'}},
        'Features': {'data': {'type': 'array'}, 'nextCursor': {'type': 'null'}},
        'Account': {'refreshToken': {'enum': [False]}, 'account': {'type': 'object'},
                    'requiresOpenaiAuth': {'type': 'boolean'}},
        'Sessions': {'refreshWorkspaceMetadata': {'enum': [False]}, 'sessions': {'type': 'array'}}}
    definitions = {name: {'type': 'object', 'required': list(props), 'properties': props}
                   for name, props in shapes.items()}
    names = dict(zip(('initialize', 'startup-account', 'config/read', 'experimentalFeature/list',
                      'account/read', 'accountSession/list'), shapes))
    requirements = {surface: [{'file': 'schema.json', 'pointer': '/$defs/' + name, 'type': 'object',
                               'required': list(shapes[name]), 'properties': shapes[name]}]
                    for surface, name in names.items()}
    return {'$defs': definitions}, copy.deepcopy(requirements)


class QualificationCollectorTests(unittest.TestCase):
    def setUp(self):
        self.case = revisions.ProviderRevisionTests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.service = self.case.service
        self.policy = self.policy_for()
        self.collector = CodexQualificationCollector(self.policy)
        self.case.profiles.revisions.qualifier = self.collector

    def policy_for(self, fault=None):
        schema, requirements = schema_fixture()
        requirements = copy.deepcopy(requirements)
        if fault == 'schema-missing-gated':
            del schema['$defs']['Initialize']['properties']['experimentalApi']
        if fault == 'schema-reference':
            schema['$defs']['Unreachable'] = {'$ref': '#/$defs/Absent'}
        if fault == 'schema-escape':
            schema['$defs']['Unreachable'] = {'$ref': '../protected.json#/foo'}
        if fault == 'schema-wrong-type':
            schema['$defs']['Sessions']['properties']['sessions']['type'] = 'object'
        script = self.case.f.base.resolve() / ('collector-' + (fault or 'valid') + '.py')
        program = '''import json,os,pathlib,sys,time
mode=sys.argv[1]
fault=FAULT
if fault=='deadline': time.sleep(30)
if fault=='overflow':
    sys.stdout.write('x'*100000);sys.exit(0)
if fault=='wrong-rejection' and mode=='configuration-loader':
    sys.stderr.write('Error: keyring unavailable\\n');sys.exit(1)
if fault=='earlier-layer' and mode=='configuration-loader':
    sys.stderr.write('Error: config.toml parse failed\\n');sys.exit(1)
if mode=='vendor-provenance':
    if fault=='provenance':sys.exit(1)
    print('fixture-origin-verified')
elif mode=='version':print('codex-cli '+('wrong' if fault=='version' else 'fixture-next'))
elif mode=='public-schema':
    out=pathlib.Path(sys.argv[3]);out.mkdir(mode=0o700)
    raw='{' if fault=='truncated' else json.dumps(SCHEMA)
    fd=os.open(out/'schema.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:f.write(raw)
    if fault=='symlink':
        (out/'bad.json').symlink_to(out/'schema.json')
    print('schema-generated')
elif mode=='configuration-loader':
    sys.stderr.write('Error: default_permissions refers to undefined profile `eos_native_validation_missing`\\n')
    sys.exit(1)
'''.replace('FAULT', repr(fault)).replace('SCHEMA', repr(schema))
        script.write_text(program); script.chmod(0o600)
        interpreter = self.case.f.base.resolve() / 'fixed-python'
        if not interpreter.exists():
            shutil.copyfile(Path(sys.executable).resolve(), interpreter)
            interpreter.chmod(0o700)
        executable = str(interpreter)
        seals = {executable: hashlib.sha256(Path(executable).read_bytes()).hexdigest(),
                 str(script): hashlib.sha256(script.read_bytes()).hexdigest()}
        criteria = {
            'vendor-provenance': (0, 'fixture-origin-verified\n', '', 'fixed-helper-provenance-only'),
            'version': (0, '', '', 'exact-version-output'),
            'public-schema': (0, 'schema-generated\n', '', 'required-public-schema-shapes-only'),
            'configuration-loader': (1, '', 'Error: default_permissions refers to undefined profile `eos_native_validation_missing`\n',
                                     'unmanaged-bootstrap-stopped-at-missing-profile-only')}
        methods = {name: {'argv': [executable, '-I', str(script), name], 'seals': seals,
                          'criterion': dict(zip(('exit_code','stdout','stderr','meaning'), criterion))}
                   for name, criterion in criteria.items()}
        return CodexQualificationPolicy(fixture_methods=methods, schema_requirements=requirements)

    def qualify(self, fault=None):
        if fault:
            self.policy = self.policy_for(fault)
            self.collector = CodexQualificationCollector(self.policy)
            self.case.profiles.revisions.qualifier = self.collector
        return self.case.qualify()

    def evidence(self):
        events = self.case.profiles._events('test')
        q = next(e['payload'] for e in reversed(events) if e['kind']=='provider-runtime-qualified')
        root = self.service.ledger.directory / 'qualifications' / q['operation_id']
        return root, copy.deepcopy(q)

    def test_actual_process_results_are_recomputed_and_stay_offline(self):
        calls = []
        original = self.collector.supervisor.run
        def observed(*args, **kwargs):
            events = self.case.profiles._events('test')
            self.assertEqual(events[-1]['kind'], 'provider-runtime-qualification-started')
            calls.append(args[1]); return original(*args, **kwargs)
        with patch.object(self.collector.supervisor, 'run', side_effect=observed):
            result = self.qualify()
        self.assertEqual(len(calls), 4)
        self.assertTrue(all(str(self.case.oracle.helper) not in argv for argv in calls))
        self.assertEqual(result['scope'], 'offline-conformance')
        self.assertFalse(result['genuine_dispatch_enabled'])
        root, q = self.evidence()
        self.case.profiles.revisions._check_evidence(q, self.case.target)
        for check in q['checks']:
            proof = loads((root/check['path']).read_text())
            self.assertEqual(proof['schema_version'], 2)
            self.assertEqual(proof['result']['layer'], None)
        self.assertIn('missing-profile-only', loads((root/'configuration-loader.json').read_text())['result']['criterion'])

    def test_default_collector_has_no_native_method_or_launch(self):
        collector = CodexQualificationCollector()
        with patch('subprocess.Popen') as launch:
            with self.assertRaisesRegex(EOSValidationError, 'not assessed'):
                collector.collect(self.case.target, self.case.f.base, {}, revalidate=lambda: None)
        launch.assert_not_called()

    def test_wrong_or_earlier_loader_rejection_is_not_exit_code_success(self):
        for fault in ('wrong-rejection', 'earlier-layer'):
            with self.subTest(fault=fault):
                case = QualificationCollectorTests();case.setUp()
                try:
                    with self.assertRaises(EOSValidationError):case.qualify(fault)
                    events=case.case.profiles._events('test')
                    self.assertEqual(events[-1]['kind'], 'provider-runtime-qualification-failed')
                    start=next(e['payload'] for e in events if e['kind']=='provider-runtime-qualification-started')
                    root=case.service.ledger.directory/'qualifications'/start['operation_id']
                    proof=loads((root/'configuration-loader.json').read_text())
                    self.assertEqual(proof['outcome'],'failed')
                    self.assertEqual(proof['result']['criterion'],'unexpected-exit-or-diagnostic')
                finally:case.doCleanups()

    def test_schema_version_provenance_and_output_failures_never_qualify(self):
        for fault in ('schema-missing-gated','schema-reference','schema-escape','schema-wrong-type',
                      'truncated','symlink','version','provenance','overflow'):
            with self.subTest(fault=fault):
                case=QualificationCollectorTests();case.setUp()
                try:
                    with self.assertRaises(EOSValidationError):case.qualify(fault)
                    self.assertEqual(case.case.profiles._events('test')[-1]['kind'],'provider-runtime-qualification-failed')
                finally:case.doCleanups()

    def test_rehashed_proofs_cannot_forge_results_bindings_or_manifest(self):
        self.qualify()
        root,q=self.evidence()
        path=root/'version.json'; original=path.read_bytes()
        for field,value in (('bindings',{}),('bindings',[]),('assessor','model-says-pass'),
                            ('policy_sha256','0'*64),('result',{'layer':None,'criterion':'asserted'}),('files',{})):
            with self.subTest(field=field,value=value):
                proof=loads(original.decode());proof[field]=value
                path.write_text(canonical(proof))
                q['checks'][1]['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
                with self.assertRaises(EOSValidationError):
                    self.case.profiles.revisions._check_evidence(q,self.case.target)
        path.write_bytes(original)

    def test_rehashed_raw_result_and_plan_are_independently_rejected(self):
        self.qualify();root,q=self.evidence()
        for name in ('methods/version/diagnostics/stdout.bin','methods/version/plan.json'):
            path=root/name;original=path.read_bytes()
            proof_path=root/'version.json';original_proof=proof_path.read_bytes()
            path.write_bytes(b'codex-cli wrong\n' if name.endswith('.bin') else b'{}')
            proof=loads(original_proof.decode());proof['files'][name]=hashlib.sha256(path.read_bytes()).hexdigest()
            proof_path.write_text(canonical(proof));q['checks'][1]['sha256']=hashlib.sha256(proof_path.read_bytes()).hexdigest()
            with self.assertRaises(EOSValidationError):self.case.profiles.revisions._check_evidence(q,self.case.target)
            path.write_bytes(original);proof_path.write_bytes(original_proof)

    def test_artifact_missing_link_permissions_or_config_changes_refuse(self):
        self.qualify();root,q=self.evidence()
        path=root/'methods/version/diagnostics/stdout.bin';raw=path.read_bytes()
        path.unlink()
        with self.assertRaises(EOSValidationError):self.case.profiles.revisions._check_evidence(q,self.case.target)
        path.write_bytes(raw);path.chmod(0o600)
        path.chmod(0o644)
        with self.assertRaises(EOSValidationError):self.case.profiles.revisions._check_evidence(q,self.case.target)
        path.chmod(0o600)
        config=root/'methods/version/home/config.toml';config.write_text('changed')
        with self.assertRaises(EOSValidationError):self.case.profiles.revisions._check_evidence(q,self.case.target)

    def test_fixed_helper_drift_prevents_launch_and_leaves_uncertainty(self):
        script=Path(self.policy.methods(self.case.target)['version']['argv'][2])
        script.write_text('raise RuntimeError("changed")')
        with patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError):self.qualify()
        launch.assert_not_called()
        self.assertEqual(self.case.profiles._events('test')[-1]['kind'],'provider-runtime-qualification-uncertain')
        with self.assertRaisesRegex(EOSValidationError,'uncertain'):self.qualify()

    def test_pause_between_methods_preserves_uncertainty_and_no_replay(self):
        original=self.collector.supervisor.run
        def pausing(*args,**kwargs):
            result=original(*args,**kwargs)
            self.service.pause('test');return result
        with patch.object(self.collector.supervisor,'run',side_effect=pausing):
            with self.assertRaises(EOSValidationError):self.qualify()
        self.assertEqual(self.case.profiles._events('test')[-1]['kind'],'provider-runtime-qualification-uncertain')
        self.assertEqual(self.service.ledger.work('test')['state'],'paused')

    def test_native_relabel_and_old_normalised_proof_refuse(self):
        self.qualify();root,q=self.evidence()
        q['scope']='native-account-free'
        with self.assertRaises(EOSValidationError):self.case.profiles.revisions._check_evidence(q,self.case.target)
        old_case=revisions.ProviderRevisionTests();old_case.setUp()
        try:
            old_case.qualify()
            q=next(e['payload'] for e in old_case.profiles._events('test') if e['kind']=='provider-runtime-qualified')
            q['scope']='native-account-free'
            with self.assertRaisesRegex(EOSValidationError,'assessed concrete'):
                old_case.profiles.revisions._check_evidence(q,old_case.target)
        finally:old_case.doCleanups()

    def test_preview_and_restart_keep_offline_policy_and_no_native_admission(self):
        q=self.qualify()
        backup=self.case.profiles.backup('test',self.case.profile['profile_id'],confirm=True)
        view=self.case.profiles.transition_preview('test',self.case.profile['profile_id'],self.case.target['descriptor_id'],
                                                  q['qualification_id'],backup['backup_path'])
        status=self.case.profiles.transition('test',view,confirm=True)
        self.service.close()
        restarted=RuntimeService(self.case.f.root,self.case.f.state);self.addCleanup(restarted.close)
        fresh=ProviderProfiles(restarted,catalog=self.case.catalog,qualifier=CodexQualificationCollector(self.policy))
        self.assertEqual(fresh.status('test')['last_transition'],status['last_transition'])
        with self.assertRaises(EOSValidationError):fresh.transition('test',view,confirm=True)
        shipped=ProviderProfiles(restarted,catalog=self.case.catalog)
        with self.assertRaises(EOSValidationError):shipped.status('test')

    def test_schema_reference_resolution_and_constraint_siblings(self):
        schema,requirements=schema_fixture()
        field=schema['$defs']['Initialize']['properties']['experimentalApi']
        schema['$defs']['Initialize']['properties']['experimentalApi']={'$ref':'types.json#/$defs/Flag'}
        documents={'schema.json':schema,'types.json':{'$defs':{'Flag':field}}}
        self.assertEqual(set(CodexSchemaContract().verify(documents,requirements)),CodexSchemaContract.SURFACES)
        schema['$defs']['Initialize']['properties']['experimentalApi']['type']='string'
        with self.assertRaises(EOSValidationError):CodexSchemaContract().verify(documents,requirements)

    def test_supervision_deadline_has_retained_diagnostic_not_a_pass(self):
        with self.assertRaises(EOSValidationError):self.qualify('deadline')
        events=self.case.profiles._events('test')
        start=next(e['payload'] for e in events if e['kind']=='provider-runtime-qualification-started')
        root=self.service.ledger.directory/'qualifications'/start['operation_id']
        proof=loads((root/'vendor-provenance.json').read_text())
        self.assertEqual(proof['result']['layer'],'supervision')
        self.assertEqual(events[-1]['kind'],'provider-runtime-qualification-failed')

    def test_cancelled_launch_is_uncertain_and_restart_never_replays(self):
        original=self.collector.supervisor.run
        def cancelling(attempt,*args,**kwargs):
            self.collector.supervisor.cancel(attempt)
            return original(attempt,*args,**kwargs)
        with patch.object(self.collector.supervisor,'run',side_effect=cancelling),patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError):self.qualify()
        launch.assert_not_called()
        self.service.close()
        restarted=RuntimeService(self.case.f.root,self.case.f.state);self.addCleanup(restarted.close)
        fresh=ProviderProfiles(restarted,catalog=self.case.catalog,qualifier=CodexQualificationCollector(self.policy))
        with patch('subprocess.Popen') as launch:
            with self.assertRaisesRegex(EOSValidationError,'uncertain'):
                fresh.qualify('test',self.case.profile['profile_id'],self.case.target['descriptor_id'],confirm=True)
        launch.assert_not_called()

    def test_second_controller_cannot_qualify_while_collection_owns_lease(self):
        second=RuntimeService(self.case.f.root,self.case.f.state);self.addCleanup(second.close)
        profiles=ProviderProfiles(second,catalog=self.case.catalog,qualifier=CodexQualificationCollector(self.policy))
        original=self.collector.supervisor.run
        def competing(*args,**kwargs):
            with self.assertRaisesRegex(EOSValidationError,'Another provider operation'):
                profiles.qualify('test',self.case.profile['profile_id'],self.case.target['descriptor_id'],confirm=True)
            return original(*args,**kwargs)
        with patch.object(self.collector.supervisor,'run',side_effect=competing):self.qualify()

    def test_candidate_config_or_source_drift_during_collection_cannot_publish(self):
        for kind in ('candidate','config','source'):
            with self.subTest(kind=kind):
                case=QualificationCollectorTests();case.setUp()
                try:
                    original=case.collector.supervisor.run
                    def drifting(*args,**kwargs):
                        result=original(*args,**kwargs)
                        if kind=='candidate':case.case.oracle.helper.write_bytes(b'changed')
                        elif kind=='source':case.enterContext(patch.object(case.case.catalog,'source_sha256',return_value='0'*64))
                        else:
                            root=Path(kwargs['cwd']).parents[2]
                            (root/'config.toml').write_text('changed')
                        return result
                    with patch.object(case.collector.supervisor,'run',side_effect=drifting):
                        with self.assertRaises(EOSValidationError):case.qualify()
                    self.assertEqual(case.case.profiles._events('test')[-1]['kind'],'provider-runtime-qualification-uncertain')
                finally:case.doCleanups()

    def test_contradictory_or_malformed_schema_fails_collection_not_uncertain(self):
        mutations = {
            'impossible': lambda s: s['$defs']['Initialize'].update({'not': {}}),
            'narrowed-gated-flag': lambda s: s['$defs']['Initialize']['properties']['experimentalApi'].update({'enum': [False]}),
            'contradictory-refresh': lambda s: s['$defs']['Account']['properties']['refreshToken'].update({'const': True}),
            'unsupported-composition': lambda s: s['$defs']['Initialize'].update({'allOf': [{'not': {}}]}),
            'malformed-properties': lambda s: s['$defs']['Initialize'].update({'properties': []}),
            'malformed-required': lambda s: s['$defs']['Initialize'].update({'required': [[]]}),
            'malformed-type': lambda s: s['$defs']['Initialize'].update({'type': None}),
            'extra-required': lambda s: s['$defs']['Initialize']['required'].append('additionalMandatoryInput'),
        }
        for label,mutate in mutations.items():
            with self.subTest(case=label):
                schema,requirements=schema_fixture();mutate(schema)
                with self.assertRaises(EOSValidationError):CodexSchemaContract().verify({'schema.json':schema},requirements)
                case=QualificationCollectorTests();case.setUp()
                try:
                    with patch('tests.test_qualification_collector.schema_fixture',return_value=(schema,requirements)):
                        case.policy=case.policy_for(label)
                    case.collector.policy=case.policy
                    with self.assertRaises(EOSValidationError):case.qualify()
                    events=case.case.profiles._events('test')
                    self.assertEqual(events[-1]['kind'],'provider-runtime-qualification-failed')
                    start=next(e['payload'] for e in events if e['kind']=='provider-runtime-qualification-started')
                    root=case.service.ledger.directory/'qualifications'/start['operation_id']
                    proof=loads((root/'public-schema.json').read_text())
                    self.assertEqual(proof['result']['layer'],'schema-contract')
                finally:case.doCleanups()

    def test_rehashed_contradictory_schema_refuses_evidence_readmission(self):
        self.qualify();root,q=self.evidence()
        schema_path=root/'methods/public-schema/home/schema/schema.json'
        schema=loads(schema_path.read_text());schema['$defs']['Initialize']['not']={}
        schema_path.write_text(canonical(schema))
        proof_path=root/'public-schema.json';proof=loads(proof_path.read_text())
        relative=schema_path.relative_to(root).as_posix()
        proof['files'][relative]=hashlib.sha256(schema_path.read_bytes()).hexdigest()
        proof_path.write_text(canonical(proof))
        q['checks'][2]['sha256']=hashlib.sha256(proof_path.read_bytes()).hexdigest()
        with self.assertRaisesRegex(EOSValidationError,'does not establish'):
            self.case.profiles.revisions._check_evidence(q,self.case.target)

    def test_annotation_reference_targets_receive_full_schema_validation(self):
        mutations = {
            'referenced-impossible': lambda node: node.update({'not': {}}),
            'referenced-composition': lambda node: node.update({'allOf': [{'not': {}}]}),
            'referenced-properties': lambda node: node.update({'properties': []}),
            'referenced-required': lambda node: node.update({'required': [[]]}),
        }
        schema,requirements=schema_fixture()
        schema['examples']=[copy.deepcopy(schema['$defs']['Initialize'])]
        schema['$defs']['Initialize']={'$ref':'#/examples/0'}
        self.assertEqual(set(CodexSchemaContract().verify({'schema.json':schema},requirements)),CodexSchemaContract.SURFACES)
        for label,mutate in mutations.items():
            with self.subTest(case=label):
                changed=copy.deepcopy(schema);mutate(changed['examples'][0])
                with self.assertRaises(EOSValidationError):CodexSchemaContract().verify({'schema.json':changed},requirements)
                case=QualificationCollectorTests();case.setUp()
                try:
                    with patch('tests.test_qualification_collector.schema_fixture',return_value=(changed,requirements)):
                        case.policy=case.policy_for(label)
                    case.collector.policy=case.policy
                    with self.assertRaises(EOSValidationError):case.qualify()
                    self.assertEqual(case.case.profiles._events('test')[-1]['kind'],'provider-runtime-qualification-failed')
                finally:case.doCleanups()
        # A supported annotation target genuinely passes fresh collection and
        # admission; changing it cannot pass even after all file hashes refresh.
        with patch('tests.test_qualification_collector.schema_fixture',return_value=(schema,requirements)):
            self.policy=self.policy_for('referenced-positive')
        self.collector.policy=self.policy
        self.qualify();root,q=self.evidence()
        self.case.profiles.revisions._check_evidence(q,self.case.target)
        schema_path=root/'methods/public-schema/home/schema/schema.json'
        proof_path=root/'public-schema.json';original=proof_path.read_bytes()
        for label,mutate in mutations.items():
            with self.subTest(readmission=label):
                changed=copy.deepcopy(schema);mutate(changed['examples'][0]);schema_path.write_text(canonical(changed))
                proof=loads(original.decode())
                proof['files'][schema_path.relative_to(root).as_posix()]=hashlib.sha256(schema_path.read_bytes()).hexdigest()
                proof_path.write_text(canonical(proof));q['checks'][2]['sha256']=hashlib.sha256(proof_path.read_bytes()).hexdigest()
                with self.assertRaisesRegex(EOSValidationError,'does not establish'):
                    self.case.profiles.revisions._check_evidence(q,self.case.target)
