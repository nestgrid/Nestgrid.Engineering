"""Receipt-bound declared intent and later explicit confirmation; no automatic bind."""
from eos.core.errors import EOSValidationError
from eos.core.json_records import digest, loads
from eos.core.provider_identity import ProviderIdentity
from .adapters.codex_intent_probe import CodexIntentProbe
from .adapters.codex_predeclared_intent import PredeclaredIntent, refusal
from .provider_profiles import ProviderProfiles
from .provider_recognition import admit_recognition


def historical_comparison(previous, current):
    try:
        old = ProviderIdentity(**previous).as_dict()
        new = ProviderIdentity(**current).as_dict()
    except (EOSValidationError, TypeError):
        return 'not-available'
    return 'matched' if old == new else 'different'


def _requirement(initiative, profile_id, runtime_revision, snapshot_id, principal_binding_id,
                 generation, previous_observation_id, previous_failure_id):
    return {'schema_version': 1, 'scope': 'declared-intent-exact-proposal-required',
            'initiative_id': initiative, 'profile_id': profile_id, 'runtime_revision': runtime_revision,
            'snapshot_id': snapshot_id, 'principal_binding_id': principal_binding_id,
            'prior_generation': generation, 'expected_receipt_generation': generation + 2,
            'previous_observation_id': previous_observation_id, 'previous_failure_id': previous_failure_id,
            'declaration_provenance': 'operator-acknowledged-independent-prior-knowledge'}


def _proposal(initiative, receipt, runtime_revision, previous_observation_id, previous_identity, requirement_sha256):
    return {'schema_version': 1, 'scope': 'metadata-only-enrolled-operator-expectation',
            'initiative_id': initiative, 'profile_id': receipt['profile_id'],
            'observation_id': receipt['observation_id'], 'runtime_revision': runtime_revision,
            'principal_binding_id': receipt['principal_binding_id'], 'snapshot_id': receipt['snapshot_id'],
            'receipt_sha256': digest(receipt), 'intent_requirement_sha256': requirement_sha256,
            'expected_current_generation': receipt['generation'],
            'previous_observation_id': previous_observation_id, 'identity': receipt['identity'],
            'matching': {'account_email': 'matched', 'workspace_reference': 'matched',
                'declaration_provenance': 'operator-acknowledged-independent-prior-knowledge',
                'identity_reference_check': 'passed-structural',
                'metadata_source': 'newly-collected-local-cache',
                'historical_reference_comparison': historical_comparison(previous_identity, receipt['identity'])},
            'confirmation_supplied': False, 'apply_authorised': False}


def _current(profiles, initiative, profile_id, runtime_revision, generation, observation_id):
    work, _, actor = profiles._actor(initiative, mutate=True)
    profiles._profile(initiative)
    state = profiles.status(initiative)
    receipt = state['latest_observation']
    if (work['generation'] != generation or state['profile_id'] != profile_id or
            state['runtime_revision'] != runtime_revision or not state['native_eligible'] or
            state['expected_identity'] is not None or state['state'] != 'identity-observed-unbound' or
            state['last_operation'] != 'provider-identity-observed' or not receipt or
            receipt['observation_id'] != observation_id or receipt['generation'] != generation or
            receipt['profile_id'] != profile_id or receipt['snapshot_id'] != work['snapshot_id'] or
            receipt['principal_binding_id'] != actor['principal_binding_id'] or
            receipt.get('runtime_revision', state['runtime_revision']) != runtime_revision):
        raise EOSValidationError('Exact current proposal receipt and enrolled principal required', 'conflicting-authority')
    return work, receipt


def observe_declared_intent(service, initiative, profile_id, *, declaration, expected_generation,
                          runtime_revision, previous_observation_id, previous_failure_id,
                          display, confirm=False, check_packet=None, on_claimed=None):
    probe = None
    try:
        if type(declaration) is not PredeclaredIntent:
            raise refusal('independent-prior-knowledge-not-acknowledged')
        declaration.validate()  # No provider/ledger intent before this local preflight.
        if confirm is not True or not callable(display):
            raise refusal('explicit-private-observation-required')
        if (type(expected_generation) is not int or expected_generation < 0 or
                type(previous_failure_id) is not str or not previous_failure_id):
            raise refusal('exact-terminal-failure-required')
        probe = CodexIntentProbe(declaration)
        profiles = ProviderProfiles(service, probe=probe)
        with profiles._operation_lock():
            with service.ledger.transaction():
                if check_packet is not None:
                    check_packet(service.ledger.db)
                requirements = service.ledger.db.execute(
                    "SELECT payload FROM events WHERE initiative=? AND kind='intent-confirmation-required'", (initiative,))
                if any(loads(row[0])['previous_failure_id'] == previous_failure_id for row in requirements):
                    raise refusal('observation-predecessor-already-claimed')
                prior = admit_recognition(profiles, initiative, profile_id, expected_generation,
                                          runtime_revision, previous_observation_id, previous_failure_id)
                work, _, actor = profiles._actor(initiative, mutate=True)
                requirement = _requirement(initiative, profile_id, runtime_revision, work['snapshot_id'],
                    actor['principal_binding_id'], expected_generation, previous_observation_id, previous_failure_id)
                # This single-use claim commits before the frozen observer records intent or collects.
                # Presentation failure/interruption can never leave a legacy-bindable receipt.
                service.ledger.event(initiative, 'intent-confirmation-required', requirement)
            if on_claimed is not None:
                on_claimed()
            previous_identity = prior['latest_observation'].get('identity')
            try:
                result = profiles._observe(initiative, profile_id, confirm=True)
            except EOSValidationError:
                # The normal observation journal retains its closed failure only.
                raise refusal(probe.intent_failure or 'metadata-collection-unavailable') from None
            receipt = result['latest_observation']
            if (not receipt or receipt['observation_id'] == previous_observation_id or
                    receipt['generation'] != expected_generation + 2):
                raise refusal('fresh-receipt-unavailable')
            _current(profiles, initiative, profile_id, runtime_revision,
                     receipt['generation'], receipt['observation_id'])
            labels = probe.take_recognition(receipt['identity'])
            try:
                display(labels, receipt)
            except Exception:
                raise refusal('private-display-incomplete-no-proposal') from None
            finally:
                labels.clear()
            proposal = _proposal(initiative, receipt, runtime_revision, previous_observation_id,
                                 previous_identity, digest(requirement))
            seal = digest(proposal)
            with service.ledger.transaction():
                _current(profiles, initiative, profile_id, runtime_revision,
                         receipt['generation'], receipt['observation_id'])
                service.ledger.event(initiative, 'intent-confirmation-proposed',
                                     {'proposal': proposal, 'proposal_sha256': seal})
            return {'schema_version': 1, 'status': 'declared-intent-observed-confirmation-pending',
                    'proposal': proposal, 'proposal_sha256': seal,
                    'personal_values_retained': False, 'binding_performed': False,
                    'genuine_dispatch_enabled': False, 'control_verification_complete': False}
    finally:
        if probe is not None:
            probe.discard_recognition()
        elif type(declaration) is PredeclaredIntent:
            declaration.discard()


def confirm_intent_proposal(service, initiative, profile_id, *, runtime_revision,
                            observation_id, expected_generation, proposal_sha256, confirm=False):
    """Later explicit exact confirmation only; tests use disposable instances."""
    if (confirm is not True or type(expected_generation) is not int or expected_generation < 0 or
            type(proposal_sha256) is not str or len(proposal_sha256) != 64):
        raise EOSValidationError('Explicit exact-proposal confirmation required', 'denied')
    profiles = ProviderProfiles(service)
    with profiles._operation_lock():
        work, receipt = _current(profiles, initiative, profile_id, runtime_revision,
                                 expected_generation, observation_id)
        records = []
        for row in service.ledger.db.execute(
                "SELECT payload FROM events WHERE initiative=? AND kind='intent-confirmation-proposed'", (initiative,)):
            value = loads(row['payload'])
            if value.get('proposal_sha256') == proposal_sha256:
                records.append(value)
        if len(records) != 1 or set(records[0]) != {'proposal', 'proposal_sha256'}:
            raise EOSValidationError('Protected exact proposal unavailable', 'denied')
        proposal = records[0]['proposal']
        if type(proposal) is not dict or digest(proposal) != proposal_sha256:
            raise EOSValidationError('Protected proposal changed', 'conflicting-authority')
        previous_id = proposal.get('previous_observation_id')
        requirement_sha256 = proposal.get('intent_requirement_sha256')
        _validate_requirement(profiles, initiative, receipt, runtime_revision, previous_id, requirement_sha256)
        observations = [event['payload'] for event in profiles._events(initiative)
                        if event['kind'] == 'provider-identity-observed' and
                        event['payload'].get('observation_id') == previous_id]
        if (len(observations) != 1 or previous_id == observation_id or
                observations[0]['generation'] >= receipt['generation'] or
                digest(proposal) != digest(_proposal(initiative, receipt, runtime_revision, previous_id,
                    observations[0].get('identity'), requirement_sha256))):
            raise EOSValidationError('Proposal does not match its current receipt and provenance', 'conflicting-authority')
        # The operation lease is already held. Use the existing enrolled binding
        # implementation, retaining all its receipt/principal/authority checks.
        return profiles._bind(initiative, profile_id, observation_id, confirm=True)


def _validate_requirement(profiles, initiative, receipt, runtime_revision, previous_id, requirement_sha256):
    events = [{**dict(row), 'payload': loads(row['payload'])} for row in profiles.ledger.db.execute(
        'SELECT sequence,kind,payload FROM events WHERE initiative=? ORDER BY sequence', (initiative,))]
    required = [e for e in events if e['kind'] == 'intent-confirmation-required' and
                digest(e['payload']) == requirement_sha256]
    if len(required) != 1 or type(required[0]['payload']) is not dict:
        raise EOSValidationError('Durable pre-collection intent requirement unavailable', 'denied')
    marker = required[0]
    value = marker['payload']
    expected = _requirement(initiative, receipt['profile_id'], runtime_revision, receipt['snapshot_id'],
        receipt['principal_binding_id'], receipt['generation'] - 2, previous_id, value.get('previous_failure_id'))
    starts = [e for e in events if e['sequence'] > marker['sequence'] and e['kind'] == 'provider-observation-started']
    observed = [e for e in events if e['kind'] == 'provider-identity-observed' and
                e['payload'].get('observation_id') == receipt['observation_id']]
    failures = [e for e in events if e['kind'] == 'provider-observation-failed' and
                e['sequence'] < marker['sequence'] and e['payload'].get('profile_id') == receipt['profile_id'] and
                e['payload'].get('observation_id') == value.get('previous_failure_id')]
    if (digest(value) != digest(expected) or len(starts) != 1 or len(observed) != 1 or len(failures) != 1 or
            starts[0]['payload'].get('observation_id') != receipt['observation_id'] or
            starts[0]['payload'].get('profile_id') != receipt['profile_id'] or
            starts[0]['sequence'] >= observed[0]['sequence']):
        raise EOSValidationError('Proposal origin does not match its pre-collection requirement', 'conflicting-authority')


def require_legacy_binding(service, initiative, observation_id):
    """Called under the public Runtime binding lease; missing presentation never waives intent."""
    receipts = [(row['sequence'], loads(row['payload'])) for row in service.ledger.db.execute(
        "SELECT sequence,payload FROM events WHERE initiative=? AND kind='provider-identity-observed'", (initiative,))]
    target = [(seq, value) for seq, value in receipts if value.get('observation_id') == observation_id]
    if len(target) > 1:
        raise EOSValidationError('Ambiguous observation binding origin', 'denied')
    for row in service.ledger.db.execute(
            "SELECT sequence,kind,payload FROM events WHERE initiative=? AND kind IN "
            "('intent-confirmation-required','intent-confirmation-proposed')", (initiative,)):
        value = loads(row['payload'])
        if type(value) is not dict:
            raise EOSValidationError('Invalid protected intent binding origin', 'denied')
        if row['kind'] == 'intent-confirmation-required' and (
                set(value) != {'schema_version', 'scope', 'initiative_id', 'profile_id', 'runtime_revision',
                    'snapshot_id', 'principal_binding_id', 'prior_generation', 'expected_receipt_generation',
                    'previous_observation_id', 'previous_failure_id', 'declaration_provenance'} or
                type(value.get('schema_version')) is not int or value['schema_version'] != 1 or
                value.get('scope') != 'declared-intent-exact-proposal-required' or
                value.get('initiative_id') != initiative or
                type(value.get('prior_generation')) is not int or
                type(value.get('expected_receipt_generation')) is not int or
                value['prior_generation'] < 0 or
                value['expected_receipt_generation'] != value['prior_generation'] + 2 or
                value.get('declaration_provenance') != 'operator-acknowledged-independent-prior-knowledge' or
                any(type(value.get(key)) is not str or not value[key] for key in
                    ('profile_id', 'runtime_revision', 'snapshot_id', 'principal_binding_id',
                     'previous_observation_id', 'previous_failure_id'))):
            raise EOSValidationError('Invalid protected intent binding origin', 'denied')
        if row['kind'] == 'intent-confirmation-proposed' and type(value.get('proposal')) is not dict:
            raise EOSValidationError('Invalid protected intent proposal', 'denied')
        proposed = row['kind'] == 'intent-confirmation-proposed' and value['proposal'].get('observation_id') == observation_id
        # Once this profile enters declared-intent collection, later observations
        # cannot escape via a generic observation/bind, including after restart.
        required = (row['kind'] == 'intent-confirmation-required' and target and
                    row['sequence'] < target[0][0] and value.get('profile_id') == target[0][1].get('profile_id'))
        if proposed or required:
            raise EOSValidationError('This receipt requires exact protected intent-proposal confirmation', 'denied')
