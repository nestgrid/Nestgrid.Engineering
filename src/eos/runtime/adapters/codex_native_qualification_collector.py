"""Explicit trusted native composition; never installed by CLI/default profiles."""
import os
from eos.core.errors import EOSValidationError
from . import codex_native_artifacts as native_artifacts
from . import codex_qualification_files as artifacts
from .codex_native_qualification_policy import CodexNativeQualificationPolicy
from .codex_native_qualification_verifier import CodexNativeQualificationVerifier
from .codex_qualification_collector import CodexQualificationCollector


class CodexNativeQualificationCollector(CodexQualificationCollector):
    scope = 'native-account-free'

    def __init__(self, policy=None, supervisor=None):
        policy = policy or CodexNativeQualificationPolicy()
        if type(policy) is not CodexNativeQualificationPolicy:
            raise EOSValidationError('Exact native policy required', 'denied')
        super().__init__(policy, supervisor)

    def verifier(self):
        return CodexNativeQualificationVerifier(self.policy)

    def prepare(self, home):
        super().prepare(home)
        (home.parent / 'scratch').mkdir(mode=0o700)

    def validate_plan(self, intent, plan):
        if intent['executable'] != self.policy.executable or self.policy.executable not in plan['argv']:
            raise EOSValidationError('Native candidate invocation differs', 'denied')

    def retain_outputs(self, directory, check, target):
        snapshot = native_artifacts.snapshot(directory, check, self.policy.executable)
        artifacts.record(directory, 'methods/' + check + '/assessment.json', self.policy.assessment(target))
        artifacts.record(directory, 'methods/' + check + '/bootstrap.json', snapshot)
        for name, metadata in snapshot.items():
            if metadata['type'] == 'directory':
                fd = os.open(directory / name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
                try: os.fsync(fd)
                finally: os.close(fd)

    def validate_home(self, directory, check):
        # Verify .env/credential/extra startup entries are absent immediately
        # before Popen, rather than detecting their effects only afterwards.
        native_artifacts.snapshot(directory, check, self.policy.executable)
