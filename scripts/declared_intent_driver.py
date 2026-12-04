#!/usr/bin/env python3
"""Prepared operator candidate. Default validates only; execution is never implicit."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import sys


BASE = Path(__file__).resolve().parent


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def read_sealed(path):
    path = Path(path)
    mode = path.lstat()
    if (path != path.resolve(strict=True) or not stat.S_ISREG(mode.st_mode) or mode.st_nlink != 1):
        raise ValueError('unsafe-file')
    return path.read_bytes()


def sha(path):
    return hashlib.sha256(read_sealed(path)).hexdigest()


def check_ledger(db, manifest):
    work = db.execute('SELECT snapshot_id,state,generation,binding,question FROM work WHERE initiative=?',
                      (manifest['initiative_id'],)).fetchone()
    events = [tuple(row) for row in db.execute(
        'SELECT sequence,kind,payload FROM events WHERE initiative=? ORDER BY sequence',
        (manifest['initiative_id'],))]
    if (work is None or work[0] != manifest['snapshot_id'] or tuple(work)[1:3] != ('blocked', manifest['generation']) or
            work[4] is not None or digest(json.loads(work[3])) != manifest['principal_binding_sha256'] or
            digest(events) != manifest['history_sha256'] or db.execute('SELECT count(*) FROM attempts').fetchone()[0] != 0):
        raise ValueError('current-admission-changed')


def preflight(db=None, *, expected_seals=None):
    mode=BASE.stat()
    if BASE != BASE.resolve(strict=True) or mode.st_uid != os.getuid() or stat.S_IMODE(mode.st_mode)&0o077:
        raise ValueError('private-candidate-directory-required')
    index = read_sealed(BASE/'candidate-seals.json')
    if expected_seals is not None and hashlib.sha256(index).hexdigest() != expected_seals:
        raise ValueError('issued-seal-index-changed')
    seals = json.loads(index)
    for name, expected in seals['files'].items():
        if name not in {'recognise_intent_once.py','intent-manifest.json','reviewed-runtime.zip'} or sha(BASE/name) != expected:
            raise ValueError('candidate-seal-changed')
    if set(seals['files']) != {'recognise_intent_once.py','intent-manifest.json','reviewed-runtime.zip'}:
        raise ValueError('candidate-seals-incomplete')
    manifest = json.loads((BASE/'intent-manifest.json').read_text())
    if os.getuid() != manifest['uid']:
        raise ValueError('operator-changed')
    state = Path(manifest['state_directory'])
    if BASE != Path(manifest['packet_directory']) or BASE.parent != state / 'operator-handovers':
        raise ValueError('packet-location-changed')
    for directory in (state, BASE.parent):
        mode = directory.lstat()
        if (directory != directory.resolve(strict=True) or not stat.S_ISDIR(mode.st_mode) or
                mode.st_uid != os.getuid() or stat.S_IMODE(mode.st_mode) != 0o700):
            raise ValueError('private-controller-handover-required')
    if any(os.path.lexists(BASE/name) for name in ('observation-started.json', 'observation-receipt.json')):
        raise ValueError('instruction-consumed-do-not-retry')
    for path, expected in {**manifest['expected_files'], **manifest['repository_source_files']}.items():
        if sha(path) != expected:
            raise ValueError('sealed-prerequisite-changed')
    current_sources = {str(p) for p in (Path(manifest['repository'])/'src/eos').rglob('*')
                       if p.is_file() and p.suffix in {'.py','.json'}}
    if current_sources != set(manifest['repository_source_files']):
        raise ValueError('source-inventory-changed')
    ledger = state/'state.sqlite3'
    if str(ledger) not in manifest['expected_files']:
        raise ValueError('ledger-seal-required')
    if any(Path(str(ledger)+suffix).exists() for suffix in ('-journal','-wal','-shm')):
        raise ValueError('ledger-sidecar-present')
    if db is not None:
        check_ledger(db, manifest)
    else:
        readonly = sqlite3.connect(ledger.as_uri()+'?mode=ro&immutable=1',uri=True)
        try:
            check_ledger(readonly, manifest)
        finally:
            readonly.close()
    return manifest


def run(manifest, expected_seals):
    sys.path.insert(0,str(BASE/'reviewed-runtime.zip'))
    from eos.core.errors import EOSValidationError
    from eos.runtime.service import RuntimeService
    from eos.runtime.provider_intent_confirmation import observe_declared_intent
    from eos.interfaces.private_intent_ui import PrivateIntentUI
    from eos.runtime.adapters.codex_predeclared_intent import refusal
    service = None
    declaration = None
    intent_validated = False
    consumed = False

    def check_packet(db=None):
        if preflight(db, expected_seals=expected_seals) != manifest:
            raise ValueError('sealed-packet-changed')

    def record_claim():
        nonlocal consumed
        consumed = True

    try:
        with PrivateIntentUI() as private:
            # Unknown/untrusted/blank intent is a clean pre-observation limitation.
            # The ledger is untouched until private intent and preflight pass.
            declaration = private.declaration()
            declaration.validate()
            intent_validated = True
            check_packet()
            service = RuntimeService(Path(manifest['repository']),Path(manifest['state_directory']),existing_only=True)
            result = observe_declared_intent(service,manifest['initiative_id'],manifest['profile_id'],
                declaration=declaration,expected_generation=manifest['generation'],
                runtime_revision=manifest['runtime_revision'],previous_observation_id=manifest['previous_observation_id'],
                previous_failure_id=manifest['previous_failure_id'],display=private,confirm=True,
                check_packet=check_packet,on_claimed=record_claim)
            result.update(instruction_consumed=True,claim_ownership_confirmed=True,observation_attempted=True)
            if not preserved(service,manifest):
                raise ValueError('preservation-failed')
            result['configuration_and_history_preserved']=True
            write_private('observation-receipt.json',result)
            print(json.dumps(result,sort_keys=True))
            return 0
    except (EOSValidationError,OSError,ValueError,UnicodeError,KeyboardInterrupt) as exc:
        attempted = False
        if consumed:
            attempted = service.ledger.db.execute(
                "SELECT 1 FROM events WHERE initiative=? AND sequence>? AND kind='provider-observation-started'",
                (manifest['initiative_id'],manifest['event_cutoff'])).fetchone() is not None
        result = {'schema_version':1,'status':'blocked' if intent_validated else 'pre-observation-limitation',
                  'reason':refusal(exc.intent_reason).intent_reason if hasattr(exc,'intent_reason') else 'private-intent-or-current-prerequisite-unavailable',
                  # Another invocation can claim while this caller is still reading private input.
                  'instruction_consumed':True if consumed else None,'claim_ownership_confirmed':consumed,
                  'observation_attempted':attempted,
                  'binding_performed':False,'genuine_dispatch_enabled':False,'control_verification_complete':False}
        if service is not None:
            result['configuration_and_history_preserved']=preserved(service,manifest)
        if consumed:
            write_private('observation-receipt.json',result)
        print(json.dumps(result,sort_keys=True))
        return 2
    finally:
        if declaration is not None: declaration.discard()
        if service is not None: service.close()


def write_private(name,value):
    fd=os.open(BASE/name,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as stream:
        json.dump(value,stream,sort_keys=True,indent=2)
        stream.flush();os.fsync(stream.fileno())


def preserved(service,manifest):
    try:
        ledger=str(Path(manifest['state_directory'])/'state.sqlite3')
        if any(sha(path)!=sealed for path,sealed in manifest['expected_files'].items() if path!=ledger):
            return False
        events=list(service.ledger.db.execute(
            'SELECT sequence,kind,payload FROM events WHERE initiative=? AND sequence<=? ORDER BY sequence',
            (manifest['initiative_id'],manifest['event_cutoff'])))
        work=service.ledger.work(manifest['initiative_id'])
        return (digest([tuple(row) for row in events])==manifest['history_sha256'] and
                work['snapshot_id']==manifest['snapshot_id'] and work['state']=='blocked' and work['question'] is None and
                digest(json.loads(work['binding']))==manifest['principal_binding_sha256'] and
                service.ledger.db.execute('SELECT count(*) FROM attempts').fetchone()[0]==0)
    except (OSError,ValueError,KeyError,sqlite3.Error):
        return False


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--confirm-one-observation',action='store_true')
    parser.add_argument('--expected-seals-sha256', help='Exact seal-index digest from the reviewed issuance record.')
    args=parser.parse_args(argv)
    try:
        if args.execute and (not args.confirm_one_observation or not args.expected_seals_sha256):
            raise ValueError('explicit-one-shot-confirmation-and-issued-seal-required')
        manifest=preflight(expected_seals=args.expected_seals_sha256)
        if not args.execute:
            print(json.dumps({'schema_version':1,'status':'prepared-only-not-issued',
                'source_records':len(manifest['repository_source_files']),
                'generation':manifest['generation'],'observation_attempted':False,
                'binding_performed':False,'genuine_dispatch_enabled':False,'control_verification_complete':False}))
            return 0
        return run(manifest,args.expected_seals_sha256)
    except (OSError,ValueError,KeyError,sqlite3.Error):
        print(json.dumps({'status':'stopped','reason':'candidate-prerequisite-unavailable-do-not-retry',
                          'observation_attempted':False,'binding_performed':False,
                          'genuine_dispatch_enabled':False,'control_verification_complete':False}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
