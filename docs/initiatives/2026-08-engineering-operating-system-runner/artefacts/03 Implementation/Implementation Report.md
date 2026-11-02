# Implementation Report — EOS First Executable Slice

```yaml
title: EOS First Executable Slice Implementation Report
eos_version: 1.3.0
version: 0.13
status: First slice implemented; full milestone blocked on effective controls
owner: Software Engineer
produced_by: Software Engineer
consumed_by: Independent Reviewer, Quality Engineer, Security Engineer, Solution Architect, Project Sponsor
date: 2026-11-02
related_decisions: ADR-010, TDR-003, PDR-003, PDR-004
related_work_items: ENG-001, ENG-002, ENG-003, ENG-004, ENG-005, IR-PD-001
handover_routing:
  next_stage: Remaining execution-control compatibility and implementation
  next_role: Software Engineer
  next_profile: Mason
  next_action: Continue remaining ENG-004 effective configuration/strict validation, network, tools/hooks, provider identity and actual controller/operator compatibility within ADR-010, then authorised EOS execution/continuation and existing assurance. Preserve confirmed SC-01 evidence; no routine fixture rerun or automatic dispatch.
  approval_required: Bounded implementation already authorised in ADR-010; no routine new Sponsor gate. Resolve effective controls before genuine dispatch; material design/risk decisions retain existing authority.
  blockers: SC-01 bounded startup/filesystem checkpoint passed in direct Terminal context; original nested caller limitation remains. Effective SC-02 configuration/tool controls unverified; genuine dispatch disabled. IR-PD-001 Open.
```

## Delivered Behaviour

The provider-free CLI resolves explicit EOS root/initiative configuration, organisation/product/initiative precedence and provenance, current owner/action, exact source hashes, and a durable private SQLite snapshot. The shipped root configuration works against EOS itself; the generic sample works independently within the EOS repository. Start/status/pause/resume/export work across process restarts. Stale authority, invalid configuration, path/symlink escape, wrong initiative and unsupported state versions fail closed.

Core contains I/O-free rules/contracts; Runtime owns repository access, protected state and application coordination; Interfaces calls Runtime. Source execution and a standard-library zipapp are usable without installing packages or a service. The build preserves CLI exit codes. The quickstart is [Local EOS CLI](../../../../guides/Local%20EOS%20CLI.md).

The neutral records, local enrolment/decision ledger and attempt/recovery/eligible-handover preparation have automated fixture coverage. The Codex adapter provides offline request/argv and event/result/failure translation, exact session handling and conservative cancellation logic. **It has no provider launch path.** The shipped Runtime has no verified control or policy-check port wired in; enrolment, JSON flags or model claims cannot enable dispatch. Injected trusted test ports are synthetic tests, not production verification. Automatic next-owner assignment/dispatch and genuine continuation are not represented as delivered.

## Validation and Engineering Assurance

**Assured with conditions for the delivered first slice; full milestone is not complete or release-ready.**

- 114 standard-library tests pass on local Python 3.14.5 / SQLite 3.50.4: Core validation, context/CLI, fresh-process recovery, grant/performer binding, invalid authority, fixture attempts/decisions/handover, offline provider failures/cancellation, package isolation and exit codes.
- A sample context and actual EOS context resolved successfully without provider invocation; snapshot/state output explicitly reports genuine dispatch disabled.
- The zipapp built and executed outside the checkout without PYTHONPATH. Documentation links and whitespace checks passed.
- Python 3.12/3.14 CI checks are configured but no remote CI result or local 3.12 compatibility result is claimed. No coverage percentage, mutation score or performance claim is made.
- Harper's independent early test contribution identified an explicit-initiative mismatch in CLI start; fixed before submission. Package testing also covers error exit status. Fixtures remain marked synthetic.

Commands from the repository root:

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -q
python3 scripts/build-eos.py --output /tmp/eos.pyz
python3 scripts/check-markdown-links.py
```

## Original Effective-control Checkpoint and Disposition (Historical)

[Control Checkpoint](Evidence/Control%20Checkpoint.json) preserves Morgan's sanitised observation, exact source/version/configuration hashes and unchanged sentinel results; [helper commands](Evidence/Codex%20Helper%20Commands.json) and the [unapplied candidate](Evidence/Unapplied%20Candidate%20Profile.toml) are archived alongside it. The candidate is not validated/effective configuration and must not be used as a verified grant.

The native helper failed `sandbox_apply: Operation not permitted` before the proposed control fixture could execute. Installed helper syntax also differs from current documentation; the tested clean-configuration form was rejected. The safe sentinels remained unchanged. This establishes a blocker in this calling context, **not host-wide incompatibility or proof of denied-action enforcement**. Alternate-tool exclusion, controller isolation and actual worker network/resource controls remain unverified. No model/inference call, bypass, privilege escalation, consumer access, deployment, new resource or paid operation occurred.

SC-01/SC-02 disposition: keep genuine dispatch disabled; preserve working provider-free functionality and offline evidence. Security/Engineering must verify the existing design in a supported approved execution context or identify a material design incompatibility for Gideon/Sponsor. Do not weaken permissions, blindly retry ambiguous work or request a routine approval solely because the early checkpoint occurred. These are observed implementation conditions, not canonical Independent Review finding IDs or an approved risk deferral.

## Product Acceptance and Remaining Work

ENG-001 is implemented with local tests; ENG-002 is offline translation only; ENG-003 has fixture-tested records/recovery/preparation, without automatic genuine continuation; ENG-004 remains blocked; ENG-005 has quickstart/report and focused Independent Review v0.7 of the bounded startup checkpoint; actual native evidence is now scoped and separately confirmed in Engineering Review v0.8. Full milestone assurance remains incomplete. No task is presented as a fully accepted runtime capability merely because its tests pass.

AC-01 has partial context/configuration evidence; AC-02 consultation occurred but is not runtime routing; AC-03 has **zero genuine executable-routed handovers**, with reduction unverified. AC-04/05 have synthetic state/decision observations only. AC-06 live mandatory policy enforcement and AC-07 runtime independent assurance remain unverified. AC-08 now has verified scoped startup/filesystem denial evidence; all agreed agent-wide controls, identity and full grant enforcement remain incomplete. AC-09 has a packaged CLI/quickstart but no independent operator acceptance observation. AC-10 has EOS-only generic content/local evidence but no completed milestone benefit/independence acceptance. All accepted targets remain; IR-PD-001 remains Open.

Engineering Review v0.5 confirmed the earlier diagnostic-preservation delta and fixture-only candidate. The subsequent actual Terminal rejection exposes an invocation defect; that earlier correction is separately confirmed at source level in Engineering Review v0.6. Subsequent Terminal evidence exposes a Python loader dependency omission; the bounded startup correction is separately assessed in focused Engineering Review v0.7, with scoped native evidence assessed by Security and separately confirmed in Engineering Review v0.8. Earlier source confirmation is not native-control compatibility. This manual review/handback is not an automated delivery handover. Scope/authority, role ownership and canonical review findings are unchanged. Whole-artefact consistency checked against the Plan, approved Pack, ADR-010, actual source/tests and checkpoint evidence. Historical review evidence remains untouched; the reviewer owns assessment and any finding recommendation.


## Engineering Review Dispositions — 2026-10-29

Initial Engineering Review v0.2 requested revision. The following records the owner dispositions/remediation; separate confirmation is recorded below:

| Finding | Assessment / disposition | Completion evidence |
| --- | --- | --- |
| IR-LE-001 High | Agree: completed work must remain completed through pause/resume/restart; blocked state alone is not enough to prove a new assignment | Preserve handover-ready and defensively refuse dispatch when a verified attempt exists. New regressions exercise resume/pause/restart and old blocked-state recovery without another adapter invocation |
| IR-LE-002 Medium | Agree: an answer with arbitrary scope/edge could be misused even though live dispatch is disabled | Bootstrap records only an explicitly selected supported workflow-choice right, its exact initiative, eligible configured edges and pinned source. Requests and answers both revalidate that binding; legacy bindings get no implied right. Recomputed question hash catches altered options/content; invalid requests do not mutate state |
| IR-LE-003 Medium | Agree: malformed typed input must be a controlled CLI validation failure | Validate mode as a string before enumeration; fresh-process regression covers array/object/null/bool/integer inputs, structured invalid-config JSON, exit 2 and no traceback |

82 local tests pass after these changes. Canonical Engineering Review v0.3, committed separately in `c61bcb1`, confirms IR-LE-001/002/003 resolved at source/behaviour level and recommends proceeding with conditions for the delivered provider-free slice only. No control failure is waived and no live functionality, new authority or milestone acceptance claim is introduced.


## Completed Review and Prior Handover — 2026-10-30 (Historical)

The separate Engineering Review v0.3 confirmed the code fixes; v0.4 now confirms the bounded fixture-runner delta with no new material finding. Current handover is Morgan / Security, with Mason / Engineering, to resolve SC-01/SC-02 in a supported approved fixture context. The present calling context cannot establish effective native controls. Existing ADR-010 authority covers safe verification; it does not authorise bypass, privilege, new expenditure or material redesign. Return to Mason when compatible controls are actually verified, or route a concrete material decision through existing authority. This is the genuine remaining blocker, not another routine Sponsor approval gate.

This administrative follow-up changes current routing and review acknowledgement only. The current assessed source/tests are `5133aa0` (fixture runner plus adapter relocation); `7eafc7d` remains the earlier source-fix checkpoint. Canonical Engineering Review v0.4 at `7971334` owns the current independent assessment/status. IR-PD-001 remains Open and real executable-routed handovers remain zero.


## Bounded Continuation — 2026-10-30 (Historical)

Morgan's [Control Verification Assessment](../05%20Security/Control%20Verification%20Assessment.md) refreshed the Role/workflow/approved context and confirmed unchanged helper binary/version using version/help only. Installed syntax is direct `sandbox … -- command`; SC-02's command form is clarified, while effective configuration remains unverified. SC-01's native failure was not repeated in the unchanged context.

Mason added a pinned, default-prepare-only synthetic fixture runner and eight offline regression tests. It checks invocation tampering, wrong helper fingerprint, fixture symlinks, false/malformed output, changed sentinels, native refusal and timeout without executing a real helper. Fixed commands touch only private synthetic inputs/outputs/sentinels; explicit native execution is separate and was not attempted here. No Runtime capability or genuine dispatch is enabled, even by a successful filesystem-only observation. The first 82 tests and their earlier independent confirmation remain historical evidence; the current 90-test run covers the added support tool. Separate Engineering Review v0.4 independently reran all 90 tests and 13 supplemental offline checks, with no new material finding; no native execution occurred.

This is unaffected Engineering work under ENG-004/ADR-010, not a new approval gate or evidence of native enforcement. SC-01, effective SC-02 controls, tool inventory and IR-PD-001 remain unresolved. The bounded Engineering Review is complete and the assessed support tool is handed back to Morgan / Security with Mason / Engineering for supported-context verification; no completed runtime handover or full milestone claim follows.


## Diagnostic-Preservation Remediation and Prior Handback — 2026-11-02 (Historical)

Morgan's [Security feedback v0.3](../05%20Security/Control%20Verification%20Assessment.md) records the Sponsor's direct Terminal observation: helper exit 1, no recognised cases, unchanged synthetic sentinels, and missing raw stdout/stderr. Its signature differs from the original exit-71 literal helper refusal, but its cause and native enforcement remain unknown. The prior temporary directory is no longer accessible in this continuation. No original evidence has been regenerated or represented as a fresh observation.

Owner disposition: agree that hashing and discarding diagnostics prevents required diagnosis. The bounded repair streams exact stdout/stderr to exclusive private 0600 files under `controller/diagnostics/` before launching the fixed probe; local launch/timeout exceptions are retained separately. Only relative paths, byte lengths and digests enter sanitised results. Existing diagnostic directories/files/symlinks or inability to prepare private evidence refuse launch; a completed plan cannot overwrite its prior diagnostic files or replay the helper. Provider flags, grant, probe, production Runtime and accepted requirements are unchanged. The fixture-only helper pin selection is explained below.

98 local tests pass, including eight new offline regressions for byte-exact retention, invalid encoding, partial timeout output, unavailable launch, directory/symlink refusal, evidence-creation failure, replay refusal and script JSON/privacy. Existing successful-filesystem coverage still requires complete-control verification and genuine dispatch false. Testing used fake helpers/injected process results only. No native helper/model invocation, installation, environment change, consumer operation or control bypass occurred. Earlier packaged CLI results remain historical; the support script runs from source, and no new distribution/native compatibility claim is made.

Engineering Assurance remains **Assured with conditions** for the delivered slice and bounded support-tool delta. SC-01/SC-02, alternate surfaces and IR-PD-001 remain unresolved; zero genuine executable-routed handovers remain. Canonical Engineering Review v0.5 at `5b32000` independently confirms 98 tests plus eight supplemental offline checks at each source checkpoint with no new material finding. Mason acknowledges that conditional recommendation; current handover is Morgan for one actual controlled Terminal observation. No routine Sponsor gate is added. Whole-artefact consistency checked against Security feedback, current source/tests, guide, approved Pack/ADR-010 and historical review; accepted Product targets and canonical finding ownership are unchanged.


Morgan's changed-helper consultation in Security feedback v0.4 records successful version/help-only compatibility for bundled CLI `0.166.0-alpha.5.1`. Mason selects fingerprint `58a91f6ea19bea477ae3a2ec48d619f0039afe75d3476260747e11d201fa7cea` for the fixed support fixture, replacing the now-refused earlier binary fingerprint. This is a bounded test-candidate selection, not a permission relaxation, installation or effective-enforcement claim. The unchanged probe/command/grant remain subject to actual native configuration and control verification. The new version cannot diagnose the earlier binary's lost error; historical hashes/evidence are preserved. The pin delta is included in the completed bounded Engineering Review v0.5.


Default preparation against the selected installed binary returned `prepared-only`, complete-control verification false and genuine dispatch false without launching a helper. Current assessed source remains `7270269`; this owner acknowledgement/routing change modifies no source/tests. Security retains the unresolved control assessment; the original failure cause remains unknown. This handback and review do not count as genuine runtime handovers.


## Unsupported Fixture Invocation — Owner Disposition and Prior Handback, 2026-11-02 (Historical v0.9)

Morgan's [Security handover v0.6](../05%20Security/Control%20Verification%20Assessment.md#current-terminal-diagnosis-and-engineering-handover--2026-11-02) verifies the real 62-byte diagnostic: `--strict-config` is unsupported for `codex sandbox`. The current and previous manual stderr hashes match; their CLI rejection signature is distinct from the original exit-71 native helper failure. No probe/native enforcement is established. The earlier successful help preflight was insufficient to validate actual execution option support.

Owner disposition: accept the demonstrated invocation defect. Remove **only** the unsupported flag from the trusted, fixed synthetic filesystem helper. This tool is separate from genuine provider dispatch; Pack v0.2's clean/strict configuration requirements for genuine execution remain unchanged and unverified. No claim of equivalent strict validation of the host's entire loaded Codex configuration is made. The supported named-profile/managed helper path is documented in the [official developer commands](https://learn.chatgpt.com/docs/developer-commands); the [CLI reference](https://learn.chatgpt.com/docs/cli/reference) scopes strict configuration to runtime commands. Retrieved 2026-11-02; actual retained helper rejection is the controlling compatibility evidence. Configuration resolution and native enforcement must still be observed by Security in the supported context.

Required fixture controls are preserved byte-for-byte: same helper pin, explicit named granular profile, managed requirements, filesystem root deny, enumerated runtime/input reads, assigned output writes, outside/controller denials, network false, fixed Python probe, clean child environment, no shell, timeout, private diagnostics and no retry/fallback. The runner now classifies the observed unsupported-option error separately from the native helper refusal while retaining raw bytes privately. Core/Runtime production composition and the genuine execution adapter are untouched; no risk is accepted or authority minted.

100 local tests pass. Two new offline regressions bind the exact Security-archived invocation (corrected argv is identical except the unsupported flag), and the actual 62-byte diagnostic/hash with blocked state/private retention. They exercise the supported fixed contract and observed failure rather than treating help success as execution evidence. Existing false/malformed/non-zero output, pin/tamper, privacy, timeout, symlink, replay and disabled-dispatch tests remain. No native/model execution, installation, environment or permission change ran here. Preparation-only smoke is not effective-policy proof.

Engineering Assurance remains **Assured with conditions** for the delivered slice and bounded correction. Canonical Engineering Review v0.6 at `26b2d33` independently confirms the bounded correction with no new material finding, 100 tests and eight supplemental offline checks. Mason acknowledges the conditional recommendation; current handover is Morgan for one controlled Terminal observation. SC-01 remains unresolved; SC-02 has a diagnosed invocation defect with source correction independently confirmed, while effective configuration and other control surfaces remain unverified. IR-PD-001 stays Open; genuine dispatch remains disabled and real routed handovers remain zero. Whole-artefact consistency checked against Security v0.6, unchanged approved Pack/Product/ADR-010, source/tests and guide; earlier handbacks are historical. No new gate or approved requirement change.


Default preparation with the corrected command succeeded without launching the helper. Assessed source/tests remain `448dea5`; this acknowledgement modifies only owner routing/review status. Actual profile composition and native execution remain unverified. Preserve the earlier retained rejection and private diagnostics; any new observation must have its own plan/fingerprints and must not overwrite old evidence.


## Bounded Startup Compatibility Checkpoint — Source Handback, 2026-11-02 (Historical v0.11)

The Sponsor directs completion of SC-01 as one bounded compatibility checkpoint, not successive missing-path patches. Morgan's Security feedback v0.8 records the actual 312-byte dyld failure: the interpreter binary was readable but its separate shared framework runtime was denied. This is a startup dependency omission, not evidence that the selected facilities cannot enforce the approved boundary. Owner disposition: assess the full fixed startup before another Terminal request, retaining all protected-resource restrictions and genuine-dispatch conditions.

[Startup assessment evidence](Evidence/Python%20Startup%20Assessment.json) records the selected CPython 3.14.5 framework runtime: fixed isolated `json`/`pathlib` imports, 68 observed file fingerprints (including cached module files), and the active-architecture recursive Mach-O graph of **five images** (executable, framework runtime, `_json`, `fcntl`, `grp`). OS CoreFoundation/libSystem shared-cache references are enumerated separately and rely on the existing supported `:minimal` platform facility; they are not a broad `/System` grant or a completed native compatibility claim. Private stdout/stderr/launch records for all six inspection commands are retained under `controller/startup-assessment/`, including failure/timeout output. This read-only assessment used trusted Python imports and `otool` only; it did not run Codex, a model or the filesystem probe. Unknown platform/framework, escaped/import-site paths, unresolved loader-relative or external dependencies, unavailable inspection or changed fingerprints refuse preparation/launch. The support tool currently assesses macOS framework CPython only, not every Python distribution or OS.

Launch configuration: same pinned helper, named granular profile and managed requirements; default filesystem deny, enumerated runtime images read-only, existing stdlib read scope with site-packages explicitly denied, fixed synthetic input read-only, assigned output writes only, outside/controller denied and network false. No broad `/Library`, framework-directory write, legacy sandbox flag, inherited worker tool, custom isolation or fallback. Isolated/no-site/no-bytecode flags (`-I -S -B`), clean child environment, input cwd, closed inherited descriptors and null stdin prevent avoidable startup/side-effect dependencies. The private plan, inventory and runtime hashes are checked before launch. Genuine provider clean/strict configuration requirements remain unchanged and unverified; this fixed helper still cannot attest the full host configuration.

Probe protocol now emits flushed, run-ID-bound start and completion records, including actual executable/isolation flags, before a result can pass. Completion must contain every required boolean allowed/denied case; exit 0, unchanged sentinels and a matching run-ID output file are also required. Private exact-byte streams/launch exceptions remain retained; per-case exception type and errno distinguish unexpected I/O errors from permission denials without logging file contents. Results distinguish recognised startup, configuration, native enforcement-startup, operation/enforcement, incomplete-probe and parsing failures; unfamiliar helper errors remain explicitly unclassified rather than inventing a cause. Complete-control verification and genuine dispatch are always false, even for a filesystem-only pass.

114 tests pass. They cover recursive closure/unknown dependency refusal, stale inventory, protected/write-scope invariants, plan tampering, protocol sequencing/attempt/runtime/flag binding, all failure layers and previous refusal/privacy/recovery regressions. A trusted integration sanity test runs the fixed probe against disposable synthetic files **without** a Codex helper: permitted I/O works and prohibited-operation cases correctly fail without enforcement. It is a negative oracle, not an isolation result or a permitted way to obtain a pass. Preparation with the actual installed helper fingerprint and complete runtime assessment succeeds without launching that helper. No native enforcement rerun, installation, environment/permission change or real protected-resource denial probe occurred here.

Engineering Assurance remains **Assured with conditions** for the bounded checkpoint source. Canonical Engineering Review v0.7 (`1b51cb4`) independently confirms 114 tests, 12 initial supplemental checks and three final diagnostic scenarios with no new material finding. Mason acknowledges its conditional recommendation and hands frozen source `1318a64` to Morgan for one scoped native observation and actual verdict. No source/test remediation was needed after review. A native pass requires both confirmed probe execution and all intended operations; it cannot close full controls or enable dispatch. On success Morgan returns scoped evidence to Mason to continue ENG-004's remaining effective-control obligations and then authorised EOS execution/continuation. If supported facilities cannot enforce the boundary, stop dependent work and route the exact incompatibility plus the smallest viable Architecture recommendation to Gideon/Sponsor; do not widen access or the milestone. IR-PD-001 remains Open, genuine handovers zero. Whole-artefact consistency checked against current source/evidence, guide, Security v0.8 and unchanged approved Product/Pack/ADR-010. No new documentation programme, gate or requirement change.

This owner acknowledgement changes current review/routing status only. Startup assessment source/probe seals remain bound to `1318a64`; all earlier native failures remain preserved. Actual evidence, rather than the next manual handback itself, must determine the remaining execution/continuation work.


## Current Scoped Native Evidence Receipt — 2026-11-02

Mason receives Morgan's [Security assessment v0.10](../05%20Security/Control%20Verification%20Assessment.md#current-scoped-native-verdict-and-engineering-handover--2026-11-02) and archived exact plan/sanitised observation. **SC-01 passes the bounded direct-Terminal startup/filesystem checkpoint.** Security verified run-bound start/completion, interpreter flags/runtime/helper/probe fingerprints, all seven allowed/denied cases, exit 0, matching assigned output and unchanged sentinels. Exactly five private diagnostic records show PermissionError/EPERM for the denied cases. No additional native run or source correction is required for this observation. The original nested-caller restriction remains and does not invalidate the distinct supported Terminal result.

ENG-004 now has actual scoped filesystem/startup evidence. This is not full effective configuration/strict validation, worker network, alternate tools/hooks, provider identity, actual controller/operator isolation or forged-decision exclusion. Those remaining obligations must be verified before genuine adapter launch/routing is enabled; the shipped adapter still has no launch path. Current tests remain 114/source `1318a64`, independently confirmed in v0.7; no source/test change or new test run is claimed here. Complete-control verification and genuine dispatch stay false; IR-PD-001 stays Open and genuine handovers zero.

The actual-evidence follow-up is complete: canonical Engineering Review v0.8 (`eb6f99d`) independently accepts the scoped result, preserves its limits and reports no new material finding. Mason acknowledges that conditional recommendation and owns the remaining ENG-004 compatibility/readiness work within ADR-010, tied to EOS execution/continuation. No new approval gate, routine rerun of the passed fixture, architecture redesign or milestone expansion is required. Engineering Assurance remains Assured with conditions for delivered scope, with full milestone still incomplete. Whole-artefact consistency checked against Security v0.10, current source/guide, evidence and unchanged approved Pack/Product; prior pending-checkpoint handback is historical. Reviewer-owned findings remain unchanged.

Current source/tests remain unchanged at `1318a64`. This evidence acknowledgement changes only current status/routing; no new suite or native run is claimed. No Sponsor decision or additional manual evidence is required to preserve the passed checkpoint; remaining unsupported controls still block genuine dispatch.
