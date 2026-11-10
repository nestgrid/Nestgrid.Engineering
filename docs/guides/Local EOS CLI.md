# Local EOS CLI

The Sponsor retained the provider-free CLI and independently assured disposable checkpoint as **partial delivery**. Bounded offline implementation has resumed. The live executable milestone is incomplete, with Product acceptance and release approval outstanding. **Genuine dispatch and complete-control verification remain false.** [Current authority](../initiatives/2026-08-engineering-operating-system-runner/artefacts/02%20Architecture/Architecture%20Recommendation.md#approved-single-operator-account-policy-and-offline-resumption--v015)

## What operators can use now

Use the provider-free CLI to inspect effective configuration and its provenance, authority references, the recorded owner, blockers and next action. The neutral sample below exercises snapshots and status on disposable state. For the enrolled controller, inspect its existing status and preserve the private ledger, stopped backup and retained evidence. Its last verified state is blocked at generation 1. The November 6 instruction is retired with use and outcome unknown. [Implementation Plan](../initiatives/2026-08-engineering-operating-system-runner/artefacts/03%20Implementation/Implementation%20Plan.md#single-completion-view)

## Retained evidence and conditions for resuming

The reviewed offline composition stages sealed inputs in a disposable directory, launches a fixed local helper, checks simulated account evidence before and after the run, and verifies assigned output before routing. It recovered across controller restarts and recorded two eligible fixture transfers. The fixture earns zero genuine handover credit. Real-provider launch and collection, effective native controls, confirmed account and workspace evidence, and executable live workflow authority remain incomplete or unverified. The first real-provider task, three genuine handovers and IR-PD-001 remain outstanding. [Independent Review v0.55](../initiatives/2026-08-engineering-operating-system-runner/reviews/Local%20EOS%20Engineering%20Independent%20Review.md#current-focused-confirmation--v055)

The assessed Codex `0.167.0-alpha.3.2` live composition remains deferred. The revised initial single-operator policy requires matching account evidence before and after a run and withholds output or dependent routing when evidence fails or is missing. An account change within a run may escape detection. Workspace restrictions and credential protection still apply. Native operations, binding, genuine model work and automatic dispatch remain held pending separately authorised checks, applicable review, effective controls and eligible enrolled workflow authority. Security and Independent Review confirmed the single account-free standalone Terminal observation on the installed build. It covers the tested file and loopback controls, stopped-process output and interruption recovery. Shared startup, real account and credential enforcement, and production controls remain unverified. [Current Plan](../initiatives/2026-08-engineering-operating-system-runner/artefacts/03%20Implementation/Implementation%20Plan.md#verified-standalone-native-checkpoint--v0116). Historical commands below supply no live instruction. [Current authority and account policy](../initiatives/2026-08-engineering-operating-system-runner/artefacts/02%20Architecture/Architecture%20Recommendation.md#approved-single-operator-account-policy-and-offline-resumption--v015)

### Historical offline runtime evidence

The [offline runtime revision foundation](../initiatives/2026-08-engineering-operating-system-runner/artefacts/03%20Implementation/Implementation%20Plan.md#offline-runtime-revision-implementation-and-engineering-assurance--2026-11-04-current-v043) implements descriptors, qualification orchestration, revision admission/cutoffs, private stopped-state backups, preview confirmation and status/recovery. Canonical Review v0.26 confirms the bounded offline implementation with conditions and resolves IR-LE-013 in that scope; no native qualification follows. The **native collector is not composed**: provider-qualify returns unsupported before intent or launch. Offline proof cannot authorise a native probe, actual enrolled-instance transition or genuine execution. The concrete collector/verifier runs and validates sealed fixed non-provider helpers in tests; Review v0.29 independently confirms the corrected offline scope and resolves IR-LE-014 there. Security v0.30 received that offline scope. [Plan v0.51](../initiatives/2026-08-engineering-operating-system-runner/artefacts/03%20Implementation/Implementation%20Plan.md#native-qualification-feasibility-and-engineering-route--2026-11-04-current-v051) now records a source-supported native method, actual static vendor-identity checks with explicit certificate limits, and Architecture/Security conformance. The bounded native policy is implemented as an explicit trusted composition under Plan v0.52, with non-provider tests; canonical Review v0.30 and Security v0.32 supply scoped source assurance. Plan v0.58 receives Security v0.33 and Review v0.31 confirmation of the actual four-check structural observation; existing source and actual-evidence assurance are complete. Default CLI collection remains unavailable; active-profile adoption, account/managed configuration and worker controls remain outside this result. The v0.55 instruction is consumed; Plan v0.64 receives completed actual assessments; no repeat instruction is current, with default CLI collection still unavailable.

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

## Execution entry point

`execute` reads a strict EOS-relative request JSON and applies the same Runtime authority/grant/admission checks:

```sh
PYTHONPATH=src python3 -m eos execute --root PATH_TO_EOS_ROOT --initiative INITIATIVE --state-dir "$state_dir" --request REQUEST.json --json
```

The shipped composition refuses execution because applicable effective controls remain unverified. There is no verified/synthetic/proof bypass flag. Enrolment, a model claim or a past fixture JSON cannot supply authority or capability. Trusted code-owned tests use fixed local helpers through this service, adapter and supervisor to exercise durable intent, candidate results, normalized events and assigned-output checks; those helpers supply no native isolation or real provider identity.

## Resolve the EOS repository

The root `eos.json` selects only EOS-owned inputs, references ADR-010 and retains its sealed Engineering Report authority reference. Current delivery and continuation scope are recorded in the Plan and approved Recommendation above. From the EOS checkout:

```sh
state_dir=$(mktemp -d)
PYTHONPATH=src python3 -m eos context --root . --initiative 2026-08-engineering-operating-system-runner --state-dir "$state_dir" --json
```

The configured performer ID is an explicit local binding label, not proof of a human/provider identity. Readable source/configuration and a successful link check do not prove semantic approval, security isolation or acceptance. Changes to selected files invalidate dependent snapshots. A snapshot stores exact source content and hashes in the private ledger; avoid including secrets in EOS inputs or exporting unsanitised private state.

## Persistent operator handovers

The temporary state in the examples is for disposable inspection or fixtures. For enrolled work, use the CLI's persistent default `~/.local/state/eos/<checkout-key>/` or a persistent `XDG_STATE_HOME/eos` under the enrolled OS user's home. `status` requires an existing ledger. Keep the controller and its backups private, outside Git and outside worker write grants. Use the existing stopped-state backup process for the compatible ledger and required evidence, excluding credentials. `provider-backup` is a ledger-only checkpoint with a narrower purpose. A provider home move needs its own path and storage assessment.

The following is the storage convention for a separately authorised handover. The standalone native fixture instruction in the Plan is consumed. No operator instruction is current. A declared-intent packet, when authorised, belongs below the controller's private `operator-handovers/` directory. Keep the exact predecessor evidence there with the reviewed packet and retain the controller's other required evidence. Preparation and inspection use the existing ledger and seals. Before operator action, compare the exact packet path, command and seals against the authoritative issuance record in the Plan. The reviewed command supplies the issued `--expected-seals-sha256` value. Collection requires a durable one-shot claim in the controller ledger before provider intent. The issued index and sealed inputs are rechecked under the operation lease, and the invocation that commits the claim owns the receipt. A competing draft, absent packet receipt or interrupted publication cannot release that claim. Retain the ledger and operation evidence together for recovery. A copied or older backup requires a separate continuity assessment and authority before use.

## Build and verify

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -t . -q
python3 scripts/build-eos.py --output /tmp/eos.pyz
python3 /tmp/eos.pyz --help
```

The standard-library zipapp runs outside the checkout with the same commands and preserves success/error exit codes. Copy the built file to a chosen local tools directory to install; no publication or new service is involved. Source/module invocation remains supported. Automated checks for Python 3.12/3.14 are configured; CI results and the 3.12 compatibility run are not established by configuration alone.

## Current limits and recovery

One local initiative per controller instance. Native runtime support targets macOS. Portable fixture tests establish fixture behaviour only. State schema version 1 is explicit. Unsupported or unversioned existing databases are rejected. Stop the application before taking a compatible private controller backup and verify its coverage and history before any authorised restoration. Keep uncertain work available for reconciliation. Discard only known disposable fixture state.

The first slice is working; automatic next-participant dispatch, live policy enforcement, real provider cancellation/continuation and genuine delivery handovers are not delivered acceptance results. The shared supervisor supplies bounded launch/diagnostics, not isolation. Its code-owned synthetic composition and the earlier injected test ports cannot enable production dispatch. The assigned-output policy checks bytes, paths within the attempt’s narrower write grant and supported JSON/Markdown structure/links/owner. Durable receipts distinguish passed, failed and unavailable checks, including across restart. Semantic Role approval and complete mandatory policies remain separate obligations. Resolution of the security checkpoint requires supported, verified controls; this application provides no bypass switch. Claude Code remains a future adapter. IR-PD-001 and the accepted Product targets remain open/unproven.


## Safe control-fixture preparation — standalone historical scope

*Historical scope and command reference. The current live holds apply.*

`python3 scripts/check-eos-controls.py` prepares the bounded macOS framework-CPython fixture. It pins the observed bundled Codex helper and performs a read-only assessment of fixed Python imports and active Mach-O dependencies using the selected isolated interpreter and system `otool`. Preparation runs no Codex helper, model or filesystem probe; unknown dependencies, changed fingerprints or unsupported runtime facilities fail closed. Nothing is installed or updated. That historical filesystem-only fixture remains pinned to `0.166.0-alpha.5.1`; it does not qualify the current alpha6 target or authorise replaying its consumed instruction.

Private inspection commands/output are retained under `controller/startup-assessment/`, including unsuccessful or timed-out assessment. The private `plan.json` records the runtime inventory/hashes, fixed command/profile, clean environment and unique run ID. Only enumerated runtime images and the standard library are readable; site-packages are denied. The profile retains root deny, input read-only, output writes only, outside/controller denials, network false and managed requirements. `-I -S -B`, null stdin and closed inherited descriptors limit startup dependencies. The filesystem helper omits unsupported `--strict-config`; genuine provider clean/strict configuration requirements remain unchanged and unverified.

Focused Engineering Review v0.7 is complete for source `1318a64`. Morgan has now verified one direct Terminal startup/filesystem pass, scoped to its exact retained plan/runtime and seven cases. A direct Terminal `python3 scripts/check-eos-controls.py --execute` observation remains the supported verification method under existing safe-fixture authority; repeat only when a material runtime/policy/change or unresolved evidence need justifies it. No broader-permission retry, alternate installation or automatic fallback is provided. Preserve the new fixture's private `plan.json`, `observation.json` and both private `controller/startup-assessment/` and `controller/diagnostics/{stdout,stderr,launch_error}.bin` together. Files are private and created exclusively before launch; raw diagnostics can contain host configuration and must be inspected locally before sharing an excerpt. Share only the printed JSON initially.

A valid pass requires run-bound probe-start and completion records, the expected interpreter/isolation flags, every allowed/denied case true, exit zero, unchanged sentinels and the matching assigned output. `probe_started`, `probe_completed`, `failure_layer`, case results, private diagnostic references/digests and the runtime-manifest digest distinguish startup, configuration, enforcement, parsing and incomplete-result failures. Unknown errors remain unclassified for local diagnosis. An already attempted plan cannot overwrite its evidence or replay.

Even a filesystem pass leaves effective full configuration, network, alternate tools/hooks, identity and controller/operator boundaries unverified. `control_verification_complete` and `genuine_dispatch_enabled` always remain false. No path from this support tool enables production dispatch. Morgan's scoped verdict returns to Mason for the remaining EOS execution/continuation work; evidence of a genuine incompatibility goes through existing Architecture authority, without widening this milestone.


## Standalone execution-control checkpoint — historical scope

*Historical scope and command reference. The current live holds apply.*

The separate `scripts/check-eos-execution.py` prepares one consolidated synthetic checkpoint for the remaining execution path. It uses no real model service or credentials. Default preparation inventories the fixed Python/packaged EOS CLI and native handler/shell startup, stages a private source archive and creates a disposable EOS controller with a synthetic pending choice. It opens no listener and runs no Codex process or worker:

```sh
python3 scripts/check-eos-execution.py --codex "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
```

**Configuration correction independently reviewed.** The previous invocation of source `9e9d49e` reached OpenAI because `--ignore-user-config` also suppressed the selected config-profile file. Its run instruction remains withdrawn. The candidate now supplies every provider/permission/exclusion setting through explicit CLI overrides, validates their resolved values and origins, and checks the actual `exec` configuration with empty stdin/no prompt before allowing a model-bearing invocation. It pins the custom peer and a distinct rejected built-in-provider guard route to loopback and disables notification/telemetry exports. Unknown settings/providers/permissions, changed helper/input, unintended route, failed pre-turn check or unavailable evidence block. Production genuine dispatch remains disabled.

Source `d97ddb5` supplies explicit goal/input-tool registration exclusions and schema-conformant fixed calls while retaining the closed allowlist. Security's [scoped verdict](../initiatives/2026-08-engineering-operating-system-runner/artefacts/05%20Security/Control%20Verification%20Assessment.md#current-scoped-execution-verdict-and-engineering-handover--2026-11-03) and separate canonical Review v0.13 (`8373c84`) confirm one actual synthetic pass: exactly command/poll tools, eleven native cases and worker-denied/operator-successful handling of the same valid choice. Mason has acknowledged it and owns the remaining approved integration plan. **Do not routinely rerun the successful fixture.** It does not verify the new shared application composition or real provider identity; full controls and genuine dispatch remain false. The shared path has fixed-helper tests and retained synthetic evidence. Focused Review v0.15 (`cceef1b`) independently confirms the two output-verification corrections at `1db4296`, with conditions for this synthetic slice only. Those confirmed corrections are inputs to the subsequent native shared-path increment. The new native checkpoint described below uses the shared application path. Focused Review v0.16 (`05beeb0`) assesses source `52c5acd` with conditions; Morgan’s Control Verification Assessment v0.20 verifies the exact new shared-native observation with limits; canonical Review v0.17 independently corroborates that exact run. The former standalone runner and its successful observation retain their historical scope. Default preparation remains available. Do not widen the allowlist, sign in, change permissions/installations or replay an attempted plan to progress. Prior SC-01 evidence and IR-LE-004's binding resolution retain their separate scopes. See the current Implementation Report for remaining authorised Engineering work; any further observation requires its actual scope and Morgan's current assessment.

Preserve the whole private fixture directory, including `plan.json`, `observation.json`, `controller/{startup,bootstrap,diagnostics,provider-home}`, resolved metadata and invocation. CLI stdout/stderr and raw scripted-peer tool results stay private; share the printed JSON initially. Never replay an attempted plan or replace earlier evidence. The runtime/profile digests and run-bound probe records identify what was tested; a filesystem-only pass is not inherited as proof of these other surfaces. Synthetic protected credentials are harmless sentinels, not a copy of account material. Configuration-only metadata is not native enforcement, and this mock-provider test cannot authenticate the real provider identity. Both complete-control verification and genuine dispatch remain false. Morgan owns the observed scoped diagnosis; Mason owns the correction within ADR-010. A reviewed native observation must establish closed actual tool inventory, actual native allowed/denied behaviour and the positive operator control; metadata alone cannot restore execution eligibility.


## Native checkpoint through the shared runtime

*Historical scope and command reference. The current live holds apply.*

The new `scripts/check-eos-runtime.py` prepares a clean EOS-owned conformance case for the actual Runtime admission, adapter, supervisor, event/result, policy-receipt and handover-preparation path:

```sh
python3 scripts/check-eos-runtime.py --codex "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
```

Default preparation runs only fixed isolated Python imports and read-only native dependency assessment. It launches no Codex process, listener or worker. Preparation is not control verification. The script creates a fresh private fixture each time; its prepared-only observation is retained, not reused for execution. Source changes invalidate the prepared source binding. Preserve historical native evidence instead of routinely replaying the former standalone fixture.

The explicit `--execute` mode is for the reviewed supported context only, after focused source review and Morgan’s scoped readiness assessment. Focused source Review v0.16 and Security v0.20 now cover source/readiness and one scoped actual pass, respectively; Review v0.17 independently corroborates that exact run. Do not routinely rerun the successful fixture. No complete-control verdict or genuine dispatch follows. It checks exact strict/effective configuration and specific negative rejections before Runtime dispatch. A credential-free local peer must expose exactly command/poll tools; its fixed native probe must start, complete, exit zero and satisfy every permitted/denied operation. Protected sentinels and both active/decision controller ledgers are denial targets. The trusted operator answers the same pending synthetic choice outside the worker boundary. Actual outputs must pass grant-bound native/structural policy checks; synthetic handover-ready earns no genuine transfer credit. The default operator `execute` command gains no capability from this support tool.

Retain the entire new private fixture: `plan.json`, `observation.json`, staged source/inputs, both pre-worker ledger copies, final ledgers/export, and `controller/` configuration, request/result/schema, startup/bootstrap, metadata/negative diagnostics, raw peer requests/SSE and per-attempt supervisor records. `outcome.json` retains process exit/reason and stdout/stderr hashes. Raw diagnostics stay private; share printed JSON first, then Morgan inspects retained bytes before requesting any further observation. Transport, configuration, protocol, startup/enforcement and parsing/policy failures must be diagnosed from those records. No permission widening, custom isolation or unsupported fallback is supplied. Even a scoped pass leaves real provider authentication/identity and complete controls unverified: `control_verification_complete` and `genuine_dispatch_enabled` remain false.


### Completed one-run instruction — source 52c5acd (historical)

This instruction produced the retained successful observation and is not a new run request:

```sh
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14 \
  /Users/knight/Projects/nestgrid/engineering/scripts/check-eos-runtime.py \
  --codex "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex" --execute
```

The returned JSON and whole new fixture are retained. Security v0.20 completed the scoped assessment; separate Review v0.17 corroborated it, and Mason received the recommendation for remaining approved integration. Preserve the raw records privately; future failure diagnosis still precedes another observation. Pre-operator immutability and listener-health timing retain the stated source/observation limits. The current caller’s native/listener restrictions are not retried or bypassed. Full controls and genuine dispatch remain false.


## Protected provider identity foundation

*Historical scope and command reference. The current live holds apply.*

The following commands use an enrolled, current, idle repository initiative and its private controller. They do not enable dispatch. `provider-prepare` requires the assessed executable; preparation/status launch no provider:

```sh
PYTHONPATH=src python3 -m eos provider-prepare --root . --initiative INITIATIVE --state-dir "$state_dir" --codex PATH_TO_ASSESSED_CODEX --json
PYTHONPATH=src python3 -m eos provider-status --root . --initiative INITIATIVE --state-dir "$state_dir" --json
```

The commands below record the bootstrap and preparation form for a separately authorised new instance. For the current EOS initiative, Plan v0.82 records the completed provider-free bootstrap. Its instruction is single-use. The provider preparation example below requires separate authority. An authorised local operator uses the selected current snapshot and existing decision for bootstrap. Worker enrolment is prohibited. Use the intended persistent private `state_dir`:

```sh
PYTHONPATH=src python3 -m eos enrol --root . --initiative 2026-08-engineering-operating-system-runner --state-dir "$state_dir" --approval-path docs/decisions/ADR-010-approve-eos-pack-and-bounded-engineering.md --confirm-bootstrap --json
PYTHONPATH=src python3 -m eos provider-prepare --root . --initiative 2026-08-engineering-operating-system-runner --state-dir "$state_dir" --codex "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex" --json
PYTHONPATH=src python3 -m eos provider-status --root . --initiative 2026-08-engineering-operating-system-runner --state-dir "$state_dir" --json
```

These commands launch no provider and query no account. Return the sanitised profile/status before attempting native account setup or observation. Corrected login follows focused assurance, supported repair and the current scoped Security verdict. The exact enrolled context, helper pin, supported storage/backend and native operator selection must be reconciled; an old controller or changed approval is not silently reset. Installation paths vary outside this inspected Nestgrid environment; use the assessed provider executable for that environment.

The adapter creates a private home/configuration under the protected controller and selects native keyring-only storage. It imports no credentials and does not log in, switch account, force a workspace or log anyone out. Changed executable/configuration, unexpected links/file credentials, stale authority and existing attempts refuse. A dedicated home alone does not prove keyring namespace isolation or availability. Security v0.23 independently corroborates the inspected instance's completed enrolment and exact v2 repair. The inspected operator subsequently reported successful native login with exit 0; retain that sanitised outcome privately and do not repeat login. Post-login status exposed a blanket-link validator false positive. The bounded correction recognises only complete pinned macOS arg0 alias pairs with sealed executable targets and safe ancestors/lock; all other links and all auth.json entries still refuse. Separate Review v0.20 found no unresolved material issue, and exact provider-free status passed at the assessed predecessor without changing the instance; the current replacement seal refuses. Morgan’s historical Security v0.24 corroborated that status and permitted the now-consumed single observation. Its outcome is a distinct later refusal, not a regression of the startup-link correction. Effective keyring/backend details, identity and entitlement remain unverified. The v0.23 verdict itself gives no metadata observation, identity binding or dispatch instruction.

For the inspected instance, Security v0.24’s single observation has been consumed: retained failure is denied/account, with no identity or pending operation. The exact branch/method was not retained and cannot be inferred; no repeat or --reconcile follows. The subsequent v0.25 attempt identified account/updated refusal during the first pending account read. Its instruction is consumed. The new startup handshake passed separate Review v0.22; Security v0.26’s corrected observation has now succeeded with unbound hashed claims. Its instruction is consumed. A later provider-free status refuses the changed executable; preserve the receipt and stop before binding or further observation pending compatibility assessment. For any other instance, establish its applicable prerequisites and scoped handback first. Explicit `provider-observe` takes `--profile-id PROFILE_ID --confirm`. It launches only the fixed metadata protocol, requests no proactive refresh and returns hashed active-user/workspace/backend references. Supported native authentication maintenance, network discovery and automatic renewal may occur under the trusted-runtime boundary; false request parameters do not promise offline or side-effect-free startup. These commands never claim authenticated identity or entitlement. Raw account content/diagnostics, email, session IDs and tokens are not persisted by EOS.

The first successful observation is `identity-observed-unbound`. For an eligible later instruction, obtain its requested provider-free status after the attempt, return only sanitised EOS output and stop; no automatic retry or binding follows. The binding API below is a separate later operator boundary. `provider-bind` takes `--profile-id PROFILE_ID --observation-id OBSERVATION_ID --confirm` and records only the enrolled operator's expectation for the exact latest observation at the unchanged work generation. A later mismatch is sticky `identity-drifted`; after trusted inspection, replacement requires another successful observation and explicit `provider-bind --reconcile`. Interrupted observation uses `provider-observe --reconcile` only after inspecting possible native effects. Reconciliation cannot bypass a live operation or prove stopped effects. Do not delete/reset state or copy credentials to obtain a pass. Failures preserve the expected binding and give a sanitised failure stage.

Fixed local helpers test these behaviours without a real account/keyring/model. No complete-control or genuine-dispatch flag can be supplied through these commands. Production control/policy and genuine authorised continuation remain unfinished; consult the current Implementation Report and Security verdict for the next eligible action.


### Native built-in provider compatibility correction

The rejected v1 native profile incorrectly defined reserved `model_providers.openai`. Current v2 selects built-in `openai` without a custom-provider table, preserving endpoints, ChatGPT mode, keyring-only storage and restrictions. Synthetic custom-provider/loopback guards are separate conformance-only settings. Do not rename the native provider, hand-edit a protected configuration, re-enrol or reset the instance to bypass this error.

The independently reviewed `provider-update` command accepts the exact existing `--profile-id` and `--confirm`, plus an explicitly selected current `--snapshot` only when its owner-handover record changed. It permits only the known unobserved/prepared v1-to-v2 correction with unchanged permissions, decisions, other authority and Role/Profile/adapter. It retains enrolment, old snapshots/events and private original configuration. `--reconcile` resumes only a recorded exact interrupted update. It can finish a recorded pause-only transition while preserving paused state; pause/resume or unrelated mutations fail closed. Required approval wording also remains unchanged. No update performs login or enables dispatch. The inspected existing instance has completed that supported repair and Security v0.23 corroborates preservation. The supplied corrected login has since succeeded according to the operator. No operator hand-edit, repeated repair or repeated login is needed.

The opt-in `EOS_NATIVE_PROVIDER_LOADER=1` test proves only shared unmanaged CLI bootstrap/configuration-builder progress, using a deliberately missing permission profile to stop before native helper/command or authentication. It reproduces v1 rejection and v2's exact expected stop. It does not validate managed loading, actual keyring availability, sign-in or full native controls. Preserve its private receipts; no routine fixture replay or broader-permission retry.


### Sanitised metadata-refusal evidence

A refused unsolicited request or authentication-related notification now retains only a closed reason, fixed local protocol phase and closed method category in `provider-status.latest_failure.diagnostic`. Unknown methods map to `unknown`; Runtime independently constrains fields before persistence. The explicit initial startup handshake is described below; subsequent guards, transport limits and raw-payload disposal are retained. Old failures have no diagnostic retrofitted, so absent details must not be guessed. A failure can reflect a protocol guard without establishing failed login or changed authentication. The consumed v0.25 diagnostic step retained its observation exit and provider-free status. It identified the f40 account-update guard; it cannot reconstruct the original 4941 lost detail or establish an authentication change. Return sanitised EOS JSON/status, stop before another native action and preserve the instance; repeat login, reset, account repair or permission widening is not indicated by a generic unavailable message.


### Native account startup handshake

The pinned server can publish account/updated when connection workspace routing becomes ready. Native identity observation therefore waits for exactly one schema-valid managed-ChatGPT startup snapshot after initialize/initialized and **before config/read**. This closes the startup window; all later account/auth notifications still refuse, including during configuration or the first account read. Mode and available plan must agree with the first account response; existing strict configuration/features, two account reads, selected session/workspace/backend consistency and final revalidation remain. The notification establishes readiness only, carries no identity binding, and is not persisted.

Missing emission expires under the existing deadline; malformed, foreign or duplicate startup, server requests and late output fail closed. No extra RPC, notification opt-out, login, credential fallback or permission change is introduced. The configuration-only test path remains separate and supplies no evidence for this handshake. Current implementation is offline-tested and separately assessed by Review v0.22. The v0.26 operator observation completed successfully for the old assessed fingerprint. The retained historical status refused a replacement executable, so its success supplies no binding or new-run instruction. Renew applicable compatibility evidence and use a supported profile transition before those later actions; do not change a pin or reuse the v1-to-v2 configuration repair to bypass the seal. Full controls remain unverified.


The first actual successful native metadata receipt is **b2fee00e… / generation 8**, unbound/unverified with both flags false. Its account-reference hashes remain private. Installed **508388df…** differs from the receipt/profile's **58a91f6e…**; historical success does not qualify it. Plan v0.40 and Review v0.25 established the bounded design; Security v0.28 handed offline implementation to Mason. Source **4e13875** and its indexed test evidence have passed separate Review v0.26 within the offline scope; Plan v0.44 receives the result, with no actual native qualification or enrolled-instance operation. New status behaviour is source/fixture evidence only; it has not been replayed against that instance. The historical v0.24 supplemental cache check retains its sequence limitation and supplies no extra formal review.

Qualification, adoption, metadata observation, explicit binding and worker controls have separate evidence and authority. Review v0.39 and CVA v0.39 cover the November 6 packet at issuance. Use the current recovery route before any operator action.

## Offline runtime revision interface

These are API references for the implemented offline increment, not instructions to operate the retained instance. `provider-qualify` accepts a code-owned descriptor ID and explicit operator confirmation; the shipped composition currently refuses because no reviewed native collector is available. No CLI option, JSON receipt or repository setting can install one or mint qualification.

`provider-backup` creates only a private stopped EOS-ledger copy after confirmation, as a separate prerequisite. `provider-transition-preview` reads exact qualified state, backup and current generation and emits the full confirmation payload, digest and ID without ledger mutation. `provider-transition` consumes that exact preview from a private controller/previews/TRANSITION_ID.json and explicit confirmation. It never reconstructs a new request from stale values or automatically retries. These operations have been exercised only with disposable controller fixtures and fixed non-provider helpers.

Provider status can now return a structured **executable-changed** diagnostic instead of treating status retrieval itself as a native admission failure. Its successful retrieval/exit is not validation of the changed executable. It exposes the stored revision, historical-observation count, last committed transition, qualification scope and disabled worker eligibility; unsafe content or stale authority still refuses. A lost transition response is resolved by inspecting the committed revision/ID, not repeating the command. New revisions require fresh eligible observations before separate binding; old receipts remain preserved and ineligible.

[Plan v0.50 receipt](../initiatives/2026-08-engineering-operating-system-runner/artefacts/03%20Implementation/Implementation%20Plan.md#security-v030-receipt-and-native-blocker--2026-11-04-current-v050) preserves independent correction confirmation and Security v0.30's scoped verdict. Its source-method investigation blocker is superseded by Plan v0.51's assessed route; IR-LE-014 remains resolved offline; the v0.55 structural-observation exception has been consumed and supplies no retry authority. Existing offline invocation/diagnostic/schema artifacts are recomputed against a conservative supported subset. The implemented native slice uses an independently sourced, release-specific 15-document contract snapshot rather than extending that engine. Its changed shared hooks and restrictive optional file mask are included in focused assurance; earlier offline reviews retain their original scope. The assessed account-free version/schema/reserved-invalid-profile checks prove structural startup only; full strict managed/effective configuration and real account consistency remain mandatory in the later separately authorised metadata observation. Fixed-helper results cannot supply installed observations. IR-LE-013 remains resolved offline only. The v0.55 qualification, v0.59 stopped backup/preview and exact separately confirmed v0.60 ledger transition are complete. Provider-free outcome status is recorded; Plan v0.61 now supersedes provider/account-observation holds only for bounded verification. Account selection/binding, work resumption, genuine model work and automatic dispatch remain held. Enrolment, configuration, snapshot-selected Report, qualification and historical evidence are preserved.


The historical generation-15 workspace-label failure and its assessed declared-intent implementation are recorded in Plan v0.78. The indexed controller, predecessor evidence and issued packet are unavailable after restart. Their repository summaries and seals are provenance for recovery assessment.

Historical `provider-recognise` required account/workspace labels and requested membership refresh under the consumed v0.74 instruction. That path and its original Review v0.37/CVA v0.38 remain historical source/readiness scope, with no retry or current run authority. The new `provider-declare-intent` path privately collects intended email and an independently known provider-native workspace ID, with explicit prior-knowledge acknowledgement **before any collection**. Unknown/blank/untrusted mapping stops before observation. EOS does not assert an evidenced acquisition route or infer intent from newly displayed references, hashes, membership kind or a sole membership.

The declared-intent path uses exact current failure/profile/runtime/generation and historical-observation admission under the existing lease and journal, without replay or reconciliation. Its only account/session RPCs are account/read(refreshToken=false), accountSession/list(refreshWorkspaceMetadata=false), then account/read(refreshToken=false). This is newly collected local cached metadata, **not freshly fetched server membership**. Existing configuration, unique active/selected session, matching membership, before/after, shutdown and current-state guards remain. No refresh, name lookup, fallback, switch, login or automatic retry.

Private no-echo declaration and necessary account/native-reference presentation use only `/dev/tty`; a missing optional workspace name is honestly displayed as unavailable and can pass with the exact intent anchor. Missing/conflicting references/email, ambiguous selection, mismatch, unsafe/conflicting presentation and drift refuse. A successful fresh receipt produces a protected opaque-only proposal with closed operator-asserted provenance/equality and matched/different/not-available historical comparison, separately from name availability. Gen15 remains not-performed; its historical tuple is never an expected intent baseline. Later `provider-confirm-intent` requires exact proposal digest and current observation/principal/profile/runtime/generation, revalidates protected evidence and uses the existing enrolled bind implementation. The public Runtime binding boundary now enforces this requirement for both API and CLI: a durable opaque-only intent-origin requirement is committed before observer intent/collection, so failed/interrupted display or proposal publication cannot leave a generically bindable receipt. Later generic observations on that profile do not waive the requirement. Exact confirmation additionally checks the marker digest/order and calls the frozen internal bind under its existing lease. The prior Review v0.39 and CVA v0.39 retain their bounded assessment of the November 6 source and packet. The current recovery hold applies.


The earlier **e84a5f6** next-assignment slice persisted and revalidated one unreserved same-adapter owner transfer. The later assured disposable checkpoint is recorded above. Live control verification, executable workflow authority and genuine sequential dispatch remain outstanding.


**Retired instruction.** The recovered notice preserves the historical command and the retirement cover. A missing marker leaves consumption uncertain. Recover and verify the enrolled ledger, protected state and one-shot history before any approved restoration or reissue. The independently known email and native workspace ID belonged to the retired declared-intent method. The approved v0.15 account policy and composition-specific deferral govern the current boundary.
