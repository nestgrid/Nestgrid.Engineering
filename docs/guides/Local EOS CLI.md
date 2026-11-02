# Local EOS CLI

The optional local application now resolves context/configuration, stores durable snapshots and reports status without invoking a provider. It also supplies local pause/resume/decision records and offline Codex contract translation. **Genuine dispatch is disabled.** Effective native enforcement could not be verified in the current execution context; neither a config flag nor enrolment enables it.

## Start with the neutral sample

The intended Python floor is 3.12; local validation currently uses Python 3.14.5. No package download, service, credentials or consumer repository is required.

```sh
state_dir=$(mktemp -d)
PYTHONPATH=src python3 -m eos context --root samples/local-eos --initiative sample --state-dir "$state_dir" --json
```

The result includes effective values and their provenance, next owner/action, exact input references and a `snapshot_id`. It is an inspection result, not authenticated authority or execution permission. Use that ID:

```sh
PYTHONPATH=src python3 -m eos start --root samples/local-eos --initiative sample --state-dir "$state_dir" --snapshot SNAPSHOT_ID --json
PYTHONPATH=src python3 -m eos status --root samples/local-eos --initiative sample --state-dir "$state_dir" --json
PYTHONPATH=src python3 -m eos pause --root samples/local-eos --initiative sample --state-dir "$state_dir" --json
PYTHONPATH=src python3 -m eos resume --root samples/local-eos --initiative sample --state-dir "$state_dir" --json
PYTHONPATH=src python3 -m eos export --root samples/local-eos --initiative sample --state-dir "$state_dir" --json
```

`start` creates one initiative in a private controller directory outside inputs. `status` and `resume` work in a fresh process. Stale authority/configuration fails closed; preserve the existing evidence and inspect the changed inputs rather than overwriting state. Uncertain attempted actions are never replayed. A stored answer does not widen a grant or turn model output into approval. Local enrolment requires an explicit confirmation and selected pinned decision source; no decision right is implied. An explicitly selected workflow-choice right is limited to the enrolled initiative/eligible edges and confers no reserved gate authority; fixtures cannot enrol, and the independent worker boundary remains unverified.

## Resolve the EOS repository

The root `eos.json` selects only EOS-owned inputs, references ADR-010 and follows the current Engineering Report handover rather than replaying the completed Architecture readiness instruction. From the EOS checkout:

```sh
state_dir=$(mktemp -d)
PYTHONPATH=src python3 -m eos context --root . --initiative 2026-08-engineering-operating-system-runner --state-dir "$state_dir" --json
```

The configured performer ID is an explicit local binding label, not proof of a human/provider identity. Readable source/configuration and a successful link check do not prove semantic approval, security isolation or acceptance. Changes to selected files invalidate dependent snapshots. A snapshot stores exact source content and hashes in the private ledger; avoid including secrets in EOS inputs or exporting unsanitised private state.

## Build and verify

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -q
python3 scripts/build-eos.py --output /tmp/eos.pyz
python3 /tmp/eos.pyz --help
```

The standard-library zipapp runs outside the checkout with the same commands and preserves success/error exit codes. Copy the built file to a chosen local tools directory to install; no publication or new service is involved. Source/module invocation remains supported. Automated checks for Python 3.12/3.14 are configured; CI results and the 3.12 compatibility run are not established by configuration alone.

## Current limits and recovery

One local initiative per controller instance. Native runtime support targets macOS; portable fixture tests do not prove native controls on other systems. State schema version 1 is explicit; unsupported/unversioned existing databases are rejected without migration. Stop the application before taking/restoring a compatible backup of the entire private controller directory. Do not migrate, delete or reset uncertain work to make it appear complete. Discard only known disposable fixture state.

The first slice is working; automatic next-participant dispatch, live policy enforcement, real provider cancellation/continuation and genuine delivery handovers are not delivered acceptance results. The offline adapter and injected test ports cannot enable production dispatch. Resolution of the security checkpoint requires supported, verified controls; this application provides no bypass switch. Claude Code remains a future adapter. IR-PD-001 and the accepted Product targets remain open/unproven.


## Safe control-fixture preparation

`python3 scripts/check-eos-controls.py` prepares a private synthetic fixture and fixed invocation plan for the assessed local helper. **Default preparation runs no helper or model.** The helper binary fingerprint must match the assessed version; nothing is installed or updated.

In a supported, approved local execution context, `python3 scripts/check-eos-controls.py --execute` explicitly runs that one filesystem fixture under the named profile and managed requirements. This continuation did **not** execute that command: the existing native-context failure remains unresolved. The script never retries with broader permissions. Keep its private `plan.json`, `observation.json` and `controller/diagnostics/` together. The runner streams exact helper stdout/stderr bytes to `stdout.bin` and `stderr.bin`; `launch_error.bin` retains any local launch/timeout exception. These files are created exclusively with mode 0600 in a private directory before launch. They are retained for failures and timeouts as well as success. The observation includes only relative paths, byte lengths and hashes; raw output is not printed or copied into repository evidence. Treat local diagnostics as potentially sensitive host configuration, and let Security inspect them locally before sharing any excerpt. No user config/auth files are intentionally copied.

Even successful filesystem cases are not a complete control verdict: network, alternate tools/hooks, identity and the actual worker/operator boundary still need separate Security evidence. Output always keeps `control_verification_complete` and `genuine_dispatch_enabled` false. There is no path from this tool's result to enabling the production dispatcher. Do not copy the old documentation's `sandbox macos` form to this installed direct-command helper.


The earlier runner discarded raw diagnostics. The repaired runner subsequently retained a 62-byte Terminal error: `--strict-config` is unsupported for `codex sandbox`; its hash matches the first manual result. The helper command now omits that unsupported option while preserving the explicit profile, managed requirements and fixed grant. The genuine provider execution requirements for clean/strict configuration are unchanged; this filesystem helper cannot attest strict validation of the host's entire configuration. A successful help invocation is not an execution-compatibility check. Canonical Engineering Review v0.6 has completed the separate bounded review of the source correction. Morgan may now obtain one controlled Terminal observation under existing safe-fixture authority; effective/native controls remain unverified. Reusing an already executed in-memory plan is refused so existing diagnostics cannot be overwritten.

The current fixture candidate is the locally observed bundled Codex CLI `0.166.0-alpha.5.1`, selected after version/help-only compatibility checks recorded in the Security assessment. The guard still refuses any different fingerprint. No native-enforcement compatibility is claimed by this selection.
