"""Assessed alpha.6 structural methods; construction grants no launch authority."""
from importlib.resources import files
from pathlib import Path

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, loads
from . import codex_qualification_files as artifacts
from .codex_qualification_policy import CodexQualificationPolicy
from .codex_runtime_catalog import CodexRuntimeCatalog


class CodexNativeQualificationPolicy(CodexQualificationPolicy):
    scope = 'native-account-free'
    assessor = 'eos-codex-alpha6-structural-v1'
    EXECUTABLE = '/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex'
    TARGET = 'codex-0.166.0-alpha.6-darwin-arm64'
    IDENTITY = ('=identifier codex and anchor apple generic and '
                'certificate 1[field.1.2.840.113635.100.6.2.6] exists and '
                'certificate leaf[field.1.2.840.113635.100.6.1.13] exists and '
                'certificate leaf[subject.OU] = "2DC432GLL2"')
    REJECTION = 'Error: default_permissions refers to unknown built-in profile `:eos-native-qualification-deny`\n'
    INPUTS = {
        '/Applications/ChatGPT.app/Contents/Resources/codex-cli/codex-package.json':
            'bd562240622195097ff91dfe6c4ff2f550715931246f9dcd21b40422d92ba489',
        '/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/Info.plist':
            'c40b0e6b87b94ef5a232ab8312678c5db2156428f57c3f3d6c32525373be7f59'}

    def __init__(self):
        # Neither a CLI argument nor repository JSON can substitute a method,
        # target, expected signer, contract baseline or executable location.
        self.executable = self.EXECUTABLE
        self._tool_sha = None

    @property
    def requirements(self):
        return loads(files('eos.runtime.adapters').joinpath('codex_native_contract.json').read_text())

    def methods(self, target):
        if canonical(target) != canonical(CodexRuntimeCatalog().get(self.TARGET)):
            raise EOSValidationError('Native structural target is not assessed', 'unsupported-capability')
        if self._tool_sha is None:
            try:
                self._tool_sha = artifacts.sha(Path('/usr/bin/codesign').read_bytes())
            except OSError as exc:
                raise EOSValidationError('Native verification tool unavailable', 'unsupported-capability') from exc
        seals = {self.executable: target['executable_sha256'], **self.INPUTS}
        verified = ''.join(self.executable + suffix for suffix in (
            ': valid on disk\n', ': satisfies its Designated Requirement\n', ': explicit requirement satisfied\n'))
        specs = {
            'vendor-provenance': (['/usr/bin/codesign', '--verify', '--strict', '--all-architectures',
                                   '--verbose=4', '--test-requirement', self.IDENTITY, self.executable],
                                  0, '', verified, 'static-apple-chain-team-identifier-content-only'),
            'version': ([self.executable, '--version'], 0, '', '', 'exact-installed-version-only'),
            'public-schema': ([self.executable, 'app-server', 'generate-json-schema', '--experimental'],
                              0, '', '', 'assessed-release-metadata-contract-only'),
            'configuration-loader': ([self.executable, 'sandbox', '--permission-profile',
                                      ':eos-native-qualification-deny', '--', '/usr/bin/false'],
                                     1, '', self.REJECTION, 'unmanaged-reserved-profile-rejection-only')}
        return {name: {'argv': argv, 'seals': {**seals, '/usr/bin/codesign': self._tool_sha},
                       'criterion': {'exit_code': code, 'stdout': out, 'stderr': err, 'meaning': meaning}}
                for name, (argv, code, out, err, meaning) in specs.items()}

    def invocation(self, target, root, check):
        parent = Path(root) / 'methods' / check
        home = parent / 'home'
        argv = list(self.methods(target)[check]['argv'])
        if check == 'public-schema':
            argv += ['--out', str(home / 'schema')]
        return {'argv': argv, 'cwd': str(home),
                'environment': {'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C',
                                'CODEX_HOME': str(home), 'TMPDIR': str(parent / 'scratch')},
                'stdin': 'DEVNULL', 'close_fds': True, 'start_new_session': True,
                'deadline_seconds': 30, 'cancel_grace_seconds': 1,
                'stdout_limit': 65536, 'stderr_limit': 65536, 'umask': 0o077}

    def revalidate(self, target):
        CodexRuntimeCatalog.check_executable(target, self.executable)
        super().revalidate(target)

    def assessment(self, target):
        return {'source_commit': self.requirements.get('source_commit'),
                'policy_sha256': self.fingerprint(target),
                'sealed_public_inputs': self.methods(target)['vendor-provenance']['seals'],
                'configuration_read_scope': {
                    'fresh_home': 'Only fixture config.toml; .env and inherited provider home absent',
                    'system_paths': ['/etc/codex/config.toml', '/etc/codex/managed_config.toml'],
                    'project_discovery': 'Fixture cwd and ancestor .codex/config.toml; filesystem Git trust lookup',
                    'mdm': 'com.openai.codex config_toml_base64 via read-only CFPreferences APIs',
                    'managed_requirements': 'Ignore; no cloud bundle or requirements snapshot',
                    'host_values_captured_or_effective_policy_verified': False},
                'claim': 'Source-enumerated input scope and sealed public package/tool bytes; '
                         'not a host configuration snapshot or managed/effective configuration verdict'}
