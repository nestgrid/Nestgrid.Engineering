#!/usr/bin/env python3
"""Prepare a sealed candidate from a preserved failed capsule; never invokes EOS/provider code."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import pwd
import shlex
import sqlite3
import stat
import zipfile


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()


def sha(path):
    path=Path(path)
    if path != path.resolve(strict=True) or not path.is_file():
        raise ValueError('unsafe prerequisite')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def private_directory(path):
    mode = path.lstat()
    if (path != path.resolve(strict=True) or not stat.S_ISDIR(mode.st_mode) or
            mode.st_uid != os.getuid() or stat.S_IMODE(mode.st_mode) != 0o700):
        raise ValueError('private canonical operator directory required')


def prepare(previous, output):
    previous = Path(previous).absolute()
    output = Path(output).absolute()
    private_directory(previous)
    old=json.loads((previous/'recognition-manifest.json').read_text())
    receipt=json.loads((previous/'observation-receipt.json').read_text())
    marker=json.loads((previous/'observation-started.json').read_text())
    if (marker['manifest_sha256'] != sha(previous/'recognition-manifest.json') or
            receipt['status'] != 'blocked' or receipt['observation_attempted'] is not True or
            receipt['identity_binding_performed'] is not False or
            receipt['generation'] != old['generation']+1):
        raise ValueError('preserved terminal failure required')
    root=Path(old['repository']).resolve(strict=True)
    state = Path(old['state_directory'])
    home = Path(pwd.getpwuid(os.getuid()).pw_dir).resolve(strict=True)
    state_home = Path(os.environ.get('XDG_STATE_HOME', home / '.local' / 'state'))
    if not state_home.is_absolute():
        raise ValueError('absolute persistent state home required')
    state_root = (state_home / 'eos').resolve()
    handovers = state / 'operator-handovers'
    if (not state_root.is_relative_to(home) or state.parent != state_root or state.is_relative_to(root) or
            previous.parent != handovers or output.parent != handovers):
        raise ValueError('persistent controller handover directory required')
    private_directory(state)
    private_directory(handovers)
    # Mutable prerequisites are controller-owned. The other sealed inputs
    # are checkout files and installed runtime dependencies.
    allowed_roots = (state, root, Path('/Applications'), Path('/Library'), Path('/System'), Path('/usr'), Path('/opt'))
    if any(not any(Path(path).is_relative_to(base) for base in allowed_roots) for path in old['expected_files']):
        raise ValueError('external handover prerequisite must be retained under the controller')
    ledger=state/'state.sqlite3'
    if str(ledger) not in old['expected_files']:
        raise ValueError('predecessor ledger seal required')
    if any(Path(str(ledger)+s).exists() for s in ('-journal','-wal','-shm')):
        raise ValueError('stopped immutable ledger required')
    db=sqlite3.connect(ledger.as_uri()+'?mode=ro&immutable=1',uri=True)
    try:
        work=db.execute('SELECT snapshot_id,state,generation,binding,question FROM work WHERE initiative=?',
                        (old['initiative_id'],)).fetchone()
        events=list(db.execute('SELECT sequence,kind,payload FROM events WHERE initiative=? ORDER BY sequence',
                               (old['initiative_id'],)))
        if (work is None or work[1:3] != ('blocked',receipt['generation']) or work[4] is not None or
                db.execute('SELECT count(*) FROM attempts').fetchone()[0] != 0 or
                not events or events[-1][1] != 'provider-observation-failed' or
                json.loads(events[-1][2]) != receipt['provider_status']['latest_failure']):
            raise ValueError('current terminal failure changed')
    finally: db.close()
    for path,sealed in old['expected_files'].items():
        if path != str(ledger) and sha(path) != sealed: raise ValueError('historical prerequisite changed')
    sources={str(p):sha(p) for p in sorted((root/'src/eos').rglob('*'))
             if p.is_file() and p.suffix in {'.py','.json'}}
    tree=ast.parse((root/'src/eos/runtime/adapters/codex_runtime_catalog.py').read_text())
    method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='source_sha256')
    names=[]
    for node in ast.walk(method):
        if isinstance(node,ast.Tuple) and all(isinstance(v,ast.Constant) and type(v.value) is str for v in node.elts):
            names.extend(v.value for v in node.elts)
    names.append('json_records.py')
    selected={Path(path).name:seal for path,seal in sources.items() if Path(path).name in names}
    if len(selected)!=25 or digest(selected)!=old['adapter_source_sha256']:
        raise ValueError('qualified selected25 changed')
    output.mkdir(mode=0o700,parents=False,exist_ok=False)
    archive=output/'reviewed-runtime.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as bundle:
        for path in sources:
            info=zipfile.ZipInfo(str(Path(path).relative_to(root/'src')))
            info.compress_type=zipfile.ZIP_DEFLATED
            raw=Path(path).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=sources[path]: raise ValueError('source changed during freeze')
            bundle.writestr(info,raw)
    expected={path:sha(path) for path in old['expected_files']}
    expected.update({str(p):sha(p) for p in previous.iterdir() if p.is_file()})
    manifest={'schema_version':1,'scope':'prepared-only-one-cache-only-declared-intent-observation',
        'repository':str(root),'state_directory':old['state_directory'],'packet_directory':str(output),
        'initiative_id':old['initiative_id'],
        'uid':os.getuid(),'generation':work[2],'snapshot_id':work[0],
        'principal_binding_sha256':digest(json.loads(work[3])),'history_sha256':digest(events),
        'event_cutoff':events[-1][0],'profile_id':receipt['provider_status']['profile_id'],
        'runtime_revision':receipt['provider_status']['runtime_revision'],
        'previous_observation_id':receipt['provider_status']['latest_observation']['observation_id'],
        'previous_failure_id':receipt['provider_status']['latest_failure']['observation_id'],
        'qualified_selected25':digest(selected),'selected25_records':selected,
        'repository_source_files':sources,'expected_files':expected,
        'collection':'account/read(refreshToken=false); accountSession/list(refreshWorkspaceMetadata=false); account/read(refreshToken=false)',
        'declaration':'Private independent prior-knowledge acknowledgement before collection; unknown workspace ID stops without observation',
        'limitations':'Newly collected local cache only; no fresh server membership, human authentication, control verification or binding authority',
        'genuine_dispatch_enabled':False,'control_verification_complete':False}
    (output/'intent-manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
    driver=Path(__file__).with_name('declared_intent_driver.py')
    (output/'recognise_intent_once.py').write_bytes(driver.read_bytes())
    seals={'schema_version':1,'status':'prepared-only-not-issued-pending-final-integration-and-assurance',
           'files':{name:sha(output/name) for name in ('intent-manifest.json','reviewed-runtime.zip','recognise_intent_once.py')}}
    (output/'candidate-seals.json').write_text(json.dumps(seals,sort_keys=True,indent=2)+'\n')
    seal_index_sha256 = sha(output/'candidate-seals.json')
    command = shlex.join(['/usr/bin/env', '-i', 'PATH=/usr/bin:/bin', 'LANG=C', 'LC_ALL=C', old['python_executable'],
                         '-I', '-S', '-B', str(output/'recognise_intent_once.py'), '--execute', '--confirm-one-observation',
                         '--expected-seals-sha256', seal_index_sha256])
    (output/'Operator Next Actions.txt').write_text('DRAFT — PREPARED ONLY; NOT ISSUED. DO NOT RUN.\n'
        'Parent confirms the integrated source seals and routes separate Independent Review and Security before issuance.\n'
        'The following single-run command is for review only; this document grants no execution authority:\n'+command+'\n'
        'Private input precedes all native calls; unknown independent workspace ID is a clean pre-observation limitation.\n'
        'Never record/trace/tee/redirect the private terminal. No refresh, name lookup, retry, marker reset, switch, login or binding.\n'
        'The controller ledger records the one-shot claim before collection. Keep the ledger, packet and predecessor evidence together.\n'
        'Later exact new-proposal confirmation remains separate; genuine work and automatic dispatch held.\n')
    for path in output.iterdir(): path.chmod(0o600)
    return {'status':'prepared-only-not-issued','capsule':str(output),'source_records':len(sources),
            'generation':work[2],'previous_failure_id':manifest['previous_failure_id'],
            'qualified_selected25':manifest['qualified_selected25'],'seals':seals['files'],
            'seal_index_sha256':seal_index_sha256}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--predecessor-capsule',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(argv)
    try:
        print(json.dumps(prepare(args.predecessor_capsule,args.output),sort_keys=True))
        return 0
    except (OSError,ValueError,KeyError,sqlite3.Error):
        print(json.dumps({'status':'stopped','reason':'candidate-preparation-prerequisite-unavailable','native_operation_performed':False}))
        return 2


if __name__=='__main__':
    raise SystemExit(main())
