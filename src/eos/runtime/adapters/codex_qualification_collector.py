"""Concrete bounded method collection; shipped native composition stays closed."""
import os

from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from eos.runtime.process_supervisor import ProcessSupervisor
from . import codex_qualification_files as artifacts
from .codex_qualification_policy import CodexQualificationPolicy
from .codex_qualification_verifier import CodexQualificationVerifier


class CodexQualificationCollector:
    scope = 'offline-conformance'

    def __init__(self, policy=None, supervisor=None):
        self.policy = policy or CodexQualificationPolicy()
        self.supervisor = supervisor or ProcessSupervisor()

    def verifier(self):
        return CodexQualificationVerifier(self.policy)

    def prepare(self, home):
        (home / 'tmp').mkdir(mode=0o700)

    def validate_plan(self, intent, plan):
        if intent['executable'] in plan['argv']:
            raise EOSValidationError('Offline collector cannot invoke the candidate', 'denied')

    def retain_outputs(self, directory, check, target):
        pass

    def validate_home(self, directory, check):
        pass

    def collect(self, target, directory, intent, *, revalidate):
        self.policy.methods(target)  # Refuse unassessed native methods before launch.
        if intent['scope'] != self.scope or self.policy.scope != self.scope:
            raise EOSValidationError('Collector composition scope differs', 'denied')
        verifier = self.verifier()
        fixture = artifacts.read(directory, 'config.toml')
        methods = directory / 'methods'
        methods.mkdir(mode=0o700)
        checks = []
        for check in self.policy.CHECKS:
            parent = methods / check
            parent.mkdir(mode=0o700)
            home = parent / 'home'
            home.mkdir(mode=0o700)
            self.prepare(home)
            fd = os.open(home / 'config.toml', os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, 'wb') as stream:
                stream.write(fixture); stream.flush(); os.fsync(stream.fileno())
            plan = self.policy.invocation(target, directory, check)
            self.validate_plan(intent, plan)
            artifacts.record(directory, 'methods/' + check + '/plan.json', plan)

            def validate(*, before_launch=False):
                revalidate()
                self.policy.revalidate(target)
                if artifacts.read(directory, 'config.toml') != fixture or (home / 'config.toml').read_bytes() != fixture:
                    raise EOSValidationError('Collector fixture changed before launch', 'conflicting-authority')
                if before_launch:
                    self.validate_home(directory, check)

            validate(before_launch=True)
            self.supervisor.run(intent['operation_id'] + '-' + check, plan['argv'], cwd=home,
                environment=plan['environment'], diagnostics=parent / 'diagnostics',
                deadline_seconds=plan['deadline_seconds'], cancel_grace_seconds=plan['cancel_grace_seconds'],
                stdout_limit=plan['stdout_limit'], stderr_limit=plan['stderr_limit'],
                revalidate=lambda: validate(before_launch=True),
                **({'umask': plan['umask']} if 'umask' in plan else {}))
            validate()
            try:
                self.retain_outputs(directory, check, target)
                inventory = verifier.manifest(directory, check)
                result = verifier.evaluate(directory, check, target)
            except (EOSValidationError, UnicodeError, OSError):
                inventory = {}
                result = {'layer': 'parsing', 'criterion': 'invalid-or-unsafe-artifacts'}
            passed = result['layer'] is None
            proof = {'schema_version': 2, 'check_id': check, 'outcome': 'passed' if passed else 'failed',
                     'bindings': {k: intent[k] for k in verifier.BINDINGS},
                     'fixture_configuration_sha256': artifacts.sha(fixture),
                     'assessor': self.policy.assessor, 'policy_sha256': self.policy.fingerprint(target),
                     'files': inventory, 'result': result}
            artifacts.record(directory, check + '.json', proof)
            directories = {directory, methods, parent, home}
            for name in inventory:
                # Flush actual artifacts before the durable qualification result.
                fd = os.open(directory / name, os.O_RDONLY | os.O_NOFOLLOW)
                try: os.fsync(fd)
                finally: os.close(fd)
                current = (directory / name).parent
                while current != directory:
                    directories.add(current)
                    current = current.parent
            for folder in sorted(directories, key=lambda p: len(p.parts), reverse=True):
                fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
                try: os.fsync(fd)
                finally: os.close(fd)
            checks.append({'schema_version': 1, 'check_id': check, 'outcome': proof['outcome'],
                           'path': check + '.json', 'sha256': artifacts.sha(artifacts.read(directory, check + '.json'))})
            if not passed:
                break  # A known rejected result is terminal, never a pass or automatic replay.
        revalidate()
        return {'schema_version': 1, 'version': target['version'], 'checks': checks}
