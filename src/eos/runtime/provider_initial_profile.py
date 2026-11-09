"""Bind a first-profile qualification target to protected idle work."""
from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, digest
from .adapters.codex_identity_configuration import identity_configuration
from .adapters.codex_initial_qualification import CodexInitialQualification
from .adapters.codex_qualification_files import sha
from .provider_profiles import ProviderProfiles


class ProviderInitialProfile:
    def __init__(self, service):
        self.profiles = ProviderProfiles(service)
        self.ledger = service.ledger

    def prepare(self, initiative, descriptor_id, *, snapshot_id, generation, principal_binding_id):
        with self.ledger.transaction():
            work, context, actor = self.profiles._actor(initiative, mutate=True)
            if (type(generation) is not int or work['generation'] != generation or
                    work['snapshot_id'] != snapshot_id or actor['principal_binding_id'] != principal_binding_id):
                raise EOSValidationError('First-profile enrolment or generation changed', 'conflicting-authority')
            enrolments = self.ledger.db.execute(
                "SELECT payload FROM events WHERE initiative=? AND kind='enrolled' LIMIT 2", (initiative,)).fetchall()
            if len(enrolments) != 1 or enrolments[0]['payload'] != canonical(actor):
                raise EOSValidationError('First-profile enrolment event does not match the current principal', 'conflicting-authority')
            if not any(ref['kind'] == 'decision' and ref == actor.get('approval_ref')
                       for ref in context['authority_refs']):
                raise EOSValidationError('First-profile approval is outside current authority', 'conflicting-authority')
            if (self.ledger.db.execute('SELECT 1 FROM decisions WHERE initiative=?', (initiative,)).fetchone() or
                    self.ledger.db.execute(
                        "SELECT 1 FROM events WHERE initiative=? AND kind LIKE 'provider-%'", (initiative,)).fetchone()):
                raise EOSValidationError('First-profile preparation requires idle work without provider history', 'denied')
            for name in ('providers', 'qualifications'):
                try:
                    (self.ledger.directory / name).lstat()
                except FileNotFoundError:
                    continue
                raise EOSValidationError('Unrecorded provider material requires trusted inspection', 'denied')

            inputs = CodexInitialQualification.prepare(descriptor_id)
            self.profiles.service._snapshot(snapshot_id)
            configuration = identity_configuration(self.ledger.directory)
            preparation = {
                'schema_version': 1,
                'initiative_id': initiative,
                'generation': generation,
                'snapshot_id': snapshot_id,
                'principal_binding_id': principal_binding_id,
                'principal_binding_sha256': digest(actor),
                'authority_sha256': digest(context['authority_refs']),
                'configuration_sha256': digest(configuration),
                'configuration_file_sha256': sha(self.profiles.adapter.configuration_bytes(configuration)),
                'descriptor_sha256': digest(inputs['descriptor']),
                **inputs,
            }
        return {'schema_version': 1, 'state': 'first-profile-qualification-required',
                'preparation': preparation, 'preparation_sha256': digest(preparation),
                'native_eligible': False, 'control_verification_complete': False,
                'genuine_dispatch_enabled': False}
