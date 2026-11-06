"""One new metadata observation, private recognition, and an unapplied exact proposal."""
from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from .adapters.codex_recognition_probe import CodexRecognitionProbe
from .adapters.codex_account_recognition import failure_details
from .provider_profiles import ProviderProfiles


def recognise(service, initiative, profile_id, *, expected_generation, runtime_revision,
              previous_observation_id, display, confirm=False):
    if confirm is not True or not callable(display):
        raise EOSValidationError('Explicit private operator recognition is required', 'denied')
    probe = CodexRecognitionProbe()
    profiles = ProviderProfiles(service, probe=probe)
    # Keep the same operation lease across admission, the standard observation
    # journal, final receipt validation and local presentation.
    with profiles._operation_lock():
        work, _, _ = profiles._actor(initiative, mutate=True)
        state = profiles.status(initiative)
        latest = state['latest_observation']
        if (type(expected_generation) is not int or work['generation'] != expected_generation or
                state['profile_id'] != profile_id or state['runtime_revision'] != runtime_revision or
                state['state'] != 'identity-observed-unbound' or state['expected_identity'] is not None or
                state['last_operation'] != 'provider-identity-observed' or not latest or
                latest['observation_id'] != previous_observation_id or
                latest['generation'] != expected_generation or not state['native_eligible']):
            raise EOSValidationError('Recognition prerequisites changed; no observation attempted', 'conflicting-authority')
        try:
            # This explicitly authorised new observation preserves the old event.
            # The existing implementation journals intent before native invocation
            # and stores only its allowlisted opaque references and provenance.
            try:
                result = profiles._observe(initiative, profile_id, confirm=True)
            except EOSValidationError:
                limitations = {
                    'insufficient-labels': 'Provider supplied insufficient account/workspace recognition labels',
                    'conflicting-labels': 'Provider supplied conflicting account/workspace recognition labels',
                    'unsafe-label': 'Provider supplied an unsafe or unsupported recognition label',
                }
                if probe.recognition_failure in limitations:
                    diagnostic = failure_details(probe.recognition_diagnostic)
                    detail = {'account-label': 'account label absent', 'workspace-label': 'workspace label absent',
                              'account-and-workspace-labels': 'account and workspace labels absent'}
                    message = limitations[probe.recognition_failure]
                    if diagnostic is not None:
                        message += ' (' + detail[diagnostic['criterion']] + ')'
                    error = EOSValidationError(message +
                        '; failed observation retained; no binding; do not retry', 'unavailable')
                    error.recognition_reason = probe.recognition_failure
                    if diagnostic is not None:
                        error.recognition_diagnostic = diagnostic
                    raise error from None
                raise
            receipt = result['latest_observation']
            if (result['state'] != 'identity-observed-unbound' or
                    receipt['observation_id'] == previous_observation_id or
                    receipt['generation'] != expected_generation + 2 or
                    result['runtime_revision'] != runtime_revision):
                raise EOSValidationError('New recognition receipt is unavailable', 'unavailable')
            current, _, _ = profiles._actor(initiative, mutate=True)
            profiles._profile(initiative)
            if current['generation'] != receipt['generation']:
                raise EOSValidationError('Recognition changed before private display; do not retry', 'conflicting-authority')
            labels = probe.take_recognition(receipt['identity'])
            display(labels, receipt)
            proposal = {'scope': 'metadata-only-enrolled-operator-expectation',
                        'profile_id': profile_id, 'observation_id': receipt['observation_id'],
                        'runtime_revision': runtime_revision,
                        'expected_current_generation': receipt['generation'],
                        'identity': receipt['identity'], 'confirmation_supplied': False,
                        'apply_authorised': False}
            return {'schema_version': 1, 'status': 'recognition-observed-confirmation-pending',
                    'recognition_displayed_locally': True, 'personal_labels_retained': False,
                    'previous_observation_id': previous_observation_id,
                    'proposal': proposal, 'proposal_sha256': digest(proposal),
                    'confirmation_text': ('I recognise the account and workspace privately displayed for observation ' +
                        receipt['observation_id'] + ' and explicitly authorise only metadata-expectation binding of proposal ' +
                        digest(proposal) + '. Genuine model work and automatic dispatch remain held.'),
                    'genuine_dispatch_enabled': False, 'control_verification_complete': False}
        finally:
            probe.discard_recognition()
