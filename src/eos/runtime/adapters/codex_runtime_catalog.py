"""Reviewed build data, separate from qualification and worker capability."""
import hashlib
from importlib.resources import files
import platform
from pathlib import Path
import stat
import sys

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, digest, loads
from .codex_identity_configuration import identity_configuration


class CodexRuntimeCatalog:
    CHECKS = ("vendor-provenance", "version", "public-schema", "configuration-loader")
    CONTRACT = "codex-native-metadata-v1"
    PROVENANCE_POLICY = 'expected-openai-native-distribution-and-exact-bytes-v1'

    def __init__(self, descriptors=None):
        # A code-owned injection port is used by disposable offline tests only.
        # Neither CLI nor repository configuration can populate this registry.
        template = digest(identity_configuration(Path('/__eos_controller__')))
        if descriptors is None:
            descriptors = [self.descriptor(version, sha, template) for version, sha in (
                ("0.166.0-alpha.5.1", "58a91f6ea19bea477ae3a2ec48d619f0039afe75d3476260747e11d201fa7cea"),
                ("0.166.0-alpha.6", "508388df35319042107560d095b271a98a512f59a542848c908b23ed1bad4b44"))]
        self._records = {}
        for value in descriptors:
            self._validate(value)
            if value['descriptor_id'] in self._records:
                raise EOSValidationError('Duplicate runtime descriptor', 'denied')
            self._records[value['descriptor_id']] = canonical(value)

    @classmethod
    def descriptor(cls, version, sha, template=None, *, host='darwin', architecture='arm64'):
        return {'schema_version': 1, 'descriptor_id': 'codex-' + version + '-' + host + '-' + architecture,
                'adapter_id': 'codex', 'provider_id': 'codex-chatgpt', 'executable_sha256': sha,
                'version': version, 'platform': host, 'architecture': architecture,
                'contract_revision': cls.CONTRACT,
                'provenance_policy': cls.PROVENANCE_POLICY,
                'configuration_template_sha256': template or digest(identity_configuration(Path('/__eos_controller__'))),
                'required_checks': list(cls.CHECKS)}

    @classmethod
    def _validate(cls, value):
        fields = {'schema_version', 'descriptor_id', 'adapter_id', 'provider_id', 'executable_sha256',
                  'version', 'platform', 'architecture', 'contract_revision', 'provenance_policy', 'configuration_template_sha256', 'required_checks'}
        if (type(value) is not dict or set(value) != fields or type(value['schema_version']) is not int or
                value['schema_version'] != 1 or value['adapter_id'] != 'codex' or value['provider_id'] != 'codex-chatgpt' or
                value['contract_revision'] != cls.CONTRACT or value['provenance_policy'] != cls.PROVENANCE_POLICY or
                value['required_checks'] != list(cls.CHECKS)):
            raise EOSValidationError('Unsupported runtime descriptor', 'unsupported-capability')
        for key in fields - {'schema_version', 'required_checks'}:
            if type(value[key]) is not str or not value[key] or len(value[key]) > 256:
                raise EOSValidationError('Invalid runtime descriptor field', 'denied')
        for key in ('executable_sha256', 'configuration_template_sha256'):
            if len(value[key]) != 64 or any(c not in '0123456789abcdef' for c in value[key]):
                raise EOSValidationError('Invalid runtime descriptor seal', 'denied')
        if value['configuration_template_sha256'] != digest(identity_configuration(Path('/__eos_controller__'))):
            raise EOSValidationError('Runtime configuration template changed', 'conflicting-authority')

    def get(self, identifier):
        if type(identifier) is not str or identifier not in self._records:
            raise EOSValidationError('Runtime build is not assessed', 'unsupported-capability')
        value = loads(self._records[identifier])
        self._validate(value)
        return value

    def predecessor(self, profile):
        matches = [loads(v) for v in self._records.values() if
                   loads(v)['executable_sha256'] == profile['executable_sha256'] and
                   loads(v)['version'] == profile['pinned_provider_version']]
        if len(matches) != 1:
            raise EOSValidationError('Predecessor build provenance is unsupported', 'unsupported-capability')
        return matches[0]

    @staticmethod
    def check_executable(descriptor, executable):
        path = Path(executable)
        try:
            metadata = path.lstat()
            if (path != path.resolve(strict=True) or not stat.S_ISREG(metadata.st_mode) or
                    metadata.st_mode & 0o022 or not metadata.st_mode & 0o111 or
                    hashlib.sha256(path.read_bytes()).hexdigest() != descriptor['executable_sha256']):
                raise EOSValidationError('Runtime executable seal changed', 'unsupported-capability')
        except OSError as exc:
            raise EOSValidationError('Runtime executable unavailable', 'unsupported-capability') from exc
        if sys.platform != descriptor['platform'] or platform.machine() != descriptor['architecture']:
            raise EOSValidationError('Runtime platform is unsupported', 'unsupported-capability')

    @staticmethod
    def source_sha256():
        adapter = files('eos.runtime.adapters')
        runtime = files('eos.runtime')
        paths = [adapter.joinpath(name) for name in ('codex_runtime_catalog.py', 'codex_provider_profile.py',
                 'codex_provider_home.py', 'codex_account_probe.py', 'codex_account_startup.py',
                 'codex_account_identity.py', 'codex_configuration_check.py', 'codex_identity_configuration.py',
                 'codex_configuration.py', 'codex_policy.py', 'codex_qualification_collector.py',
                 'codex_qualification_policy.py', 'codex_qualification_verifier.py',
                 'codex_qualification_files.py', 'codex_schema_contract.py',
                 'codex_native_qualification_policy.py', 'codex_native_qualification_collector.py',
                 'codex_native_qualification_verifier.py', 'codex_native_artifacts.py', 'codex_native_contract.json')]
        paths += [runtime.joinpath(name) for name in ('provider_revisions.py', 'provider_runtime_records.py',
                                                     'provider_profiles.py', 'process_supervisor.py')]
        paths += [files('eos.core').joinpath('json_records.py')]
        return digest({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
