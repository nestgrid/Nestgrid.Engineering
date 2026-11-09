"""Controller-owned account checks for trusted, synthetic execution composition."""
import os

from eos.core.errors import EOSValidationError
from eos.core.json_records import digest, loads
from eos.core.provider_identity import ProviderIdentity
from .provider_runtime_records import natural, sha, token


_BOUND = 'provider-identity-bound'
_OBSERVED = 'provider-identity-observed'
_PROPOSED = 'account-guard-replacement-proposed'
_REPLACED = 'account-guard-replacement-confirmed'
_BEFORE = 'account-guard-before'
_AFTER_STARTED = 'account-guard-after-started'
_AFTER = 'account-guard-after'
_ATTEMPT_EVENTS = (_BEFORE, _AFTER_STARTED, _AFTER)
_OBSERVATION_EVENTS = (_OBSERVED, 'provider-observation-started', 'provider-observation-failed',
                       'provider-observation-reconciled')
_PROFILE_CHANGES = ('provider-profile-update-started', 'provider-profile-updated',
                    'provider-runtime-transition-intent', 'provider-runtime-transition-completed')


def _identity(value):
    if type(value) is dict:
        try:
            return ProviderIdentity(**value)
        except (TypeError, EOSValidationError):
            pass
    raise EOSValidationError('Opaque account identity is unavailable', 'unavailable')


def _route(identity):
    return identity.provider_id, identity.tenant_sha256, identity.audience_sha256


def _same_record(left, right):
    try:
        return digest(left) == digest(right)
    except (TypeError, ValueError, RecursionError):
        return False


def _record(text):
    try:
        value = loads(text)
    except (EOSValidationError, TypeError):
        value = None
    if type(value) is not dict:
        raise EOSValidationError('Protected account evidence is unavailable', 'unavailable')
    return value


class ProviderAccountGuard:
    """Use a trusted observe(phase, profile_id, attempt_id) callback.

    Each call must collect a new ProviderIdentity or return None. Call guard
    methods outside an existing transaction. The caller owns dispatch and
    output transitions and must require the retained postcheck for that attempt.
    The controller supplies its current source and sealed snapshot validator.
    """

    def __init__(self, ledger, observe, *, revalidate):
        self.ledger = ledger
        self.observe = observe
        self.revalidate = revalidate

    def _events(self, initiative, *kinds):
        placeholders = ','.join('?' for _ in kinds)
        rows = self.ledger.db.execute(
            f'SELECT sequence, kind, payload FROM events WHERE initiative=? AND kind IN ({placeholders}) '
            'ORDER BY sequence', (initiative, *kinds))
        return [(row['sequence'], row['kind'], _record(row['payload'])) for row in rows]

    def _authority(self, initiative, snapshot_id, generation):
        natural(generation)
        work = self.ledger.work(initiative)
        if work['snapshot_id'] != snapshot_id or work['generation'] != generation:
            raise EOSValidationError('Account check authority is stale', 'conflicting-authority')
        enrolled = self._events(initiative, 'enrolled')
        binding = enrolled[0][2] if len(enrolled) == 1 else {}
        context = self.revalidate(snapshot_id)
        if (not work['binding'] or not binding or not _same_record(_record(work['binding']), binding) or
                type(binding.get('uid')) is not int or binding['uid'] != os.getuid() or
                binding.get('scope') != initiative or context.get('initiative_id') != initiative or
                not context.get('config_sha256') or binding.get('config_sha256') != context['config_sha256'] or
                binding.get('approval_ref') not in context.get('authority_refs', ())):
            raise EOSValidationError('Current enrolled operator is required for the account guard', 'denied')
        return {'snapshot_id': snapshot_id, 'generation': generation, 'binding_sha256': digest(binding),
                'principal_binding_id': token(binding.get('principal_binding_id')),
                'config_sha256': sha(binding['config_sha256'])}

    def _inherits(self, initiative, authority, origin):
        """Follow only durable, verified sequential assignments within this enrolment."""
        current = authority['snapshot_id']
        assignments = self._events(initiative, 'next-assignment')
        visited = set()
        while current != origin and current not in visited:
            visited.add(current)
            transition = self.ledger.snapshot(current)['payload'].get('handover_transition')
            if type(transition) is not dict or transition.get('binding_sha256') != authority['binding_sha256']:
                return False
            matches = [payload for _, _, payload in assignments if payload.get('snapshot_id') == current]
            if len(matches) != 1:
                return False
            assignment = matches[0]
            parent = transition.get('source_snapshot_id')
            attempt_id = transition.get('attempt_id')
            grant = assignment.get('grant')
            if (type(parent) is not str or not parent or type(attempt_id) is not str or not attempt_id or
                    assignment.get('source_snapshot_id') != parent or assignment.get('attempt_id') != attempt_id or
                    assignment.get('edge_id') != transition.get('edge_id') or type(grant) is not dict or
                    grant.get('principal_binding_id') != authority['principal_binding_id']):
                return False
            row = self.ledger.db.execute('SELECT state, payload FROM attempts WHERE initiative=? AND id=?',
                                         (initiative, attempt_id)).fetchone()
            if row is None or row['state'] != 'verified':
                return False
            completion = _record(row['payload'])
            if (type(completion.get('request')) is not dict or type(completion.get('result')) is not dict or
                    completion['request'].get('attempt_id') != attempt_id or completion['result'].get('attempt_id') != attempt_id or
                    digest(completion['request']) != transition.get('request_sha256') or
                    digest(completion['result']) != transition.get('result_sha256')):
                return False
            source_grant = completion['request'].get('grant')
            if type(source_grant) is not dict or source_grant.get('principal_binding_id') != authority['principal_binding_id']:
                return False
            parent_context = self.ledger.snapshot(parent)['payload']
            if parent_context.get('initiative_id') != initiative or parent_context.get('config_sha256') != authority['config_sha256']:
                return False
            current = parent
        return current == origin

    def _observation(self, initiative, authority, observation_id, *, inherit=False):
        token(observation_id)
        records = [row for row in self._events(initiative, _OBSERVED) if row[2].get('observation_id') == observation_id]
        if len(records) != 1:
            raise EOSValidationError('One protected account observation is required', 'unavailable')
        sequence, _, receipt = records[0]
        origin = sha(receipt.get('snapshot_id'))
        if (receipt.get('principal_binding_id') != authority['principal_binding_id'] or
                (origin != authority['snapshot_id'] and not (inherit and self._inherits(initiative, authority, origin))) or
                natural(receipt.get('generation')) > authority['generation']):
            raise EOSValidationError('Account observation belongs to different authority', 'conflicting-authority')
        token(receipt.get('profile_id'))
        _identity(receipt.get('identity'))
        return sequence, receipt

    def _expected(self, initiative, authority):
        records = self._events(initiative, _BOUND, _REPLACED)
        if (not records or records[0][1] != _BOUND or any(kind != _REPLACED for _, kind, _ in records[1:]) or
                records[0][2].get('authority') != 'enrolled-local-operator-expectation-only'):
            raise EOSValidationError('A confirmed account expectation is unavailable or ambiguous', 'unavailable')
        sequence, _, binding = records[-1]
        observed_at, receipt = self._observation(initiative, authority, binding.get('observation_id'), inherit=True)
        if (observed_at >= sequence or receipt['profile_id'] != binding.get('profile_id') or
                _identity(receipt['identity']) != _identity(binding.get('identity')) or
                any(row[0] > observed_at for row in self._events(initiative, *_PROFILE_CHANGES))):
            raise EOSValidationError('Confirmed account evidence no longer matches its profile', 'conflicting-authority')
        return sequence, receipt

    def _attempt_events(self, initiative, attempt_id):
        return [row for row in self._events(initiative, *_ATTEMPT_EVENTS) if row[2].get('attempt_id') == attempt_id]

    def _check(self, phase, expected, attempt_id):
        try:
            observed = self.observe(phase, expected['profile_id'], attempt_id)
        except Exception:
            observed = None
        if type(observed) is not ProviderIdentity:
            raise EOSValidationError('Fresh account evidence is unavailable', 'unavailable')
        if observed != _identity(expected['identity']):
            raise EOSValidationError('Fresh account evidence differs from the confirmed identity', 'denied')

    def _before(self, initiative, attempt_id, snapshot_id, generation):
        authority = self._authority(initiative, snapshot_id, generation)
        if (self._attempt_events(initiative, attempt_id) or
                self.ledger.work(initiative)['state'] not in {'blocked', 'ready', 'intent-recorded', 'dispatched'}):
            raise EOSValidationError('Attempt is ineligible for a new account precheck', 'denied')
        sequence, receipt = self._expected(initiative, authority)
        return {'schema_version': 1, **authority, 'initiative_id': initiative, 'attempt_id': attempt_id,
                'binding_sequence': sequence, 'profile_id': receipt['profile_id'],
                'observation_id': receipt['observation_id'], 'identity': receipt['identity']}

    def before(self, initiative, *, attempt_id, snapshot_id, generation):
        """Require a fresh match and retain the exact expectation for this attempt."""
        if type(attempt_id) is not str:
            raise EOSValidationError('A controller attempt reference is required', 'denied')
        token(attempt_id.replace(':', '.'))  # Sequential controller references use a colon prefix separator.
        with self.ledger.transaction():
            expected = self._before(initiative, attempt_id, snapshot_id, generation)
        self._check('before', expected, attempt_id)
        with self.ledger.transaction():
            if self._before(initiative, attempt_id, snapshot_id, generation) != expected:
                raise EOSValidationError('Confirmed account changed during the precheck', 'conflicting-authority')
            self.ledger.event(initiative, _BEFORE, expected)
        return expected

    def _after_context(self, initiative, expected, generation):
        authority = self._authority(initiative, expected['snapshot_id'], generation)
        sequence, receipt = self._expected(initiative, authority)
        attempt = self.ledger.db.execute('SELECT state FROM attempts WHERE initiative=? AND id=?',
                                         (initiative, expected['attempt_id'])).fetchone()
        if (generation < expected['generation'] or authority['binding_sha256'] != expected['binding_sha256'] or
                sequence != expected['binding_sequence'] or receipt['identity'] != expected['identity'] or
                receipt['observation_id'] != expected['observation_id'] or receipt['profile_id'] != expected['profile_id'] or
                attempt is None or attempt['state'] != 'dispatched' or self.ledger.work(initiative)['state'] != 'dispatched'):
            raise EOSValidationError('Postcheck no longer matches the admitted attempt and account', 'conflicting-authority')

    def after(self, initiative, before, *, generation):
        """Consume the one postcheck for this attempt before collecting fresh evidence."""
        attempt_id = before.get('attempt_id') if type(before) is dict else None
        if type(attempt_id) is not str:
            raise EOSValidationError('The exact retained precheck is required', 'denied')
        with self.ledger.transaction():
            records = self._attempt_events(initiative, attempt_id)
            if len(records) != 1 or records[0][1] != _BEFORE or not _same_record(records[0][2], before):
                raise EOSValidationError('The exact retained precheck must be unused', 'denied')
            expected = records[0][2]
            link = {'attempt_id': attempt_id, 'before_sha256': digest(expected)}
            self.ledger.event(initiative, _AFTER_STARTED, link)
        try:
            with self.ledger.transaction():
                self._after_context(initiative, expected, generation)
            self._check('after', expected, attempt_id)
            with self.ledger.transaction():
                self._after_context(initiative, expected, generation)
                result = {**link, 'generation': generation, 'outcome': 'matched'}
                self.ledger.event(initiative, _AFTER, result)
        except EOSValidationError as exc:
            with self.ledger.transaction():
                reason = exc.code if exc.code in {'denied', 'unavailable', 'conflicting-authority'} else 'unavailable'
                self.ledger.event(initiative, _AFTER, {**link, 'outcome': 'withheld', 'reason': reason})
            raise
        return result

    def require_after(self, initiative, attempt_id, *, publication=None):
        """Read the durable matched postcheck before accepting output or handover."""
        records = self._attempt_events(initiative, attempt_id)
        if tuple(kind for _, kind, _ in records) == _ATTEMPT_EVENTS:
            if publication is not None:
                intent_sequence, result_sequence = publication
                if not intent_sequence < records[0][0] < records[2][0] < result_sequence:
                    raise EOSValidationError('Account postcheck is outside the attempt publication order', 'denied')
            link = {'attempt_id': attempt_id, 'before_sha256': digest(records[0][2])}
            result = records[2][2]
            generation = result.get('generation')
            prior = records[0][2].get('generation')
            if (records[1][2] == link and type(generation) is int and type(prior) is int and generation >= prior and
                    result == {**link, 'generation': generation, 'outcome': 'matched'}):
                return result
        raise EOSValidationError('Account postcheck did not release this attempt', 'denied')

    def _replacement(self, initiative, observation_id, snapshot_id, generation):
        authority = self._authority(initiative, snapshot_id, generation)
        current_sequence, current = self._expected(initiative, authority)
        observed_at, candidate = self._observation(initiative, authority, observation_id)
        lifecycle = self._events(initiative, *_OBSERVATION_EVENTS)
        active = self.ledger.db.execute('SELECT 1 FROM attempts WHERE initiative=? AND state IN '
                                        "('intent-recorded','dispatched','result-received')", (initiative,)).fetchone()
        if (observed_at <= current_sequence or lifecycle[-1][0] != observed_at or candidate['generation'] != generation or
                active or self.ledger.work(initiative)['state'] in {'intent-recorded', 'dispatched', 'result-received'}):
            raise EOSValidationError('Replacement requires a fresh current observation outside active work', 'conflicting-authority')
        old, new = _identity(current['identity']), _identity(candidate['identity'])
        if (new == old or _route(new) != _route(old) or any(current.get(key) != candidate.get(key) for key in
                ('profile_id', 'runtime_revision', 'configuration_sha256', 'executable_sha256'))):
            raise EOSValidationError('Replacement must keep the confirmed profile, workspace and route', 'denied')
        return {'schema_version': 1, **authority, 'initiative_id': initiative, 'profile_id': candidate['profile_id'],
                'observation_id': observation_id, 'observation_sequence': observed_at,
                'observation_sha256': digest(candidate), 'previous_binding_sequence': current_sequence,
                'previous_identity': old.as_dict(), 'identity': new.as_dict()}

    def propose_replacement(self, initiative, *, observation_id, snapshot_id, generation):
        """Seal a current, protected observation without replacing the expectation."""
        with self.ledger.transaction():
            proposal = self._replacement(initiative, observation_id, snapshot_id, generation)
            record = {'proposal': proposal, 'proposal_sha256': digest(proposal)}
            existing = [row[2] for row in self._events(initiative, _PROPOSED)
                        if row[2].get('proposal_sha256') == record['proposal_sha256']]
            if not existing:
                self.ledger.event(initiative, _PROPOSED, record)
            elif not _same_record(existing, [record]):
                raise EOSValidationError('Protected account proposal is ambiguous', 'denied')
        return record

    def confirm_replacement(self, initiative, *, observation_id, snapshot_id, generation, proposal_sha256, confirm=False):
        """Confirm the exact proposal for future offline attempts only."""
        if confirm is not True:
            raise EOSValidationError('Explicit exact account proposal confirmation is required', 'denied')
        sha(proposal_sha256)
        with self.ledger.transaction():
            proposal = self._replacement(initiative, observation_id, snapshot_id, generation)
            stored = [row[2] for row in self._events(initiative, _PROPOSED)
                      if row[2].get('proposal_sha256') == proposal_sha256]
            record = {'proposal': proposal, 'proposal_sha256': proposal_sha256}
            if not _same_record(stored, [record]) or digest(proposal) != proposal_sha256:
                raise EOSValidationError('Protected exact account proposal is unavailable', 'denied')
            receipt = {**proposal, 'proposal_sha256': proposal_sha256}
            self.ledger.event(initiative, _REPLACED, receipt)
        return receipt
