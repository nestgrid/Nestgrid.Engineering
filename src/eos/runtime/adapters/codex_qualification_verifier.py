"""Recompute collector verdicts from bounded private process/schema evidence."""
from pathlib import Path

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical
from . import codex_qualification_files as artifacts
from .codex_schema_contract import CodexSchemaContract


class CodexQualificationVerifier:
    BINDINGS = {'operation_id', 'qualification_id', 'profile_id', 'revision_id', 'descriptor_sha256',
                'adapter_source_sha256', 'configuration_sha256', 'snapshot_id', 'principal_binding_id',
                'authority_sha256', 'generation', 'scope', 'executable'}
    FIELDS = {'schema_version', 'check_id', 'outcome', 'bindings', 'fixture_configuration_sha256',
              'assessor', 'policy_sha256', 'files', 'result'}

    def __init__(self, policy):
        self.policy = policy

    def validate_scope(self, qualification):
        if qualification['scope'] != self.policy.scope or qualification['scope'] != 'offline-conformance':
            raise EOSValidationError('Native method policy is not assessed', 'unsupported-capability')

    def schema_contract(self, root, check):
        prefix = 'methods/' + check + '/home/schema/'
        documents = {name[len(prefix):]: artifacts.json_read(root, name)
                     for name in self.manifest(root, check) if name.startswith(prefix)}
        CodexSchemaContract().verify(documents, self.policy.requirements)

    def manifest(self, root, check):
        prefix = 'methods/' + check + '/'
        names = [prefix + 'plan.json', prefix + 'diagnostics/invocation.json',
                 prefix + 'diagnostics/outcome.json', prefix + 'diagnostics/stdout.bin',
                 prefix + 'diagnostics/stderr.bin', prefix + 'home/config.toml']
        if check == 'public-schema':
            directory = Path(root) / prefix / 'home/schema'
            if directory.exists():
                # No recursive glob follows a directory symlink. The bounded
                # traversal verifies every directory/file before descending.
                pending = [directory]
                entries = 0
                while pending:
                    parent = pending.pop()
                    if (parent.is_symlink() or not parent.is_dir() or parent.stat().st_mode & 0o077):
                        raise EOSValidationError('Unsafe public-schema directory', 'denied')
                    for child in parent.iterdir():
                        entries += 1
                        if entries > 256 or len(child.relative_to(directory).parts) > 16:
                            raise EOSValidationError('Public-schema inventory exceeds limit', 'denied')
                        if child.is_symlink():
                            raise EOSValidationError('Unsafe public-schema link', 'denied')
                        if child.is_dir():
                            pending.append(child)
                        else:
                            if child.suffix != '.json':
                                raise EOSValidationError('Unexpected public-schema artifact', 'denied')
                            names.append(child.relative_to(root).as_posix())
                        if len(names) + len(pending) > 256:
                            raise EOSValidationError('Public-schema inventory exceeds limit', 'denied')
        if len(names) > 128:
            raise EOSValidationError('Public-schema inventory exceeds limit', 'denied')
        result = {}
        total = 0
        for name in sorted(names):
            raw = artifacts.read(root, name)
            total += len(raw)
            if total > artifacts.LIMIT:
                raise EOSValidationError('Collector artifacts exceed aggregate limit', 'denied')
            result[name] = artifacts.sha(raw)
        return result

    def evaluate(self, root, check, target):
        prefix = 'methods/' + check + '/'
        plan = self.policy.invocation(target, root, check)
        actual = artifacts.json_read(root, prefix + 'plan.json')
        invocation = artifacts.json_read(root, prefix + 'diagnostics/invocation.json')
        expected = {k: v for k, v in plan.items() if k != 'environment'}
        expected['environment_keys'] = sorted(plan['environment'])
        if canonical(actual) != canonical(plan) or canonical(invocation) != canonical(expected):
            return {'layer': 'configuration', 'criterion': 'fixed-invocation-mismatch'}
        outcome = artifacts.json_read(root, prefix + 'diagnostics/outcome.json')
        if (type(outcome) is not dict or set(outcome) != {'started', 'returncode', 'reason', 'retained_bytes', 'streams'} or
                outcome['started'] is not True or type(outcome['returncode']) is not int):
            return {'layer': 'startup', 'criterion': 'process-not-observed'}
        stdout = artifacts.read(root, prefix + 'diagnostics/stdout.bin', plan['stdout_limit'])
        stderr = artifacts.read(root, prefix + 'diagnostics/stderr.bin', plan['stderr_limit'])
        if (canonical(outcome['retained_bytes']) != canonical({'stdout': len(stdout), 'stderr': len(stderr)}) or
                outcome['streams'] != {'stdout': artifacts.sha(stdout), 'stderr': artifacts.sha(stderr)}):
            return {'layer': 'parsing', 'criterion': 'stream-receipt-mismatch'}
        if outcome['reason'] is not None:
            return {'layer': 'supervision', 'criterion': 'incomplete-or-bounded-stop'}
        criterion = self.policy.methods(target)[check]['criterion']
        if type(criterion) is not dict or set(criterion) != {'exit_code', 'stdout', 'stderr', 'meaning'}:
            raise EOSValidationError('Unassessed result criterion', 'denied')
        if outcome['returncode'] != criterion['exit_code'] or stderr != criterion['stderr'].encode():
            return {'layer': {'vendor-provenance': 'provenance', 'configuration-loader': 'configuration'}.get(check, 'startup'),
                    'criterion': 'unexpected-exit-or-diagnostic'}
        if check == 'version':
            valid = stdout == ('codex-cli ' + target['version'] + '\n').encode()
        else:
            valid = stdout == criterion['stdout'].encode()
        if not valid:
            return {'layer': 'parsing', 'criterion': 'unexpected-result'}
        if check == 'public-schema':
            try:
                self.schema_contract(root, check)
            except EOSValidationError:
                return {'layer': 'schema-contract', 'criterion': 'incomplete-or-incompatible-public-schema'}
        # Meaning is explicit: a loader's deliberate early rejection is only
        # structural bootstrap evidence, never managed/effective enforcement.
        return {'layer': None, 'criterion': criterion['meaning']}

    def verify(self, root, proof, qualification, target):
        from eos.runtime import provider_runtime_records as records
        if (type(proof) is not dict or set(proof) != self.FIELDS or
                type(proof['schema_version']) is not int or proof['schema_version'] != 2):
            raise EOSValidationError('Unsupported concrete collector proof', 'denied')
        check = proof['check_id']
        if type(check) is not str or check not in self.policy.CHECKS:
            raise EOSValidationError('Unsupported collector check', 'denied')
        # Fixed-helper policy can never be relabelled as native admission.
        self.validate_scope(qualification)
        if type(proof['bindings']) is not dict or set(proof['bindings']) != self.BINDINGS:
            raise EOSValidationError('Invalid collector context bindings', 'denied')
        bindings = {key: qualification[key] for key in self.BINDINGS}
        bindings['generation'] -= 1  # Durable intent precedes result generation.
        for key in self.BINDINGS:
            if key == 'generation':
                records.natural(proof['bindings'].get(key))
        if (canonical(proof['bindings']) != canonical(bindings) or proof['assessor'] != self.policy.assessor or
                proof['policy_sha256'] != self.policy.fingerprint(target) or proof['outcome'] != 'passed' or
                proof['fixture_configuration_sha256'] != qualification['fixture_configuration_sha256']):
            raise EOSValidationError('Concrete collector proof binding differs', 'denied')
        self.policy.revalidate(target)
        cfg = artifacts.read(root, 'config.toml')
        if (artifacts.sha(cfg) != proof['fixture_configuration_sha256'] or
                artifacts.read(root, 'methods/' + check + '/home/config.toml') != cfg):
            raise EOSValidationError('Collector fixture configuration changed', 'denied')
        if proof['files'] != self.manifest(root, check):
            raise EOSValidationError('Collector artifact inventory changed', 'denied')
        result = self.evaluate(root, check, target)
        if result['layer'] is not None or proof['result'] != result:
            raise EOSValidationError('Collector result does not establish its criterion', 'denied')
        return result
