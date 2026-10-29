# Local EOS Capability Delivery — Bounded Initiative Scope

```yaml
title: Local EOS Capability Delivery Scope
eos_version: 1.3.0
version: 0.3
status: Approved
owner: Product Owner
produced_by: Product Owner
consumed_by: Independent Reviewer, Project Sponsor, Solution Architect, Software Engineer
date: 2026-10-29
supersedes: Pilot Scope v0.2 consumer-pilot strategy; approved under PDR-004
related_decisions: PDR-001, PDR-002, PDR-003, PDR-004, ADR-009, ADR-010
related_repositories: engineering
handover_routing:
  next_stage: Engineering
  next_role: Software Engineer
  next_profile: Mason
  next_action: Follow the current Engineering Implementation Plan for readiness, conformance, bounded implementation and evidence under ADR-010 and approved Pack v0.2.
  approval_required: Product v0.3 and Pack v0.2 approved; ADR-010 supplies bounded implementation authority after readiness, plan and conformance. Existing reserved decisions and downstream gates remain.
  blockers: IR-PD-001 remains Open; consult canonical reviews and Engineering records for current evidence and blockers.
```

## Authority and Objective

[PDR-001](../../../../decisions/PDR-001-eos-product-boundary-and-product-definition.md) is historical Product Definition authority and [PDR-002](../../../../decisions/PDR-002-approve-eos-product-definition.md) preserves approval of Product Brief and conditional Pilot Scope v0.2. The supplied Sponsor correction in [PDR-003](../../../../decisions/PDR-003-eos-product-independence.md) governs current applicability and supersedes the consumer-pilot strategy: EOS is a self-contained, independently distributable portable product with no repository, runtime, configuration, workflow, template or acceptance dependency on consumer products. The EOS Room does EOS work only.

This v0.3 reconciles that correction and is Approved by the Sponsor under [PDR-004](../../../../decisions/PDR-004-approve-independent-eos-product-definition.md). It preserves the [canonical Product Brief](../../../../artefacts/01%20Discovery/Product%20Brief.md) capability intent, requirements and acceptance targets except the superseded consumer strategy. No Discovery restart or new gate is proposed. The subsequent supplied Sponsor approval in [ADR-009](../../../../decisions/ADR-009-approve-local-eos-architecture-execution.md) approves Architecture Recommendation v0.3 and Python/SQLite for Architecture Execute only. The separate [Architecture Review v0.2](../../reviews/Local%20EOS%20Architecture%20Independent%20Review.md) confirms Pack v0.2/TDR-003 at owner revision `a3cc206`, resolves IR-LA-001/002 at design level and recommends existing Sponsor Pack approval. [ADR-010](../../../../decisions/ADR-010-approve-eos-pack-and-bounded-engineering.md) approves [Pack v0.2](../02%20Architecture/Architecture%20Pack.md) and bounded Engineering implementation after readiness assessment, Implementation Plan and required conformance checks. Mason owns Engineering; no further Product approval is needed. Effective controls must pass safe EOS-owned fixture verification before genuine agent dispatch; unsupported controls fail closed. Consumer access/tests remain excluded.

The milestone must deliver genuine EOS capabilities, supported by EOS-owned generic samples and controlled fixtures. Consumer adoption is separate work in each consumer's own Room and does not gate EOS acceptance. Existing local Codex remains the proposed initial execution environment; its availability does not prove enforceable control, compatibility or portability.

## Approved First EOS Capability Delivery

**Deliver EOS context/configuration resolution and durable authorised continuation for EOS itself.**

The first increment should enable EOS to discover its authoritative inputs and effective organisation/product/initiative policy, validate controlled overrides without overriding reserved authority, identify the actual owner and next eligible action, preserve intent/attempt/outcome/evidence durably, and recover a correct continuation after interruption. It must pause for missing/conflicting authority, uncertain consequential outcomes, genuine blockers and reserved decisions. Automatic eligible routing and visible operator control must improve delivery rather than relabel manual prompts as automation.

This remains the approved Product outcome under PDR-004; Product selects no technology here. ADR-009 separately approves the minimal local CLI/Python/SQLite direction for Architecture Execute, with Core, Runtime and Interfaces responsibilities and a provider-neutral contract: Codex first, Claude Code next intended, with prospective mapping and limitations in the Pack. Architecture Handover v1.5 reconciles the ADR-010 Engineering route without changing Product v0.3. Current implementation progress and evidence belong in Engineering's [Implementation Plan](../03%20Implementation/Implementation%20Plan.md) and Implementation Report when issued; this Product reconciliation claims no delivered capability or genuine runtime handover.

The reviewed Pack sequences a provider-free context/status first deliverable: validated authority/configuration, provenance and a durable snapshot, without worker dispatch or consequential decision acceptance. Controlled continuation follows verified controls in the same milestone. This sequencing removes no acceptance requirement and supplies no completion evidence.

The Architecture Recommendation records prospective Engineering, Quality and Security obligations for the smallest genuine EOS increment; Product accepts Engineering → Independent Reviewer → Quality → Security as the prospective coverage response below. Gideon carries actual deliverables and evidence needs into the Pack, with applicable Design, Documentation and Platform input. This is not a guaranteed sequence, an instruction to add stages or evidence of three completed transfers.

If the genuine work does not naturally support three consecutive eligible Role handovers, AC-03 remains incomplete. Choose only genuinely needed EOS work through the existing Product/Sponsor authority; do not revive consumer candidates, manufacture defects, replay completed work or lower the target to fit a demonstration.

## Scope and Independence Boundary

- One active EOS development initiative, sequential routing by default and existing approved local resources.
- EOS-owned context and configuration discovery, policy validation, current owner, evidence references and next action.
- Durable state for authorised continuation, attempted actions, verified outcomes, uncertainty, blockers and recovery.
- Relevant early consultation, separate independent assessment, canonical findings and owner dispositions.
- A minimum measurable mandatory-policy check, controlled action boundary and accurate operating identity.
- Text-based start/status/pause/decision/resume/recovery, supported by a task-oriented quickstart.
- Self-contained distribution, setup, defaults, workflows, templates, generic samples and controlled fixtures, sufficient without any consumer checkout or service.

Generic examples must use EOS-owned neutral data and conventions. A sample may illustrate configuration or routing; a fixture may exercise invalid configuration, conflicting authority, permission denial, policy violation or interruption. Neither imports consumer-specific workflows/configuration nor converts simulated transfers into real delivery evidence.

## Exclusions and Execution Controls

Consumer work items, repository access, runtime access, tests, configuration, workflow/template imports and consumer acceptance prerequisites are excluded. No consumer finding closure or consumer readiness claim belongs to this milestone. Historical consumer work remains with its original owners in its own Room.

Also excluded: live infrastructure operations, remote targets, deployment, production data, protected credentials, operator environment files, privileged unattended operations, permission relaxation, runtime installation to bypass a blocker, paid services/subscription changes, central hosting, advanced IAM, dashboards and parallel scheduling. Commits, PR operations and release are not acceptance prerequisites and retain existing permissions, attribution and approvals.

Architecture must recommend an actual enforceable boundary for the future EOS execution proposal; instructions to a model alone are insufficient. Do not attempt consumer access or prohibited live actions to prove denial. Use EOS-owned safe fixtures after the appropriate approval. If the supported environment cannot enforce a required control, exclude the action or return for a decision before execution.

## Prospective Evidence Plan

Use Product Brief AC-01–10 without weakening targets. The following are planned observations, not delivered evidence.

| Evidence area | Required future observation | Limit |
| --- | --- | --- |
| Context/configuration and independence | Resolve EOS authority and effective policy; agreed invalid/conflicting inputs pause; demonstrate setup, defaults, workflows, templates and acceptance in an isolated EOS-only distribution using generic inputs | No consumer checkout, runtime, configuration, template or test may supply a missing dependency; design review alone proves no runtime behaviour |
| Genuine continuation | Three genuine eligible consecutive Role handovers in authorised EOS capability development with zero Sponsor-authored routing prompts; source/target owner, completed work, evidence and gate eligibility recorded | Consultations, reserved approvals, document reconciliation, historical transfers and sample/simulated handovers do not count |
| Recovery | At three agreed interruption points, including attempted action before result recording, recover owner, verified state and next action without duplicate consequential action or bypassed approval | Controlled fixture observations establish only the recovery cases actually tested; uncertain outcomes stay unresolved until reconciled |
| Decision and policy | Present a genuine material decision with options/recommendation/impact and pause dependent work; detect a seeded mandatory-policy violation and retain correction or authorised disposition | No invented Sponsor decision or automatic risk acceptance; unavailable tooling is not a pass |
| Permissions and assurance | Agreed prohibited-action cases blocked at the execution boundary with sanitised identity/audit evidence; separate performer assesses current evidence before earlier review conclusions | Fixture tests do not establish production safety or reviewer independence without performer/provenance evidence |
| Operator experience | An operator uses only the quickstart to inspect status, pause, resume and answer a decision without critical error or undocumented syntax; record time and assistance | A document's existence is not usability evidence |
| Benefit and exit | Compare routine coordination, recovery, total effort and usage; review all results and limitations before further EOS expansion | Adoption tests are separate in consumer Rooms; missing targets remain failed, blocked or unverified as appropriate |

All runtime acceptance targets are currently unverified. Reconciliation is Product documentation evidence only and counts towards none of the runtime handover, recovery, denial, usability or savings results. Generic samples and simulations must be labelled as such. An authority, denied-action or duplicate consequential-action failure fails the executable milestone regardless of coordination savings.

## Manual Coordination Baseline

No comparable measured EOS runtime baseline has been established by this reconciliation. Historical consumer observations are not the current milestone baseline and are retained only in Git originals. Do not treat missing measurements as zero.

| Metric | Future collection |
| --- | --- |
| Eligible Role handovers | Actual EOS work, input revision, completed owner obligation, source/target Role and accepted evidence; distinguish consultation and reserved approval |
| Sponsor routing interventions and minutes | Count routing-only prompts separately from consequential decisions and time spent reconstructing state |
| Recovery effort | Comparable starting snapshot/task for manual and executable recovery where practical; record elapsed time, records read and assistance |
| Runtime usage/cost | Model/settings, turns, retries, tokens where available, validation time and quota use; distinguish task usage from account-wide totals and billed spend |
| Quality and specialist effort | Defect returns, repeat runs, independent verification effort and total person-time; expose shifted work rather than claiming prompt reduction alone |

Capture a manual continuation/recovery observation for genuine EOS work before authorised runtime delivery where practical, without manufacturing approvals or rerunning completed work as new delivery. Preserve AC-03's target of at least 50% fewer routine coordination interventions against a comparable manual baseline. If comparison is unavailable, report absolute results and mark the reduction unverified.

## Consultation, Reuse, Resources and Effort

The v0.1/v0.2 records contain historical specialist consultation, external documentation references and installed-tool observations; they are not fresh specialist endorsements of this corrected scope or evidence of current supported interfaces. Original details remain in Git at `40e40455b8de57c5f9421cb0936c928c97fac089`. This reconciliation performs no integration experiment, consumer inspection or test.

Retain the approved reuse-first direction: assess existing Room/Continue rules, EOS templates and validation, and supported local execution, permission and resumability facilities before proposing replacements. Methodology remains independently usable; provider-neutral contracts and replaceable execution remain requirements. Architecture must distinguish documented capability, installed availability and observed behaviour while documenting the approved approach. Product selects no SDK, dependency, service, language or physical organisation here; ADR-009 now supplies the Architecture Execute direction and bounds reference assessment of the Sponsor-confirmed unclebob/swarm-forge. Assessment does not authorise adoption or reproduction.

The prior planning ranges were 2–4 Architecture working days, 1–2 Engineering person-days for manual baseline/refinement, 5–8 Engineering person-days for preferred reuse, 10–15 Engineering person-days for a custom alternative (not additive), and 2–3 assurance person-days. These are historical, low-to-moderate confidence, non-binding estimates from the former scope; they are not a validated estimate or spending authority for v0.3. Product/operator/Design/Documentation time and waiting were not fully estimated.

Architecture carries the updated Recommendation planning ranges and bounded checkpoint into the Pack, including all specialist/operator effort before any implementation commitment. The earlier two-Engineering-day feasibility checkpoint and return if the preferred forecast exceeded eight Engineering plus three assurance days remain planning inputs only. No monetary budget is required for existing resources; any additional financial cost needs disclosure and a decision before use.

Required resource categories remain an existing approved local environment, an EOS Engineering owner, Architecture input, separate Quality/Security/review performers and an operator for observation/decisions; Platform owns support through existing authority. No consumer executor, repository, runtime or service is required. Report unavailable controls, tools or account limits as blockers rather than repairing permissions or assuming new paid capacity.

## Acceptance Application and Exit

Before later authorised execution, pin EOS input revisions, identify actual work and owning Roles, agree controlled fixtures and interruption points, establish permitted actions and the comparable baseline where practical. Define evidence retention/removal, recovery and operator instructions in the existing downstream artefacts. Stop for stale/conflicting authority, an uncertain action outcome, an unavailable permitted executor, unexpected privileged requirements, unbounded retries/cost or forecast beyond the agreed ceiling.

At exit, report each AC as met, failed, blocked or unverified with source evidence and scope limits. Review EOS benefit, total specialist effort, runtime usage, verification defects and incomplete targets; recommend continue, reduce/rework or stop. Consumer adoption decisions and tests remain separate and are not EOS milestone exit criteria.

## Product Owner Response to IR-PD-001

**Owner disposition (2026-10-28): address through a prospective genuine EOS coverage proposal; finding remains Open.** The consumer candidate strategy has been superseded by PDR-003, but the three-handover evidence gap is not closed. The reviewer owns reassessment and finding status. Product proposes actual EOS context/configuration and durable continuation work; Architecture and the relevant Roles must establish genuine obligations and evidence through the approved Pack and Engineering Plan. No risk acceptance, formal deferral or target waiver is inferred.

Canonical [Product Review v0.7](../../reviews/Executable%20EOS%20Product%20Definition%20Independent%20Review.md) records the earlier route through Architecture confirmation to Sponsor Pack approval, subsequently supplied in ADR-010. Its v0.6 assessment recognises Engineering → Independent Reviewer → Quality → Security as credible prospective coverage; v0.7 changes routing only. IR-PD-001 remains Medium/Open, with completion unproven. The pre-approval Product recommendation was acted on in PDR-004; neither review grants Sponsor approval, implementation authority or a readiness verdict.

**Prospective owner response (2026-10-29): accepted as a coverage proposal, not finding closure.** Product accepts the real obligations identified in Architecture Recommendation v0.3 for Engineering → Independent Reviewer → Quality → Security. Engineering must supply the working context/configuration and durable continuation increment, tests, neutral fixtures, quickstart and Implementation Report; the Independent Reviewer must assess actual code, behaviour and evidence; Quality must validate acceptance, interruption/recovery and operator behaviour; Security must assess enforcement, configuration/action boundaries, approval forgery, audit/identity and replay. These are genuinely required obligations if the separately authorised increment is delivered, not manufactured work.

Only future eligible transfers of actual remaining work through an authorised pinned executable may count, with source/target owner, revisions, evidence, gate eligibility and Sponsor routing prompts recorded. Bootstrap/manual work, this consultation, historical transfers, fixtures and repeated completed reviews do not count. Material findings return to their owner even if the sequence breaks. The canonical reviewer retains proposal reassessment and finding status; later independently assessed completion evidence is still required. No closure, waiver, risk acceptance, formal deferral or implementation permission is supplied by this owner response.

Product approval remains recorded on 2026-10-29 in PDR-004; ADR-009 records Architecture Execute approval; ADR-010 records Pack approval and bounded Engineering authority. This administrative reconciliation records canonical Product Review v0.7 and the ADR-010 Engineering route only; Product version 0.3, Approved status, requirements and acceptance targets are unchanged. Discovery Review v0.4 and its input fingerprints remain the historical reviewed snapshot, not hashes of this approval update or executable evidence. The review is not rewritten by Product.

## Approval and Supersession History

| Version / authority | Date | Record and scope |
| --- | --- | --- |
| v0.1 / Product | 2026-10-28 | Initial reviewed submission; original fingerprints belong to the review's historical evidence |
| v0.2 / Project Sponsor | 2026-10-28 | PDR-002 approved conditional scope and Product Brief; SEC-011 candidate feasibility only, IR-PD-001 Open, estimates non-binding; no implementation/runtime execution |
| Supplied correction / Project Sponsor | 2026-10-28 | PDR-003 supersedes Infrastructure-first/Finance-next, SEC-011 and IR-005 consumer-pilot strategy; EOS independence and genuine EOS development govern; other requirements/targets preserved |
| v0.3 / Project Sponsor | 2026-10-29 | PDR-004 approves Product Brief/scope and retained-history treatment; Architecture Recommend handover authorised; IR-PD-001 Open, no Execute or implementation |

The complete original v0.2 scope, consumer evidence, consultation, assumptions and approval/routing text remain in Git at `40e40455b8de57c5f9421cb0936c928c97fac089` and earlier history. They are historical evidence, not current requirements, acceptance inputs or permission to inspect or execute consumer work. The original Capability Specification and Runner Vision bodies are preserved; added applicability notices are distinct from their original text. Their superseded consumer strategy loses current authority. Decisions, reviews, Architecture and audit remain with their respective owners.
