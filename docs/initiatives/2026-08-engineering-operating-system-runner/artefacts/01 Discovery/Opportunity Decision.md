# Executable EOS — Opportunity Assessment and Recommendation

```yaml
title: Executable EOS Opportunity Decision
eos_version: 1.3.0
version: 1.2
status: Approved
owner: Product Owner
produced_by: Product Owner
consumed_by: Project Sponsor
date: 2026-10-29
supersedes: Opportunity Decision v1.0 consumer-pilot applicability and routing; historical assessment retained
related_repositories: engineering
related_decisions: PDR-001, PDR-002, PDR-003, PDR-004, ADR-009, ADR-001, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007, ADR-008, TDR-001, TDR-002
handover_routing:
  next_stage: Existing Sponsor Architecture Pack approval
  next_role: Project Sponsor
  next_profile:
  next_action: Consider Pack v0.2, TDR-003 and canonical Architecture review v0.2 at existing Sponsor Pack approval; record any approval and explicit Engineering implementation authority separately, retaining mandatory readiness/conformance before implementation.
  approval_required: Product v0.3 approval complete; Architecture review recommends Sponsor Pack approval. Pack approval and explicit implementation authority remain pending; mandatory Engineering readiness/conformance follows approved Architecture. No further Product approval.
  blockers: No remaining material design finding in the bounded Architecture confirmation; IR-PD-001 Medium/Open with credible prospective coverage only; runtime acceptance and effective controls remain unverified.
```

## Current Opportunity Decision — 2026-10-29

The opportunity remains approved as an existing-product change. [PDR-001](../../../../decisions/PDR-001-eos-product-boundary-and-product-definition.md) records historical opportunity authority and [PDR-002](../../../../decisions/PDR-002-approve-eos-product-definition.md) records historical v0.2 Product approval. [PDR-003](../../../../decisions/PDR-003-eos-product-independence.md) governs current applicability: EOS is a self-contained, independently distributable portable product, with standalone methodology and optional execution, and no repository, runtime, configuration, workflow, template or acceptance dependency on consumers. The EOS Room develops EOS only; consumer adoption tests are separate in each consumer's own Room.

The [Product Brief](../../../../artefacts/01%20Discovery/Product%20Brief.md) and [Local EOS Capability Delivery Scope](Pilot%20Scope.md) v0.3 are Approved under [PDR-004](../../../../decisions/PDR-004-approve-independent-eos-product-definition.md), prioritising genuine EOS context/configuration resolution and durable authorised continuation. All accepted requirements and targets remain, including three genuine eligible consecutive handovers; simulations and this reconciliation count as no runtime delivery evidence. IR-PD-001 remains Medium/Open. Initial local Codex is a scoped environment, not a universal dependency; runtime behaviour remains unverified.

Canonical [Product Review v0.7](../../reviews/Executable%20EOS%20Product%20Definition%20Independent%20Review.md) retains IR-PD-001 Medium/Open with credible prospective coverage and completion unproven. The separate [Architecture Review v0.2](../../reviews/Local%20EOS%20Architecture%20Independent%20Review.md) confirms owner revision `a3cc206`, resolves IR-LA-001/002 at design level and recommends proceeding to existing Sponsor Architecture Pack approval. [Pack v0.2](../02%20Architecture/Architecture%20Pack.md) remains In Review until Sponsor approval. [Architecture Handover v1.4](../../../../artefacts/01%20Discovery/Architecture%20Handover.md) now routes to the Project Sponsor at that existing boundary; explicit Engineering implementation authority and mandatory readiness/conformance after approved Architecture remain required. No further Product approval, Discovery restart, new gate, implementation or consumer access/tests is authorised.

The reviewed Pack sequences provider-free context/status, validated authority/configuration, provenance and a durable snapshot first, without worker dispatch or consequential decision acceptance. Controlled continuation follows verified controls within the same milestone. Product scope and acceptance targets remain unchanged.

The original body of the [Capability Specification v0.1](../../../../artefacts/01%20Discovery/Product%20Capability%20Specification%20v0.1.md) and the original [Runner Vision](../../Runner%20Vision.md) body are preserved as source direction, with applicability notices distinguished from their original text. The source's earlier pilot sequence has historical applicability only.

Product approval remains recorded on 2026-10-29 in PDR-004; ADR-009 separately records the subsequent Architecture Execute approval. This current-section administrative reconciliation records the confirming review and Sponsor Pack approval route only; Product v0.3, requirements, acceptance targets and historical assessment remain unchanged. Discovery Review v0.4 and its input fingerprints remain the historical reviewed snapshot, not hashes of this approval update or executable evidence. The review is not rewritten by Product.

### Approval and Supersession History

| Authority / version | Date | Applicability |
| --- | --- | --- |
| Sponsor / PDR-001, Opportunity v1.0 | 2026-10-28 | Opportunity accepted and Product Definition authorised; original approval preserved |
| Sponsor / PDR-002 | 2026-10-28 | Product Brief and conditional Pilot Scope v0.2 approved; candidate feasibility only; no Execute or implementation |
| Sponsor / PDR-003 | 2026-10-28 | Consumer-pilot strategy superseded; independence and genuine EOS delivery govern; other capability requirements/targets preserved |
| Product / Opportunity v1.1 | 2026-10-28 | Applicability/routing reconciliation before approval; historical state |
| Sponsor / PDR-004; Opportunity v1.2 | 2026-10-29 | Product Brief and scope v0.3 Approved; history retained in place approved; Product handover to Architecture Recommend completed; no Execute/implementation |

The original v1.0 record and approval/routing are preserved in Git at `40e40455b8de57c5f9421cb0936c928c97fac089`. The historical assessment below is retained verbatim; its original use of "standalone orchestration platform" concerns a broader hosting programme, not a restriction on the independently distributable EOS boundary now required by PDR-003.

## Historical Assessment — Draft v0.1

> All assessment sections below reproduce the initial recommendation before Sponsor acceptance. Their pending questions, proposed limits, draft status descriptions, consumer references and future actions are historical, not current requirements or routing. PDR-001 is historical opportunity authority; PDR-003 governs current applicability. Use the current decision above and linked reconciled Product records for next actions; do not access consumer repositories or run consumer tests from this assessment.

## Idea or Observed Problem

The Sponsor's Product Capability Specification Draft v0.1 proposes a provider-neutral EOS for human and AI collaboration across the software product lifecycle. Its primary outcome is reducing routine Sponsor prompting and handover work while preserving consequential decisions, authority, evidence and independent assurance.

This assessment treats that specification as proposed direction. It does not approve the specification, select an architecture, authorise implementation or change an existing product's scope.

## Conversation Summary

The Sponsor proposes eight capability groups: configuration, orchestration, collaboration, engineering quality, identity and permissions, independent assurance, durable state and operator experience. The proposed product has a portable methodology and an optional runtime. Infrastructure is the first proving ground, followed by Finance. Development of EOS must not indefinitely delay those products.

The proposal is sufficiently clear for an opportunity recommendation. Formal Product Definition still needs agreed operating limits, a selected pilot task and measurable acceptance criteria.

## Emerging Shared Understanding

### Existing Product Definition and Reconciliation

Repository inspection found no canonical EOS Product Brief. The current definition is distributed across the [repository README](../../../../../README.md), [Engineering Context](../../../../../ENGINEERING-CONTEXT.md), accepted [decisions](../../../../decisions/README.md), workflows and handbook. The absence of a single Product Brief is a discovery gap, not permission to treat the Sponsor draft as approved.

- The README defines a reusable methodology, allows future executable orchestration, and distinguishes universal process from Nestgrid technology defaults. The draft strengthens execution and external adoption rather than replacing this foundation.
- ADR-001 preserves Markdown-first content and repository authority. Runtime state must have an explicit relationship to those records; a hidden competing source of approved decisions would conflict with the current model. Architecture must assess that relationship before choosing storage.
- ADR-003, TDR-001 and the existing lifecycle preserve established record locations. No repository reorganisation is needed for this assessment.
- ADR-004/005 distinguish Roles from Profiles and support humans, automation and mixed teams. Participant assignment must preserve authority rather than equate a named Profile or model with permission.
- ADR-006 supports an opportunity recommendation before Product Definition. This is an existing EOS product evolution, not yet a separately approved Runner product.
- ADR-007/008 preserve operationalisation across the lifecycle and Platform ownership of Operations. Any runtime still needs installation, upgrade, recovery, support and operational evidence.
- TDR-002 preserves the Nestgrid baseline as a local default. External consumers must be able to select their own technologies without changing universal EOS rules.
- The [Runner Vision](../../Runner%20Vision.md), [Commandable EOS](../../../2026-08-commandable-engineering-operating-system/README.md) and [Extensibility initiative](../../../2026-08-08-001-eos-extensibility-roles-and-capabilities/README.md) are Proposed. Their earlier recommendation to wait for stable manual use is a readiness concern to test against current evidence, not an approved prohibition to silently supersede.

The two proposed product forms are compatible in principle with these decisions. Their technical architecture, packaging and commercial relationship remain open. None of the eight capability groups is evidence for a separate service, module or Role.

### Consultation

The current Role and Profile documents were read for each consultation. Evelyn retains Product ownership; these contributions do not constitute approvals or handovers.

- **Gideon — Solution Architect:** prove authority, state transitions and interruption recovery in one local workflow before committing to a broader runtime. Provider neutrality does not require simultaneous implementation for every provider. Resolve the source of truth and duplicate-action risks in Architecture.
- **Iris — Product Designer:** prioritise start, status, pause, decision, resume and recovery journeys. Users should understand the current owner, supporting evidence and required decision without remembering Profile invocation syntax. Accessible text output can test the first experience; a dashboard is not needed to establish usability.
- **Quinn — Technical Writer:** distinguish available methodology features from proposed runtime features. Test a task-oriented quickstart, configuration example and recovery instructions. Reconcile existing proposed initiatives after a Sponsor decision, retaining their historical context. Underlying correctness remains with each owning Role.
- **Morgan — Security Engineer:** advanced IAM can follow later, but a runtime that performs external actions needs a real permission boundary from its first pilot. Document what the environment enforces, what EOS only advises, and what remains unavailable. Repository content and model output must not grant their own permissions or approvals.

## Users or Stakeholders

| User | Immediate value | External adoption needs beyond the Nestgrid pilot |
| --- | --- | --- |
| Sponsor or engineering lead | Fewer routing prompts; concise decisions with options, recommendation and impact | Onboarding without Nestgrid knowledge; clear support and compatibility commitments |
| Human engineer or AI participant | Clear assignment, evidence, permissions and next action | Own Roles/Profiles and tools; technology and provider choices |
| Independent reviewer | Inspectable evidence and separation from execution | Documented isolation and attribution across different teams and runtimes |
| Operator or maintainer | Recover progress, inspect failure and intervene safely | Repeatable installation, upgrade and migration; organisation-specific data and credential policies |

The value proposition is governed continuity of engineering work with less coordination effort. More agents, more artefacts or greater autonomy are not success measures by themselves. External demand, willingness to adopt and commercial packaging have not been validated.

## Desired Outcome and Capability Assessment

Priorities below are recommendations, not an approved backlog.

| Capability | Minimum for reliable Nestgrid use | Later external adoption proof |
| --- | --- | --- |
| CAP-01 Configuration | One organisation default, product configuration and explicit initiative exception; report effective policy and invalid/missing inputs | Demonstrate a non-Nestgrid baseline and documented override compatibility |
| CAP-02 Orchestration | Select and route one approved workflow; stop on missing or conflicting authority; resume correctly | Additional workflows, runtime adapters and independent teams |
| CAP-03 Collaboration | Request relevant early specialist input and preserve the owning Role; allow feedback to return work to its owner | Adapt to different team structures and human availability |
| CAP-04 Quality | One measurable mandatory policy, one recorded judgement-based review and a traceable exception path | Stack-specific policy packs, tool availability and cost guidance; no universal coverage/mutation threshold |
| CAP-05 Identity and permissions | Record participant, Role, Profile, runtime and executing account; constrain pilot actions and record denial | Broader IAM, delegated credentials and organisation integration |
| CAP-06 Assurance | Reviewer separated from execution, canonical review evidence and actionable routing | Demonstrated separation across supported runtimes/providers |
| CAP-07 Durable state | Current owner, work, decisions, evidence, blockers and next action recoverable after interruption; conflicting authority causes a visible pause | Multi-repository concurrency, upgrades and wider organisation compatibility |
| CAP-08 Operator experience | Start, inspect, pause, resume and answer decisions through the selected local environment | Wider onboarding tests, richer interfaces and multi-project visibility |

State, authority and permissions are dependencies of automatic routing. Reviewer independence depends on performer identity and evidence provenance; a new session alone is insufficient. Configurable quality depends on knowing the effective policy and available tools. Operator visibility is necessary to evaluate all of them.

## Evidence Considered

### Repository Evidence

- README, Engineering Context, accepted decisions, Product Owner Role/Profile, relevant Discovery handbook chapters and Opportunity Exploration/New Product workflows.
- Proposed Runner, Commandable EOS and Extensibility records identified above. These establish prior intent, not delivered runtime capability.
- [Canonical EOS Independent Review](../../../../reviews/Engineering%20Operating%20System%20Independent%20Review.md) v1.8 remains Proposed. Commit `905df12` supplies remediation evidence awaiting separate review. This recommendation does not close findings or settle the review.
- Infrastructure Product Brief v1.1 is Approved and limits that product to Nestgrid use. Its Implementation Report v5.6, dated 2026-10-28, routes work through Quality and Security and records a missing Docker socket, outstanding runtime evidence and no live deployment authority. The pilot must recover that blocked state accurately, rather than manufacture progress or override the existing gate.
- Finance Implementation Independent Review v0.5 shows existing evidence and staged review. It is a sampled record, not a fresh assessment of Finance readiness. Its current authoritative state must be rediscovered before selecting the second pilot.

### Inference and Evidence Limits

Repeated manual routing in the Room and the proposed initiatives suggest coordination cost, but there is no measured baseline for elapsed time, Sponsor effort or failure rate. No runtime portability, enforcement or end-to-end automation result has been demonstrated by this assessment. No external consumer interview or market comparison was performed.

## Assumptions and Uncertainties

- Nestgrid's immediate need is reliable continuation using existing coding-agent environments; external adoption is a product constraint and later validation objective.
- A first delivery can be limited to one active initiative, one local runtime environment and one end-to-end workflow. This is proposed scope, not a technology selection.
- Scope of filesystem access, repository writes, commits, PR operations, remote calls, model access to data and spending limits needs Sponsor definition.
- Governance invariants should initially reference existing authority, approval, attribution, assurance and evidence rules. New universal non-negotiable policies need their own justified decisions.
- Recovery must distinguish intent, attempted action and verified outcome. Interrupted non-repeatable actions require reconciliation before retry; an agent's completion claim is insufficient.
- Ordinary local process failures and interrupted sessions are initial recovery cases. Distributed execution and central service availability targets are outside the proposed pilot.

## Alternative Framings and Existing Solutions Considered

1. **Continue with written EOS and governed Continue:** lowest implementation cost and the baseline for measuring improvement. It retains manual coordination and only works when the host environment and participant follow the rules.
2. **Standard commands and targeted validation using existing runtime capabilities:** potentially sufficient if most friction is invocation and missing checks. Test this before writing a replacement scheduler, permission system or user interface.
3. **Bounded optional execution capability for the existing EOS product — recommended:** automate only the gaps needed to prove the pilot after assessing reuse of existing environment support.
4. **Standalone orchestration platform now:** defer. Multi-project hosting, advanced IAM, dashboards, billing and broad integrations do not yet have enough user or operational evidence to justify their cost.

Existing EOS commands, routing metadata, templates and environment-provided task/permission facilities are reuse candidates. Their suitability needs an Architecture feasibility assessment; this record does not claim they satisfy unattended routing, recovery or permission enforcement. No external framework is selected or rejected without a later evidence-based comparison where needed.

## Opportunity Assessment and Initial Delivery Recommendation

Recommend an existing-product change with two bounded increments:

1. **Define and prepare:** agree the pilot work item, baseline measurements, effective policy, permitted actions, operator journeys and acceptance suite. Establish the EOS Product Brief and reconcile the proposed initiatives. Assess whether existing environment capabilities can satisfy the needs. Current EOS review findings remain on their existing assurance route; discovery can proceed, but no claim of settled governance or release follows from it.
2. **Execute one local pilot after Product and Architecture approvals:** one Infrastructure work item, one supported local environment, one active initiative and sequential execution by default. Support relevant early consultation, durable state, automatic routing within authority, consolidated Sponsor decisions, independent review and minimal policy validation. Parallel task execution is deferred until ownership and recovery are demonstrated. If a selected action cannot be constrained in the environment, exclude it or return to the Sponsor for a changed pilot boundary before execution.

Finance follows only if the Infrastructure pilot passes its agreed criteria and the Sponsor chooses to fund the next increment. Do not broaden interfaces or integrations to compensate for a failed first pilot without diagnosing the failure and revisiting scope.

## Proposed Measurable Acceptance

These are proposed targets for Sponsor agreement, not observed results. Capture the current manual baseline before the pilot and report workload, action count, review defects, elapsed time, Sponsor minutes and runtime cost alongside the results.

| Scenario/outcome | Proposed acceptance and evidence |
| --- | --- |
| Discover and configure | For the selected work item, identify its effective policy, approved inputs, owner and next action with traceable sources. Invalid configuration and conflicting current-state records pause before execution; all agreed negative cases pass. |
| Early consultation | Applicable specialists contribute before the selected material Architecture commitment; omissions have owner-recorded rationale. Consultation does not change ownership. |
| Routine continuation | Complete three eligible consecutive Role handovers with zero Sponsor-authored routing prompts; reserved approvals are counted separately. Report at least 50% fewer routine coordination interventions than the recorded comparable manual baseline. If no comparable baseline exists, report the absolute result and defer the reduction claim. |
| Resume and recover | At three agreed interruption points, including after an action is attempted but before completion is recorded, a fresh session finds the correct owner, verified outcome and next action. No duplicate consequential action or bypassed gate. A simulated runtime outage produces an accurate blocked state and resumable next action. |
| Sponsor decision | An unresolved material decision is presented with options, recommendation, impact and work that can continue; dependent execution remains paused until a traceable authorised decision arrives. |
| Quality enforcement | Detect a seeded mandatory-policy violation, retain evidence and block dependent progression until corrected or explicitly accepted by the authorised owner. Missing tooling cannot be reported as a pass. Judgement-based quality remains a recorded review. |
| Independent assurance | A performer separate from implementation assesses the evidence before reading earlier review conclusions; findings route to their owners. The implementer cannot close its own findings by asserting completion. |
| Action restriction and attribution | Every agreed prohibited-action case is blocked at the actual execution boundary and produces a sanitised audit record. Successful actions record the executing identity, scope and result. Test on safe fixtures, not production systems. |
| Operator usability | A Sponsor/test operator can find status, pause, resume and answer a decision using only the quickstart, with no undocumented routing syntax or critical task error. Record assistance needed and completion time. |
| Bounded delivery | Stop after the Infrastructure evidence review and assess benefit against the agreed effort/cost ceiling. Finance and broader adoption require a positive continuation decision. |

A failed authority, denied-action or duplicate consequential-action test is a pilot failure even if manual coordination improves. Broader portability later requires a second runtime/provider and a non-Nestgrid configuration; those claims cannot be inferred from a provider-neutral design alone.

## Decision

**Recommended outcome: Pursue as an existing-product change. Pending Sponsor decision.**

The initial scope supports reliable Nestgrid delivery while preserving a path to external adoption. It does not approve all CAP-01–08 at full depth, a standalone runtime product or the proposed technical architecture.

## Consolidated Sponsor Decisions Required

1. **Product boundary and delivery:** accept EOS as one existing product with a usable standalone methodology and an optional execution capability; prioritise the bounded Infrastructure pilot, then evaluate Finance. Treat broader commercial/centralised operation and simultaneous multi-provider execution as later discovery. The two-form direction goes to formal Architecture assessment after Product Definition.
2. **Pilot authority and data:** identify the Infrastructure work item and initial coding-agent environment. Recommended initial permissions are local repository inspection, approved edits and local validation, with any commit/PR operations explicitly scoped; live infrastructure changes, deployment, protected credentials and production data remain outside the pilot. Confirm permitted model data, action permissions and spending limits. Basic enforcement and accurate attribution are required from the first executable milestone.
3. **Investment and success:** agree an effort/cost ceiling and the proposed acceptance targets. Review the outcome before Finance; stop or reduce scope if the pilot does not improve delivery within that ceiling. No delivery duration is promised before feasibility and effort assessment.

## Rationale

The draft addresses a demonstrated coordination problem and fits the existing product's intended evolution. The strongest next investment is evidence that a small executable workflow improves delivery while preserving the rules already established. A broad runtime programme would make the Sponsor's bounded-delivery principle difficult to enforce before basic recovery and action authority are proven.

## Next Action or Reconsideration Trigger

Stop at the Opportunity Recommend boundary for the three Sponsor choices above. After acceptance, Evelyn should draft a canonical EOS Product Brief under `docs/artefacts/01 Discovery/` and a bounded initiative scope, carrying CAP IDs, users, priorities, acceptance, operational requirements and deferred scope. Reconcile the Runner, Commandable and Extensibility proposal records with the accepted direction; mark prior proposals historically where appropriate rather than silently rewriting them as approved.

The Sponsor-provided specification should be preserved as a clearly labelled source draft when formalising Product Definition. It remains unapproved; this assessment summarises its direction and does not reproduce or supersede it.

Use the existing Discovery review and Product Definition approval before Evelyn produces the Architecture Handover. Gideon then assesses the proposed two-form architecture, reuse, feasibility, state authority, permission enforcement and review isolation through Recommend before Architecture execution. No Architecture Handover or implementation task is authorised by this draft.
