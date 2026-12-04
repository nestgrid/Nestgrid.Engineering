"""Public inputs and fixed check candidates for first-profile qualification."""
from importlib.resources import files
from pathlib import Path
import stat

from eos.core.errors import EOSValidationError
from eos.core.json_records import loads
from .codex_native_qualification_policy import CodexNativeQualificationPolicy
from .codex_qualification_files import sha
from .codex_runtime_catalog import CodexRuntimeCatalog


class CodexInitialQualification:
    VERSION = '0.167.0-alpha.3.2'
    EXECUTABLE_SHA256 = 'a636331ed87605efc4cf84028ac2884a75363f9d10ead63cffb57ea0016d486e'
    PACKAGE_ROOT = Path('/Applications/ChatGPT.app/Contents/Resources/codex-cli')
    EXECUTABLE_PATH = Path('CodexCLI.app/Contents/MacOS/codex')
    METADATA = {
        'codex-package.json': 'c42ac09659ffc913833dafc6b915ac8da99c1b427437df7c3c0d09903454e906',
        'CodexCLI.app/Contents/Info.plist': 'c40b0e6b87b94ef5a232ab8312678c5db2156428f57c3f3d6c32525373be7f59',
    }

    # The remaining selected documents match the previously sealed export.
    SCHEMA_CHANGES = {
        'ClientRequest.json': (320118, '2d629aaaceea335d7e58ab19ce5908c8dd75ca3f3a6161a5f015bf59aadd3295'),
        'ServerNotification.json': (218864, 'df09d283cc8fa8d52eb2499091bb69d082a40a7d45dce9441533cb4036ec0b74'),
        'v1/InitializeParams.json': (2669, 'c608ff6bdd94e661423dca9b44cd1dcea7eac610f74e1310284c61eab64280bc'),
    }

    @classmethod
    def requirements(cls):
        base = loads(files('eos.runtime.adapters').joinpath('codex_native_contract.json').read_text())
        return {
            'schema_version': 1,
            'source_commit': 'c40729ea5cf8e947481b130c59807273eda2f8e9',
            'source_export': {
                'path': base['source_export']['path'],
                'sha256': '72216e6360b4aadb896c46fe3608f43c2f1f1e46ff894da0f82539703faa5667',
            },
            'files': {**base['files'], **{
                name: {'bytes': size, 'sha256': seal}
                for name, (size, seal) in cls.SCHEMA_CHANGES.items()
            }},
        }

    @classmethod
    def prepare(cls, descriptor_id):
        target = CodexRuntimeCatalog.descriptor(cls.VERSION, cls.EXECUTABLE_SHA256)
        if descriptor_id != target['descriptor_id']:
            raise EOSValidationError('First-profile build is not assessed for preparation', 'unsupported-capability')
        executable = cls.PACKAGE_ROOT / cls.EXECUTABLE_PATH
        CodexRuntimeCatalog.check_executable(target, executable)
        seals = {str(executable): target['executable_sha256']}
        for name, seal in cls.METADATA.items():
            path = cls.PACKAGE_ROOT / name
            cls._check_metadata(path, seal)
            seals[str(path)] = seal
        return {'descriptor': target, 'executable': str(executable),
                'sealed_public_inputs': seals, 'schema_requirements': cls.requirements()}

    @staticmethod
    def structural_methods(inputs):
        """Describe checks for already verified preview inputs without admitting collection."""
        reference = CodexNativeQualificationPolicy()
        if inputs['executable'] != reference.executable:
            raise EOSValidationError('Structural candidate executable location differs', 'unsupported-capability')
        # Reuse the assessed commands and criteria without adding alpha.3.2
        # to the collector's policy or borrowing the alpha.6 package seals.
        methods = reference.methods(CodexRuntimeCatalog().get(reference.TARGET))
        provenance = methods['vendor-provenance']
        tool = provenance['argv'][0]
        seals = {**inputs['sealed_public_inputs'], tool: provenance['seals'][tool]}
        for method in methods.values():
            method['seals'] = seals.copy()
        methods['version']['criterion']['stdout'] = 'codex-cli ' + inputs['descriptor']['version'] + '\n'
        return methods

    @staticmethod
    def _check_metadata(path, seal):
        try:
            metadata = path.lstat()
            if (path != path.resolve(strict=True) or not stat.S_ISREG(metadata.st_mode) or metadata.st_mode & 0o022 or
                    metadata.st_size > 4096 or sha(path.read_bytes()) != seal):
                raise EOSValidationError('First-profile package metadata seal changed', 'conflicting-authority')
        except OSError as exc:
            raise EOSValidationError('First-profile package metadata unavailable', 'unavailable') from exc
