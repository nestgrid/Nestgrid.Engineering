"""Opt-in pinned CLI bootstrap regression; never sign in or launch a command."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from eos.runtime.adapters.codex_identity_configuration import identity_configuration, legacy_identity_configuration
from eos.runtime.adapters.codex_provider_profile import CodexProviderProfile
from eos.runtime.adapters.codex_policy import PINNED_HELPER_SHA256


@unittest.skipUnless(os.environ.get('EOS_NATIVE_PROVIDER_LOADER') == '1',
                     'Explicit pinned CLI unmanaged-bootstrap regression only')
class NativeProviderLoaderTests(unittest.TestCase):
    def test_actual_cli_rejects_legacy_and_consumes_builtin_without_authentication(self):
        helper = Path('/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex')
        self.assertEqual(hashlib.sha256(helper.read_bytes()).hexdigest(), PINNED_HELPER_SHA256)
        root = Path(tempfile.mkdtemp(prefix='eos-native-loader-regression-')).resolve()
        home = root/'home'; home.mkdir(mode=0o700)
        env = {'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','CODEX_HOME':str(home)}
        missing = 'eos_native_validation_missing'
        # Pinned debug_sandbox.rs chooses Ignore-managed for an explicit named
        # profile. Its cloud loader is ready(None), not authentication. The
        # deliberately absent selection fails ConfigBuilder before launching
        # any helper/command. This is not a native enforcement or login test.
        argv = [str(helper),'sandbox','--permission-profile',missing,'--','/usr/bin/false']
        records = {}
        for name, configuration in (('legacy',legacy_identity_configuration(root)), ('builtin',identity_configuration(root))):
            self.assertNotIn(missing, configuration['permissions'])
            content = CodexProviderProfile.configuration_bytes(configuration)
            path = home/'config.toml';path.write_bytes(content);path.chmod(0o600)
            result = subprocess.run(argv,cwd=home,env=env,stdin=subprocess.DEVNULL,capture_output=True,
                                    timeout=15,close_fds=True,start_new_session=True)
            for stream, data in (('stdout',result.stdout),('stderr',result.stderr),('config.toml',content)):
                target = root/(name+'.'+stream)
                with os.fdopen(os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(data)
            records[name] = {'exit_code':result.returncode,'configuration_sha256':hashlib.sha256(content).hexdigest(),
                'stdout_sha256':hashlib.sha256(result.stdout).hexdigest(),'stderr_sha256':hashlib.sha256(result.stderr).hexdigest()}
            self.assertEqual(result.returncode,1)
            self.assertEqual(result.stdout,b'')
            if name=='legacy':
                self.assertIn(b'model_providers contains reserved built-in provider IDs: `openai`',result.stderr)
            else:
                self.assertEqual(result.stderr,b'Error: default_permissions refers to undefined profile `eos_native_validation_missing`\n')
            self.assertFalse((home/'auth.json').exists())
        receipt = {'schema_version':1,'argv':argv,'environment':env,'helper_sha256':PINNED_HELPER_SHA256,
            'cases':records,'scope':'Actual shared unmanaged CLI bootstrap/configuration builder only, stopped at the deliberately absent selected permission profile.',
            'limits':'Managed requirements deliberately excluded only by this validation invocation. No native helper/command, sign-in, keyring, model, account RPC or enforcement. No production setting/storage changed. Later login/managed/default-profile validation unproven.',
            'genuine_dispatch_enabled':False,'control_verification_complete':False}
        target=root/'receipt.json';target.write_text(json.dumps(receipt,indent=2)+'\n');target.chmod(0o600)
        marker=os.environ.get('EOS_NATIVE_PROVIDER_LOADER_MARKER')
        if marker:Path(marker).write_text(str(root))
        print('Actual native configuration-loader evidence:',root)
