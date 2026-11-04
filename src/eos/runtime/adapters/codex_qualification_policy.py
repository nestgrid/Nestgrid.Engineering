"""Code-owned method assessment. No installed native build is approved here."""
from pathlib import Path

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, digest, loads
from . import codex_qualification_files as artifacts


class CodexQualificationPolicy:
    scope = 'offline-conformance'
    assessor = 'eos-codex-collector-fixed-helper-v1'
    CHECKS = ('vendor-provenance', 'version', 'public-schema', 'configuration-loader')

    def __init__(self, *, fixture_methods=None, schema_requirements=None):
        # This trusted code port is not reachable from CLI/configuration/JSON.
        # Native methods require their own assessed provenance, outer-bootstrap
        # and stopping rule. A scope string cannot install such a rule.
        self._methods = canonical(fixture_methods) if fixture_methods is not None else None
        self._requirements = canonical(schema_requirements)

    def methods(self, target):
        if self._methods is None:
            raise EOSValidationError('Exact native methods/provenance/stopping are not assessed', 'unsupported-capability')
        methods = loads(self._methods)
        if set(methods) != set(self.CHECKS):
            raise EOSValidationError('Incomplete code-owned collector method policy', 'denied')
        for key, method in methods.items():
            if (type(method) is not dict or set(method) != {'argv', 'seals', 'criterion'} or
                    type(method['argv']) is not list or not method['argv'] or
                    any(type(v) is not str or not v or '\x00' in v for v in method['argv']) or
                    type(method['seals']) is not dict or method['argv'][0] not in method['seals'] or
                    any(type(v) is not str or len(v) != 64 for v in method['seals'].values())):
                raise EOSValidationError('Invalid fixed helper assessment', 'denied')
        return methods

    @property
    def requirements(self):
        return loads(self._requirements)

    def fingerprint(self, target):
        return digest({'methods': self.methods(target), 'requirements': self.requirements,
                       'scope': self.scope, 'assessor': self.assessor})

    def invocation(self, target, root, check):
        method = self.methods(target)[check]
        home = Path(root) / 'methods' / check / 'home'
        argv = list(method['argv'])
        if check == 'public-schema':
            argv += ['--out', str(home / 'schema')]
        return {'argv': argv, 'cwd': str(home),
                'environment': {'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C',
                                'CODEX_HOME': str(home), 'TMPDIR': str(home / 'tmp')},
                'stdin': 'DEVNULL', 'close_fds': True, 'start_new_session': True,
                'deadline_seconds': 5, 'cancel_grace_seconds': 1,
                'stdout_limit': 65536, 'stderr_limit': 65536}

    def revalidate(self, target):
        for method in self.methods(target).values():
            for name, expected in method['seals'].items():
                path = Path(name)
                if (not path.is_absolute() or path != path.resolve(strict=True) or
                        not path.is_file() or path.stat().st_mode & 0o022 or
                        artifacts.sha(path.read_bytes()) != expected):
                    raise EOSValidationError('Assessed collector helper changed', 'conflicting-authority')
