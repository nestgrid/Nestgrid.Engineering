"""Safe native-metadata/identity oracles; no real account, keyring or model."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from eos.core.provider_identity import ProviderIdentity
from eos.runtime.service import RuntimeService
from eos.runtime.provider_profiles import ProviderProfiles
from eos.runtime.adapters.codex_account_probe import CodexAccountProbe
from eos.runtime.adapters.codex_account_identity import observed_identity
from eos.runtime.adapters.codex_identity_configuration import identity_configuration
from eos.runtime.adapters.codex_policy import EXCLUDED_FEATURES
from tests.support import Fixture
from tests.test_execution_fixture import origins


class ProviderIdentityTests(unittest.TestCase):
    def setUp(self):
        self.f=Fixture();self.addCleanup(self.f.close)
        self.service=RuntimeService(self.f.root,self.f.state);self.addCleanup(self.service.close)
        self.snapshot=self.service.context('eos.json','test')['snapshot_id'];self.service.start(self.snapshot)
        self.service.enrol('test','docs/approval.md',confirm=True)
        self.helper=self.f.base.resolve()/'native-metadata-stand-in'
        self.mode=getattr(self,'mode','complete');self.subject='native-user-a'
        self.event_id=4;self.event_method='account/updated'
        self.startup_params={'authMode':'chatgpt','planType':'pro'}
        self.startup_method='account/updated'
        self.startup_noise=0
        self.startup_frame_extra={}
        self.write_helper()
        self.pin=patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',hashlib.sha256(self.helper.read_bytes()).hexdigest())
        self.pin.start();self.addCleanup(self.pin.stop)
        self.profiles=ProviderProfiles(self.service)

    def account(self):
        return {'requiresOpenaiAuth':True,'account':{'type':'chatgpt','email':'never-export@example.invalid','planType':'pro'},
            'workspaceRouting':{'chatgptAccountId':'workspace-a','backendOrigin':'https://chatgpt.com','accountRoutingOverride':'NO_CONSTRAINT'}}

    def sessions(self):
        return {'activeSessionId':'session-a','sessions':[{'sessionId':'inactive','isActive':False,'userId':'other-private-user',
                'email':'other-never-export@example.invalid','selectedWorkspaceAccountId':'other','workspaces':[]},
            {'sessionId':'session-a','isActive':True,'userId':self.subject,'selectedWorkspaceAccountId':'workspace-a',
             'workspaces':[{'accountId':'workspace-a','name':'display-only'}]}]}

    def write_helper(self):
        cfg=identity_configuration(self.service.ledger.directory)
        flags=[{'name':n,'enabled':False} for n in (*EXCLUDED_FEATURES,'code_mode','shell_tool')]
        metadata={'config':cfg,'origins':origins(cfg),'layers':[{'name':{'type':'sessionFlags'},'version':'sha256:'+'a'*64,'config':cfg}]}
        self.helper.write_text(f'''#!{sys.executable}
# Fixed local stdio oracle only. Does not access a provider account or keyring.
import json,os,sys,time
assert 'OPENAI_API_KEY' not in os.environ
mode={self.mode!r}
workspace_refreshed=False
startup=dict(method={self.startup_method!r},params={self.startup_params!r})
startup.update({self.startup_frame_extra!r})
values={{1:{{'userAgent':'fixed-oracle'}},2:{metadata!r},3:{{'data':{flags!r},'nextCursor':None}},
4:{self.account()!r},5:{self.sessions()!r},6:{self.account()!r}}}
for raw in sys.stdin:
 request=json.loads(raw)
 if request.get('method')=='initialized':
  if mode not in ('configuration-only','startup-missing','startup-co-buffered','startup-before-initialize'):
   events=[startup,startup] if mode=='startup-duplicate' else [startup]
   events=[dict(method='notice/info',params={{}})]*{self.startup_noise!r}+events
   if mode=='startup-request': events[0]={{**startup,'id':77}}
   sys.stdout.write(''.join(json.dumps(event)+'\\n' for event in events));sys.stdout.flush()
  continue
 ident=request['id']
 expected={{1:'initialize',2:'config/read',3:'experimentalFeature/list',4:'account/read',5:'accountSession/list',6:'account/read'}}
 assert request['method']==expected[ident]
 if mode=='startup-missing': assert ident==1
 if mode=='startup-noise' and {self.startup_noise!r}>=100: assert ident==1
 if ident==1 and mode in ('startup-co-buffered','startup-before-initialize'):
  events=[dict(id=ident,result=values[ident]),startup]
  if mode=='startup-before-initialize': events.reverse()
  sys.stdout.write(''.join(json.dumps(event)+'\\n' for event in events));sys.stdout.flush();continue
 if mode=='configuration-only': assert ident <= 3
 if mode in ('diagnostic-notification','diagnostic-request') and ident=={self.event_id!r}:
  event=dict(method={self.event_method!r},params={{'private':'RAW_SECRET_DO_NOT_EXPORT','email':'never-export@example.invalid'}})
  if mode=='diagnostic-request': event['id']=77
  print(json.dumps(event),flush=True);continue
 if ident in (4,6): assert request['params']=={{'refreshToken':False}}
 if ident==5:
  workspace_refreshed=request['params'].get('refreshWorkspaceMetadata') is True
  assert request['params'] in {[{'refreshWorkspaceMetadata': value} for value in getattr(self, 'workspace_refresh_values', (False,))]!r}
  for session in values[5]['sessions']:
   session['displayName']=None
   if not request['params']['refreshWorkspaceMetadata']:
    for workspace in session['workspaces']:
     workspace['name']=None;workspace['kind']=None
  if request['params']['refreshWorkspaceMetadata']:
   errors={{'membership-failed':'Failed to fetch workspace metadata',
           'membership-timeout':'Workspace metadata request timed out',
           'membership-context-changed':'Authentication changed while listing account sessions',
           'membership-unknown-error':'RAW_SECRET_DO_NOT_EXPORT'}}
   if mode in errors:
    print(json.dumps(dict(id=ident,error={{'code':-32603,'message':errors[mode]}})),flush=True);continue
   current=values[5]['sessions'][1]
   if mode=='membership-other-only': current['workspaces']=[{{'accountId':'other','name':'FOREIGN_NAME_DO_NOT_DISPLAY'}}]
   if mode=='membership-duplicate': current['workspaces'].append(dict(current['workspaces'][0]))
   if mode in ('membership-missing-name','membership-both-missing'): current['workspaces'][0]['name']=None
   if mode=='membership-foreign-name': current['workspaces']=[{{'accountId':'other','name':'FOREIGN_NAME_DO_NOT_DISPLAY'}},{{'accountId':'workspace-a','name':None}}]
   if mode=='membership-order': current['workspaces']=[{{'accountId':'other','name':'FOREIGN_NAME_DO_NOT_DISPLAY'}},{{'accountId':'workspace-a','name':'Selected fixture workspace'}}]
   if mode=='membership-event':
    print(json.dumps(dict(method='account/updated',params={{'authMode':'chatgpt','planType':'pro'}})),flush=True)
   if mode=='membership-hang': time.sleep(20)
 if mode in ('membership-account-missing','membership-both-missing'):
  values[4]['account']['email']=None;values[6]['account']['email']=None
 if mode=='membership-drift' and ident==6 and workspace_refreshed: values[6]['account']['email']='changed-during-observation@example.invalid'
 if mode=='hang': time.sleep(20)
 if mode=='request' and ident==2:
  print(json.dumps(dict(id=77,method='account/chatgptAuthTokens/refresh',params={{'private':'never-export'}})),flush=True);continue
 if mode=='error' and ident==4:
  print(json.dumps(dict(id=ident,error={{'code':-1,'message':'RAW_SECRET_DO_NOT_EXPORT'}})),flush=True);continue
 if mode=='malformed': print('not-json',flush=True);continue
 if mode=='duplicate' and ident==2:
  print(json.dumps(dict(id=1,result={{}})),flush=True);continue
 if mode=='auth-change' and ident==4:
  print(json.dumps(dict(method='account/updated',params={{'authMode':'chatgpt','private':'never-export'}})),flush=True)
 if mode=='missing-user': values[5]['sessions'][1]['userId']=None
 if mode=='wrong-configuration': values[2]['config']['permissions']['eos-worker']['network']['enabled']=True
 if mode=='late' and ident==6:
  print(json.dumps(dict(id=ident,result=values[ident])),flush=True)
  print(json.dumps(dict(method='account/updated',params={{'authMode':'chatgpt'}})),flush=True);continue
 print(json.dumps(dict(id=ident,result=values[ident])),flush=True)
 print('RAW_STDERR_DO_NOT_EXPORT',file=sys.stderr,flush=True)
''')
        self.helper.chmod(0o700)

    def prepare(self):
        return self.profiles.prepare('test',self.helper)

    def observe(self, state):
        return self.profiles.observe('test',state['profile_id'],confirm=True)

    def test_preparation_and_status_never_spawn_or_read_credentials(self):
        with patch('subprocess.Popen') as launch:
            state=self.prepare();again=self.prepare()
        launch.assert_not_called();self.assertEqual(state,again)
        self.assertEqual(state['state'],'identity-unobserved')
        home=Path(state['provider_home'])
        self.assertEqual(home.stat().st_mode&0o777,0o700)
        self.assertFalse((home/'auth.json').exists())
        self.assertIn('"cli_auth_credentials_store"="keyring"',(home/'config.toml').read_text())
        self.assertNotIn('forced_login_method',(home/'config.toml').read_text())

    def test_real_fixed_stdio_observation_explicit_binding_and_restart_are_not_capability(self):
        prepared=self.prepare()
        with patch.dict('os.environ',{'OPENAI_API_KEY':'not-inherited'}): state=self.observe(prepared)
        self.assertEqual(state['state'],'identity-observed-unbound');self.assertIsNone(state['expected_identity'])
        observation=state['latest_observation']
        state=self.profiles.bind('test',state['profile_id'],observation['observation_id'],confirm=True)
        self.assertEqual(state['state'],'expected-bound-metadata-only')
        self.assertFalse(state['genuine_dispatch_enabled']);self.assertFalse(state['control_verification_complete'])
        exported=json.dumps(self.service.export('test'))
        for private in ('never-export','native-user-a','workspace-a','RAW_STDERR','RAW_SECRET'):
            self.assertNotIn(private,exported)
        self.service.close();self.service=RuntimeService(self.f.root,self.f.state);self.addCleanup(self.service.close)
        self.profiles=ProviderProfiles(self.service)
        self.assertEqual(self.profiles.status('test')['expected_identity'],state['expected_identity'])
        with self.assertRaises(EOSValidationError):
            self.profiles.bind('test',state['profile_id'],observation['observation_id'],confirm=True)
        self.assertEqual(self.service.export('test')['attempts'],[])

    def test_identity_uses_stable_subject_not_email_or_plan(self):
        first=self.account(); second=copy.deepcopy(first)
        second['account'].update(email='changed-display@example.invalid',planType='enterprise')
        a=observed_identity(first,self.sessions(),first,'profile')
        b=observed_identity(second,self.sessions(),second,'profile')
        self.assertEqual(a,b)
        missing=self.sessions();missing['sessions'][1]['userId']=None
        with self.assertRaises(EOSValidationError): observed_identity(first,missing,first,'profile')

    def test_native_startup_aliases_preserve_unbound_status_and_pre_probe_refusal(self):
        state = self.prepare()
        home = Path(state['provider_home'])
        session = home / 'tmp/arg0-macos/codex-arg0abc123'
        session.mkdir(parents=True, mode=0o755)
        session.parent.chmod(0o700)
        (session / '.lock').touch(mode=0o644)
        for name in ('apply_patch', 'applypatch'):
            (session / name).symlink_to(self.helper)
        generation = self.service.ledger.work('test')['generation']
        with patch('subprocess.Popen') as launch:
            self.assertEqual(self.profiles.status('test'), state)
        launch.assert_not_called()
        self.assertEqual(self.service.ledger.work('test')['generation'], generation)
        (session / 'applypatch').unlink()
        (session / 'applypatch').symlink_to(home / 'missing')
        with patch('subprocess.Popen') as launch:
            with self.assertRaisesRegex(EOSValidationError, 'startup links'):
                self.observe(state)
        launch.assert_not_called()
        self.assertEqual(self.service.ledger.work('test')['generation'], generation)

    def test_missing_ambiguous_mismatched_or_unexpected_account_is_never_inferred(self):
        for kind in ('none','api-key','auth-free','workspace','multiple-active','duplicate','backend','routing','changed'):
            with self.subTest(kind=kind):
                account=self.account();after=copy.deepcopy(account);sessions=self.sessions()
                if kind=='none': account['account']=None
                if kind=='api-key': account['account']['type']='apiKey'
                if kind=='auth-free': account['requiresOpenaiAuth']=False
                if kind=='workspace': sessions['sessions'][1]['selectedWorkspaceAccountId']='other'
                if kind=='multiple-active': sessions['sessions'][0]['isActive']=True
                if kind=='duplicate': sessions['sessions'].append(copy.deepcopy(sessions['sessions'][1]))
                if kind=='backend': account['workspaceRouting']['backendOrigin']='https://unapproved.invalid'
                if kind=='routing': account['workspaceRouting']['accountRoutingOverride']='unknown'
                if kind!='changed': after=copy.deepcopy(account)
                else: after['account']['email']='changed-during-observation'
                with self.assertRaises(EOSValidationError): observed_identity(account,sessions,after,'profile')

    def test_observation_requires_explicit_operator_and_exact_profile(self):
        state=self.prepare()
        for profile,confirmed in ((state['profile_id'],False),('different',True)):
            with patch('subprocess.Popen') as launch:
                with self.assertRaises(EOSValidationError): self.profiles.observe('test',profile,confirm=confirmed)
            launch.assert_not_called()
        with patch('eos.runtime.provider_profiles.os.getuid',return_value=-1):
            with self.assertRaises(EOSValidationError): self.profiles.status('test')

    def test_profile_configuration_executable_or_authority_change_blocks_before_probe(self):
        state=self.prepare();home=Path(state['provider_home']);original=(home/'config.toml').read_text()
        for kind in ('config','helper','credential','authority','symlink'):
            with self.subTest(kind=kind):
                helper_bytes=self.helper.read_bytes()
                if kind=='config': (home/'config.toml').write_text('changed')
                if kind=='helper': self.helper.write_text('changed')
                if kind=='credential': (home/'auth.json').write_text('synthetic forbidden credential')
                if kind=='authority': (self.f.root/'docs/approval.md').write_text('changed')
                if kind=='symlink': (home/'link').symlink_to(self.helper)
                with patch('subprocess.Popen') as launch:
                    with self.assertRaises(EOSValidationError): self.observe(state)
                launch.assert_not_called()
                self.helper.write_bytes(helper_bytes);self.helper.chmod(0o700);(home/'config.toml').write_text(original)
                for name in ('auth.json','link'):
                    p=home/name
                    if p.exists() or p.is_symlink():p.unlink()
                (self.f.root/'docs/approval.md').write_text('# Test Approval\n\n## Decision\n\nSynthetic fixture only.\n')

    def test_protocol_refusals_and_provider_errors_are_redacted_and_durable(self):
        for mode in ('malformed','duplicate','request','auth-change','late','error','missing-user','wrong-configuration'):
            with self.subTest(mode=mode):
                # Each mode gets an independent private profile; no existing profile is replaced.
                other=ProviderIdentityTests();other.setUp()
                try:
                    other.mode=mode;other.write_helper()
                    with patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',hashlib.sha256(other.helper.read_bytes()).hexdigest()):
                        state=other.prepare()
                        with self.assertRaises(EOSValidationError):other.observe(state)
                        status=other.profiles.status('test')
                        self.assertEqual(status['state'],'identity-unavailable')
                        self.assertIsNone(status['expected_identity'])
                        output=json.dumps(other.service.export('test'))
                        self.assertNotIn('RAW_SECRET',output);self.assertNotIn('RAW_STDERR',output);self.assertNotIn('never-export',output)
                        self.assertEqual(other.service.export('test')['attempts'],[])
                finally:other.doCleanups()

    def test_both_account_guards_retain_only_closed_diagnostics_across_restart(self):
        cases = (
            ('diagnostic-notification', 'account/updated', 4, 'account-update'),
            ('diagnostic-notification', 'account/rateLimits/updated', 6, 'rate-limits-update'),
            ('diagnostic-notification', 'account/gatewayOAuth/changed', 4, 'gateway-auth-change'),
            ('diagnostic-notification', 'mcpServer/oauthLogin/completed', 6, 'mcp-oauth-login'),
            ('diagnostic-notification', 'account/RAW_SECRET_METHOD', 4, 'unknown'),
            ('diagnostic-request', 'account/chatgptAuthTokens/refresh', 4, 'credential-refresh'),
            ('diagnostic-request', 'RAW_SECRET_METHOD', 6, 'unknown'),
        )
        for mode, method, ident, category in cases:
            with self.subTest(mode=mode, method=method):
                other=ProviderIdentityTests();other.setUp()
                try:
                    other.mode=mode;other.event_method=method;other.event_id=ident;other.write_helper()
                    with patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',hashlib.sha256(other.helper.read_bytes()).hexdigest()):
                        state=other.prepare()
                        with self.assertRaises(EOSValidationError):other.observe(state)
                        status=other.profiles.status('test')
                        expected={'reason':'unsolicited-request' if mode=='diagnostic-request' else 'auth-notification-refused',
                                  'method_category':category,'phase':'account-read-before' if ident==4 else 'account-read-after'}
                        self.assertEqual(status['latest_failure']['diagnostic'],expected)
                        self.assertEqual(status['latest_failure']['failure'],'denied')
                        self.assertEqual(status['latest_failure']['stage'],'account')
                        self.assertEqual(status['state'],'identity-unavailable')
                        self.assertIsNone(status['expected_identity']);self.assertIsNone(status['pending_observation_id'])
                        self.assertFalse(status['genuine_dispatch_enabled']);self.assertFalse(status['control_verification_complete'])
                        exported=json.dumps(other.service.export('test'))
                        for private in ('RAW_SECRET','never-export','native-user-a','workspace-a','RAW_STDERR'):
                            self.assertNotIn(private,exported)
                        self.assertEqual(other.service.export('test')['attempts'],[])
                        other.service.close()
                        other.service=RuntimeService(other.f.root,other.f.state);other.addCleanup(other.service.close)
                        other.profiles=ProviderProfiles(other.service)
                        self.assertEqual(other.profiles.status('test'),status)
                finally:other.doCleanups()

    def test_co_buffered_initial_snapshot_completes_unbound(self):
        self.mode='startup-co-buffered';self.startup_frame_extra={'jsonrpc':'2.0'};self.write_helper()
        with patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',hashlib.sha256(self.helper.read_bytes()).hexdigest()):
            state=self.observe(self.prepare())
        self.assertEqual(state['state'],'identity-observed-unbound')
        self.assertIsNone(state['expected_identity'])
        self.assertFalse(state['genuine_dispatch_enabled'])

    def test_startup_snapshot_malformed_foreign_duplicate_and_early_refuse(self):
        cases=(('complete',None),('complete',{}),('complete',{'authMode':'apikey'}),
               ('complete',{'authMode':'chatgptAuthTokens'}),('complete',{'authMode':None}),
               ('complete',{'authMode':'chatgpt','planType':[]}),
               ('complete',{'authMode':'chatgpt','planType':'RAW_SECRET'}),
               ('complete',{'authMode':'chatgpt','token':'RAW_SECRET'}),
               ('startup-duplicate',{'authMode':'chatgpt','planType':'pro'}),
               ('startup-before-initialize',{'authMode':'chatgpt','planType':'pro'}))
        for mode, params in cases:
            with self.subTest(mode=mode,params=params):
                other=ProviderIdentityTests();other.setUp()
                try:
                    other.mode=mode;other.startup_params=params;other.write_helper()
                    with patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',hashlib.sha256(other.helper.read_bytes()).hexdigest()):
                        state=other.prepare()
                        with self.assertRaises(EOSValidationError):other.observe(state)
                        status=other.profiles.status('test')
                        self.assertEqual(status['state'],'identity-unavailable')
                        self.assertIsNone(status['latest_observation'])
                        self.assertNotIn('RAW_SECRET',json.dumps(other.service.export('test')))
                finally:other.doCleanups()

    def test_startup_snapshot_plan_mismatch_refuses_before_identity(self):
        self.startup_params={'authMode':'chatgpt','planType':'free'};self.write_helper()
        with patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',hashlib.sha256(self.helper.read_bytes()).hexdigest()):
            state=self.prepare()
            with self.assertRaises(EOSValidationError):self.observe(state)
            failure=self.profiles.status('test')['latest_failure']
        self.assertEqual(failure['diagnostic']['reason'],'startup-snapshot-mismatch')
        self.assertEqual(failure['diagnostic']['phase'],'account-read-before')

    def test_startup_refuses_conflicting_or_invalid_protocol_envelopes(self):
        for extra in ({'result':{'private':'RAW_SECRET'}},{'error':{'message':'RAW_SECRET'}},{'jsonrpc':'RAW_SECRET'}):
            with self.subTest(extra=extra):
                other=ProviderIdentityTests();other.setUp()
                try:
                    other.startup_frame_extra=extra;other.write_helper()
                    with patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',hashlib.sha256(other.helper.read_bytes()).hexdigest()):
                        state=other.prepare()
                        with self.assertRaises(EOSValidationError):other.observe(state)
                        self.assertEqual(other.profiles.status('test')['latest_failure']['diagnostic']['reason'],'startup-snapshot-invalid')
                        self.assertIsNone(other.profiles.status('test')['latest_observation'])
                        self.assertNotIn('RAW_SECRET',json.dumps(other.service.export('test')))
                finally:other.doCleanups()

    def test_every_post_startup_phase_refuses_account_updates(self):
        for ident, phase in ((2,'configuration'),(3,'features'),(4,'account-read-before'),(5,'session-list'),(6,'account-read-after')):
            with self.subTest(ident=ident):
                other=ProviderIdentityTests();other.setUp()
                try:
                    other.mode='diagnostic-notification';other.event_id=ident;other.write_helper()
                    with patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',hashlib.sha256(other.helper.read_bytes()).hexdigest()):
                        state=other.prepare()
                        with self.assertRaises(EOSValidationError):other.observe(state)
                        failure=other.profiles.status('test')['latest_failure']
                        self.assertEqual(failure['diagnostic'],{'reason':'auth-notification-refused','method_category':'account-update','phase':phase})
                finally:other.doCleanups()

    def test_startup_window_refuses_other_auth_notifications_and_server_requests(self):
        for mode, method, reason in (('complete','account/rateLimits/updated','auth-notification-refused'),
                                     ('complete','account/login/completed','auth-notification-refused'),
                                     ('complete','auth/RAW_SECRET','auth-notification-refused'),
                                     ('startup-request','account/updated','unsolicited-request')):
            with self.subTest(mode=mode,method=method):
                other=ProviderIdentityTests();other.setUp()
                try:
                    other.mode=mode;other.startup_method=method;other.write_helper()
                    with patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',hashlib.sha256(other.helper.read_bytes()).hexdigest()):
                        state=other.prepare()
                        with self.assertRaises(EOSValidationError):other.observe(state)
                        failure=other.profiles.status('test')['latest_failure']
                        self.assertEqual(failure['diagnostic']['reason'],reason)
                        self.assertEqual(failure['diagnostic']['phase'],'startup-account')
                        self.assertNotIn('RAW_SECRET',json.dumps(other.service.export('test')))
                finally:other.doCleanups()

    def test_missing_startup_expires_without_issuing_config_or_account_rpc(self):
        self.mode='startup-missing';self.write_helper()
        with patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',hashlib.sha256(self.helper.read_bytes()).hexdigest()):
            state=self.prepare()
            class FastProbe:
                def observe(self,p,c,**kwargs):return CodexAccountProbe().observe(p,c,timeout=.2,**kwargs)
            profiles=ProviderProfiles(self.service,probe=FastProbe())
            with self.assertRaises(EOSValidationError):profiles.observe('test',state['profile_id'],confirm=True)
            failure=profiles.status('test')['latest_failure']
        self.assertEqual(failure['diagnostic'],{'reason':'startup-snapshot-unavailable','method_category':'unknown','phase':'startup-account'})
        self.assertEqual(failure['stage'],'startup')

    def test_startup_counts_towards_existing_notification_limit(self):
        for noise, allowed in ((99,True),(100,False)):
            with self.subTest(noise=noise):
                other=ProviderIdentityTests();other.setUp()
                try:
                    other.mode='startup-noise';other.startup_noise=noise;other.write_helper()
                    with patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',hashlib.sha256(other.helper.read_bytes()).hexdigest()):
                        state=other.prepare()
                        if allowed:
                            self.assertEqual(other.observe(state)['state'],'identity-observed-unbound')
                        else:
                            with self.assertRaises(EOSValidationError):other.observe(state)
                            failure=other.profiles.status('test')['latest_failure']
                            self.assertEqual(failure['failure'],'protocol-error')
                            self.assertIsNone(other.profiles.status('test')['latest_observation'])
                finally:other.doCleanups()

    def test_runtime_rejects_untrusted_diagnostic_fields_and_preserves_expected_binding(self):
        state=self.observe(self.prepare())
        bound=self.profiles.bind('test',state['profile_id'],state['latest_observation']['observation_id'],confirm=True)
        valid={'reason':'auth-notification-refused','method_category':'unknown','phase':'account-read-before'}
        for value in (None, {'raw':'RAW_SECRET'}, {**valid,'payload':'RAW_SECRET'},
                      {**valid,'method_category':'RAW_SECRET_METHOD'}, {**valid,'phase':[]}, {**valid,'reason':True}):
            class RefusingProbe:
                def observe(self, *args, **kwargs):
                    error=EOSValidationError('RAW_SECRET_DO_NOT_EXPORT','denied')
                    error.metadata_stage='account';error.metadata_diagnostic=value
                    raise error
            profiles=ProviderProfiles(self.service,probe=RefusingProbe())
            with self.subTest(value=value), self.assertRaises(EOSValidationError):
                profiles.observe('test',state['profile_id'],confirm=True)
            after=profiles.status('test')
            self.assertNotIn('diagnostic',after['latest_failure'])
            self.assertEqual(after['expected_identity'],bound['expected_identity'])
            self.assertFalse(after['genuine_dispatch_enabled'])
            self.assertNotIn('RAW_SECRET',json.dumps(self.service.export('test')))

    def test_deadline_does_not_leave_a_success_or_expected_binding(self):
        self.mode='hang';self.write_helper()
        with patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',hashlib.sha256(self.helper.read_bytes()).hexdigest()):
            state=self.prepare()
            class FastProbe:
                def observe(self,p,c,**kwargs):return CodexAccountProbe().observe(p,c,timeout=.2,**kwargs)
            profiles=ProviderProfiles(self.service,probe=FastProbe())
            with self.assertRaises(EOSValidationError):profiles.observe('test',state['profile_id'],confirm=True)
            self.assertEqual(profiles.status('test')['state'],'identity-unavailable')

    def test_drift_is_sticky_until_explicit_current_observation_reconciliation(self):
        state=self.observe(self.prepare());first=state['latest_observation']['identity']
        state=self.profiles.bind('test',state['profile_id'],state['latest_observation']['observation_id'],confirm=True)
        class FixedProbe:
            def __init__(self,value):self.value=value
            def observe(self,p,c,**kwargs):kwargs['revalidate']();return {'identity':self.value}
        changed={**first,'subject_sha256':'b'*64}
        profiles=ProviderProfiles(self.service,probe=FixedProbe(changed))
        state=profiles.observe('test',state['profile_id'],confirm=True)
        self.assertEqual(state['state'],'identity-drifted');self.assertEqual(state['expected_identity'],first)
        profiles.probe=FixedProbe(first);state=profiles.observe('test',state['profile_id'],confirm=True)
        self.assertEqual(state['state'],'identity-drifted')
        with self.assertRaises(EOSValidationError):profiles.bind('test',state['profile_id'],state['latest_observation']['observation_id'],confirm=True)
        state=profiles.bind('test',state['profile_id'],state['latest_observation']['observation_id'],confirm=True,reconcile=True)
        self.assertEqual(state['state'],'expected-bound-metadata-only')

    def test_confirmation_rejects_metadata_after_work_generation_changes(self):
        state=self.observe(self.prepare());observation=state['latest_observation']['observation_id']
        self.service.pause('test');self.service.resume('test')
        with self.assertRaises(EOSValidationError):
            self.profiles.bind('test',state['profile_id'],observation,confirm=True)
        self.assertIsNone(self.profiles.status('test')['expected_identity'])

    def test_live_operator_lease_cannot_be_bypassed_by_reconcile_flag(self):
        state=self.prepare()
        with self.profiles._operation_lock(), patch('subprocess.Popen') as launch:
            with self.assertRaisesRegex(EOSValidationError,'active'):
                ProviderProfiles(self.service).observe('test',state['profile_id'],confirm=True,reconcile=True)
        launch.assert_not_called()

    def test_concurrent_pause_preserves_work_and_refuses_identity_receipt(self):
        state=self.prepare()
        identity=observed_identity(self.account(),self.sessions(),self.account(),state['profile_id']).as_dict()
        service=self.service
        class PausingProbe:
            def observe(self,p,c,**kwargs):
                kwargs['revalidate']();service.pause('test');return {'identity':identity}
        profiles=ProviderProfiles(self.service,probe=PausingProbe())
        with self.assertRaises(EOSValidationError):profiles.observe('test',state['profile_id'],confirm=True)
        self.assertEqual(self.service.status('test')['state'],'paused')
        self.assertIsNone(profiles.status('test')['expected_identity'])

    def test_interrupted_observation_requires_explicit_reconciliation_and_never_reuses_pid(self):
        state=self.prepare()
        with self.service.ledger.transaction():self.service.ledger.event('test','provider-observation-started',{'observation_id':'interrupted','profile_id':state['profile_id']})
        self.assertEqual(self.profiles.status('test')['state'],'observation-uncertain')
        with self.assertRaises(EOSValidationError):self.observe(state)
        state=self.profiles.observe('test',state['profile_id'],confirm=True,reconcile=True)
        self.assertEqual(state['state'],'identity-observed-unbound')
        events=self.service.export('test')['events']
        ack=[e['payload'] for e in events if e['kind']=='provider-observation-reconciled'][-1]
        self.assertTrue(ack['effects_not_attested'])

    def test_paused_or_unenrolled_work_cannot_observe_or_prepare(self):
        state=self.prepare();self.service.pause('test')
        with patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError):self.observe(state)
        launch.assert_not_called()
        with self.service.ledger.transaction():self.service.ledger.db.execute('UPDATE work SET binding=NULL')
        with self.assertRaises(EOSValidationError):self.profiles.prepare('test',self.helper)

    def test_core_identity_is_opaque_and_strict(self):
        with self.assertRaises(EOSValidationError):ProviderIdentity('codex','raw-user','a'*64,'b'*64)
        with self.assertRaises(EOSValidationError):ProviderIdentity('bad\nprovider','a'*64,'a'*64,'a'*64)

    def test_configuration_only_transport_cannot_reach_account_methods(self):
        self.mode='configuration-only';self.write_helper()
        with patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',hashlib.sha256(self.helper.read_bytes()).hexdigest()):
            state=self.prepare();profile,cfg=self.profiles._profile('test')
            result=CodexAccountProbe().observe(profile,cfg,revalidate=lambda:None,configuration_only=True)
        self.assertEqual(result['account_queries'],0);self.assertEqual(result['message_count'],3)
        self.assertNotIn('identity',result)

    def test_fresh_cli_provider_status_has_no_native_query_or_verification_bypass(self):
        state=self.prepare()
        # Test-only code-owned pin injection; the CLI has no pin override flag.
        shim="import sys;import eos.runtime.adapters.codex_provider_profile as p;p.PINNED_HELPER_SHA256="+repr(hashlib.sha256(self.helper.read_bytes()).hexdigest())+";from eos.interfaces.cli import main;raise SystemExit(main())"
        command=[sys.executable,'-c',shim,'provider-status','--root',str(self.f.root),'--initiative','test','--state-dir',str(self.f.state),'--json']
        result=subprocess.run(command,capture_output=True,timeout=5)
        self.assertEqual(result.returncode,0);self.assertEqual(json.loads(result.stdout)['profile_id'],state['profile_id'])
        denied=subprocess.run(command+['--verified'],capture_output=True,timeout=5)
        self.assertEqual(denied.returncode,2)
