"""Qualified executable revisions; native collection is a closed trusted port."""
import hashlib
import os
from pathlib import Path
import uuid

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, digest, loads
from . import provider_runtime_records as records


class ProviderRevisions:
    SCOPE = {'offline-conformance', 'native-account-free'}
    START_FIELDS = {'schema_version', 'operation_id', 'qualification_id', 'profile_id', 'revision_id',
                    'descriptor_id', 'descriptor_sha256', 'adapter_source_sha256', 'configuration_sha256',
                    'snapshot_id', 'principal_binding_id', 'authority_sha256', 'generation', 'scope', 'executable'}

    def __init__(self, profiles, catalog, qualifier=None):
        self.profiles = profiles
        self.ledger = profiles.ledger
        self.catalog = catalog
        self.qualifier = qualifier

    @staticmethod
    def _sha(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()

    def _file(self, path, parent):
        path = Path(path)
        if not path.is_relative_to(parent) or path == parent:
            raise EOSValidationError('Runtime evidence escaped its protected directory', 'denied')
        current = path.parent
        while current != self.ledger.directory:
            self.profiles._private(current, True)
            current = current.parent
        self.profiles._private(path)
        if path.stat().st_nlink != 1 or path.stat().st_size > 4_194_304:
            raise EOSValidationError('Runtime evidence is unsafe or oversized', 'denied')
        return path

    @staticmethod
    def legacy_revision(profile):
        return 'legacy-' + digest(profile)

    def current(self, initiative, base):
        """Replay only complete, coherent append-only transitions, never old bytes."""
        p = dict(base)
        revision = self.legacy_revision(base)
        cutoff, latest, qualification = 0, None, None
        events = self.profiles._events(initiative)
        allowed = {'provider-runtime-transition-intent', 'provider-runtime-transition-completed',
                   'provider-runtime-qualification-started', 'provider-runtime-qualified',
                   'provider-runtime-qualification-failed', 'provider-runtime-qualification-uncertain'}
        if any(e['kind'].startswith('provider-runtime-') and e['kind'] not in allowed for e in events):
            raise EOSValidationError('Unknown provider runtime event', 'denied')
        shapes = {'provider-runtime-transition-intent': {'schema_version', 'preview', 'preview_sha256'},
                  'provider-runtime-transition-completed': {'schema_version', 'transition_id', 'preview_sha256', 'profile'},
                  'provider-runtime-qualification-started': self.START_FIELDS,
                  'provider-runtime-qualified': records.QUALIFICATION_FIELDS,
                  'provider-runtime-qualification-failed': {'schema_version', 'operation_id', 'qualification_id', 'outcome'},
                  'provider-runtime-qualification-uncertain': {'schema_version', 'operation_id', 'qualification_id', 'outcome'}}
        for event in events:
            if event['kind'] in shapes:
                records.closed(event['payload'], shapes[event['kind']])
            if event['kind'] == 'provider-runtime-qualified':
                records.qualification(event['payload'])
            if event['kind'] == 'provider-runtime-qualification-started':
                self._start(event['payload'])
        relevant = [e for e in events if e['kind'].startswith('provider-runtime-transition-')]
        if len(relevant) % 2:
            raise EOSValidationError('Incomplete runtime transition record', 'denied')
        ids = set()
        for start, end in zip(relevant[::2], relevant[1::2]):
            if start['kind'] != 'provider-runtime-transition-intent' or end['kind'] != 'provider-runtime-transition-completed':
                raise EOSValidationError('Contradictory runtime transition ordering', 'denied')
            intent = records.closed(start['payload'], {'schema_version', 'preview', 'preview_sha256'})
            view = records.preview(intent['preview'])
            completed = records.closed(end['payload'], {'schema_version', 'transition_id', 'preview_sha256', 'profile'})
            if (view['transition_id'] in ids or end['sequence'] != start['sequence'] + 1 or
                    digest(view) != intent['preview_sha256'] or completed['preview_sha256'] != digest(view) or
                    completed['transition_id'] != view['transition_id'] or view['predecessor_revision'] != revision or
                    view['predecessor_sha256'] != p['executable_sha256'] or view['profile_id'] != p['profile_id'] or
                    view['initiative_id'] != initiative or view['snapshot_id'] != p['snapshot_id'] or
                    view['principal_binding_id'] != p['principal_binding_id'] or
                    view['configuration_sha256'] != p['configuration_sha256'] or
                    view['configuration_file_sha256'] != p['configuration_file_sha256']):
                raise EOSValidationError('Runtime transition provenance changed', 'denied')
            target = self.catalog.get(view['target_descriptor_id'])
            qualification = self._qualification(initiative, view['qualification_id'], p, revision, before=start['sequence'])
            if (digest(target) != view['target_descriptor_sha256'] or digest(qualification) != view['qualification_sha256'] or
                    qualification['descriptor_id'] != target['descriptor_id'] or qualification['generation'] != view['generation']):
                raise EOSValidationError('Runtime transition qualification changed', 'denied')
            expected = {**p, 'executable_sha256': target['executable_sha256'], 'pinned_provider_version': target['version']}
            records.profile(completed['profile'])
            if completed['profile'] != expected:
                raise EOSValidationError('Runtime transition changed protected profile', 'denied')
            ids.add(view['transition_id'])
            p, revision, cutoff = expected, view['transition_id'], end['sequence']
            latest = {'transition_id': revision, 'preview_sha256': digest(view), 'sequence': cutoff,
                      'predecessor_revision': view['predecessor_revision'], 'descriptor_id': target['descriptor_id']}
        return p, revision, cutoff, latest, qualification

    def _start(self, value):
        records.closed(value, self.START_FIELDS)
        for key in self.START_FIELDS - {'schema_version', 'generation', 'executable'}:
            (records.sha if key.endswith('_sha256') else records.token)(value[key])
        records.natural(value['generation'])
        if (value['scope'] not in self.SCOPE or type(value['executable']) is not str or
                not value['executable'].startswith('/') or len(value['executable']) > 4096):
            raise EOSValidationError('Invalid qualification intent', 'denied')
        return value

    def _pending(self, events):
        started = [e for e in events if e['kind'] == 'provider-runtime-qualification-started']
        seen, done, outcomes = set(), set(), set()
        for e in started:
            value = self._start(e['payload'])
            records.token(value['operation_id'])
            if value['operation_id'] in seen:
                raise EOSValidationError('Duplicate qualification intent', 'denied')
            seen.add(value['operation_id'])
        for e in events:
            if e['kind'] not in {'provider-runtime-qualified', 'provider-runtime-qualification-failed', 'provider-runtime-qualification-uncertain'}:
                continue
            fields = records.QUALIFICATION_FIELDS if e['kind'] == 'provider-runtime-qualified' else {'schema_version', 'operation_id', 'qualification_id', 'outcome'}
            value = records.closed(e['payload'], fields)
            ident = records.token(value['operation_id'])
            if ident not in seen or ident in outcomes:
                raise EOSValidationError('Orphan or contradictory qualification result', 'denied')
            outcomes.add(ident)
            start = next(x for x in started if x['payload']['operation_id'] == ident)
            if start['sequence'] >= e['sequence'] or value['qualification_id'] != start['payload']['qualification_id']:
                raise EOSValidationError('Qualification result ordering changed', 'denied')
            if e['kind'] == 'provider-runtime-qualification-uncertain':
                if value['outcome'] != 'unknown':
                    raise EOSValidationError('Invalid uncertain qualification', 'denied')
            else:
                if e['kind'] == 'provider-runtime-qualification-failed' and value['outcome'] != 'failed':
                    raise EOSValidationError('Invalid qualification failure', 'denied')
                done.add(ident)
        if any(e['payload'].get('operation_id') not in done for e in started):
            raise EOSValidationError('Qualification effects are uncertain; inspect before continuation', 'unavailable')

    def _eligible(self, initiative):
        work, context, actor = self.profiles._actor(initiative, mutate=True)
        if work['state'] != 'blocked' or self.ledger.db.execute(
                'SELECT 1 FROM decisions WHERE initiative=?', (initiative,)).fetchone():
            raise EOSValidationError('Stopped, decision-free instance required', 'denied')
        base = self.profiles._stored_profile(initiative)
        p, revision, cutoff, _, _ = self.current(initiative, base)
        records.profile(p)
        self.profiles.adapter.predecessor_content(p, self.catalog.predecessor(p))
        events = self.profiles._events(initiative)
        self._pending(events)
        recent = [e for e in events if e['sequence'] > cutoff]
        if any(e['kind'] in {'provider-identity-bound', 'provider-identity-drifted'} for e in events):
            raise EOSValidationError('Bound or drifted profiles are unsupported for this transition', 'unsupported-capability')
        lifecycle = [e for e in recent if e['kind'] in {'provider-observation-started', 'provider-identity-observed',
                     'provider-observation-failed', 'provider-observation-reconciled'}]
        if not lifecycle or lifecycle[-1]['kind'] != 'provider-identity-observed':
            raise EOSValidationError('A completed unbound predecessor observation is required', 'denied')
        receipt = lifecycle[-1]['payload']
        if not self.receipt_matches(p, revision, receipt, legacy=cutoff == 0):
            raise EOSValidationError('Predecessor observation provenance changed', 'denied')
        return work, context, actor, p, revision

    @staticmethod
    def receipt_matches(p, revision, value, *, legacy=False):
        return (type(value) is dict and value.get('profile_id') == p['profile_id'] and
                value.get('snapshot_id') == p['snapshot_id'] and
                value.get('principal_binding_id') == p['principal_binding_id'] and
                value.get('executable_sha256') == p['executable_sha256'] and
                value.get('configuration_sha256') == p['configuration_sha256'] and
                (legacy and 'runtime_revision' not in value or value.get('runtime_revision') == revision))

    def _qualification(self, initiative, identifier, p, revision, *, before=None):
        records.token(identifier)
        events = self.profiles._events(initiative)
        found = [e for e in events if e['kind'] == 'provider-runtime-qualified' and
                 e['payload'].get('qualification_id') == identifier]
        if len(found) != 1 or before is not None and found[0]['sequence'] >= before:
            raise EOSValidationError('Exact completed qualification required', 'denied')
        q = records.qualification(found[0]['payload'])
        target = self.catalog.get(q['descriptor_id'])
        work, context, actor = self.profiles._actor(initiative)
        expected = {'profile_id': p['profile_id'], 'revision_id': revision,
                    'descriptor_sha256': digest(target), 'executable': p['executable'],
                    'executable_sha256': target['executable_sha256'], 'version': target['version'],
                    'adapter_source_sha256': self.catalog.source_sha256(), 'contract_revision': target['contract_revision'],
                    'platform': target['platform'], 'architecture': target['architecture'],
                    'configuration_template_sha256': target['configuration_template_sha256'],
                    'configuration_sha256': p['configuration_sha256'], 'snapshot_id': work['snapshot_id'],
                    'principal_binding_id': actor['principal_binding_id'], 'authority_sha256': digest(context['authority_refs'])}
        if any(q.get(k) != v for k, v in expected.items()) or type(q['scope']) is not str or q['scope'] not in self.SCOPE:
            raise EOSValidationError('Qualification source, context or scope changed', 'conflicting-authority')
        records.token(q['operation_id']); records.natural(q['generation'])
        starts = [e for e in events if e['kind'] == 'provider-runtime-qualification-started' and
                  e['payload'].get('operation_id') == q['operation_id']]
        if len(starts) != 1 or starts[0]['sequence'] >= found[0]['sequence']:
            raise EOSValidationError('Qualification has no unique prior intent', 'denied')
        start = self._start(starts[0]['payload'])
        if (any(start.get(k) != q.get(k) for k in self.START_FIELDS - {'schema_version', 'generation'}) or
                type(start['generation']) is not int or q['generation'] != start['generation'] + 1):
            raise EOSValidationError('Qualification intent and result differ', 'denied')
        self._check_evidence(q, target)
        return q

    def _check_evidence(self, q, target):
        root = self.ledger.directory / 'qualifications' / q['operation_id']
        cfg = self._file(root / 'config.toml', root)
        if self._sha(cfg) != q['fixture_configuration_sha256']:
            raise EOSValidationError('Qualification fixture configuration changed', 'denied')
        if type(q['checks']) is not list or len(q['checks']) != len(target['required_checks']):
            raise EOSValidationError('Qualification check inventory is incomplete', 'denied')
        seen = set()
        for check in q['checks']:
            records.closed(check, {'schema_version', 'check_id', 'outcome', 'path', 'sha256'})
            if (type(check['check_id']) is not str or check['check_id'] in seen or
                    check['check_id'] not in target['required_checks'] or check['outcome'] != 'passed' or
                    check['path'] != check['check_id'] + '.json'):
                raise EOSValidationError('Qualification check failed or is unsupported', 'denied')
            records.sha(check['sha256'])
            path = self._file(root / check['path'], root)
            if self._sha(path) != check['sha256']:
                raise EOSValidationError('Qualification evidence changed', 'denied')
            proof = loads(path.read_text())
            if type(proof) is dict and proof.get('schema_version') == 2:
                from .adapters.codex_qualification_verifier import CodexQualificationVerifier
                from .adapters.codex_qualification_policy import CodexQualificationPolicy
                from .adapters.codex_native_qualification_policy import CodexNativeQualificationPolicy
                from .adapters.codex_native_qualification_verifier import CodexNativeQualificationVerifier
                policy = getattr(self.qualifier, 'policy', None)
                # Read-only native evidence replay uses the shipped fixed policy
                # even while the default composition still forbids collection.
                # A protected receipt selects verification, never a launch port.
                if policy is None and q['scope'] == 'native-account-free':
                    policy = CodexNativeQualificationPolicy()
                if type(policy) is CodexQualificationPolicy:
                    verifier = CodexQualificationVerifier(policy)
                elif type(policy) is CodexNativeQualificationPolicy:
                    verifier = CodexNativeQualificationVerifier(policy)
                else:
                    raise EOSValidationError('Concrete collector policy is unavailable', 'unsupported-capability')
                verifier.verify(root, proof, q, target)
                if proof['check_id'] != check['check_id']:
                    raise EOSValidationError('Concrete collector check differs', 'denied')
                seen.add(check['check_id'])
                continue
            if q['scope'] != 'offline-conformance':
                raise EOSValidationError('Native qualification requires assessed concrete evidence', 'unsupported-capability')
            proof = records.closed(proof, {'schema_version', 'check_id', 'outcome',
                       'descriptor_sha256', 'adapter_source_sha256', 'fixture_configuration_sha256', 'scope'})
            if (proof['check_id'] != check['check_id'] or proof['outcome'] != 'passed' or
                    any(proof[k] != q[k] for k in ('descriptor_sha256', 'adapter_source_sha256',
                                                   'fixture_configuration_sha256', 'scope'))):
                raise EOSValidationError('Qualification proof has incorrect bindings', 'denied')
            seen.add(check['check_id'])

    def qualify(self, initiative, profile_id, descriptor_id, *, confirm=False):
        if confirm is not True:
            raise EOSValidationError('Explicit candidate qualification confirmation required', 'denied')
        # Shipped composition deliberately supplies no native collector. Data,
        # CLI flags, a stored pass or model text cannot install one.
        if self.qualifier is None or type(getattr(self.qualifier, 'scope', None)) is not str or self.qualifier.scope not in self.SCOPE:
            raise EOSValidationError('Native candidate qualification is unavailable pending scoped implementation assurance', 'unsupported-capability')
        self.profiles._actor(initiative, mutate=True)
        with self.profiles._operation_lock():
            work, context, actor, p, revision = self._eligible(initiative)
            if p['profile_id'] != profile_id:
                raise EOSValidationError('Qualification profile differs', 'denied')
            target = self.catalog.get(descriptor_id)
            if target['executable_sha256'] == p['executable_sha256']:
                raise EOSValidationError('Candidate must be a distinct assessed build', 'denied')
            self.catalog.check_executable(target, p['executable'])
            ident = uuid.uuid4().hex
            root = self.ledger.directory / 'qualifications' / ident
            root.parent.mkdir(mode=0o700, exist_ok=True); self.profiles._private(root.parent, True)
            root.mkdir(mode=0o700)
            from .adapters.codex_identity_configuration import identity_configuration
            fixture = self.profiles.adapter.configuration_bytes(identity_configuration(root))
            self.profiles.adapter._write_exclusive(root / 'config.toml', fixture)
            intent = {'schema_version': 1, 'operation_id': ident, 'qualification_id': ident, 'profile_id': profile_id,
                      'revision_id': revision, 'descriptor_id': descriptor_id, 'descriptor_sha256': digest(target),
                      'adapter_source_sha256': self.catalog.source_sha256(), 'configuration_sha256': p['configuration_sha256'],
                      'snapshot_id': work['snapshot_id'], 'principal_binding_id': actor['principal_binding_id'],
                      'authority_sha256': digest(context['authority_refs']), 'generation': work['generation'] + 1,
                      'scope': self.qualifier.scope, 'executable': p['executable']}
            self.profiles._advance(initiative, work['generation'], 'provider-runtime-qualification-started', intent)
            returned = False
            try:
                def revalidate():
                    fresh, current_context, _, current, current_revision = self._eligible_qualifying(initiative, ident)
                    if (fresh['generation'] != intent['generation'] or current != p or current_revision != revision or
                            self.catalog.source_sha256() != intent['adapter_source_sha256'] or
                            digest(current_context['authority_refs']) != intent['authority_sha256']):
                        raise EOSValidationError('Qualification invalidated concurrently', 'conflicting-authority')
                    self.catalog.check_executable(target, p['executable'])
                revalidate()
                result = self.qualifier.collect(target, root, dict(intent), revalidate=revalidate)
                returned = True
                records.closed(result, {'schema_version', 'version', 'checks'})
                if result['version'] != target['version']:
                    raise EOSValidationError('Observed candidate version differs', 'unsupported-capability')
                q = {**intent, 'generation': intent['generation'] + 1,
                     'executable_sha256': target['executable_sha256'], 'version': result['version'],
                     'contract_revision': target['contract_revision'], 'platform': target['platform'],
                     'architecture': target['architecture'], 'configuration_template_sha256': target['configuration_template_sha256'],
                     'fixture_configuration_sha256': hashlib.sha256(fixture).hexdigest(), 'checks': result['checks']}
                self._check_evidence(q, target)
                with self.ledger.transaction():
                    revalidate()
                    self._check_evidence(q, target)
                    self.ledger.event(initiative, 'provider-runtime-qualified', q)
                    self.ledger.db.execute('UPDATE work SET generation=generation+1 WHERE initiative=?', (initiative,))
            except BaseException:
                # A completed collector with rejected evidence is terminal. Lost
                # execution acknowledgement stays uncertain and cannot be replayed.
                with self.ledger.transaction():
                    kind = 'provider-runtime-qualification-failed' if returned else 'provider-runtime-qualification-uncertain'
                    self.ledger.event(initiative, kind, {'schema_version': 1, 'operation_id': ident,
                                      'qualification_id': ident, 'outcome': 'failed' if returned else 'unknown'})
                raise
            return {'schema_version': 1, 'qualification_id': ident, 'scope': q['scope'],
                    'generation': q['generation'], 'genuine_dispatch_enabled': False, 'control_verification_complete': False}

    def _eligible_qualifying(self, initiative, operation_id):
        # Reuse admission while excluding exactly our currently durable intent.
        work, context, actor = self.profiles._actor(initiative, mutate=True)
        if work['state'] != 'blocked' or self.ledger.db.execute('SELECT 1 FROM decisions WHERE initiative=?', (initiative,)).fetchone():
            raise EOSValidationError('Qualification work changed', 'denied')
        base = self.profiles._stored_profile(initiative)
        p, revision, _, _, _ = self.current(initiative, base)
        records.profile(p)
        self.profiles.adapter.predecessor_content(p, self.catalog.predecessor(p))
        events = self.profiles._events(initiative)
        self._pending([e for e in events if e['payload'].get('operation_id') != operation_id])
        if any(e['kind'] in {'provider-identity-bound', 'provider-identity-drifted'} for e in events):
            raise EOSValidationError('Qualification identity changed', 'denied')
        return work, context, actor, p, revision

    def backup(self, initiative, profile_id, *, confirm=False):
        if confirm is not True:
            raise EOSValidationError('Explicit stopped-state backup confirmation required', 'denied')
        self.profiles._actor(initiative, mutate=True)
        with self.profiles._operation_lock(), self.ledger.transaction():
            _, _, _, p, _ = self._eligible(initiative)
            if profile_id != p['profile_id'] or self.ledger.db.execute('PRAGMA journal_mode').fetchone()[0] != 'delete':
                raise EOSValidationError('Unsupported stopped-state backup', 'denied')
            directory = self.ledger.directory / 'backups'
            directory.mkdir(mode=0o700, exist_ok=True); self.profiles._private(directory, True)
            path = directory / (uuid.uuid4().hex + '.sqlite3')
            raw = self.ledger.path.read_bytes()
            self.profiles.adapter._write_exclusive(path, raw)
            self.profiles.adapter._sync_directory(directory)
            return {'schema_version': 1, 'backup_path': str(path), 'backup_sha256': hashlib.sha256(raw).hexdigest(),
                    'genuine_dispatch_enabled': False}

    def preview(self, initiative, profile_id, descriptor_id, qualification_id, backup_path, *, transition_id=None):
        work, _, actor, p, revision = self._eligible(initiative)
        if profile_id != p['profile_id']:
            raise EOSValidationError('Transition profile differs', 'denied')
        target = self.catalog.get(descriptor_id)
        q = self._qualification(initiative, qualification_id, p, revision)
        if (q['descriptor_id'] != descriptor_id or q['generation'] != work['generation'] or
                q['scope'] == 'offline-conformance' and not (self.qualifier and self.qualifier.scope == 'offline-conformance')):
            raise EOSValidationError('Qualification is stale or has no applicable native scope', 'denied')
        self.catalog.check_executable(target, p['executable'])
        path = self._file(backup_path, self.ledger.directory / 'backups')
        if path.suffix != '.sqlite3' or self._sha(path) != self._sha(self.ledger.path):
            raise EOSValidationError('Current stopped-state backup required', 'denied')
        value = {'schema_version': 1, 'transition_id': transition_id or uuid.uuid4().hex, 'initiative_id': initiative,
                 'profile_id': profile_id, 'snapshot_id': work['snapshot_id'], 'principal_binding_id': actor['principal_binding_id'],
                 'generation': work['generation'], 'predecessor_revision': revision, 'predecessor_sha256': p['executable_sha256'],
                 'target_descriptor_id': descriptor_id, 'target_descriptor_sha256': digest(target),
                 'qualification_id': qualification_id, 'qualification_sha256': digest(q),
                 'configuration_sha256': p['configuration_sha256'], 'configuration_file_sha256': p['configuration_file_sha256'],
                 'backup_path': str(path), 'backup_sha256': self._sha(path)}
        records.preview(value)
        return {'schema_version': 1, 'preview': value, 'preview_sha256': digest(value),
                'genuine_dispatch_enabled': False, 'control_verification_complete': False}

    def transition(self, initiative, supplied, *, confirm=False):
        records.closed(supplied, {'schema_version', 'preview', 'preview_sha256', 'genuine_dispatch_enabled', 'control_verification_complete'})
        view = records.preview(supplied['preview'])
        if (confirm is not True or supplied['genuine_dispatch_enabled'] is not False or
                supplied['control_verification_complete'] is not False or supplied['preview_sha256'] != digest(view)):
            raise EOSValidationError('Explicit exact preview confirmation required', 'denied')
        self.profiles._actor(initiative, mutate=True)
        with self.profiles._operation_lock(), self.ledger.transaction():
            expected = self.preview(initiative, view['profile_id'], view['target_descriptor_id'],
                                    view['qualification_id'], view['backup_path'], transition_id=view['transition_id'])
            if supplied != expected:
                raise EOSValidationError('Transition preview is stale or changed', 'conflicting-authority')
            _, _, _, p, _ = self._eligible(initiative)
            if any(e['payload'].get('transition_id') == view['transition_id'] or
                   e['payload'].get('preview', {}).get('transition_id') == view['transition_id']
                   for e in self.profiles._events(initiative)):
                raise EOSValidationError('Transition ID already consumed', 'denied')
            target = self.catalog.get(view['target_descriptor_id'])
            self.catalog.check_executable(target, p['executable'])
            self.ledger.event(initiative, 'provider-runtime-transition-intent',
                              {'schema_version': 1, 'preview': view, 'preview_sha256': digest(view)})
            new = {**p, 'executable_sha256': target['executable_sha256'], 'pinned_provider_version': target['version']}
            self.ledger.event(initiative, 'provider-runtime-transition-completed', {'schema_version': 1,
                              'transition_id': view['transition_id'], 'preview_sha256': digest(view), 'profile': new})
            self.ledger.db.execute('UPDATE work SET generation=generation+1 WHERE initiative=?', (initiative,))
        return self.profiles.status(initiative)

    def transition_file(self, initiative, path, *, confirm=False):
        self.profiles._actor(initiative, mutate=True)
        file = self._file(path, self.ledger.directory / 'previews')
        if file.stat().st_size > 65536 or file.suffix != '.json':
            raise EOSValidationError('Invalid protected transition preview file', 'denied')
        supplied = loads(file.read_text())
        if type(supplied) is not dict or type(supplied.get('preview')) is not dict:
            raise EOSValidationError('Invalid transition preview envelope', 'denied')
        ident = records.token(supplied['preview'].get('transition_id'))
        if file.name != ident + '.json':
            raise EOSValidationError('Preview file does not match its transition ID', 'denied')
        return self.transition(initiative, supplied, confirm=confirm)
