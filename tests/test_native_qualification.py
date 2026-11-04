"""Native policy oracles with sealed non-provider helpers; no native invocation."""
import copy
import hashlib
import os
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, loads
from eos.runtime.adapters.codex_native_qualification_policy import CodexNativeQualificationPolicy
from eos.runtime.adapters.codex_native_qualification_collector import CodexNativeQualificationCollector
from eos.runtime.adapters.codex_native_qualification_verifier import CodexNativeQualificationVerifier
from eos.runtime.adapters.codex_qualification_verifier import CodexQualificationVerifier
from eos.runtime.adapters.codex_runtime_catalog import CodexRuntimeCatalog
from eos.runtime.provider_profiles import ProviderProfiles
from tests import test_provider_revisions as revisions


class NativeQualificationTests(unittest.TestCase):
    def setUp(self):
        self.case = revisions.ProviderRevisionTests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.policy = CodexNativeQualificationPolicy()
        self.policy.executable = str(self.case.oracle.helper)
        # Independent miniature test snapshots; never presented as vendor API
        # evidence. Production expected snapshots remain source-derived data.
        self.documents = {'wire.json': canonical({'oneOf': [{'$ref': '#/$defs/R'}],
                            '$defs': {'R': {'properties': {'flag': {'type': 'boolean'}}}}})}
        self.requirements = {'files': {n: {'bytes': len(raw.encode()),
                              'sha256': hashlib.sha256(raw.encode()).hexdigest()}
                              for n, raw in self.documents.items()}}
        self.enterContext(patch.object(CodexNativeQualificationPolicy, 'requirements',
                                      new=property(lambda _: copy.deepcopy(self.requirements))))
        self.script = self.case.f.base.resolve() / 'native-method-oracle.py'
        self.python = self.case.f.base.resolve() / 'native-oracle-python'
        shutil.copyfile(Path(sys.executable).resolve(), self.python)
        self.python.chmod(0o700)
        self.configure()

    def configure(self, fault=None):
        program = '''import json,os,pathlib,sys,time
mode=sys.argv[1];fault=FAULT;home=pathlib.Path.cwd()
if fault=='timeout': time.sleep(40)
if fault=='overflow':sys.stdout.write('x'*100000);sys.exit(0)
if fault=='aliases' and mode=='version':
 d=home/'tmp/arg0-macos/codex-arg0Fixture';d.mkdir(parents=True)
 (d/'.lock').write_bytes(b'')
 for n in ('apply_patch','applypatch'):(d/n).symlink_to(sys.argv[2])
if fault=='unknown-file':(home/'auth.json').write_text('synthetic forbidden sentinel')
if mode=='vendor-provenance':print('fixed-origin')
elif mode=='version':print('codex-cli '+('wrong' if fault=='version' else 'fixture-next'))
elif mode=='public-schema':
 out=pathlib.Path(sys.argv[-1]);out.mkdir(mode=0o700)
 docs=DOCUMENTS
 for name,raw in docs.items():
  path=out/name;path.parent.mkdir(mode=0o700,parents=True,exist_ok=True);path.write_text(raw)
 if fault=='schema-change':(out/'wire.json').write_text('{}')
 if fault=='schema-missing':(out/'wire.json').unlink()
 if fault=='extra-bounded':
  for i in range(466):(out/(str(i)+'.json')).write_text('{}')
 if fault=='symlink':(out/'bad.json').symlink_to(out/'wire.json')
 if fault=='hardlink':os.link(out/'wire.json',out/'bad.json')
 if fault=='special':os.mkfifo(out/'bad.json')
 if fault=='oversize':
  for i in range(3):(out/(str(i)+'.json')).write_text('x'*3000000)
 if fault=='large-bounded':
  for i in range(2):(out/(str(i)+'.json')).write_text('x'*2200000)
 if fault=='too-many':
  for i in range(1025):(out/(str(i)+'.json')).write_text('{}')
elif mode=='configuration-loader':
 if fault=='child-reached':(home/'child-ran').write_text('forbidden')
 sys.stderr.write(REJECTION if fault not in ('wrong-stop','early-error') else 'Error: wrong earlier layer\\n')
 sys.exit(1)
'''
        program = program.replace('FAULT', repr(fault)).replace('DOCUMENTS', repr(self.documents))
        program = program.replace('REJECTION', repr(CodexNativeQualificationPolicy.REJECTION))
        self.script.write_text(program);self.script.chmod(0o600)
        seals = {str(self.python): hashlib.sha256(self.python.read_bytes()).hexdigest(),
                 str(self.script): hashlib.sha256(self.script.read_bytes()).hexdigest(),
                 self.policy.executable: self.case.target['executable_sha256']}
        methods = {name: {'argv': [str(self.python), '-I', str(self.script), name,
                                  self.policy.executable], 'seals': seals,
                         'criterion': {'exit_code': 1 if name=='configuration-loader' else 0,
                           'stdout': 'fixed-origin\n' if name=='vendor-provenance' else '',
                           'stderr': CodexNativeQualificationPolicy.REJECTION if name=='configuration-loader' else '',
                           'meaning': 'fixed-non-provider-native-policy-test-only'}} for name in self.policy.CHECKS}
        if not hasattr(self, 'method_patch'):
            self.method_patch = self.enterContext(patch.object(self.policy, 'methods'))
        self.method_patch.return_value = methods
        self.collector = CodexNativeQualificationCollector(self.policy)
        self.case.profiles.revisions.qualifier = self.collector

    def qualify(self):
        return self.case.qualify()

    def evidence(self):
        q=next(e['payload'] for e in reversed(self.case.profiles._events('test'))
               if e['kind']=='provider-runtime-qualified')
        return self.case.service.ledger.directory/'qualifications'/q['operation_id'],copy.deepcopy(q)

    def test_collected_evidence_is_recomputed_with_durable_intent_and_private_output(self):
        original=self.collector.supervisor.run;calls=[]
        def observed(attempt,argv,**kwargs):
            self.assertEqual(self.case.profiles._events('test')[-1]['kind'],'provider-runtime-qualification-started')
            self.assertEqual(argv[0],str(self.python))
            calls.append(argv)
            return original(attempt,argv,**kwargs)
        with patch.object(self.collector.supervisor,'run',side_effect=observed):q=self.qualify()
        self.assertEqual(len(calls),4);self.assertFalse(q['genuine_dispatch_enabled'])
        root,record=self.evidence();self.case.profiles.revisions._check_evidence(record,self.case.target)
        self.assertEqual(record['scope'],'native-account-free')
        self.assertEqual((root/'methods/public-schema/home/schema/wire.json').stat().st_mode&0o777,0o600)
        before=self.case.profiles._stored_profile('test')
        self.assertEqual(before,self.case.profile)
        shipped=ProviderProfiles(self.case.service,catalog=self.case.catalog)
        with patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError):shipped.qualify('test',before['profile_id'],self.case.target['descriptor_id'],confirm=True)
        launch.assert_not_called()

    def test_reserved_stop_and_unsafe_output_fail_closed(self):
        for fault in ('wrong-stop','early-error','child-reached','schema-change','schema-missing',
                      'symlink','hardlink','special','oversize','too-many','unknown-file','version','overflow'):
            with self.subTest(fault=fault):
                case=NativeQualificationTests();case.setUp()
                try:
                    case.configure(fault)
                    with self.assertRaises(EOSValidationError):case.qualify()
                    self.assertEqual(case.case.profiles._events('test')[-1]['kind'],'provider-runtime-qualification-failed')
                finally:case.doCleanups()

    def test_native_inventory_exceeds_fixture_count_without_widening_fixture_engine(self):
        self.configure('extra-bounded');self.qualify();root,q=self.evidence()
        proof=loads((root/'public-schema.json').read_text())
        self.assertGreater(len(proof['files']),128)
        self.case.profiles.revisions._check_evidence(q,self.case.target)
        from eos.runtime.adapters.codex_qualification_policy import CodexQualificationPolicy
        with self.assertRaises(EOSValidationError):CodexQualificationVerifier(CodexQualificationPolicy()).manifest(root,'public-schema')

    def test_native_aggregate_between_four_and_eight_mib_is_retained(self):
        self.configure('large-bounded');self.qualify();root,q=self.evidence()
        self.case.profiles.revisions._check_evidence(q,self.case.target)
        files=list((root/'methods/public-schema/home/schema').iterdir())
        self.assertGreater(sum(p.stat().st_size for p in files),4_194_304)

    def test_cancelled_native_composition_never_launches_or_replays(self):
        original=self.collector.supervisor.run
        def cancelled(attempt,*args,**kwargs):
            self.collector.supervisor.cancel(attempt)
            return original(attempt,*args,**kwargs)
        with patch.object(self.collector.supervisor,'run',side_effect=cancelled),patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError):self.qualify()
        launch.assert_not_called()
        from eos.runtime.service import RuntimeService
        self.case.service.close()
        restarted=RuntimeService(self.case.f.root,self.case.f.state);self.addCleanup(restarted.close)
        profiles=ProviderProfiles(restarted,catalog=self.case.catalog,qualifier=self.collector)
        with patch('subprocess.Popen') as launch:
            with self.assertRaisesRegex(EOSValidationError,'uncertain'):
                profiles.qualify('test',self.case.profile['profile_id'],self.case.target['descriptor_id'],confirm=True)
        launch.assert_not_called()

    def test_rehashed_invocation_and_policy_changes_refuse(self):
        self.qualify();root,q=self.evidence()
        proofpath=root/'version.json';original=proofpath.read_bytes()
        proof=loads(original.decode());proof['policy_sha256']='0'*64
        proofpath.write_text(canonical(proof));q['checks'][1]['sha256']=hashlib.sha256(proofpath.read_bytes()).hexdigest()
        with self.assertRaises(EOSValidationError):self.case.profiles.revisions._check_evidence(q,self.case.target)
        proof=loads(original.decode())
        path=root/'methods/version/plan.json';plan=loads(path.read_text());plan['environment']['INHERITED']='forbidden'
        path.write_text(canonical(plan))
        proof['files']['methods/version/plan.json']=hashlib.sha256(path.read_bytes()).hexdigest()
        proofpath.write_text(canonical(proof));q['checks'][1]['sha256']=hashlib.sha256(proofpath.read_bytes()).hexdigest()
        with self.assertRaises(EOSValidationError):self.case.profiles.revisions._check_evidence(q,self.case.target)

    def test_permitted_alias_residual_is_retained_and_changed_alias_refuses(self):
        self.configure('aliases');self.qualify();root,q=self.evidence()
        bootstrap=loads((root/'methods/version/bootstrap.json').read_text())
        self.assertTrue(any(v['type']=='symlink' for v in bootstrap.values()))
        self.case.profiles.revisions._check_evidence(q,self.case.target)
        alias=root/'methods/version/home/tmp/arg0-macos/codex-arg0Fixture/apply_patch'
        alias.unlink();alias.symlink_to('/usr/bin/false')
        with self.assertRaises(EOSValidationError):self.case.profiles.revisions._check_evidence(q,self.case.target)

    def test_rehashed_contract_mutation_and_forged_proof_still_refuse(self):
        self.qualify();root,q=self.evidence()
        path=root/'methods/public-schema/home/schema/wire.json'
        value=loads(path.read_text());value['$defs']['R']['properties']['flag']['type']='string'
        path.write_text(canonical(value))
        # Refresh all artifact/proof hashes as an adversary could. Independent
        # expected contract bytes, invocation and bound policy still govern.
        from eos.runtime.adapters import codex_native_artifacts as a
        (root/'methods/public-schema/bootstrap.json').write_text(canonical(a.snapshot(root,'public-schema',self.policy.executable)))
        proofpath=root/'public-schema.json';proof=loads(proofpath.read_text())
        proof['files']=CodexNativeQualificationVerifier(self.policy).manifest(root,'public-schema')
        proofpath.write_text(canonical(proof));q['checks'][2]['sha256']=hashlib.sha256(proofpath.read_bytes()).hexdigest()
        with self.assertRaises(EOSValidationError):self.case.profiles.revisions._check_evidence(q,self.case.target)

    def test_wrong_policy_scope_or_old_normalized_proof_cannot_admit_native(self):
        self.qualify();root,q=self.evidence()
        q['scope']='offline-conformance'
        with self.assertRaises(EOSValidationError):self.case.profiles.revisions._check_evidence(q,self.case.target)
        from eos.runtime.adapters.codex_qualification_collector import CodexQualificationCollector
        with self.assertRaises(EOSValidationError):CodexNativeQualificationCollector(CodexQualificationCollector().policy)

    def test_changed_helper_and_cancellation_leave_uncertainty_without_replay(self):
        self.script.write_text('changed')
        with patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError):self.qualify()
        launch.assert_not_called()
        self.assertEqual(self.case.profiles._events('test')[-1]['kind'],'provider-runtime-qualification-uncertain')
        with patch('subprocess.Popen') as launch:
            with self.assertRaisesRegex(EOSValidationError,'uncertain'):self.qualify()
        launch.assert_not_called()

    def test_dotenv_injected_at_launch_boundary_is_refused_before_process(self):
        original=self.collector.supervisor.run
        def injected(*args,**kwargs):
            path=Path(kwargs['cwd'])/'.env';path.write_text('SYNTHETIC=1');path.chmod(0o600)
            return original(*args,**kwargs)
        with patch.object(self.collector.supervisor,'run',side_effect=injected),patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError):self.qualify()
        launch.assert_not_called()
        self.assertEqual(self.case.profiles._events('test')[-1]['kind'],'provider-runtime-qualification-uncertain')

    def test_fixed_production_methods_and_independent_baseline(self):
        policy=CodexNativeQualificationPolicy();target=CodexRuntimeCatalog().get(policy.TARGET)
        # No host tool/provider run or read is required to inspect fixed argv.
        policy._tool_sha='a'*64
        methods=policy.methods(target)
        self.assertEqual(methods['version']['argv'],[policy.EXECUTABLE,'--version'])
        self.assertEqual(methods['configuration-loader']['argv'][1:],
             ['sandbox','--permission-profile',':eos-native-qualification-deny','--','/usr/bin/false'])
        self.assertNotIn('--strict-config',methods['public-schema']['argv'])
        self.assertIn('anchor apple generic',methods['vendor-provenance']['argv'][-2])
        baseline=loads(Path('src/eos/runtime/adapters/codex_native_contract.json').read_text())
        self.assertEqual(baseline['source_commit'],'4f093f2748667f3b0e6a07e3d4055121cbd3ce64')
        self.assertEqual(len(baseline['files']),15)
        self.assertEqual(sum(v['bytes'] for v in baseline['files'].values()),584463)
        changed=copy.deepcopy(target);changed['executable_sha256']='0'*64
        with self.assertRaises(EOSValidationError):policy.methods(changed)
        plan=policy.invocation(target,Path('/private/fixture'),'configuration-loader')
        self.assertEqual(set(plan['environment']),{'PATH','LANG','LC_ALL','CODEX_HOME','TMPDIR'})
        self.assertEqual(plan['umask'],0o077)
        self.assertFalse(Path(plan['environment']['CODEX_HOME']).is_relative_to(plan['environment']['TMPDIR']))
