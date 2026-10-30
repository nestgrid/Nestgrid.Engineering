# Local EOS Engineering Independent Review

```yaml
title: Local EOS Engineering Independent Review
eos_version: 1.3.0
review_series_id: local-eos-engineering
version: 0.4
status: Bounded fixture-runner review complete; genuine dispatch blocked
owner: Independent Reviewer
produced_by: Review
consumed_by: Software Engineer, Quality Engineer, Security Engineer, Solution Architect, Project Sponsor
date: 2026-10-30
supersedes: v0.3 current assessment and routing; earlier assessments retained as Historical
review_scope: Fixture runner at c3e5871 plus adapter relocation/import-only delta at 5133aa0 under Security feedback 4acb773
review_stage: Bounded Engineering Review
review_type: Bounded follow-up
recommendation: Proceed with bounded handback to Security; retain first-slice conditions and disabled genuine dispatch
next_review_trigger: Material runner change or supported-control evidence and remaining implementation
related_decisions: PDR-003, PDR-004, ADR-010, TDR-003
handover_routing:
  next_stage: Engineering acknowledgement and tool handback to Security
  next_role: Software Engineer
  next_profile: Mason
  next_action: Acknowledge this confirming result and update owner routing separately; hand the assessed tool to Morgan / Security Engineer with Mason for supported-context verification under existing authority. Do not repeat native execution here or enable genuine dispatch.
  approval_required: ADR-010 supplies bounded authority; no routine Sponsor approval. Existing reserved decisions apply to material design change or unresolved risk acceptance.
  blockers: SC-01 native-context blocker unchanged; SC-02 syntax clarified, effective policy/tool inventory unverified; genuine dispatch disabled. IR-PD-001 Medium/Open; zero genuine executable-routed handovers.
```

## Current bounded assessment — v0.4

**No new material source finding. Proceed with the bounded tool handback.**
IR-LE-001–003 remain Resolved; delivered first-slice conditions remain in force.
This review supplies the confirmation Mason needs before handback to Morgan;
it adds no approval gate and establishes no native enforcement or milestone pass.

Fresh Sentinel / Independent Reviewer assessment established current Room,
Role/Profile, Engineering Stage workflow, approved Product v0.3, Pack v0.2,
TDR-003 and ADR-010 criteria before source or prior-review inspection. Applied
Security feedback `4acb773` to the bounded runner, script, tests and guide/report
at `c3e5871`, assessed at clean HEAD **`5133aa00febde292aa6f96adf165724a99f8832f`**.
The latter is a 100% file relocation to
`src/eos/runtime/adapters/codex_control_fixture.py` plus script/test imports only:
provider flags and pin now terminate at the adapter boundary; behaviour is unchanged.
Current assessment was recorded before consulting v0.3 for continuity. No source,
test, configuration or owner-evidence remediation was performed by this reviewer.

- Default CLI preparation hashes the pinned helper and creates private synthetic
  files/plan without starting a helper or model. Only explicit `--execute` selects
  the fixed filesystem probe; future use requires a supported approved context.
- Pre-launch checks bind canonical private root, no fixture symlinks, fixed argv,
  minimal environment, helper/probe hashes and neutral sentinel baselines. Launch
  uses no shell, one bounded attempt and no fallback. Native refusal, timeout,
  unavailable launch, malformed/false output, non-zero exit or changed sentinels
  cannot pass; successful output also requires the expected assigned file.
- Results expose sanitised classifications/digests, retain unverified surfaces,
  and keep complete-control verification and genuine dispatch false even for all
  filesystem cases passing. The tool imports no application dispatcher or ledger;
  production composition does not import it. Existing Codex `invoke` still
  unconditionally refuses genuine dispatch. Fixture output mints no capability,
  approval, independent assurance or genuine handover evidence.

## Current findings register

Stable IDs and original severities retained. Mason owns dispositions and fixes;
Sentinel owns reviewer confirmation. v0.3 confirmation is retained; the bounded
v0.4 delta does not alter these fixes. Original observations remain below.

| ID | Severity | Current status | Separate confirmation / evidence limit |
| --- | --- | --- | --- |
| IR-LE-001 | High | Resolved — source/behaviour confirmed | `resume` checks verified attempts and preserves handover-ready; `pause` retains completion. `dispatch` separately refuses any verified attempt for the initiative, including legacy blocked state. Regression completes once, resumes/pauses/reopens state and rejects another invocation; defensive-table regression rejects replay independently of the work-state label. No new assignment or automatic next dispatch is inferred. |
| IR-LE-002 | Medium | Resolved — source/behaviour confirmed | Bootstrap records only an explicitly selected `workflow-choice` right with exact initiative, eligible source-role edges and pinned decision source; omission/legacy binding supplies no implicit right. Both request and answer call `_decision_right`; current snapshot revalidation binds source/configuration, and answer capture recomputes the pending-question hash. Tests reject unbound edge/outside scope without mutation, legacy rights and altered pending scope/edge/options; existing principal/stale-source/hash/atomic-consumption/replay checks pass. Local bootstrap is the declared trust root, not automatic authentication of Sponsor authority or worker containment. |
| IR-LE-003 | Medium | Resolved — delivered CLI behaviour confirmed | String validation precedes mode enumeration. Fresh-process array/object/null/boolean/integer cases return structured `invalid-config`, exit **2**, no traceback/stdout and dispatch false. No provider attempt is enabled. |

## Verification and acceptance limits

Independently reran `PYTHONPATH=src python3 -m unittest discover -s tests -q`:
**90 tests passed**. Thirteen supplemental temporary offline checks passed for
invalid/duplicate/non-finite/trailing JSON, extra fields/cases, boolean schema,
false cases, missing output, altered profile/baselines, unavailable launch and
CLI default preparation. These used a fake helper and injected process results;
no `--execute`, native helper, model, network, credential, consumer or
outside-context probe ran. No Python 3.12 or remote CI result is claimed.

v0.3's 82-test confirmation remains historical evidence below. No full milestone,
release or runtime AC-07 claim follows. AC-03 remains **zero genuine executable-routed
handovers**; comparative savings remain unverified. IR-PD-001 remains **Medium/Open**.
Live controls/policy, operator acceptance, supported-floor/distribution acceptance
and milestone benefit remain incomplete. IR-LA-001/002 stay resolved at design
level only. Filesystem fixture success alone cannot remove these limits.

## Current route and unresolved controls

**Next Role: Software Engineer / Mason**, to acknowledge this confirmation and
update the owner report/routing separately, then hand the assessed tool back to
**Security Engineer / Morgan**, with Mason, under ADR-010. Reviewer-owned routing
here records that exact sequence; this reviewer changes no owner artefact.

SC-01 remains the earlier `sandbox_apply: Operation not permitted` in this calling
context; Security's same-binary preflight supplies no new enforcement result or
host-wide incompatibility proof. SC-02's installed direct `sandbox … -- command`
syntax is clarified by `4acb773`; effective policy/configuration and alternate-tool
exclusion (SC-03) remain unverified. Do not repeat the known native failure here.

Supported-context verification remains bounded to approved safe EOS-owned
fixtures. Keep genuine dispatch disabled even if filesystem cases pass: complete,
version/configuration-bound resource, network, controller/operator and enabled-tool
controls remain prerequisites. Record actual evidence/limits or precise
incompatibility, then return to Mason for remaining implementation and separate
review. Material incompatibility goes to Gideon / Solution Architect and reserved
design/risk decisions to the Project Sponsor through existing authority. No bypass,
permission relaxation, extra approval gate or risk acceptance is inferred.

No new finding or Engineering Handbook feedback; IDs, dispositions and history
are preserved. This manual review/handback earns no runtime handover credit.

## Review history

| Version | Date | Type | Scope / finding change | Recommendation |
| --- | --- | --- | --- | --- |
| 0.1 | 2026-10-29 | Initial | Frozen `51bf60b`; 76 tests independently pass; packaged actual/sample CLI verified; IR-LE-001–003 opened; genuine dispatch remains blocked | Revise |
| 0.2 | 2026-10-29 | Targeted follow-up | Owner delta `bd85d0f`: actual EOS context selects Engineering Report/Sentinel; distinct binding labels and Python-support wording verified; code/tests unchanged; findings and security blocker unchanged | Revise |
| 0.3 | 2026-10-29 | Separate confirmation | Owner remediation `7eafc7d`; 82 local tests independently pass; IR-LE-001–003 resolved at source/behaviour level; controls unchanged, IR-PD-001 Open and zero genuine handovers | Proceed with conditions for provider-free first slice; Morgan with Mason for supported-control verification under ADR-010 |
| 0.4 | 2026-10-30 | Bounded follow-up | Runner `c3e5871` and relocation/import-only `5133aa0` under `4acb773`; 90 tests and 13 supplemental offline checks pass; no new finding; no native execution; existing IDs/statuses retained | Proceed to Mason acknowledgement/owner routing, then Morgan with Mason for supported-context verification; genuine dispatch stays disabled |

## Historical confirmation — v0.3

The following preserves the separate confirmation at `7eafc7d` and its then-current
route/evidence. v0.4 above governs current assessment and routing.

### Confirmation at v0.3

**IR-LE-001–003 are resolved for the assessed source/behaviour.** Proceed with
conditions for the delivered provider-free first slice, including independent
Quality validation of that slice. Native-control success is not a prerequisite
to accepting this first slice. Full milestone acceptance and genuine dispatch
remain blocked; none of the findings is accepted or deferred as risk.

Fresh, separately assigned Sentinel / Independent Reviewer pass: read current
Room, Role and Profile; establish approved Product v0.3, Pack v0.2 and ADR-010
criteria before source inspection. Assess FR-04/NFR-01 completed-work recovery,
FR-05/NFR-02 explicit decision authority and typed configuration/CLI refusal,
while preserving Pack's first-slice/full-milestone distinction. Read current
source, owner remediation and tests, reconcile behaviour and record the current
assessment before consulting the previous canonical Engineering review for
continuity. Engineering Stage workflow retains normal assurance and reserved
decisions; it introduces no routine Sponsor gate.

Reviewed owner commit **`7eafc7d1501fcc3a5e8dbaae497cbb265d147717`** (clean
checkout at assessment), principally `src/eos/runtime/service.py`, context/snapshot
revalidation, `src/eos/core/configuration.py`, CLI and behavioural regressions.
Owner dispositions are in [Implementation Report v0.2](../artefacts/03%20Implementation/Implementation%20Report.md#engineering-review-dispositions--2026-10-29),
committed separately from this confirmation. This reviewer performed no source,
test, configuration or owner-evidence remediation. The separate assignment and
commit establish review provenance; shared Git identity proves no technical
performer isolation.

### Verification at v0.3

Independently ran `PYTHONPATH=src python3 -m unittest discover -s tests -q`:
**82 tests passed** on local **Python 3.14.5 / SQLite 3.50.4**. These are EOS-owned
local tests, including synthetic adapters/state and fresh-process CLI/package
checks. No model invocation, native enforcement probe, consumer or secret access,
external research, deployment or source change occurred. No new Python 3.12 or
remote CI result is claimed.

The adapter still has no provider launch path; shipped Runtime still has no
verified control/policy port. Synthetic injected ports do not establish control
verification, genuine continuation or acceptance. AC-01 retains partial
provider-free evidence; AC-04/05 have corrected synthetic recovery/decision
semantics only. This manual independent review supplies no runtime AC-07 proof.
AC-03 remains **zero genuine executable-routed handovers**, and comparative
savings remain unverified. IR-PD-001 remains **Medium/Open**. Live policy/denial,
operator acceptance, supported-floor/distribution acceptance and full milestone
benefit remain incomplete/unverified. IR-LA-001/002 stay resolved at design level
only; this confirmation does not reopen them or claim effective enforcement.

### Route at v0.3

SC-01 remains the observed native `sandbox_apply: Operation not permitted` in
that calling context; SC-02 remains installed helper/clean-configuration
compatibility unverified. Effective alternate-tool exclusion (checkpoint SC-03)
is also unverified. Unchanged sentinels establish no successful denial and the
checkpoint proves no host-wide incompatibility. These genuine blockers are
unchanged by code-finding closure.

**Morgan / Security Engineer**, with **Mason / Software Engineer**, is the next
responsible participant for the bounded control checkpoint under
[ADR-010](../../../decisions/ADR-010-approve-eos-pack-and-bounded-engineering.md)
and approved Pack v0.2. Use a supported approved execution context and safe
EOS-owned fixtures to establish version/effective-configuration-bound resource,
network, controller/worker-origin decision and enabled-tool controls. Record
actual results and limits; this review performs or schedules no probes.
Return verified evidence or the precise incompatibility to Mason. Mason then
completes remaining controlled implementation and submits separate Engineering
Review before full Quality → Security → Platform obligations. Quality may
validate the accepted provider-free slice within its limits meanwhile.

No routine Sponsor approval is needed to verify the existing design. Keep
genuine dispatch disabled until controls pass. Material design incompatibility
returns to **Gideon / Solution Architect**, and any reserved design/risk decision
to the **Project Sponsor** under existing authority; no bypass, weaker fallback,
implicit risk acceptance or new gate is authorised. Parent/owning Roles reflect
this confirmation in their own report/routing separately. This manual handback
counts as no genuine runtime handover.

No new finding or Engineering Handbook feedback. Prior review snapshots, finding
IDs and evidence are preserved below. Narrow notices in the older Product and
Architecture reviews now cite ADR-010 and this current route; their substantive
assessments/fingerprints remain historical and unchanged.

## Historical assessment — v0.1–v0.2

Everything below preserves the previous canonical v0.2 record, including its
initial evidence, Open statuses and return to Mason. Those statements describe
the earlier snapshots; v0.4 above is the current assessment and routing.

```yaml
title: Local EOS Engineering Independent Review
eos_version: 1.3.0
review_series_id: local-eos-engineering
version: 0.2
status: Review complete; owner response required; genuine dispatch blocked
owner: Independent Reviewer
produced_by: Review
consumed_by: Software Engineer, Quality Engineer, Security Engineer, Solution Architect, Project Sponsor
date: 2026-10-29
review_scope: First-slice code/tests at 51bf60b plus bounded configuration/quickstart delta at bd85d0f
review_stage: Bounded Engineering Review
review_type: Targeted follow-up
recommendation: Revise
next_review_trigger: Separate owner remediation and evidence for the findings below
related_decisions: PDR-003, PDR-004, ADR-010, TDR-003
handover_routing:
  next_stage: Engineering finding disposition and bounded remediation
  next_role: Software Engineer
  next_profile: Mason
  next_action: Disposition IR-LE-001 through IR-LE-003; remediate within existing authority and supply separate confirmation evidence. Retain the security-control blocker.
  approval_required: ADR-010 already authorises bounded work; existing reserved decisions apply, with no new routine approval gate.
  blockers: SC-01/SC-02 effective controls unresolved; genuine dispatch disabled; IR-PD-001 remains Open.
```

## Mandate and criteria established first

Fresh Sentinel / Independent Reviewer assessment under the current Room, Role,
Profile and Engineering Stage workflow, following actual implementation. Criteria
were established from approved Product Brief/scope v0.3, Pack v0.2, ADR-010 and
TDR-003 **before source or previous review findings/narrative were inspected**:

- Explicit EOS-only configuration, precedence/provenance, current routing and
  hashed authority; invalid, ambiguous or changed inputs block dependent work
  (FR-01/02, NFR-02/03, AC-01).
- Core/Runtime/Interfaces dependency separation, neutral contracts and private,
  transactional state; recover owner/result/next action without replaying
  consequential work (FR-04/10, NFR-01, OR-03).
- Decisions remain bound to enrolled principal, scope, workflow and existing
  rights; model/repository assertions cannot approve gates (FR-05/08, NFR-02).
- Provider-free context/snapshot/status is reviewable independently of native
  controls. Unsupported controls refuse genuine dispatch; offline fixtures
  establish only observed semantics, never milestone acceptance (ADR-010,
  Pack's first-slice sequence, AC-03/04/07/08).

Approval/readiness/conformance precede code: ADR-010 and Architecture handover,
readiness/plan `d7c6fd3`, conformance `e0817ff`, implementation `51bf60b`.
No Architecture redesign, external research, consumer access, credential access,
model inference or native-control probe formed part of this review.

## Assessment and evidence

**Revise for the findings below.** The working provider-free slice is established;
the Implementation Report's 76-test statement and bounded delivery claims are
accurate. The offline Codex adapter has **no launch path**. Shipped Runtime
composition has neither a verified control port nor policy-check port; enrolment
and JSON cannot enable dispatch. Automatic next-owner dispatch is explicitly
undelivered. Dormant-runtime defects below are not evidence of a live permission
bypass and do not turn native-control success into a prerequisite for this review.

Inspected all `src/eos` modules, all four test modules/support, root/sample
`eos.json`, neutral sample content, build script, quickstart, CI configuration,
Implementation Plan/Report and archived checkpoint/helper/candidate evidence.
Core stays I/O-free; Interfaces delegates storage/provider work to Runtime.
Tests meaningfully cover stale authority, path/symlink escapes, private state,
unknown database versions, forged/replayed answers, uncertainty and malformed
offline events. Missing cases identified below remain important despite the pass.

Initial local verification at `51bf60b` on Python **3.14.5**, SQLite **3.50.4**:

- `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -B -m unittest discover -s tests -q`:
  **76 passed**, no warnings emitted.
- Built zipapp with `scripts/build-eos.py`; ran it from a temporary directory
  outside the checkout without `PYTHONPATH`, against both actual EOS and the
  shipped neutral sample. Context/start/status/pause/resume/export succeeded
  across fresh processes; status was blocked, dispatch false and attempts empty.
  Existing package tests independently exercised error exit code 2.
- Additional temporary synthetic reproductions established IR-LE-001–003 below.
  Only trusted fake adapters were invoked; no provider process executed.
- Archived helper-command and unapplied-candidate SHA-256 values match the
  checkpoint. Candidate TOML is not effective policy. Python 3.12 compatibility
  and remote CI results remain unverified; configured jobs are not results.

### Targeted configuration follow-up — v0.2

Separately committed owner change `bd85d0f` modifies only root `eos.json` and the
quickstart. Assessed against the existing FR-01/AC-01 current-routing criterion:
the root configuration now selects the Implementation Report handover and adds
its exact source reference, retaining Pack/ADR-010 inputs. The report is hashed
when a new snapshot is resolved. Reviewer/Security bindings use distinct
configured performer labels; these authenticate no person or independent runtime.
Permissions, controls and workflow edges are unchanged. Quickstart now correctly
distinguishes intended Python 3.12 support from actual local 3.14.5 validation.

Fresh CLI processes using disposable private state confirmed actual EOS context
resolves **Independent Reviewer / Sentinel / Bounded Engineering Review**, with
three hashed authority references and `authority_authenticated: false`.
Start/status/export retained blocked state, dispatch false and zero attempts.
This corrects selection of the completed Pack readiness instruction; it does not
perform the review, route an executable handover or change this review's return
to Mason for dispositions. Existing snapshots require normal reconciliation
after the configuration change; none were migrated or overwritten.

Git comparison confirms `src/eos` and `tests` are unchanged from `51bf60b`.
The 76-test result above remains that initial run; this follow-up ran targeted
CLI checks only. No finding remediation is claimed: IR-LE-001–003 remain Open,
and SC-01/SC-02 still block genuine dispatch. No model run or native probe occurred.

## Current findings register

All findings are **Open**, owned for response by **Software Engineer / Mason**.
IDs remain stable for this Engineering review series.

| ID | Severity / applicability | Finding and evidence | Required owner response |
| --- | --- | --- | --- |
| IR-LE-001 | High; dormant runtime, before live wiring | `resume` loses verified handover state. In `src/eos/runtime/service.py:101–113`, only active attempts are considered; a verified attempt is omitted, so `handover-ready` becomes `blocked`. Dispatch accepts blocked work (`:163`). Reproduction using existing `RuntimeStateTests` fixture: dispatch `attempt-1` → verify/route → resume → dispatch `attempt-2` invokes the fake adapter again for the same work; ledger retains first attempt verified and second result-received. The existing duplicate-verification test misses resume/re-dispatch. | Preserve completed work/transfer eligibility through resume and pause/restart; prevent a new consequential attempt for already verified work without an explicitly authorised new work assignment. Add a behavioural regression covering the transition. |
| IR-LE-002 | Medium; dormant decision records, before reliance on approvals | Enrolment records UID/source/initiative but no named decision right (`service.py:76–92`). `request_decision` accepts arbitrary scope/edge, and `decision` checks binding scope against initiative rather than the pending scope/right (`:115–155`). With existing synthetic enrolment, a pending `edge_id=not-an-enrolled-edge`, `scope=outside-enrolled-initiative` is accepted and persisted as a schema-valid Approval. It grants no dispatch today, but cannot safely be consumed as authorised decision evidence. | Bind supported decision rights, edge and question scope to explicit enrolled authority; reject outside-scope/unbound questions and answers. Test refusal and non-mutation, retaining principal/hash/replay checks. |
| IR-LE-003 | Medium; delivered configuration/CLI | A valid JSON document with `mode: []` reaches set membership before string validation (`src/eos/core/configuration.py:21`) and raises `TypeError`. A fresh CLI context process exits **1**, emits a traceback and no structured validation result; CLI only catches EOSValidationError/OSError/UnicodeError (`src/eos/interfaces/cli.py`). Dispatch stays disabled, but the documented typed-input/error behaviour is incomplete. Existing wrong-type tests omit this field. | Validate the mode type before membership and check comparable input-shape boundaries. Add a fresh-process regression requiring controlled invalid-config JSON/exit 2, no traceback and no attempt creation. |

## Owner dispositions and review integrity

No owner disposition, acceptance or deferral has been supplied for these new
findings. Mason owns remediation/rationale and completion evidence; Security
owns effective-control assessment. Sentinel owns this register and subsequent
independent confirmation. This review changes no source, tests, configuration or
owner evidence and confirms no remediation performed by this reviewer.

## Security blocker and actual acceptance scope

The [Control Checkpoint](../artefacts/03%20Implementation/Evidence/Control%20Checkpoint.json)
records SC-01: nested Seatbelt `sandbox_apply: Operation not permitted` before
fixture execution; SC-02: installed helper/documented clean-config syntax
mismatch. Effective tool inventory is also unverified (checkpoint SC-03).
Unchanged harmless sentinels do **not** establish denial. These are genuine
unresolved controls in the observed calling context, not proof of host-wide
incompatibility, successful isolation or authorised risk acceptance.

Keep genuine dispatch disabled. Security/Engineering may establish supported
controls within existing authority; a material design incompatibility returns
to Gideon/Sponsor through the existing reserved-decision route. No bypass,
additional approval cycle or further native probe is requested by this review.

AC-01 has partial provider-free evidence, with IR-LE-003 outstanding. AC-04/05
have synthetic evidence only, limited further by IR-LE-001/002. This fresh manual
review supplies an independent code assessment, not runtime AC-07 acceptance.
AC-03 remains **zero genuine executable-routed handovers**; comparative savings
are unverified. Live mandatory policy/denial, independent operator usability,
Python-floor/distribution acceptance and milestone benefit remain incomplete or
unverified. No full milestone, release or consumer-readiness claim is supported.

## Continuity

After recording the current assessment, consulted the canonical
[Product Review v0.7](Executable%20EOS%20Product%20Definition%20Independent%20Review.md)
and [Architecture Review v0.2](Local%20EOS%20Architecture%20Independent%20Review.md).
IR-PD-001 remains **Medium/Open**; IR-LA-001/002 remain **Resolved at design
level only**. IR-LE-001–003 concern observed implementation, not reopened design
findings. No prior finding, disposition, fingerprint or history is rewritten.

Those reviews' pre-ADR-010 Sponsor-Pack-pending routes describe their earlier
review points. ADR-010 subsequently supplied Pack approval/bounded authority;
readiness/conformance and now actual implementation followed. The current
Engineering route is this review → Mason for disposition, retaining the security
blocker. Their historical approval wording creates no repeat approval requirement.

## Recommendation and next review

Return to Mason for findings disposition and bounded remediation, with separate
independent confirmation of changed behaviour. Address the delivered CLI issue
before unrestricted first-slice Quality handover; retain dormant-runtime findings
as explicit conditions before decision reliance/live wiring. Unaffected
provider-free work remains within ADR-010. Stop progression at the unresolved
effective-control blocker; no full-product readiness recommendation is made.
This manual review/return creates no genuine handover credit or new gate.

No new Engineering Handbook finding. No accepted/deferred risk is inferred.

## Review history

| Version | Date | Type | Scope / finding change | Recommendation |
| --- | --- | --- | --- | --- |
| 0.1 | 2026-10-29 | Initial | Frozen `51bf60b`; 76 tests independently pass; packaged actual/sample CLI verified; IR-LE-001–003 opened; genuine dispatch remains blocked | Revise |
| 0.2 | 2026-10-29 | Targeted follow-up | Owner delta `bd85d0f`: actual EOS context selects Engineering Report/Sentinel; distinct binding labels and Python-support wording verified; code/tests unchanged; findings and security blocker unchanged | Revise |
