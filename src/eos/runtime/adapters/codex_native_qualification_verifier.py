"""Native-only fixed snapshot checks; no expansion of the offline schema engine."""
from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical
from . import codex_native_artifacts as native_artifacts
from . import codex_qualification_files as artifacts
from .codex_native_qualification_policy import CodexNativeQualificationPolicy
from .codex_qualification_verifier import CodexQualificationVerifier


class CodexNativeQualificationVerifier(CodexQualificationVerifier):
    def validate_scope(self, qualification):
        if (type(self.policy) is not CodexNativeQualificationPolicy or
                self.policy.scope != 'native-account-free' or qualification['scope'] != self.policy.scope):
            raise EOSValidationError('Native evidence requires its exact assessed policy', 'denied')

    def manifest(self, root, check):
        prefix = 'methods/' + check + '/'
        snapshot = native_artifacts.snapshot(root, check, self.policy.executable)
        if canonical(artifacts.json_read(root, prefix + 'bootstrap.json')) != canonical(snapshot):
            raise EOSValidationError('Native startup output inventory changed', 'denied')
        names = [prefix + name for name in ('plan.json', 'assessment.json', 'bootstrap.json', 'diagnostics/invocation.json',
                 'diagnostics/outcome.json', 'diagnostics/stdout.bin', 'diagnostics/stderr.bin')]
        names += [name for name, value in snapshot.items() if value['type'] == 'file']
        return {name: artifacts.sha(artifacts.read(root, name)) for name in sorted(names)}

    def evaluate(self, root, check, target):
        assessment = artifacts.json_read(root, 'methods/' + check + '/assessment.json')
        if canonical(assessment) != canonical(self.policy.assessment(target)):
            return {'layer': 'configuration', 'criterion': 'source-input-assessment-mismatch'}
        return super().evaluate(root, check, target)

    def schema_contract(self, root, check):
        prefix = 'methods/' + check + '/home/schema/'
        manifest = self.manifest(root, check)
        for name, expected in self.policy.requirements['files'].items():
            path = prefix + name
            if path not in manifest:
                raise EOSValidationError('Missing required native contract document', 'denied')
            raw = artifacts.read(root, path)
            if len(raw) != expected['bytes'] or artifacts.sha(raw) != expected['sha256']:
                raise EOSValidationError('Native contract snapshot differs', 'denied')
