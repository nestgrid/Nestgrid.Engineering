# Local EOS Architecture Independent Review

```yaml
title: Local EOS Architecture Independent Review
eos_version: 1.3.0
review_series_id: local-eos-architecture
version: 0.3
status: Focused live Pro execution feasibility and trust-boundary assessment complete; recommendation returned to Gideon for consolidation and Sponsor disposition
owner: Independent Reviewer
produced_by: Review
consumed_by: Solution Architect, Project Sponsor, Security Engineer, Software Engineer, Product Owner
date: 2026-11-09
supersedes: v0.2 current notice and routing; v0.2 bytes preserved below as historical
review_scope: Architecture Recommendation v0.10 "Focused Independent Feasibility Handover" at cbdd5a0bd0fdac75f516d1682b6d0ee6cfad48be; pinned upstream codex 0.167.0-alpha.3.2 at c40729ea5cf8e947481b130c59807273eda2f8e9; retained Plan v0.87-v0.89, v0.98 and Control Verification Assessment v0.39 evidence
review_stage: Architecture Review
review_type: Focused source and retained-evidence feasibility review; the completed offline checker review is out of scope
recommendation: Smallest explicit trust-model and integration change for Sponsor decision (native workspace and login-method restriction from the confirmed binding plus detective subject checks around each run); otherwise build-specific deferral with the reopening condition stated below
next_review_trigger: Sponsor disposition of v0.9/v0.10, a changed pinned build or authentication contract, or verification evidence for the recommended change
related_decisions: PDR-003, PDR-004, ADR-009, ADR-010, TDR-003
related_repositories: engineering
handover_routing:
  next_stage: Architecture consolidation and Sponsor disposition of live Pro execution
  next_role: Solution Architect
  next_profile: Gideon
  next_action: Consolidate this classification and recommendation with v0.9 and Morgan's Security view, disposition IR-LA-003-005, and present one decision to the Project Sponsor. No native operation, sign-in, binding or dispatch follows from this review.
  approval_required: The Sponsor retains decision authority over any trust-model change or deferral. Existing authority applies to changed assurance, authentication, dependencies and integration. No risk acceptance is made or inferred here.
  blockers: Live Pro onboarding and execution hold stands. IR-LA-003 High/Open, IR-LA-004 Medium/Open, IR-LA-005 Low/Open. Native operations, binding and genuine dispatch held; IR-PD-001 Medium/Open; genuine handovers zero.
```

## Current focused feasibility assessment — v0.3

**Classification: the pinned build can preventively enforce the confirmed workspace and login method across initial, reloaded and renewed credentials, but it cannot preventively enforce the confirmed subject within that workspace, and it exposes no per-request identity to EOS. Recommendation: the smallest explicit trust-model and integration change below, for Sponsor decision; if the Sponsor declines it, build-specific deferral with the stated reopening condition.** The Sponsor retains decision authority. This review grants no native, sign-in, binding, dispatch, risk-acceptance or deployment authority.

### Mandate, criteria and independent sequence

Freshly read the Engineering Room, Independent Reviewer Role, Sentinel Profile and Architecture Review workflow (unchanged since `905df12`/`1e866d5`/`0a1db9f`). Criteria were fixed before reading v0.9 reasoning or prior review narrative: Product FR-08 (enforceable boundary, accurate actual operating identity), OR-01 (existing approved account, verified interfaces) and AC-08 (successful actions carry accurate operating identity and scope); Pack v0.2 (trusted harness owns provider authentication; record the actual observed session; unsupported controls fail closed); TDR-003; ADR-010; and the approved v0.8 policy, in particular "credit preventive enforcement only if the exact build applies the allowlist to initial and resumed or renewed credentials" and "recheck the bound identity against the authentication context actually used for execution; changed or uncertain identity stops dependent work".

Inspected the exact public commit `c40729ea5cf8e947481b130c59807273eda2f8e9` ("Release 0.167.0-alpha.3.2") by read-only sparse checkout of `codex-rs/{exec,app-server,app-server-protocol,login,core/src,protocol}`; nothing was built or executed. Retained evidence: Plan v0.87-v0.89 and v0.98, CVA v0.39. The independent assessment was recorded privately before reading Recommendation v0.9 and canonical v0.2. Line references below are to that commit.

### Source trace

| Path | Source-proven behaviour |
| --- | --- |
| Exec startup (`exec/src/lib.rs` 661-667, 1029) | Before starting its own in-process app-server, `codex exec` calls `enforce_login_restrictions` unless workload identity is selected. It rejects `ChatgptAuthTokensRefresh` server requests (2218-2223) and forwards only `AuthRecoveryStarted/Completed` turn notifications, which carry no account or subject (1697-1699). |
| Startup restriction (`login/src/auth/manager.rs` 1397-1500) | Applies only if `forced_login_method` or `forced_chatgpt_workspace_id` is configured. Method mismatch, or a ChatGPT credential whose `chatgpt_account_id` (workspace) is not listed, **logs out**, deleting the profile's stored credentials. No user/subject is compared. |
| Credential selection (`manager.rs` 1572-1700) | Precedence: `CODEX_API_KEY` env (if API mode allowed), then the in-memory ephemeral store, then `CODEX_ACCESS_TOKEN` env, then the persistent file/keyring store. Workspace checks apply to PAT/agent-identity branches and, for managed ChatGPT credentials, through the filter below. |
| Managed reload filter (`manager.rs` 1352-1390, 2995-3027) | Every managed load (startup, `reload`, 401 reload, proactive-refresh reload) passes `validate_auth_restrictions`: wrong method or a workspace outside the allowlist yields no credential (unauthenticated), not a silent switch. |
| 401 recovery (`manager.rs` 2018-2120) | Step 1 reloads from storage only if the stored `account_id` equals the process baseline's; step 2 refreshes. Comparison is workspace-only. |
| Proactive renewal (`manager.rs` 2603-2618, 3343-3384) | `auth()` refreshes near expiry; `refresh_token_with_reason` first runs the same workspace-only guarded reload; if storage changed it adopts the stored credential and skips refresh; a mismatch is a permanent refresh error. |
| Refresh write guard (`manager.rs` 1715-1770) | Persisting refreshed tokens requires the stored credential to be the same login with unchanged refresh/access tokens (`compare_and_save`); refresh cannot overwrite a newer login. |
| Owner tracking (`login/src/auth/change_state.rs` 43-66; `manager.rs` 3036-3095) | Owner = (auth mode, `chatgpt_user_id`, `account_id`, `login_owner_id`). `owner_generation` advances when the cached credential's owner changes **relative to the process's previously cached credential**. The baseline is whatever the process first loaded; EOS's confirmed subject is never an input. |
| Model client (`core/src/client.rs` 765-772, 746-753, 1204-1250, 1826-1858, 1905-1935, 2538-2540) | Auth and routing are resolved from current auth at each request. WebSocket: an owner change resets turn state and **reconnects with the new credential**. HTTP: `stream_responses_http` aborts on owner change only when `expected_auth_owner` is `Some`; the ordinary Responses path passes `None` (2538-2540), so it continues. Only remote compaction passes the owner (`core/src/compact_remote_v2.rs` 308-309). |
| App-server notifications (`app-server/src/account_notifications.rs` 30-40; `request_processors/account_processor.rs` 254-262) | `account/updated` carries only `authMode` and `planType` and is published on explicit login/logout flows, suppressed if the owner changed; account reads are owner-consistent within one read. No identity-bearing signal is emitted for a background reload owner change. |
| Keyring namespace (`login/src/auth/storage.rs` 307-321) | Key is `cli|` + first 16 hex of SHA-256 of the canonical `CODEX_HOME`. A distinct private home isolates the credential from other homes (including the desktop app); any process of the same user using the same home shares it. |

### Concrete wrong-subject scenario

Assumptions (in scope, no hostile actor): one trusted enrolled operator; EOS's dedicated private profile home `H`; the pinned trusted runtime (`a636331e…`, alpha.3.2); an isolated worker that cannot reach `H`, the keyring or the controller; an uncompromised provider. The confirmed binding is subject `A` in workspace `W`, and the private profile is configured with `forced_login_method = chatgpt` and `forced_chatgpt_workspace_id = [W]`. Subject `B` is a different account that the operator legitimately controls and that is also a member of `W`.

1. **Between EOS's final comparison and use.** EOS's launch-time owner-consistent account read reports `A`. Before `codex exec` loads credentials, the operator legitimately reauthenticates `B` in `H` (a native sign-in prompt, or a manual `codex login` with that home). Exec's startup restriction passes (`B ∈ W`), the new process's baseline is `B`, no owner change ever occurs inside it, and every model request runs as `B`. EOS would attribute the run to `A`.
2. **Within a run.** Exec starts as `A`. The operator reauthenticates `B` in `H` mid-run. At the next proactive renewal or 401 recovery the workspace-only reload adopts `B`; `owner_generation` advances; the WebSocket path reconnects as `B` and the HTTP fallback continues as `B`. No identity reaches EOS during the turn.
3. **Cross-workspace variant.** If `B ∉ W`, every managed load filters `B` out: startup logs out (destructively) and in-run reloads leave the process unauthenticated, so requests fail. This is preventive, but destroys the profile's stored credential.

### Responsibility boundary

| EOS owns | Provider owns |
| --- | --- |
| The confirmed binding (subject and workspace) and its protected record; the dedicated private home and therefore the keyring namespace; launch constraints (sanitised environment without `CODEX_API_KEY`, `OPENAI_API_KEY` or `CODEX_ACCESS_TOKEN`, generated strict configuration including the native method and workspace restriction, no other client of `H` during a run, operation lease); effective-control admission; owner-consistent identity checks before launch and after completion; evidence classification, refusal of output acceptance and stopping dependent work on change or uncertainty. | Credential selection precedence; workspace routing resolution; renewal (proactive refresh, 401 reload and refresh); retries and transport fallback; native sign-in and account switching by any client of the same home; the startup logout side effect. |

Native management independently guarantees, regardless of the WebSocket and HTTP branches: the configured method and workspace allowlist on every managed load; reload only within the process baseline's workspace; refresh never overwriting a newer login; owner-consistent account reads. Each compares against the process's own baseline or configured allowlist, never against EOS's confirmed subject.

### Classification of key limits

| Limit | Classification |
| --- | --- |
| Native workspace and method restriction applied to initial, reloaded and renewed managed credentials | **Supported by source; missing evidence** that EOS's generated strict launch effectively loads `forced_login_method` and `forced_chatgpt_workspace_id` (value taken from the confirmed binding) on this build. Preventive only across workspaces. |
| Native stop on an in-run subject change within the allowed workspace | **Demonstrated incompatibility** in source: ordinary paths reconnect or continue under the new owner; only remote compaction aborts. |
| Per-request identity of the actual execution context exposed to EOS | **Stronger guarantee than the integration exposes**: no expected-subject precondition, no identity on turn or recovery notifications. |
| Atomic check-and-use between EOS's comparison and native credential load | **Stronger guarantee than the integration exposes**; EOS's lease cannot cover native storage of the same home. |
| Private single-client app-server composition | **Insufficient**: it removes other clients of that server, but not same-home storage replacement adopted on reload; `account/updated` lacks identity and is not emitted for background owner changes; the v2 surface is the experimental export (Plan v0.87). It does not close the subject gap. |
| A Pro personal workspace admitting exactly one member (which would make the workspace allowlist a subject pin) | **Missing evidence**: provider policy, not shown by source or retained metadata. |

### Continuity with v0.9 (read after the above)

v0.9 correctly identifies that use-time subject continuity cannot be enforced before the model request, including on renewal and retry, and that a private app-server turn has no expected-account precondition. It does not credit the native workspace and method restriction, which the pinned source applies to initial, reloaded and renewed managed credentials, and so bundles a preventable workspace dimension with the non-preventable subject dimension in its deferral condition (IR-LA-004). Canonical v0.2's design confirmation is unaffected; no prior finding is reopened. No duplicate finding exists.

### Recommendation

**Smallest explicit trust-model and integration change (Sponsor decision).** For the initial single-operator Pro use case only:

1. Derive `forced_login_method = chatgpt` and `forced_chatgpt_workspace_id = [W]` from the confirmed binding into the generated private profile configuration, so the provider preventively enforces the workspace and method on initial, reloaded and renewed credentials.
2. Keep `H` dedicated and exclusive to EOS for the duration of a run, under the existing operation lease, with a sanitised environment free of credential variables. The operator rule is explicit: no sign-in or reauthentication against `H` while an EOS run is in progress.
3. Perform owner-consistent subject checks against the confirmed binding immediately before launch and after completion. Any difference or uncertainty classifies the run identity-uncertain: its output is not accepted, dependent work stops, and the existing expectation is preserved for explicit reconciliation.
4. Amend the v0.8 recheck requirement explicitly from "the authentication context actually used for execution" to "preventive workspace and method enforcement plus detective subject checks bracketing each run", because the stronger form is not exposed by this build.

**Residual risk:** a run, or part of one, may execute under a different subject of the same workspace between the two checks; this is detected, not prevented, and provider-side usage may already be attributed to that subject. The exposure is limited to a trusted operator's own legitimate action against the dedicated home. Startup logout on a workspace or method mismatch destroys the profile credential and requires re-onboarding.

**Verification before reliance:** (a) account-free structural evidence that the exact build loads both restrictions from EOS's generated strict configuration; (b) offline tests that launch refuses without a matching confirmed binding, that the environment excludes credential variables, and that a pre/post mismatch or uncertainty refuses output acceptance and stops dependent work; (c) one separately authorised supported-context run showing equal owner-consistent checks before and after. Do not test a mismatched allowlist against stored credentials, because startup would delete them.

**If the Sponsor declines this change:** build-specific deferral. Reopen when a pinned build exposes an expected-subject precondition honoured on every model-request path including renewal and retry, or per-request owner attestation available to EOS, or when provider evidence shows the selected Pro workspace admits exactly one member. Delivery consequence: no live Pro task or real-provider handover; the three genuine executable-routed handovers for IR-PD-001/AC-03 stay blocked; provider-free work continues under ADR-010.

## Current Findings Register

| ID | Severity | Current status | Finding / required response |
| --- | --- | --- | --- |
| IR-LA-001 | High | Resolved — design confirmed | Unchanged from v0.2 (see historical record below). |
| IR-LA-002 | Medium | Resolved — design confirmed | Unchanged from v0.2 (see historical record below). |
| IR-LA-003 | High | Open | On alpha.3.2 the v0.8 requirement to recheck identity against the authentication context actually used for execution cannot be met preventively for the subject within the confirmed workspace: native owner tracking uses the process's own baseline, ordinary request paths continue under a changed owner, and no per-request identity is exposed. Required response: Gideon presents the Sponsor with either the explicit trust-model change above or build-specific deferral; do not claim use-time subject enforcement. |
| IR-LA-004 | Medium | Open | v0.9 bundles workspace and subject in its deferral condition, although the pinned source applies the native workspace and method restriction to initial, reloaded and renewed managed credentials. Required response: separate the two dimensions in the consolidated decision and treat the workspace restriction as a supported preventive control subject to effective-configuration verification. |
| IR-LA-005 | Low | Open | Provider-owned startup enforcement logs out on a workspace or method mismatch, deleting the profile's stored credentials. Required response: the operator recovery path and evidence must expect this; no verification may deliberately trigger it against real credentials. |

### Evidence and limits

| Input at `cbdd5a0` | SHA-256 |
| --- | --- |
| Architecture Recommendation v0.10 | `c77f93fc4fc34982cb224889cba4a79df9025a8ec8fb6f30025b23e149271683` |
| Architecture Pack v0.2 | `37f746a93c4d887cb0ec53d1a6c0773c87f6913048f5866b69a734286f7b78dc` |
| Implementation Plan v0.98 | `3187b32a535374a9d336040a1d891e5de8197aca24244bd3857fe50752feca44` |
| Control Verification Assessment v0.39 | `d4a0c9e24d3f1179b95222ea4284cb900f6d8e6b6868dc3b6e3676a8fe41b0a6` |
| Product Brief v0.3 | `e00269f0488aa37133fb6df260152301dbed3cfc729264af312981be97ad9e6c` |
| TDR-003 | `858dd4d2c0d33c558a9fd33f0c09328470dfaca9d01e8c80331eb6c739fcc81d` |
| ADR-010 | `7516e08ad6113782965cca7091ad945c5024322fb5cc816c5ee6afda9d82a90b` |

Source behaviour is established by reading the pinned commit; it is not runtime observation. Correspondence between the installed `a636331e…` binary and this commit rests on retained Plan v0.87/v0.89 evidence (package metadata and signature), not on reproduction. Hosted sign-in presentation, effective configuration loading and provider workspace membership policy are outside source evidence. No native operation, sign-in, label acquisition, credential or keyring inspection, private controller access, binding, dispatch, implementation or new authentication mode or dependency occurred. The configured shared Git identity does not authenticate performer separation.

### Lifecycle and Engineering Handbook feedback

Lifecycle: the live hold stands pending Sponsor disposition; Mason's provider-free work is unaffected. Handbook feedback: none new; the provider-update feedback recorded in Engineering Review v0.24 already covers external runtimes the product cannot control.

### Whole-artefact consistency

v0.3 alone governs current metadata, assessment, findings and routing to Gideon. The v0.2 notice, confirmation, register and history below are preserved byte-for-byte as historical; their routing has no current authority. No owner artefact is changed by this review.

## Review History

| Version | Date | Review type | Scope / finding changes | Recommendation |
| --- | --- | --- | --- | --- |
| 0.1 | 2026-10-29 | Initial | Pack v0.1 at `32a9604`; IR-LA-001 High/Open and IR-LA-002 Medium/Open; exact record retained below | Revise |
| 0.2 | 2026-10-29 | Separate confirmation | Owner revision `a3cc206`; both findings resolved at design level; no runtime/acceptance evidence or authority added | Proceed to existing Sponsor Architecture Pack approval |
| 0.3 | 2026-11-09 | Focused feasibility and trust-boundary review | Recommendation v0.10 at `cbdd5a0`; pinned alpha.3.2 source at `c40729ea` traced for exec startup, credential selection, managed reload filter, 401 recovery, renewal, refresh write guard, owner tracking, model-client HTTP/WebSocket checks, app-server notifications and keyring namespace; criteria fixed and assessment recorded before v0.9 and v0.2. IR-LA-003 High, IR-LA-004 Medium and IR-LA-005 Low opened; IR-LA-001/002 unchanged. No native or credential activity | Smallest explicit trust-model and integration change for Sponsor decision; otherwise build-specific deferral with reopening condition |

## Historical review — v0.2

The following v0.2 metadata, notice, confirmation, register, history and initial record are preserved byte-for-byte as historical evidence. Their current-state labels and routing have no current authority; v0.3 above governs.

```yaml
title: Local EOS Architecture Independent Review
eos_version: 1.3.0
review_series_id: local-eos-architecture
version: 0.2
status: Design review complete; Pack approved under ADR-010; follow current Engineering review
owner: Independent Reviewer
produced_by: Review
consumed_by: Solution Architect, Product Owner, Software Engineer, Quality Engineer, Security Engineer, Project Sponsor
date: 2026-10-29
supersedes: v0.1 current assessment and recommendation; initial evidence retained as Historical
review_scope: Bounded design confirmation of committed Pack v0.2 and TDR-003 under approved Product v0.3 and ADR-009
review_stage: Architecture Review
review_type: Separate confirming review
recommendation: Design confirmation retained; follow ADR-010 and current Engineering review
next_review_trigger: Material design or authority change; later separately authorised implementation/evidence review through Engineering
related_decisions: PDR-003, PDR-004, ADR-009, ADR-010, TDR-003
related_repositories: engineering
handover_routing:
  next_stage: Bounded effective-control verification under existing Engineering authority
  next_role: Security Engineer
  next_profile: Morgan
  next_action: With Mason, follow Engineering Review v0.3 for supported-control verification, then return evidence to Mason for remaining implementation and separate review.
  approval_required: Pack v0.2 and bounded implementation approved in ADR-010; no routine Sponsor approval. Existing reserved decisions remain.
  blockers: SC-01/SC-02 and effective-tool inventory unverified; genuine dispatch disabled; IR-PD-001 Medium/Open. No remaining material design finding in this review.
```

## Current approval/routing notice — 2026-10-29

Administrative update only: [ADR-010](../../../decisions/ADR-010-approve-eos-pack-and-bounded-engineering.md)
supplied Pack v0.2 approval and bounded implementation authority. Readiness,
conformance and implementation subsequently occurred. Follow
[Engineering Review v0.3](Local%20EOS%20Engineering%20Independent%20Review.md):
IR-LE-001–003 are resolved for assessed source/behaviour; the provider-free first
slice may proceed with conditions. Morgan / Security Engineer, with Mason /
Software Engineer, owns the supported-control verification return under existing
authority. Genuine dispatch remains blocked by SC-01/SC-02 and unverified tool
inventory. IR-PD-001 remains Open; zero genuine handovers. Material design/risk
changes retain the existing Gideon/Sponsor route, with no routine approval cycle.

Review v0.2's design confirmation, findings, source hashes and history are
unchanged. Approval-pending and return statements in that assessment below are
historical to its pre-ADR-010 snapshot; this notice supersedes their routing only.
No new design review, source remediation or control evidence is supplied.

## Historical confirmation — v0.2

**Proceed to the existing Sponsor Architecture Pack approval.** IR-LA-001 and IR-LA-002 are resolved at design level. The selected controls and authority representation are sufficient to implement without leaving a material architectural choice implicit. This confirms design completeness, not installed compatibility, effective enforcement, acceptance or implementation readiness. No risk acceptance or formal deferral is inferred.

Fresh Sentinel / Independent Reviewer activation read current Room, Role, Profile and workflow. Criteria were established from approved Product Brief/scope v0.3 and ADR-009 before inspecting Pack v0.2/TDR-003 or prior review narrative: deterministic authority/configuration (FR-01/02/05, NFR-02/03), enforceable isolation and independent assurance (FR-07/08, OR-01/05), durable recovery, EOS-only distribution, unchanged AC-01–10 and ADR-009's neutral Core/Runtime/Interfaces direction. The current source assessment was recorded before consulting v0.1/IR-LA-001/002 and Product review v0.6 for continuity. No new broad reference assessment was needed.

## Current Findings Register and Confirmation Evidence

| ID | Severity | Current status | Owner disposition / separate reviewer confirmation |
| --- | --- | --- | --- |
| IR-LA-001 | High | Resolved — design confirmed | Gideon agrees and supplies the selected control composition in separately committed Pack v0.2, **First Supported Platform and Control Composition**, **Enrolment, Decision Predicate and Neutral Record Types**, **Permission Boundary and Assurance**, and TDR-003. Reviewer confirms the design below; control effectiveness remains Engineering evidence. |
| IR-LA-002 | Medium | Resolved — design confirmed | Gideon agrees and supplies typed records, binding and actual input mapping in Pack v0.2, **Configuration and Authority Resolution**, **Enrolment, Decision Predicate and Neutral Record Types** and **Representative Current EOS Mapping**. Reviewer confirms deterministic semantics sufficient for this increment; parser/code verification remains Engineering. |

IR-LA-001: the existing local macOS/Codex native Seatbelt **eos-worker** profile is selected. The trusted coordinator/harness retains provider/authentication access; generated worker commands receive default-deny resources, bounded outputs/scratch and no command network. Clean configuration/workspace, closed descriptors and disabled alternate tools/hooks address inherited execution paths. The protected entire instance ledger is accessed directly by trusted operator CLI processes; no worker-callable IPC/approval callback exists. Invoking CLI code from a worker must retain its restriction and fail to open the ledger. Shared UID is explicitly insufficient. This is a concrete design, with unsupported composition blocking live dispatch rather than triggering a permissive fallback.

Bootstrap explicitly trusts the authorised local operator, binds actual OS principal and decision right to hashed supplied Sponsor evidence, and requires local confirmation. No Git-name/default-Sponsor inference is allowed. Decision acceptance checks the bound caller, worker exclusion, pending ID, matching question/authority/configuration/scope, permitted answer and source decision right; atomic consumption rejects replay. This is sufficient within the stated trusted-host/operator threat model, not independent authentication of Sponsor source or remote IAM.

IR-LA-002: versioned typed AuthorityRef/Envelope/Grant/Approval/Request/Result/Evidence records define required fields, enums, unknown/duplicate rejection and Runtime validation. Principal, grant, edge and approval bindings, exact unique current section, whole-file hash, verified revision/sealed snapshot and changed-authority invalidation are explicit. The mapping names actual Product Brief **Approved Direction and Architecture Handover**, PDR-004/ADR-009 **Decision**, and the Pack's current routing, assigning Sentinel a separate performer and review-only grant. These sources and headings exist; they grant documentation/review authority only. Runtime-generated exact hashes are appropriate future capture, not missing design or proof of enrolment. Detailed classes, storage layout and parser tests remain implementation choices within these semantics.

## Evidence, Independence and Limits

Reviewed committed owner revision `a3cc2068c51a5058cc79ab019a0838de1cdb3af4`, following initial review commit `a39ad138e21bb22ab5542fd25949499080563dcd`. Working source matched that revision. Owner remediation is Gideon's; this fresh separate assignment performed no remediation and changes only reviews. The configured shared Git identity does not authenticate cross-session performer separation or runtime isolation. Sponsor approval is neither authored nor inferred.

| Current input | SHA-256 at owner revision |
| --- | --- |
| [Pack v0.2](../artefacts/02%20Architecture/Architecture%20Pack.md) | `ba03d37c0cb62c321ccdb41634d94f036d1103bef5bbdd113ac41651047ebbd5` |
| [TDR-003](../../../decisions/TDR-003-local-eos-runtime-and-provider-boundary.md) | `ca253bcbbf33be75bf1241c1a6a2b2d07d1a0e9a4a5db8bf04e473720c654961` |

Approved Product v0.3 criteria use Brief `91818d213aed97e7c2ccc9858818058925f6e85513ae90849c1f8ffc1e388bda`, scope `879dd197626ba720d99da4cb94bbe613dea6f14892c397164f6fc9075b11af94` and ADR-009 `407be3657d6b46f9f85c0f7dc6172d8766337c4b16d2a2d0b078c36a243946cf`. Initial v0.1 fingerprints below remain unchanged. Version/help inspection is owner-recorded evidence only; no provider run, enforcement probe, credential/consumer access or runtime test occurred in this confirmation. No executable EOS implementation was submitted. External references and prospective Claude mapping are not freshly reverified or claimed compatible.

## Delivery Boundary and Return

The Pack now explicitly sequences a **provider-free context/status first deliverable**, including validated authority/configuration, provenance and durable snapshot, with no worker dispatch or consequential decision acceptance. Full live authorised continuation remains in the same milestone after verified controls. Engineering later verifies effective configuration/version, all enabled surfaces, protected-ledger/forged-decision denial, identity and absence of prohibited effects using safe EOS-owned fixtures under explicit authority. Those are verification obligations for a selected design, not missing design decisions or runtime prerequisites to this Architecture recommendation. Unsupported controls stop dependent dispatch and any material change returns through existing authority.

IR-PD-001 remains **Medium/Open**. Engineering → Independent Reviewer → Quality → Security remains credible prospective coverage, supplies no completed transfers, and preserves AC-03/50% reduction and all other targets. Provider-free sequencing cannot substitute for full milestone acceptance. The Product review v0.7 changes administrative routing only.

Return Pack v0.2, TDR-003, owner dispositions and this review to the **existing Sponsor Pack approval**. No repeat Product/direction approval or new gate is proposed. Engineering readiness/conformance and separate explicit implementation authority remain; no readiness verdict precedes approved Architecture. Parent/owning Roles reconcile Product/source routing after this result; pending-review wording in owner files does not supersede this current canonical conclusion. No Handbook feedback or EOS-wide finding reassessment is required.

Whole-artefact consistency, historical preservation, source fingerprints, local links, whitespace and review-only commit scope are validated before commit. The initial Revise recommendation below is historical and superseded, not a competing current route.

## Review History

| Version | Date | Review type | Scope / finding changes | Recommendation |
| --- | --- | --- | --- | --- |
| 0.1 | 2026-10-29 | Initial | Pack v0.1 at `32a9604`; IR-LA-001 High/Open and IR-LA-002 Medium/Open; exact record retained below | Revise |
| 0.2 | 2026-10-29 | Separate confirmation | Owner revision `a3cc206`; both findings resolved at design level; no runtime/acceptance evidence or authority added | Proceed to existing Sponsor Architecture Pack approval |

**Administrative provenance acknowledgement — 2026-10-29:** inspected owner commit `b4eff7f7827d54fc06e308a9de683e0a1b6464c3`: Pack routing/confirmation acknowledgement, historical finding labels and typo correction; Recommendation/Independence Assessment routing; decision-index Product-approval applicability. Also inspected `7e41bd1888231f54b949ec486482abf82534665d`: the representative mapping is explicitly historical to `a3cc206`, and Recommendation/Independence Assessment refer to the current Product Handover rather than stale v1.2. These are administrative changes, with no substantive contract, schema or control revision. The assessed source remains `a3cc206` and its fingerprints above are preserved. Review v0.2, design finding statuses and recommendation are unchanged; Pack v0.2 remains In Review pending existing Sponsor approval. No new substantive review, runtime evidence, implementation authority or readiness verdict is supplied.

## Historical Initial Review — v0.1

Everything below is the unchanged initial review record apart from heading depth. Its metadata, Open statuses, Revise recommendation, source hashes and then-current routes apply only to v0.1. Exact original is retained in review commit `a39ad13`; the current recommendation and register above supersede it.

```yaml
title: Local EOS Architecture Independent Review
eos_version: 1.3.0
review_series_id: local-eos-architecture
version: 0.1
status: Review complete; owner response pending
owner: Independent Reviewer
produced_by: Review
consumed_by: Solution Architect, Product Owner, Software Engineer, Quality Engineer, Security Engineer, Project Sponsor
date: 2026-10-29
supersedes: None; separate Architecture scope from the canonical Product Definition review
review_scope: Local EOS Architecture Pack v0.1, TDR-003 and Recommendation v0.4 under ADR-009
review_stage: Architecture Review
review_type: Initial
recommendation: Revise
next_review_trigger: Separately committed owner response to IR-LA-001 and IR-LA-002, or explicit Sponsor disposition
related_decisions: PDR-003, PDR-004, ADR-009, TDR-003
related_repositories: engineering
handover_routing:
  next_stage: Architecture feedback and revision
  next_role: Solution Architect
  next_profile: Gideon
  next_action: Disposition the two findings and revise the bounded Pack; return for separate confirmation and the existing Sponsor Pack approval.
  approval_required: Existing Sponsor Architecture Pack approval and explicit implementation authority remain pending; Engineering readiness remains required.
  blockers: IR-LA-001 High/Open; IR-LA-002 Medium/Open; no implementation authority.
```

### Mandate and Criteria Established First

Fresh Sentinel / Independent Reviewer activation read Engineering Room, Role, Profile, ENGINEERING-CONTEXT 1.3.0, New Product, Architecture Review, Engineering Stage and the handover process. This is a genuinely separate documentation assurance pass. The reviewer performed no Architecture remediation. No executable EOS code exists in the submitted source snapshot; none is authorised by ADR-009. No provider invocation, runtime/permission probe, consumer access, credential inspection or external messaging was performed.

The following criteria were established from approved Product Brief/scope v0.3 and ADR-009 **before inspecting the Pack/TDR/current Recommendation**. Previous Product/EOS review documents were excluded from initial judgement. Owner references to earlier findings in Product/Architecture sources were treated as claims, not evaluation criteria.

| Criterion | Approved basis | Architecture question |
| --- | --- | --- |
| Correct authority and configuration | FR-01/02/05, NFR-02/03, AC-01/05 | Are current inputs, permitted overrides, supported authority format, trusted approval capture and stale/conflicting authority handling deterministic enough to implement? |
| Enforceable control and assurance | FR-07/08, OR-01/05, AC-07/08 | Is there a supported technical design for worker permissions, controller protection, operating identity and a separate reviewer, rather than instructions or self-approval? |
| Durable continuation | FR-03/04, NFR-01, OR-03/04, AC-03/04 | Are intent, attempt, outcome, uncertainty, cancellation, eligibility and atomic handover/recovery coherent without blind replay? |
| Small independent product | FR-09/10, NFR-04/05/07, OR-02/06/07, AC-09/10 | Is the CLI/application/distribution/support design self-contained, understandable and independent of consumer resources? |
| Real delivery and measurement | FR-06, NFR-06, AC-02/03/06/10 | Do actual prospective obligations support three eligible transfers without fabricated work, while preserving policy, effort and acceptance targets? |
| Approved architecture direction | ADR-009 | Are Core/Runtime/Interfaces, CLI first, Python/SQLite, all ten neutral contract concerns, Codex first/Claude Code next and the confirmed bounded unclebob/swarm-forge assessment represented? |

This gate assesses implementability of the design. It does **not** require implemented controls, three completed transfers, a working second adapter or runtime acceptance results now. Later verification is an Engineering obligation within separately granted authority, not an additional approval gate.

### Overall Assessment

**Revise before recommending approval of the complete continuation design.** The logical boundaries, technology decision, small application shape, recovery invariants, contract coverage and prospective assurance work are credible. Two decisions remain insufficiently specified for Engineering to implement without inventing material authority/security behaviour: the actual supported control and operator enrolment boundary, and the machine representation that binds approval evidence to allowed work.

This is a design completeness finding, not a claim that Codex cannot enforce the requirements. A fail-closed future experiment limits exposure but does not choose the missing architecture. No runtime proof is requested to resolve this review. A concise documented mapping/schema and explicit owner disposition are sufficient inputs for a separate confirming review.

The Sponsor may consider an explicitly bounded **provider-free context/status first slice** through the existing Pack/implementation-authority decision and Engineering readiness. It must not dispatch workers, accept consequential decisions or claim live continuation acceptance. Live continuation remains part of the same approved Product milestone; first-slice sequencing neither removes its obligations nor creates another gate. This review grants no implementation permission.

### Reviewed Snapshots and Evidence

Architecture source commit: `32a960469373c6a405f6fb369e41a14fdca47e7a` (`[Architecture] Define local EOS boundaries and neutral execution contract`). Pack v0.1 In Review, TDR-003, Recommendation v0.4 and ADR-009 matched that commit byte-for-byte during assessment. Later decision-index formatting commit `f5ce888c9594d7c3efbb4c83015254e869af969f` changed none of these inputs. No later owner draft/remediation is assessed here.

| Input | Version / snapshot | SHA-256 |
| --- | --- | --- |
| [Architecture Pack](../artefacts/02%20Architecture/Architecture%20Pack.md) | v0.1 at `32a9604` | `e9fbc9d7305cbae6524be74df091cda5808f3900023b7553d3d89d49d1c1b88b` |
| [TDR-003](../../../decisions/TDR-003-local-eos-runtime-and-provider-boundary.md) | Architecture Execute decision at `32a9604` | `63a85417c6fad497105875201d04201bc77f2af8042660be7b1ae8bbed72e4a8` |
| [Architecture Recommendation](../artefacts/02%20Architecture/Architecture%20Recommendation.md) | v0.4 at `32a9604`; v0.3 direction approved | `ee51321e90d80b5868b014c8fd6249f6015a23ba31e3b7af9ad53a66e61b85c2` |
| [ADR-009](../../../decisions/ADR-009-approve-local-eos-architecture-execution.md) | Accepted, Execute only, at `32a9604` | `407be3657d6b46f9f85c0f7dc6172d8766337c4b16d2a2d0b078c36a243946cf` |
| [Product Brief](../../../artefacts/01%20Discovery/Product%20Brief.md) | Approved v0.3 at `32a9604`; initial criteria | `a712331e592c3f6e7a80478bd0599069b199e2abb1bcc12665d0cc2520642ddf` |
| [Scope](../artefacts/01%20Discovery/Pilot%20Scope.md) | Approved v0.3 at `32a9604`; initial criteria | `66682fdc2918f33e5083f1e371b95f757adb02b437c34eb2603137b398a1df3d` |
| Product Brief concurrent administrative snapshot | v0.3; routing applicability only | `91818d213aed97e7c2ccc9858818058925f6e85513ae90849c1f8ffc1e388bda` |
| Scope concurrent administrative snapshot | v0.3; prospective Product owner coverage response | `879dd197626ba720d99da4cb94bbe613dea6f14892c397164f6fc9075b11af94` |
| [Architecture Handover](../../../artefacts/01%20Discovery/Architecture%20Handover.md) concurrent administrative snapshot | v1.3; ADR-009 route | `5395a0e9f63e4d46de6e6a39a83f3a4caf9b168dbfd60d7cb27aa59c864e5c37` |

Concurrent Product snapshots were read for current routing and the prospective owner response only; they do not replace the committed Product requirements used to establish criteria or any earlier review fingerprint. Their content was initially identified by hash while uncommitted, then confirmed in Product commit `39e4beee1981fc9e296ec9b5a9ff861cdea40690` (`[Product] Reconcile Architecture Execute authority and genuine coverage response`). This later commit is provenance for the administrative inputs, not the Architecture source commit.

Additional source evidence: current Room/Role/workflows; `scripts/check-markdown-links.py` and `.github/workflows/markdown-validation.yml`; submitted Repository Independence Assessment v0.2 for distribution design limits. The existing checker is a reusable measurable policy, not a semantic/authority validator. Repository inspection found no submitted `src/` or `tests/` runtime tree. Historical consumer evidence was not used to prove this design.

Primary documentation/source was inspected read-only on 2026-10-29. These are mutable documentation snapshots, not installed-version or observed-runtime proof:

- [Codex non-interactive execution](https://learn.chatgpt.com/docs/non-interactive-mode) supports the proposed subprocess/event/result direction. [Codex permissions](https://learn.chatgpt.com/docs/permissions) separates command enforcement from other tool/service controls and describes profile/configuration interactions; this supports the need for an explicit effective control mapping.
- [Claude programmatic execution](https://code.claude.com/docs/en/headless), [sandboxing](https://code.claude.com/docs/en/sandboxing) and [CLI reference](https://code.claude.com/docs/en/cli-reference) support prospective structured invocation and exact-session reuse, with separate tool permissions and startup/authentication limitations. No Claude installation, entitlement or invocation was inspected.
- Sponsor-confirmed [SwarmForge README](https://github.com/unclebob/swarm-forge/blob/main/README.md), [launcher](https://github.com/unclebob/swarm-forge/blob/main/swarmforge/scripts/swarmforge.bb), [handoff protocol](https://github.com/unclebob/swarm-forge/blob/main/swarmforge/handoff-protocol.md) and [board](https://github.com/unclebob/swarm-forge/blob/main/swarmforge/scripts/pack_board.bb) support bounded pattern assessment. The launcher includes permissive launch flags and project-trust writes; rejecting those is appropriate. No source was incorporated, installed or executed. Mutable references limit reproducibility; they are not an adoption dependency or an additional blocker.

### Current Findings Register

| ID | Severity | Finding | Impact / required response | Owner Role | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| IR-LA-001 | High | Required worker/controller and trusted-operator separation has no selected supported control mapping | Specify the supported platform/profile and effective tool/process boundaries, plus concrete enrolment/principal binding and operator-channel isolation. Resolve or explicitly disposition before approval depends on live continuation. Runtime verification remains later. | Solution Architect, with Security/Engineering input; Sponsor for reserved changes or risk disposition | Open | Pack lines 46, 60, 74, 83, 87, 91–98; Recommendation lines 71–75; TDR-003 lines 29–36 |
| IR-LA-002 | Medium | Authority envelope and approval/grant binding are semantic descriptions without a deterministic machine schema | Specify the minimum versioned representation and validation/reconciliation rules, mapped to real current metadata and decision sections, so Engineering need not invent authority semantics. | Solution Architect | Open | Pack lines 44–48, 56–64, 83–87; Recommendation lines 60–67 |

#### IR-LA-001 — Supported enforcement and trusted approval capture

The Pack correctly requires controller files/state/configuration outside worker write access, closed inherited control descriptors, an inaccessible decision channel, verified grants and no escalation. It also correctly states that a shared UID, a worktree or a fresh session is insufficient. However, it does not select the mechanism that makes these claims implementable. “Supported effective permission policy” and “keep operator IPC outside worker access” leave open the actual protection against worker commands invoking the controller as the same account, contacting its operator interface, or forging enrolment. The operator who establishes the initial binding is itself described as authorised, without specifying the concrete trusted entry and how that authorisation is bound to Sponsor evidence and subsequent command identity.

The official permission documentation distinguishes command controls from MCP/connector/browser/computer/service paths. A command profile therefore cannot by itself substantiate the entire boundary. The missing mapping matters even though all live dispatch is correctly conditional on later verification: failed Engineering compatibility would otherwise require a new architectural choice rather than verification of a chosen design.

**Required owner response:** document one supported initial platform and effective profile/control composition, including loading precedence and inherited tool/startup exclusions; identify what process holds provider/auth access and how worker commands are separated; define protected controller/approval paths and operator transport/access checks; state the initial trusted enrolment/principal-binding procedure and rejection of worker-originated/replayed control requests. Equivalent concise architecture guidance is sufficient; no flags catalogue, new identity service or custom isolation programme is requested. If supported facilities cannot supply a required control, exclude the affected action and route any material change/risk decision to the Sponsor. Engineering subsequently verifies the selected design with the already-required safe fixtures before genuine dispatch.

#### IR-LA-002 — Deterministic authority representation

The limited YAML reader is a reasonable proportionate choice. Exact input references, hashes and explicit approval evidence are also sound. But the Pack has no concrete versioned envelope/approval/grant record shape connecting those elements: required keys/types, identity and authority-reference binding, scope of the approved actions/edge, or deterministic section/hash interpretation. Naming a `schema_version` and rejecting unsupported syntax does not define the schema being validated. The Recommendation expressly requires the exact admissible representation and reconciliation procedure before Engineering.

**Required owner response:** supply a small normative schema or field table with a representative current EOS input mapping. Define approval/principal/grant references, revision/section selection and hashing, required/unknown/duplicate-field behaviour, agreement with current routing and invalidation/re-enrolment when relevant authority changes. Preserve Markdown as semantic authority and keep operator-confirmed configuration distinct from permission to approve a gate. Detailed parser code, database DDL and a general YAML engine are unnecessary. This is an existing Architecture deliverable, not a new universal artefact or gate.

### Contract, Implementability and Coverage Assessment

| Area | Assessment of submitted v0.1 |
| --- | --- |
| Core / Runtime / Interfaces | Clear inward dependency rule, one package/CLI, no unjustified services or CAP modules. Python/SQLite exception is traceable to ADR-009/TDR-003; support-floor verification belongs to Engineering. |
| Invocation, events, capabilities | Work/attempt IDs, structured requests/results, controller sequencing, capability states/evidence and malformed/unknown event handling cover ADR-009. Non-Codex fixtures are appropriate; no second adapter is required now. |
| Identity and permissions | Identity dimensions are honest about unknowns. Contract fields exist; binding them to actual enforceable grants/trusted approval remains IR-LA-001/002. |
| Cancellation and session continuation | Requested/confirmed/unknown cancellation, possible surviving effects, exact-session revalidation and fresh cross-provider context avoid false rollback or transport-as-authority claims. |
| Evidence and failure | Runtime validation rather than exit-zero success, pinned evidence, normalised failures, bounded pre-dispatch retry and uncertain-effect reconciliation are coherent. |
| Recovery and transactions | Single writer/lease, intent before launch, uncertainty in acknowledgement gaps and atomic next-owner publication provide implementable invariants without promising external exactly-once execution. |
| Claude Code, especially review | Prospective mapping covers all contract concerns. Fresh reviewer context and distinct performer remain necessary; changing provider alone proves neither independence nor permission safety. Tool pre-approval is not tool availability restriction; Bash sandbox does not cover built-in file/web tools or startup processes. Minimal startup can change authentication. These limitations are acknowledged sufficiently for this direction; precise future adapter controls and live compatibility are unverified. |
| Reuse and SwarmForge | Room/Continue semantics, repository policy checker and supported provider facilities are assessed before custom work. Confirmed reference assessment covers launch/configuration, separation, handoffs and operator controls; it rejects bypass/trust patterns and framework adoption. No dependency, reproduction or parallel scheduling is justified. |
| Operations and independent distribution | Neutral defaults/examples, standalone content, sanitised export, schema rejection, stopped backup/rollback and Platform support are proportionate. Packaging, quickstart usability and runtime independence remain future evidence. |
| Prospective three handovers | Engineering → Independent Reviewer → Quality → Security has substantive prospective owner obligations within the existing workflow. It is a credible coverage proposal, subject to safe authorised self-use and genuinely remaining eligible work; it supplies zero completed transfers. |

For coverage, Engineering owes working context/configuration and durable continuation code, tests, neutral fixtures, quickstart and Implementation Report. The Independent Reviewer owes separate code/behaviour/evidence assessment. Quality owes independent acceptance, interruption/recovery and operator validation. Security owes assessment of actual configuration/action boundaries, approval forgery, identity/audit and replay. These are naturally required by the approved capability, not added merely to reach a count. Product's prospective owner response accepts those obligations; each execution owner still owns its actual handover evidence.

A pinned authorised candidate separate from mutable development must be available before runtime-routed assurance transfers can count. Bootstrap/manual work, this Architecture review, consultations, samples and repeated completed assessments count as none. Material findings return to their owner even if that breaks consecutiveness. AC-03 and the 50% coordination-reduction target remain unchanged; unavailable comparison remains unverified. All runtime AC-01–10 results remain prospective, including genuine decisions and operator observations.

### Initial Assessment Record and Independence

The above recommendation, findings and coverage assessment were formed and recorded before opening prior Product/EOS review documents. A concurrent owner message reported similar pre-readiness concerns and future provider-free sequencing after the reviewer's material finding had already been communicated; it is consultation context, not independent proof or remediation. Pack v0.1 remains the reviewed submission. No owner draft, disposition or completed remediation is inferred from that message.

Only after recording that assessment in this file, read the canonical [Product Definition review v0.5](Executable%20EOS%20Product%20Definition%20Independent%20Review.md) and bounded continuity portions of the [EOS-wide review v1.8](../../../reviews/Engineering%20Operating%20System%20Independent%20Review.md). IR-PD-001 is the continuing Product coverage concern, distinct from the two Architecture design findings here. The credible prospective three-transfer response warrants a v0.6 coverage/applicability update in the same Product review, with its ID, Medium severity, Open status, historical evidence and owner disposition preserved. No completion, closure, waiver, acceptance or deferral is inferred. The EOS-wide review retains its own F11/F14/F15 route and all statuses; none is reassessed or changed here. No duplicate Product review or EOS-wide scope is created.

### Owner Dispositions, Lifecycle Feedback and Return

No dispositions, risk acceptance or deferrals are recorded by the reviewer. Gideon owns response and revisions; relevant lifecycle owners supply evidence. Sponsor owns reserved risk/direction decisions and the existing Pack approval. Review findings and later independent confirmation remain separate from remediation and Sponsor approval in both session and commit history.

1. Gideon records owner dispositions and separately commits a bounded revision addressing IR-LA-001/002, or identifies the precise decision needed from the Sponsor. Product's unchanged scope does not need reapproval.
2. A genuinely separate confirming review assesses that pinned revision against the same criteria and updates this canonical series. No runtime/probe is required at Architecture Review; no owner remediation is independently confirmed in this pass.
3. Return the Pack, TDR, current review and owner dispositions to the **existing Sponsor Architecture Pack approval / explicit implementation-authority boundary**, retaining Engineering readiness/conformance. If the Sponsor chooses a provider-free initial slice or accepts/defers a material finding, record that specific boundary and authorised disposition there; do not imply full continuation approval.
4. Within later authorised Engineering, verify supported interfaces/effective controls using safe EOS fixtures before any dependent live dispatch; stop unsupported actions or material forecast/direction changes through existing authority. Continue to measure genuine remaining transfers and preserve incomplete targets.

No EOS-wide finding reassessment, consumer work or Handbook change is proposed. This review adds no Role, gate, runtime proof prerequisite or documentation programme.

### Whole-Artefact Consistency and Validation

Checked current metadata, source versions/hashes, findings, ownership, recommendation, evidence limits and return route as one artefact. The source Pack remains v0.1 In Review and is not represented as approved. Product v0.6 carries only current applicability/routing and prospective coverage reassessment; historical sections and review history remain preserved. Local Markdown links and review-file whitespace are checked before commit. Only these two reviewer-owned files belong to the review commit; source remediation and any later confirming pass remain separate.

### Review History

| Version | Date | Review Type | Scope / evidence | Finding changes | Recommendation |
| --- | --- | --- | --- | --- | --- |
| 0.1 | 2026-10-29 | Initial | Separate ADR-009 Architecture review of frozen `32a9604` Pack v0.1/TDR-003/Recommendation v0.4; approved Product criteria established first; concurrent Product routing distinguished by hashes | IR-LA-001 High/Open and IR-LA-002 Medium/Open; prospective three-transfer coverage credible, no completion evidence | Revise; return through owner response and existing Sponsor Pack approval |

### Overall Recommendation

**Revise.** Preserve the accepted direction and complete the two bounded architecture definitions. Return owner dispositions and a separately assessed revision at the existing Sponsor approval boundary. Provider-free sequencing can be considered there; implementation, live continuation and runtime acceptance are not authorised or established by this review.
