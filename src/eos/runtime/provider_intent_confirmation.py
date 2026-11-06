"""Receipt-bound declared intent and later explicit confirmation; no automatic bind."""
from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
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


def _proposal(initiative, receipt, runtime_revision, previous_observation_id, previous_identity):
    return {'schema_version': 1, 'scope': 'metadata-only-enrolled-operator-expectation',
            'initiative_id': initiative, 'profile_id': receipt['profile_id'],
            'observation_id': receipt['observation_id'], 'runtime_revision': runtime_revision,
            'principal_binding_id': receipt['principal_binding_id'], 'snapshot_id': receipt['snapshot_id'],
            'receipt_sha256': digest(receipt), 'expected_current_generation': receipt['generation'],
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
                          display, confirm=False):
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
            prior = admit_recognition(profiles, initiative, profile_id, expected_generation,
                                      runtime_revision, previous_observation_id, previous_failure_id)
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
            proposal = _proposal(initiative, receipt, runtime_revision, previous_observation_id, previous_identity)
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
            from eos.core.json_records import loads
            value = loads(row['payload'])
            if value.get('proposal_sha256') == proposal_sha256:
                records.append(value)
        if len(records) != 1 or set(records[0]) != {'proposal', 'proposal_sha256'}:
            raise EOSValidationError('Protected exact proposal unavailable', 'denied')
        proposal = records[0]['proposal']
        if type(proposal) is not dict or digest(proposal) != proposal_sha256:
            raise EOSValidationError('Protected proposal changed', 'conflicting-authority')
        previous_id = proposal.get('previous_observation_id')
        observations = [event['payload'] for event in profiles._events(initiative)
                        if event['kind'] == 'provider-identity-observed' and
                        event['payload'].get('observation_id') == previous_id]
        if (len(observations) != 1 or previous_id == observation_id or
                observations[0]['generation'] >= receipt['generation'] or
                digest(proposal) != digest(_proposal(initiative, receipt, runtime_revision, previous_id, observations[0].get('identity')))):
            raise EOSValidationError('Proposal does not match its current receipt and provenance', 'conflicting-authority')
        # The operation lease is already held. Use the existing enrolled binding
        # implementation, retaining all its receipt/principal/authority checks.
        return profiles._bind(initiative, profile_id, observation_id, confirm=True)


def require_legacy_binding(service, initiative, observation_id):
    """A proposed intent receipt must use the exact-proposal operator interface."""
    from eos.core.json_records import loads
    for row in service.ledger.db.execute(
            "SELECT payload FROM events WHERE initiative=? AND kind='intent-confirmation-proposed'", (initiative,)):
        value = loads(row['payload'])
        if value.get('proposal', {}).get('observation_id') == observation_id:
            raise EOSValidationError('This receipt requires exact protected intent-proposal confirmation', 'denied')
