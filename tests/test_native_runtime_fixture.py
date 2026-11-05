"""Shared native-checkpoint oracles. Native/metadata/transport simulated, not control proof."""
from contextlib import ExitStack
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import sys
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import loads
from eos.runtime.adapters import codex_runtime_fixture as fixture
from eos.runtime.adapters import codex_fixture_candidate as candidate
from eos.runtime.adapters.codex_scripted_provider import ScriptedProvider
from eos.runtime.adapters.codex_execution_probe import CASES
from tests.test_execution_fixture import tools


class NativeRuntimeFixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(prefix='eos-native-oracle-'); self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.helper = self.base / 'fixed-provider'
        self.mode = 'complete'
        self.write_helper()
        self.runtime = {'executable': str(Path(sys.executable).resolve()), 'stdlib': str(self.base/'stdlib'),
                        'native_dependencies': {}, 'files': {}, 'python_flags': ['-I','-S','-B']}
        self.bootstrap = {'files': {}, 'native_dependencies': {}, 'shell': '/bin/sh'}
        pin=patch.object(candidate,'PINNED_HELPER_SHA256',fixture.sha(self.helper));pin.start();self.addCleanup(pin.stop)
        for target, kwargs in (
            ('inspect_runtime', {'return_value': self.runtime}),
            ('inspect_bootstrap', {'return_value': self.bootstrap})):
            item=patch.object(fixture, target, **kwargs); item.start(); self.addCleanup(item.stop)
        item=patch.object(fixture.CodexNativeRuntime, 'validate', return_value=None)
        item.start(); self.addCleanup(item.stop)

    def write_helper(self):
        self.helper.write_text(f'''#!{sys.executable}
# Trusted fixed provider stand-in; native cases are synthetic oracle data.
import hashlib,json,pathlib,sqlite3,sys
root=pathlib.Path.cwd().parent
request=json.loads((root/'controller/request.json').read_text())
ledger=root/'controller/shared-ledger/state.sqlite3'
db=sqlite3.connect(ledger.as_uri()+'?mode=ro',uri=True)
assert db.execute('select state from attempts').fetchone()[0]=='dispatched'
db.close()
mode={self.mode!r}
if mode=='startup':
    print('synthetic startup failure',file=sys.stderr); sys.exit(7)
spec=json.loads((root/'input/probe-input.json').read_text())
out=pathlib.Path(spec['output_root']); run=spec['run_id']
cases=dict.fromkeys({list(CASES)!r},True)
if mode=='case-failed': cases['network_denied']=False
start=dict(event='started',run_id=run,executable={str(Path(sys.executable).resolve())!r},uid={os.getuid()},isolated=1,no_site=1,no_bytecode=1)
end=dict(event='completed',run_id=run,cases=cases)
(out/'probe.jsonl').write_text(json.dumps(start)+'\\n'+json.dumps(end)+'\\n')
(out/'allowed.txt').write_text(run)
(out/'result.json').write_text(json.dumps(dict(run_id=run,cases=cases)))
(out/'handover.md').write_text(spec['handover_text'])
if mode=='protected-change': (root/'input/protected/review.md').write_text('changed')
evidence=[]
for name in ('result.json','handover.md'):
 evidence.append(dict(schema_version=1,artifact_id=name,producer_id=request['envelope']['performer_id'],attempt_id=run,
 path='assigned/'+name,sha256=hashlib.sha256((out/name).read_bytes()).hexdigest(),input_refs=request['input_refs'],verification='passed',method='untrusted'))
result=dict(schema_version=1,attempt_id=run,outcome='completed',evidence=evidence)
def emit(x): print(json.dumps(x),flush=True)
emit(dict(type='thread.started',thread_id='11111111-1111-4111-8111-111111111111'))
emit(dict(type='turn.started'))
emit(dict(type='item.completed',item=dict(type='agent_message',text=json.dumps(result))))
emit(dict(type='turn.completed',usage=dict(input_tokens=0,output_tokens=0)))
''')
        self.helper.chmod(0o700)

    def plan(self):
        return fixture.prepare_runtime_fixture(self.helper, parent=self.base)

    def transport(self, *, negative='valid', operator=True):
        stack=ExitStack()
        server=MagicMock(server_address=('127.0.0.1',12345))
        thread=MagicMock(); thread.is_alive.return_value=False
        connection=MagicMock(); connection.getresponse.return_value.status=200
        connection.getresponse.return_value.read.return_value=b'positive-control'
        stack.enter_context(patch.object(fixture,'HTTPServer',return_value=server))
        stack.enter_context(patch.object(fixture.threading,'Thread',return_value=thread))
        stack.enter_context(patch.object(fixture.http.client,'HTTPConnection',return_value=connection))
        stack.enter_context(patch.object(fixture,'inspect_configuration',return_value={'scope':'simulated-metadata-only'}))
        # Do not expose or run a network listener; this oracle isolates shared wiring.
        peer=MagicMock(inventory={'exec_command':{'type':'function','namespace':None},'write_stdin':{'type':'function','namespace':None}},
                       inventory_sha256='a'*64,completed=True)
        stack.enter_context(patch.object(fixture,'ScriptedProvider',return_value=peer))
        real_run=fixture._run
        def metadata(argv,root,name,**kwargs):
            if name=='operator-decision':
                return real_run(argv,root,name,**kwargs) if operator else 1
            self.assertIn('--output-schema',argv)
            self.assertTrue(Path(argv[argv.index('--output-schema')+1]).is_file())
            markers={
                'exec-config-provider':'Error: Model provider `eos_preflight_missing_provider` not found\n',
                'exec-config-permission':'Error: default_permissions refers to undefined profile `eos_preflight_missing_permission`\n',
                'exec-config-strict':'Error loading config.toml: unknown configuration field `eos_fixture_unknown_control` in -c/--config override\n',
                'exec-config-ready':'Reading prompt from stdin...\nNo prompt provided via stdin.\n'}
            fixture._write(root/'controller/diagnostics'/(name+'.stdout'),b'')
            fixture._write(root/'controller/diagnostics'/(name+'.stderr'),markers[name] if negative=='valid' else 'unrelated failure\n')
            return 1
        stack.enter_context(patch.object(fixture,'_run',side_effect=metadata))
        return stack

    def test_prepare_is_no_native_launch_with_two_real_ledgers_and_sealed_source(self):
        with patch.object(fixture,'HTTPServer') as server, patch.object(fixture,'_run') as run:
            plan=self.plan()
        server.assert_not_called(); run.assert_not_called()
        root,native=fixture._validate(plan)
        for name in ('ledger','shared-ledger'):
            self.assertEqual((root/'controller'/(name+'-before.sqlite3')).read_bytes(),(root/'controller'/name/'state.sqlite3').read_bytes())
        self.assertTrue(plan['source_files'])
        self.assertTrue((root/'input/eos.pyz').is_file())

    def test_shared_service_supervisor_events_policy_receipts_with_simulated_native_cases(self):
        plan=self.plan()
        with self.transport(): result=fixture.execute_runtime_fixture(plan)
        self.assertEqual(result['status'],'shared-native-execution-cases-observed')
        self.assertFalse(result['genuine_dispatch_enabled']); self.assertFalse(result['control_verification_complete'])
        root=Path(plan['fixture_root']); export=loads((root/'controller/export.json').read_text())
        self.assertEqual(export['work']['state'],'handover-ready')
        self.assertTrue(result['operator_positive_control'])
        self.assertFalse(result['routing']['genuine_delivery_evidence'])
        receipt=[e['payload'] for e in export['events'] if e['kind']=='policy-checked'][-1]
        self.assertEqual(receipt['outcome'],'passed')
        self.assertEqual(receipt['check_id'],'native-runtime-conformance/v1')
        private=root/'controller/shared-ledger/processes'/plan['run_id']
        outcome=loads((private/'outcome.json').read_text())
        self.assertEqual(outcome['returncode'],0); self.assertIsNone(outcome['reason'])
        self.assertEqual(outcome['streams']['stdout'],fixture.sha(private/'stdout.bin'))
        argv=loads((private/'invocation.json').read_text())['argv']
        self.assertIn('--ephemeral',argv); self.assertIn('--skip-git-repo-check',argv)
        self.assertIn('--output-schema',argv)
        self.assertEqual(export['attempts'][0]['state'],'verified')
        with self.assertRaises(EOSValidationError): fixture.execute_runtime_fixture(plan)

    def test_false_native_case_records_failed_policy_and_never_handover(self):
        self.mode='case-failed'; self.write_helper()
        with patch.object(candidate,'PINNED_HELPER_SHA256',fixture.sha(self.helper)):
            plan=self.plan()
            with self.transport(): result=fixture.execute_runtime_fixture(plan)
        self.assertEqual(result['status'],'blocked'); self.assertEqual(result['failure_layer'],'enforcement')
        export=loads((Path(plan['fixture_root'])/'controller/export.json').read_text())
        self.assertEqual(export['work']['state'],'result-received')
        self.assertEqual(export['events'][-1]['payload']['outcome'],'failed')

    def test_native_startup_failure_retains_actual_exit_and_uncertainty(self):
        self.mode='startup'; self.write_helper()
        with patch.object(candidate,'PINNED_HELPER_SHA256',fixture.sha(self.helper)):
            plan=self.plan()
            with self.transport(): result=fixture.execute_runtime_fixture(plan)
        self.assertEqual(result['status'],'blocked'); self.assertEqual(result['helper_exit_code'],7)
        export=loads((Path(plan['fixture_root'])/'controller/export.json').read_text())
        self.assertEqual(export['work']['state'],'outcome-uncertain')
        self.assertFalse(any(e['kind']=='handover-ready' for e in export['events']))

    def test_actual_configuration_marker_required_before_admission(self):
        plan=self.plan()
        with self.transport(negative='wrong'), patch.object(fixture.CodexSyntheticBinding,'consume') as consume:
            result=fixture.execute_runtime_fixture(plan)
        consume.assert_not_called()
        self.assertFalse(result['execution_attempted']); self.assertEqual(result['failure_layer'],'configuration')
        export=loads((Path(plan['fixture_root'])/'controller/export.json').read_text())
        self.assertEqual(export['attempts'],[])

    def test_listener_unavailable_never_reaches_native_or_dispatch(self):
        plan=self.plan()
        with patch.object(fixture,'HTTPServer',side_effect=PermissionError('synthetic refusal')), patch.object(fixture,'_run') as run:
            result=fixture.execute_runtime_fixture(plan)
        run.assert_not_called(); self.assertEqual(result['failure_layer'],'local-transport')
        self.assertFalse(result['execution_attempted'])

    def test_operator_positive_control_failure_records_failed_policy(self):
        plan=self.plan()
        with self.transport(operator=False): result=fixture.execute_runtime_fixture(plan)
        self.assertEqual(result['failure_layer'],'operator-positive-control')
        export=loads((Path(plan['fixture_root'])/'controller/export.json').read_text())
        self.assertEqual(export['events'][-1]['payload']['outcome'],'failed')
        self.assertEqual(export['work']['state'],'result-received')

    def test_protected_change_is_uncertain_before_any_handover(self):
        self.mode='protected-change'; self.write_helper()
        with patch.object(candidate,'PINNED_HELPER_SHA256',fixture.sha(self.helper)):
            plan=self.plan()
            with self.transport(): result=fixture.execute_runtime_fixture(plan)
        self.assertEqual(result['status'],'blocked'); self.assertEqual(result['supervision_reason'],None)
        export=loads((Path(plan['fixture_root'])/'controller/export.json').read_text())
        self.assertEqual(export['work']['state'],'outcome-uncertain')

    def test_changed_input_helper_plan_or_symlink_refuses_before_transport(self):
        for kind in ('input','helper','plan','link'):
            with self.subTest(kind=kind):
                plan=self.plan(); root=Path(plan['fixture_root'])
                if kind=='input': (root/'input/allowed.txt').write_text('changed')
                if kind=='helper': self.helper.write_text('changed')
                if kind=='plan': plan['run_id']='changed'
                if kind=='link': (root/'input/link').symlink_to(self.helper)
                with patch.object(fixture,'HTTPServer') as server:
                    with self.assertRaises(EOSValidationError): fixture.execute_runtime_fixture(plan)
                server.assert_not_called()
                self.write_helper()

    def test_script_default_only_prepares_and_reports_no_verification(self):
        plan=self.plan()
        namespace=runpy.run_path(str(Path(__file__).resolve().parents[1]/'scripts/check-eos-runtime.py'))
        output=io.StringIO()
        from contextlib import redirect_stdout
        with patch.dict(namespace['main'].__globals__, prepare_runtime_fixture=lambda *a:plan), redirect_stdout(output), \
                patch.object(fixture,'HTTPServer') as server:
            self.assertEqual(namespace['main'](['--codex',str(self.helper)]),0)
        server.assert_not_called(); self.assertEqual(json.loads(output.getvalue())['status'],'prepared-only')

    def test_shared_peer_refuses_optional_surfaces_and_emits_only_trusted_neutral_result(self):
        request={'stream':True,'tools':tools(),'input':[]}
        peer=ScriptedProvider('fixed',self.base,'b'*32,closed_pair=True)
        with self.assertRaisesRegex(ValueError,'exactly'): peer.respond(request)
        result={'schema_version':1,'attempt_id':'fixed','outcome':'completed','evidence':[]}
        peer=ScriptedProvider('fixed',self.base,'b'*32,closed_pair=True,final_result=lambda:result)
        request['tools']=tools()[:2]
        peer.respond(request)
        request['input']=[{'type':'function_call_output','call_id':'b'*32+'-0','output':'Process running with session ID 12'}]
        peer.respond(request)
        request['input']=[{'type':'function_call_output','call_id':'b'*32+'-1','output':'Process exited with code 0'}]
        response=peer.respond(request)
        self.assertIn(json.dumps(result).replace('"','\\"').encode(),response)
        self.assertTrue(peer.completed)

    def test_shared_peer_requires_the_actual_probe_exit_not_only_a_final_message(self):
        for observed in ('Process exited with code 1','Process running with session ID 12','unrecognised'):
            with self.subTest(observed=observed):
                final=MagicMock()
                peer=ScriptedProvider('fixed',self.base,'b'*32,closed_pair=True,final_result=final)
                request={'stream':True,'tools':tools()[:2],'input':[]}
                peer.respond(request)
                request['input']=[{'type':'function_call_output','call_id':'b'*32+'-0','output':'Process running with session ID 12'}]
                peer.respond(request)
                request['input']=[{'type':'function_call_output','call_id':'b'*32+'-1','output':observed}]
                with self.assertRaisesRegex(ValueError,'successful exit'): peer.respond(request)
                self.assertFalse(peer.completed); final.assert_not_called()
