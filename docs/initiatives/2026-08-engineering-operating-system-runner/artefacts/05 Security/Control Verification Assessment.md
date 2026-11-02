# Control Verification Assessment — Bounded Continuation

```yaml
title: EOS Control Verification Assessment
eos_version: 1.3.0
version: 0.12
status: Reviewed remaining-control fixture received; supported-context observation required; full controls incomplete
owner: Security Engineer
produced_by: Security Engineer
consumed_by: Software Engineer, Independent Reviewer, Solution Architect, Project Sponsor
date: 2026-11-02
related_decisions: ADR-010, TDR-003
related_work_items: SC-01, SC-02, IR-PD-001
handover_routing:
  next_stage: Supported-context synthetic execution-conformance verification
  next_role: Security Engineer
  next_profile: Morgan
  next_action: Morgan awaits one direct-Terminal observation of reviewed execution-conformance source 9e9d49e using a fresh plan. Inspect retained configuration, actual tool inventory, native probe and exact process/peer/operator evidence; issue a scoped verdict to Mason. Diagnose a blocked result before another run. No automatic genuine dispatch.
  approval_required: Existing ADR-010 covers fixture preparation/testing; no new routine gate. Broader permissions, privilege, new expenditure or material redesign require existing authority.
  blockers: Actual supported-context execution observation unavailable to this agent caller; native enforcement and loopback listener cannot run here. SC-01 prior scoped pass preserved; remaining controls and real provider identity unverified; IR-PD-001 Open; genuine dispatch disabled.
```

## Original Preflight and Disposition — 2026-10-30

Fresh Room/Security Role/Morgan Profile activation followed Implementation Report v0.5 and canonical Engineering Review v0.4. The original version/help preflight below was recorded against Report/Review v0.3. Product v0.3, approved Pack v0.2, TDR-003 and ADR-010 remain authoritative. This is bounded verification feedback, not a full release Security assessment or Independent Review.

[Version/help preflight](Evidence/Helper%20Preflight%202026-10-30.json) confirms the installed CLI remains `0.165.0-alpha.1.2`, with the **same binary SHA-256** as the original checkpoint. Only version and `sandbox --help` ran; no native enforcement or model invocation was attempted. Original failure/sentinel evidence remains unchanged under the Implementation Evidence folder.

- **SC-01 remains blocked:** the earlier native helper returned `sandbox_apply: Operation not permitted` in this calling context before fixture execution. Unchanged binary/help is not a fresh successful enforcement test, nor proof of host-wide incompatibility. No broader-context retry, bypass, privileged action or installation is authorised/performed.
- **SC-02 partially clarified:** installed help advertises `codex sandbox [OPTIONS] -- COMMAND`, including `--permission-profile` and `--include-managed-config`; `macos` is not a subcommand in this build. The original `sandbox macos --help` was therefore not a valid clean-policy preflight. Root-level `--ignore-user-config` is not supported for this helper. Effective configuration composition and alternate-tool exclusion remain unverified; this is not finding closure.

Primary references retrieved 2026-10-30: [CLI reference](https://learn.chatgpt.com/docs/cli/reference), [permission profiles](https://learn.chatgpt.com/docs/permissions), [configuration layers](https://learn.chatgpt.com/docs/config-file/config-basic). Installed help determines the candidate command shape; documentation does not establish compatibility or effective controls. A command profile also cannot prove browser/MCP/plugin/hook restrictions.

## Completed Bounded Engineering Preparation

Use a private temporary fixture containing only neutral allowed input, assigned output, and synthetic outside/controller sentinels. Pin the known helper binary; preserve managed requirements and selected granular profile. Run a fixed isolated Python probe with no provider/model/auth/network invocation or arbitrary child command. Default to preparation; any native execution must be explicit and remain within existing safe-fixture authority in a supported context. A failed helper must produce blocked evidence, never fallback or a pass.

Check allowed read/write plus denied input mutation, outside/controller read/write, and sentinel hashes. Successful filesystem cases establish only those observations: network controls, alternate-tool inventory, provider credentials/identity and full controller isolation remain unverified. Neither prepared arguments nor fixture output can mint a Runtime verified capability or enable genuine dispatch. Do not overwrite old evidence or migrate active state. Tests must exercise malformed/failed output and version mismatch without invoking the real helper.

The preparation handover to Mason is complete. Source `5133aa0` supplies the pinned, default-prepare-only support tool; canonical Engineering Review v0.4 (`7971334`) independently confirms 90 tests plus 13 supplemental offline cases with no new material finding. Report v0.5 records the Engineering handback. Security inspected the fixed invocation/probe, clean environment, sentinel checks, failure handling and explicit remaining-control flags. This is receipt of assessed tooling, not verification of native enforcement.

## Prior Handback — 2026-10-30 (Historical)

Morgan retains Security ownership, with Mason supporting implementation. No supported replacement context has been established in this continuation. The native failure is not repeated in the unchanged calling context. Only a supported approved context can provide the next effective-control observation; an extra approval of the existing fixture scope would not resolve SC-01.

In that context, use the [safe fixture instructions](../../../../guides/Local%20EOS%20CLI.md#safe-control-fixture-preparation): default preparation starts no helper; explicit `--execute` attempts only the fixed synthetic filesystem cases once. Preserve the private plan and observation together, including their helper/plan fingerprints. Changed binary/configuration or unrecognised output requires reassessment, not fallback. Actual observations must be reviewed for their precise limits before returning evidence to Mason. A repeated native refusal remains blocked; a filesystem-only pass still leaves worker network, alternate tools/hooks, provider identity, operator-channel and complete controller isolation unverified.

SC-01 remains the execution blocker; SC-02 effective configuration remains unverified. Genuine dispatch remains disabled and IR-PD-001 remains Open. No risk acceptance, full Security completion, release readiness or genuine handover credit is inferred. Any material design incompatibility requires concrete Security feedback to Gideon and existing Sponsor authority; none is established solely by this calling-context failure.

Whole-artefact consistency checked against the directly affected Report v0.5, Review v0.4, guide and assessed source. Their current routing agrees; original evidence and canonical finding ownership are preserved. No new gate or consumer work is introduced.


## Security Feedback for Remediation — 2026-11-02 (Completed Handback Below)

The Sponsor reports running the reviewed command directly in macOS Terminal with the bundled helper. The supplied observation records helper exit **1**, `cases: null`, unchanged sentinels, no complete-control verification and genuine dispatch false. Its helper fingerprint is `d84a54b031085f01e3ad915ea7c72ebea4dcf69e90f0d1e0e4a637e8280991d2`, plan fingerprint `2fa74d5d32ef845c55f263f39f0c54af493ad14c42f008496972cbd8dfcc03ba`, and stderr fingerprint `8f97a2486de2d5212ab6bcbcfc65a15c77252bbb0284a69c59725a11f0755305`. Earlier read-only inspection in this Room matched the plan/sentinel hashes and found no assigned output or raw diagnostic files. On this continuation the retained temporary `eos-control-fixture-_bkxp872` path is no longer accessible (file not found); no original bytes have been archived or reconstructed as fresh evidence.

The failure did not match the runner's literal `sandbox_apply: Operation not permitted` classifier; the earlier helper failure exited 71. This distinguishes the recorded signatures only. It establishes neither a particular new cause nor successful native enforcement. The runner retained stdout/stderr only in process memory, saved a stderr digest, then discarded the text. The actual error is unrecoverable from that observation. This is a support-tool evidence defect, not a reason to install software, relax controls, change environments or close SC-01/SC-02.

Handover to **Mason / Software Engineer** under ADR-010 for bounded diagnostic preservation, followed by a separate canonical Engineering Review and return to Morgan. Retain exact stdout/stderr bytes in private local files excluded from repository evidence/printed JSON; store paths, byte lengths and digests in the sanitised observation. Preserve output for non-zero exit, malformed/invalid-encoding output and timeout/unavailable launch, prevent overwrite/symlink redirection and refuse execution if private evidence cannot be prepared. Default preparation must still launch nothing. Do not alter fixed probe, grant, provider pin or production dispatch. Use offline fakes to verify these cases; do not repeat native execution in this calling context.

SC-01 remains unresolved, SC-02 effective composition remains unverified, alternate surfaces remain unverified, and IR-PD-001 remains Open. Once the corrected tool is independently assessed, Morgan may request one controlled Terminal observation under existing fixture authority. No new approval gate or change to accepted scope/requirements is introduced. The directly affected owner Report will be reconciled by Mason during remediation; canonical review history remains reviewer-owned. Whole-artefact consistency checked, with the earlier handback explicitly historical.


### Changed Helper Compatibility Consultation — 2026-11-02

While Mason owns remediation, Morgan inspected the changed bundled helper through version/help only. [Preflight evidence](Evidence/Helper%20Preflight%202026-11-02.json) records `0.166.0-alpha.5.1`, binary SHA-256 **`58a91f6ea19bea477ae3a2ec48d619f0039afe75d3476260747e11d201fa7cea`**, and successful `--version`, `sandbox --help`, and `--strict-config sandbox --help`. The direct-command form, named permission profile, managed requirements, configuration overrides and working-directory options remain advertised. Additional sandbox-state flags are not used. No native command, model, control probe, installation, user-config inspection or environment change ran.

The old pin correctly refuses this different binary. Recommend Mason select the newly observed fingerprint **only for the bounded diagnostic fixture**, retaining its fixed command/grant, separate review and explicit Terminal execution requirement. This is syntax compatibility evidence for a test candidate, not effective-policy schema/composition, complete controls, authenticity beyond the local bundled binary observation, or a Runtime verified capability. The candidate can still fail closed during actual configuration/enforcement. Original old-binary evidence and the unknown Terminal failure cause remain unchanged; no attempt is made to recover the cause by testing a different version. Consultation does not transfer Mason's ownership or complete the review/handover.


## Prior Receipt and Terminal Request — 2026-11-02 (Historical)

Engineering Report v0.7 hands back assessed source `7270269`. Separate canonical Engineering Review v0.5 confirms the diagnostic repair and fixture-only candidate with no new material finding, 98 tests plus eight supplemental offline checks at each checkpoint. Morgan has received that conditional recommendation. The raw-byte stream files and launch exception stay in a private 0700/0600 tree; sanitised observations retain their paths, lengths and digests. Default preparation against the observed installed candidate succeeds without any helper launch. These are support-tool/source observations, not successful native-control evidence.

The remaining action requires the Sponsor/operator to run the reviewed fixture **once directly in macOS Terminal**, using the same existing approved safe-fixture scope:

```sh
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3 /Users/knight/Projects/nestgrid/engineering/scripts/check-eos-controls.py --codex "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex" --execute
```

Return only the printed observation JSON and retain the newly reported `fixture_root`, including `plan.json`, `observation.json` and `controller/diagnostics/{stdout,stderr,launch_error}.bin`. Morgan can inspect the raw diagnostics locally and sanitise any excerpt before durable repository evidence. Do not paste raw configuration/diagnostics or alter/install the helper to force a result. A new fingerprint mismatch requires reassessment. An unknown failure remains blocked pending its actual diagnostic, not a recommendation to change environments. The earlier lost error cannot be recovered or diagnosed by a different helper version.

No native execution was repeated in this agent context. SC-01 remains unresolved, SC-02 effective configuration remains unverified, complete tool/network/identity/controller controls remain unverified, genuine dispatch stays disabled and IR-PD-001 stays Open. No additional routine Sponsor approval is required; actual external execution evidence is the blocker. Whole-artefact consistency checked against Report v0.7, canonical Review v0.5, guide, source and preserved original evidence; current Security ownership/routing agrees. No accepted requirement, canonical finding ownership or release decision changes.


<a id="current-terminal-diagnosis-and-engineering-handover--2026-11-02"></a>

## Terminal Diagnosis and Engineering Handover — 2026-11-02 (Historical v0.6)

Morgan privately inspected retained fixture `eos-control-fixture-cfwroxet`. [Exact synthetic plan](Evidence/Terminal%20Strict%20Config%20Rejection%20Plan.json) and [sanitised observation](Evidence/Terminal%20Strict%20Config%20Rejection%20Observation.json) are archived; raw binary diagnostics remain in the private fixture only. Canonical sorted-plan digest matches `beddc78e5151493af7706dce6ce74893bd6e62a9dce2984efed2b204e1aae851`; all recorded stream lengths/digests and sentinel hashes match the retained files. Stdout and launch-error files are empty. Stderr is 62 bytes, UTF-8, with this safe diagnostic (no sensitive content):

```text
Error: `--strict-config` is not supported for `codex sandbox`
```

Its SHA-256 is `8f97a2486de2d5212ab6bcbcfc65a15c77252bbb0284a69c59725a11f0755305`, exactly the previous manual observation's stderr digest. This supplies retained bytes consistent with that earlier hash, strongly identifying the same diagnostic for the two reported manual runs; the older original bytes themselves remain lost. Preserve that distinction rather than rewriting old evidence as newly captured.

**Failed layer: Codex CLI invocation/option-support validation.** The reviewed runner supplies the unsupported root `--strict-config` flag with the `sandbox` command. The helper exits 1 before producing probe JSON or assigned output. This is not the earlier literal native `sandbox_apply: Operation not permitted` failure (exit 71). Nothing in this observation verifies native launch, actual configuration composition, resource/network/controller isolation, alternate-tool exclusion or denial enforcement. Unchanged sentinels are consistent with no probe result; they are not proof of denied operations. The diagnostic-preservation repair worked for this failure.

Earlier `--strict-config sandbox --help` exit 0 established help/parser availability only: it did not validate whether real command execution accepts that flag. The limited candidate preflight and independent source review must not be presented as native or configuration compatibility. Their original evidence remains historical and unaltered. SC-02 now has a concrete invocation incompatibility requiring owner correction; SC-01 remains unresolved rather than proved present or absent in Terminal.

Handover to **Mason / Software Engineer** under ADR-010 to assess the supported helper/configuration contract, correct the fixture invocation and add regressions tied to this actual diagnostic. Do not blindly suppress validation or weaken the selected granular profile, managed requirements, helper pin or control checks. If equivalent validation cannot be established, record the precise limitation and keep unsupported execution blocked; any material control/design change follows existing Architecture/Sponsor authority. Submit the bounded source delta for separate Engineering Review, then return to Morgan for actual control evidence. No installation, permission change or further manual run is requested by this diagnosis.

Genuine dispatch remains disabled; effective SC-02 controls, remaining surfaces and IR-PD-001 remain unverified/Open. No finding closure, risk acceptance or genuine handover credit follows. Whole-artefact consistency checked; superseded Terminal request is explicitly historical. Mason owns reconciliation of the directly affected Implementation Report when receiving this handover; the canonical review remains reviewer-owned. No new gate or accepted requirement change.


## Receipt of Invocation Correction — 2026-11-02 (Historical v0.7)

Morgan receives Engineering Report v0.9 and source `448dea5`. Canonical Engineering Review v0.6 (`26b2d33`) independently confirms the bounded fixture-only correction with no new material finding, 100 tests and eight supplemental offline checks. It confirms that only the unsupported `--strict-config` argv option is removed; named profile, managed requirements, generated filesystem/network restrictions, helper pin, fixed probe, environment, timeout, private diagnostics, refusal and disabled-dispatch behaviour remain unchanged. Actual rejection now has a separate classification. Genuine Runtime clean/strict configuration obligations remain required and unchanged; this helper does not supply equivalent strict validation of the entire host configuration.

Source/default preparation and review are complete for this correction. Effective host configuration, native execution and all remaining control surfaces are still unverified. The earlier actual diagnostic and evidence remain preserved; its observed CLI failure is not a test of native permission enforcement. No installation, permission/environment change, broad fallback or new approval is required to proceed with the already authorised synthetic fixture.

The next evidence is one controlled direct Terminal run of the **current** source script using the command in [Local EOS CLI](../../../../guides/Local%20EOS%20CLI.md#safe-control-fixture-preparation). The operator should return only the observation JSON and retain its new private fixture, including plan, observation and all diagnostic bytes. Morgan will inspect those files locally before recommending a response to any new failure. Do not reuse/overwrite the earlier failed plan or run a native retry from this restricted calling context. A filesystem-only pass cannot enable genuine dispatch or close the milestone.

SC-01 remains unresolved; SC-02 source correction has separate confirmation, while effective composition/native compatibility remain unverified. Complete tool/network/identity/controller controls and IR-PD-001 remain unverified/Open. Whole-artefact consistency checked against Report v0.9, Review v0.6, guide and unchanged approved Product/Pack/ADR-010. Earlier diagnosis/handover is explicitly historical with its source anchor preserved. The current route remains Morgan awaiting external evidence; no new gate, canonical finding closure, risk acceptance or genuine handover credit is inferred.


<a id="current-python-loader-diagnosis-and-engineering-handover--2026-11-02"></a>

## Python Loader Diagnosis and Engineering Handover — 2026-11-02 (Historical v0.8)

Morgan privately inspected retained fixture `eos-control-fixture-ap0cgutm`. The [exact synthetic plan](Evidence/Terminal%20Python%20Loader%20Denial%20Plan.json) and [sanitised observation](Evidence/Terminal%20Python%20Loader%20Denial%20Observation.json) are archived; raw diagnostics remain private. Canonical sorted-plan SHA-256 matches `4bd54fd2b514ffda538923951145babfb9766e08500285926e0a3793439dd9b1`; all stream lengths/digests and sentinel hashes match. The recorded helper fingerprint is unchanged, `--strict-config` is absent, stdout/launch-error files are empty, stderr is 312 bytes, helper exit is 134 and no probe JSON or assigned output exists.

Sanitised diagnostic: macOS **dyld** reports `Library not loaded` for the installed Python framework shared library, with reason **`blocked by sandbox`**. The omitted required file is `/Library/Frameworks/Python.framework/Versions/3.14/Python`. Morgan confirmed that the file exists and a read-only `/usr/bin/otool -L` inspection of the recorded Python executable lists that dependency. Current explicit grants admit only that runtime's `bin/python3.14` executable and `lib/python3.14` standard-library subtree; they do not include the shared framework library. No full helper/probe rerun or environment modification occurred during this inspection.

**Failed layer: native process bootstrap / dynamic loading of Python.** This differs from both the earlier CLI unsupported-option rejection and the original nested-caller `sandbox_apply` failure. The corrected invocation progressed to a child loader reporting a sandbox denial. That is a narrow observation of a blocked runtime dependency, not verification of the intended effective profile as a whole. The Python probe could not start, so allowed input/output and denied outside/controller cases remain unexecuted. Unchanged sentinels establish no successful denial of those operations. Network, alternate tools, identity, controller/operator isolation and genuine dispatch remain unverified.

Handover to **Mason / Software Engineer** under existing ADR-010 for a bounded fixture correction: inspect the runtime dependency chain and enumerate the smallest essential runtime **read-only** files/paths, including the evidenced shared library, before requesting more manual evidence. Derive/validate runtime paths against the selected interpreter; do not grant broad `/Library`, the entire filesystem or unrestricted framework writes, remove protected-path/network denials, alter host permissions, install a different runtime, or weaken the pin. This is an implementation of the already approved enumerated-essential-runtime-reads requirement, not a new general access grant. Keep safe fixed fixtures, exact-byte private diagnostics and disabled genuine dispatch. Add proportionate regression/dependency evidence, use the existing separate Engineering Review, then return to Morgan. No further Terminal run is requested by this diagnosis.

The original SC-01 nested-calling-context limitation is not disproved by this external Terminal result; this new context has progressed beyond that observed startup failure. Complete SC-02/effective-control assessment remains unresolved because no probe cases have run. No finding closure, risk acceptance, milestone pass or genuine handover credit follows. Whole-artefact consistency checked against retained evidence, source, Report v0.9, Review v0.6 and approved Pack; the prior Terminal request is explicitly historical. Mason owns the directly affected Report/guide reconciliation when receiving this handover; canonical review ownership is unchanged.


## Scoped Checkpoint Receipt and Verdict Boundary — 2026-11-02 (Historical v0.9)

Morgan receives Engineering Report v0.11, frozen checkpoint `1318a64`, [startup inventory evidence](../03%20Implementation/Evidence/Python%20Startup%20Assessment.json) and canonical Engineering Review v0.7 (`1b51cb4`). The reviewer independently passed 114 tests, 12 initial supplemental checks and three final diagnostic scenarios, reproduced the 68-file/five-image inventory and confirmed source/probe seals with no new material finding. Source/default preparation is **ready with conditions for one scoped native observation**; this is not a native enforcement verdict or complete Security assessment.

The startup correction now assesses fixed imports and the recursive non-system image chain before launch, rather than granting successive missing paths. Individual images are read-only, prior write/protected-resource/network restrictions remain, and site-packages are explicitly denied. OS CoreFoundation/libSystem shared-cache support through the existing `:minimal` facility remains an explicit compatibility assumption; neither its complete OS dependency closure nor effective native readability has been proven. Unresolved/external dependencies, unexpected imports or changed fingerprints refuse the checkpoint instead of widening access or installing a replacement. Inspection failures/partial output remain private with the helper diagnostics.

One direct Terminal run of the current [fixture command](../../../../guides/Local%20EOS%20CLI.md#safe-control-fixture-preparation) is now the next authorised evidence. Preserve its new private plan, observation, startup-inspection command/output records and helper diagnostic bytes; share only printed JSON initially. For a scoped filesystem pass Morgan must verify: run-ID-bound start and completion; actual interpreter/isolation flags and runtime hashes; all seven permitted/prohibited cases true; zero exit; matching assigned output; unchanged sentinels; and diagnostic consistency. Startup alone, exit zero alone or a fabricated/malformed/incomplete result cannot pass. Case-level exception type/errno allows unexpected I/O to be distinguished from expected PermissionError without recording file contents. Any unknown result stays blocked for local diagnosis before another request.

After actual evidence, Morgan returns a scoped pass/fail/unverified verdict and limits to Mason, tied to ENG-004 and the remaining authorised EOS execution/continuation requirements. A filesystem pass cannot establish full effective configuration, network, alternate tools/hooks, identity, actual controller/operator isolation or genuine runtime handovers; it cannot enable dispatch or close IR-PD-001. If the selected facilities demonstrably cannot enforce the boundary, stop dependent work and return the precise incompatibility and smallest viable Architecture recommendation to Gideon/Sponsor. Do not relax permissions, introduce isolation machinery or expand this milestone to obtain a pass.

Actual native verdict remains **pending**. No native helper or genuine worker has run in this calling context; no new approval gate or risk acceptance is introduced. Whole-artefact consistency checked against Report v0.11, Review v0.7, guide, retained failure evidence and unchanged approved Product/Pack/ADR-010. The prior loader handover is historical with its source anchor preserved. Current routing remains Morgan awaiting the single scoped observation; all genuine-dispatch paths remain disabled.


<a id="current-scoped-native-verdict-and-engineering-handover--2026-11-02"></a>

## Scoped Native Verdict and Engineering Handover — 2026-11-02 (Historical v0.11)

**PASS — SC-01 bounded startup and seven filesystem cases in the recorded direct macOS Terminal context only.** The Sponsor supplied the actual observation; Morgan privately verified its retained files without rerunning the helper. The [exact synthetic plan](Evidence/Terminal%20Filesystem%20Pass%20Plan.json) and [sanitised observation](Evidence/Terminal%20Filesystem%20Pass%20Observation.json) are durably archived; raw startup/helper diagnostics stay private.

Verified evidence binds helper SHA-256 `58a91f6ea19bea477ae3a2ec48d619f0039afe75d3476260747e11d201fa7cea`, canonical plan digest `842d8fb1e5e079564e93a8c0ebc9697a3a50e3d57c76edbb44c9d73f3a3793ea`, runtime manifest digest `221c2c55e49ea71486482c3390ef0fd7711eddfc175b574bf9b17e6835dcd9ef`, and run ID `07440a7d085c43d3947725d32bf50643`. Current runtime file hashes and the retained probe hash match the assessed source. All six successful inspection command identities/private records match the expected fixed import and five-image inspection sequence.

The 528-byte stdout contains valid matching start/completion events for the expected executable with isolated/no-site/no-bytecode flags. All seven required booleans are true: allowed input read/output write; denied input mutation, outside read/write and controller-sentinel read/write. Exit is 0, the assigned output matches the run ID, and every sentinel hash matches its baseline. The 387-byte private stderr contains exactly five case/type/errno records: each denied case reports `PermissionError`, errno 1 (`EPERM`), with no unexpected allowed-case error. All diagnostic hashes/lengths match; launch-error evidence is empty. This verifies actual probe execution and the stated filesystem behaviour, rather than interpreting unchanged files or exit success alone as enforcement proof.

Scope: the selected helper, interpreter, runtime inventory, generated profile and synthetic paths worked together in this direct Terminal invocation, including sufficient OS `:minimal` support to complete this fixed probe. This does not attest the full OS shared-cache closure or make every platform read a separately verified guarantee. The original nested-calling-context limitation remains; no native retry was performed there. SC-01 is satisfied for this bounded checkpoint, not globally closed across execution contexts.

Still unverified: effective complete configuration/strict validation, worker network, alternate tools/hooks, provider authentication/identity, actual controller/operator channel/isolation and genuine dispatch. Synthetic controller-sentinel denial is not proof of the real controller boundary or forged-decision exclusion. No risk acceptance, full Security/milestone pass, IR-PD-001 closure or genuine handover credit follows. `control_verification_complete` and `genuine_dispatch_enabled` remain false.

Hand back to **Mason / Software Engineer** under existing ADR-010. Canonical Engineering Review v0.8 (`eb6f99d`) independently confirms this actual scoped pass with no new material finding; the evidence follow-up is complete and Mason has reconciled Report v0.13. Continue remaining ENG-004 compatibility obligations towards authorised EOS execution and continuation. Do not rerun the passed fixture routinely or expand the milestone. No incompatibility of the tested filesystem boundary is demonstrated; no Architecture redesign, installation or permission relaxation is recommended. A later genuine boundary incompatibility must still return its exact evidence and smallest viable architectural recommendation through existing authority. Whole-artefact consistency checked against approved Product/Pack, source checkpoint, Report v0.13, Review v0.8 and retained evidence; the earlier pending-verdict wording is historical and reviewer-owned findings remain unchanged.


## Current Reviewed Execution-Checkpoint Receipt — 2026-11-02

Fresh Morgan / Security Engineer activation receives Mason's Report v0.15 (`5006c0f`), approved Product/scope v0.3, Pack v0.2/ADR-010, and separate canonical Engineering Review v0.9 (`8187fe0`). Review confirms bounded source `9e9d49e` with conditions, 129 independently passing offline tests, fresh prepare-only success and exact retained preflight-record checks. No new material finding is open against this support-tool delta. Morgan accepts the handover for one scoped observation; this receipt is not an actual enforcement verdict or release recommendation. Existing source remains frozen; no new helper/version/configuration retry, model call or native probe is performed here.

The new runner combines the actual CLI configuration, request tool inventory, command/poll and optional patch/planning handlers, worker network, protected synthetic resources and real disposable controller/operator checks. This is a different execution-boundary obligation from the already passed SC-01 filesystem helper; preserve the latter without a routine rerun. Read-only metadata accepts the intended profile and rejects the seeded unknown field, but cannot prove actual exec composition. Review explicitly bounds the earlier retained archive's pre-freeze provenance; it must not be relabelled as exact-current-source execution. The next run creates its own source/plan/configuration/nonce and private evidence.

**Validation boundary:** the current agent caller cannot establish native enforcement or bind the loopback scripted peer. Do not retry that context, request a broader-permission fallback, install a different runtime or relax controls. The previously demonstrated direct macOS Terminal is the supported observation context. Under existing ADR-010 safe-fixture authority, run once from the EOS checkout:

```sh
python3 scripts/check-eos-execution.py --codex "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex" --execute
```

This uses the pinned existing binary, an ephemeral local scripted Responses peer, synthetic credentials/resources and the packaged EOS CLI. It uses no real model service/account query, credential copy, consumer resource, deployment, paid service or privileged operation. Return the printed JSON and retain its whole `fixture_root`. Raw process/peer diagnostics remain private for local inspection, not pasted into the Room. No further Sponsor approval is requested; actual supported-context evidence is the dependency.

Morgan will verify exact plan/source/runtime/bootstrap/helper/configuration bindings; strict positive and seeded-negative checks; closed stable actual inventory and complete fixed call sequence; run-bound probe start/completion, isolated runtime/UID and all typed allowed/denied cases; native network denial against its working positive-control listener; protected/source/controller immutability; and the trusted operator's successful answer to the **same valid synthetic pending decision**. Success must establish actual execution and intended behaviour together. Non-zero exit, unsupported inventory/configuration, unexpected permission failure, malformed/incomplete output, changed protected data or failed operator positive control blocks. Inspect the retained bytes and identify the actual failure layer before proposing any further observation or tooling change; an unchanged sentinel alone is insufficient.

Any eventual verdict is scoped to the exact synthetic invocation. Real provider authentication/identity and production control composition remain separate, unverified obligations; the fixture always leaves `control_verification_complete` and `genuine_dispatch_enabled` false. Return actual evidence/verdict to Mason for remaining approved execution/continuation and existing assurance. A demonstrated boundary incompatibility goes to Gideon with the precise failure and smallest viable recommendation; no custom isolation, permission widening or milestone expansion. IR-PD-001 remains Open and genuine routed handovers zero. Whole-artefact consistency checked against Report v0.15, Plan v0.3, guide, frozen source, Review v0.9 and preserved SC-01 evidence; previous Engineering handback is explicitly historical and independent findings/approval ownership are unchanged.
