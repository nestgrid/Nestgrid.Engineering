"""Closed internal records for runtime qualification and ledger-only revisions."""
import re

from eos.core.errors import EOSValidationError


PROFILE_FIELDS = {'schema_version', 'configuration_version', 'profile_id', 'adapter_id', 'uid',
                  'principal_binding_id', 'snapshot_id', 'executable', 'executable_sha256',
                  'pinned_provider_version', 'home', 'configuration_file', 'configuration_file_sha256',
                  'configuration_sha256', 'credential_store'}
PREVIEW_FIELDS = {'schema_version', 'transition_id', 'initiative_id', 'profile_id', 'snapshot_id',
                  'principal_binding_id', 'generation', 'predecessor_revision', 'predecessor_sha256',
                  'target_descriptor_id', 'target_descriptor_sha256', 'qualification_id', 'qualification_sha256',
                  'configuration_sha256', 'configuration_file_sha256', 'backup_path', 'backup_sha256'}
QUALIFICATION_FIELDS = {'schema_version', 'qualification_id', 'operation_id', 'profile_id', 'revision_id',
                        'descriptor_id', 'descriptor_sha256', 'executable', 'executable_sha256', 'version',
                        'adapter_source_sha256', 'contract_revision', 'platform', 'architecture',
                        'configuration_template_sha256', 'configuration_sha256', 'fixture_configuration_sha256',
                        'principal_binding_id', 'snapshot_id', 'authority_sha256', 'generation', 'checks', 'scope'}


def closed(value, fields):
    if (type(value) is not dict or set(value) != fields or type(value.get('schema_version')) is not int or
            value['schema_version'] != 1):
        raise EOSValidationError('Unsupported provider runtime record', 'denied')
    return value


def token(value):
    if type(value) is not str or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,255}', value):
        raise EOSValidationError('Invalid provider runtime identifier', 'denied')
    return value


def sha(value):
    if type(value) is not str or not re.fullmatch(r'[0-9a-f]{64}', value):
        raise EOSValidationError('Invalid provider runtime digest', 'denied')
    return value


def natural(value):
    if type(value) is not int or value < 0:
        raise EOSValidationError('Invalid provider runtime generation', 'denied')
    return value


def profile(value):
    closed(value, PROFILE_FIELDS)
    if (type(value['configuration_version']) is not int or value['configuration_version'] != 2 or
            type(value['uid']) is not int or value['adapter_id'] != 'codex' or value['credential_store'] != 'keyring'):
        raise EOSValidationError('Unsupported predecessor representation', 'unsupported-capability')
    for key in ('profile_id', 'principal_binding_id', 'snapshot_id', 'pinned_provider_version'):
        token(value[key])
    for key in ('executable_sha256', 'configuration_file_sha256', 'configuration_sha256'):
        sha(value[key])
    for key in ('home', 'executable', 'configuration_file'):
        if type(value[key]) is not str or not value[key] or len(value[key]) > 4096:
            raise EOSValidationError('Invalid protected provider path', 'denied')
    return value


def preview(value):
    closed(value, PREVIEW_FIELDS)
    for key in PREVIEW_FIELDS - {'schema_version', 'generation', 'backup_path'}:
        (sha if key.endswith('_sha256') else token)(value[key])
    natural(value['generation'])
    if type(value['backup_path']) is not str or len(value['backup_path']) > 4096:
        raise EOSValidationError('Invalid backup reference', 'denied')
    return value


def qualification(value):
    closed(value, QUALIFICATION_FIELDS)
    for key in QUALIFICATION_FIELDS - {'schema_version', 'generation', 'checks', 'executable'}:
        (sha if key.endswith('_sha256') else token)(value[key])
    natural(value['generation'])
    if value['scope'] not in {'offline-conformance', 'native-account-free'}:
        raise EOSValidationError('Unsupported qualification scope', 'denied')
    if type(value['executable']) is not str or not value['executable'].startswith('/') or len(value['executable']) > 4096:
        raise EOSValidationError('Invalid qualification executable', 'denied')
    if type(value['checks']) is not list or len(value['checks']) != 4:
        raise EOSValidationError('Invalid qualification check list', 'denied')
    for check in value['checks']:
        closed(check, {'schema_version', 'check_id', 'outcome', 'path', 'sha256'})
        token(check['check_id']); sha(check['sha256'])
        if check['outcome'] != 'passed' or check['path'] != check['check_id'] + '.json':
            raise EOSValidationError('Invalid qualification check outcome', 'denied')
    return value
