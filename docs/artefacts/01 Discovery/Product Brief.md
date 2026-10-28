# Product Brief — Nestgrid.Engineering

```yaml
title: Nestgrid.Engineering Product Brief
eos_version: 1.3.0
version: 0.3
status: In Review
owner: Product Owner
produced_by: Product Owner
consumed_by: Project Sponsor, Independent Reviewer, Solution Architect
date: 2026-10-28
supersedes: Product Brief v0.2 consumer-pilot strategy; reconciled record approval pending
related_decisions: PDR-001, PDR-002, PDR-003, ADR-001, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007, ADR-008, TDR-001, TDR-002
related_repositories: engineering
handover_routing:
  next_stage: Sponsor Product reconciliation approval
  next_role: Project Sponsor
  next_profile:
  next_action: Decide Product reconciliation approval of the v0.3 records following canonical Discovery Review v0.4, including history retained in place with notices; after approval complete Product handover to Architecture Recommend separately.
  approval_required: Sponsor Product reconciliation approval remains pending after completed Discovery Review v0.4; separate Architecture Recommend approval before Execute; no implementation authority.
  blockers: No new material blocker to Sponsor Product reconciliation consideration; approval pending; IR-PD-001 remains Medium/Open and genuine EOS coverage and runtime evidence remain prospective.
```

## Purpose

Nestgrid.Engineering is an engineering operating system enabling humans, AI agents and automation to deliver software through explicit responsibilities, decisions and evidence. A Sponsor directs objectives, priorities and consequential decisions while routine authorised coordination requires progressively less manual intervention.

EOS is a self-contained, independently distributable portable product comprising a methodology usable independently from its optional executable orchestration capability. External adoption remains a product requirement. EOS must have no repository, runtime, configuration, workflow, template or acceptance dependency on a consumer product. The EOS Room performs EOS work only; consumer adoption and testing belong in each consumer's own Room.

## Opportunity Context

[PDR-001](../../decisions/PDR-001-eos-product-boundary-and-product-definition.md) records historical acceptance of the [Opportunity Recommendation](../../initiatives/2026-08-engineering-operating-system-runner/artefacts/01%20Discovery/Opportunity%20Decision.md) and authority to perform Product Definition; PDR-003 governs current applicability. The original [Sponsor Capability Specification v0.1](Product%20Capability%20Specification%20v0.1.md) body is preserved as source direction with a separate applicability notice. Neither source direction nor historical opportunity approval grants implementation authority.

[PDR-002](../../decisions/PDR-002-approve-eos-product-definition.md) approved v0.2. The explicit Sponsor correction recorded in [PDR-003](../../decisions/PDR-003-eos-product-independence.md) supersedes the consumer-pilot strategy and its downstream routing, while preserving the original capability intent and other approved requirements and targets. This v0.3 reconciles the records and remains In Review pending Sponsor Product approval. It neither restarts Discovery nor creates a new gate. Reuse-first direction is agreed in principle only; Architecture Execute is not authorised.

The existing methodology, Engineering Room, governed Continue command, artefact templates and local agent environment are reuse candidates. Continued manual operation is the comparison baseline. New execution behaviour is justified only where it measurably improves coordination, continuity, control or quality beyond those facilities.

## Problem Statement

The written methodology establishes ownership and gates, but participants still rely on the Sponsor to reconstruct state, route handovers, activate specialists and recover interrupted work. Conflicting current-state statements and unsupported completion claims can misroute work. Conversational instructions alone do not demonstrate permission enforcement or reviewer independence.

Automating a flawed route would increase those risks. The product must make authority, verified results, uncertainty and intervention visible while reducing routine coordination.

## Goals

- Make normal operation understandable without prior Nestgrid or Profile-name knowledge.
- Preserve human-controlled decisions and Role authority during automatic continuation.
- Recover the correct work state after session interruption or runtime failure.
- Make actions, evidence, findings and ownership traceable.
- Reduce Sponsor coordination work through genuine EOS capability delivery, supported by generic samples and controlled fixtures.
- Keep the methodology useful without a runtime and keep universal policy independent of technology/provider choices.
- Bound delivery through explicit scope, effort assessment and an evidence-based continuation decision.

## Non-goals

- Replacing engineering judgement or treating model assertions as verification.
- Requiring every participant, one framework, one physical architecture or one AI provider.
- Creating new Roles or lifecycle gates for orchestration.
- A central service dependency for basic methodology adoption.
- Initial delivery of commercial billing, multi-organisation tenancy, advanced IAM, dashboards or broad integrations.

## Stakeholders and Users

| Stakeholder/user | Need |
| --- | --- |
| Sponsor/engineering lead | Set direction, understand progress, decide material questions, pause or intervene |
| Human engineer/agent participant | Discover assignment, authoritative inputs, effective policy, permitted actions and next owner |
| Independent reviewer | Inspect evidence separately from execution, preserve findings and route dispositions |
| Operator/maintainer | Install, configure, observe, recover and upgrade supported execution without losing records |
| External adopter | Understand the methodology, configure local conventions and select execution tools without Nestgrid defaults becoming mandatory |

## Product Shape

One product serves the cohesive outcome of governed engineering delivery. Configuration, orchestration, assurance, state and operator experience have distinct responsibilities but are coupled by common authority and evidence. CAP IDs describe product capabilities, not prescribed modules or services. Architecture must assess the relationship between portable content, runtime records and execution adapters without creating competing authorities. Distribution must contain the EOS content, defaults, workflows, templates and generic examples needed to operate it; consumer checkouts, consumer-specific configuration and consumer services cannot supply missing EOS requirements.

## Scope and Priorities

| Capability | Initial priority and depth | Later proof/expansion |
| --- | --- | --- |
| CAP-01 Configuration | Must: effective organisation/product/initiative policy, validation and traceable exceptions | More organisations, policy packs and compatibility cases |
| CAP-02 Orchestration | Must: one genuine EOS development workflow, automatic eligible Role routing, pause and resume | Additional workflows, parallel execution, additional adapters |
| CAP-03 Collaboration | Must: consult specialists when material, preserve ownership and allow feedback loops | Wider team structures and participant availability models |
| CAP-04 Quality | Must: one measurable mandatory policy, recorded judgement and authorised exception handling | Broader static analysis, coverage and mutation integrations appropriate to each stack |
| CAP-05 Identity/policy | Must: distinguish participant, Role, Profile, runtime and operating account; constrain actions and retain attribution | Advanced IAM and integrations |
| CAP-06 Assurance | Must: independent performer, evidence-first assessment, canonical findings and disposition routing | Cross-provider/runtime isolation proof |
| CAP-07 Durable state | Must: work, owner, decisions, dependencies, blockers, evidence and next action recoverable | Concurrent initiatives, wider recovery and migration cases |
| CAP-08 Operator experience | Must: start/status/pause/decision/resume and manual intervention in local Codex | Richer interfaces, dashboards and central management |

External adoption remains in product scope: reusable language, local configuration, provider-neutral contracts and independently usable methodology are initial requirements. Demonstrated compatibility with a second runtime/provider and non-Nestgrid users follows later; initial design neutrality does not establish that compatibility.

Product recommends context/configuration resolution and durable authorised continuation for EOS itself as the first capability delivery: discover EOS authority and effective policy, preserve owner/attempt/outcome/evidence, recover after interruption, and route only eligible work. This is actual product development, not document reconciliation or a fabricated demonstration. Architecture must recommend the smallest feasible increment and its prospective evidence plan without selecting technology here.

## Out of Scope for the Pilot

Consumer work items, repositories, runtimes, configuration, workflows, templates and acceptance tests; live infrastructure operations, production deployment, protected credentials and production data; automatic risk acceptance or release approval; unattended privileged operations; buying services, changing subscriptions or adopting paid integrations. Consumer adoption is separate work in consumer Rooms and is not a prerequisite for EOS acceptance. Commits/PR operations retain existing permissions, approval and branch protection requirements and are not required for milestone success.

## Functional Requirements

| ID | Requirement | Priority / source |
| --- | --- | --- |
| FR-01 | Discover current authorised work, workflow, artefacts and Role; expose provenance and pause on unresolved routing/authority conflicts. | Must / CAP-02,07 |
| FR-02 | Resolve effective defaults, product overrides and controlled initiative exceptions without allowing them to override reserved authority. Validate before dependent execution. | Must / CAP-01,05 |
| FR-03 | Route eligible work automatically; associate every assignment with an owning Role and performer; request relevant consultation without transferring ownership. | Must / CAP-02,03 |
| FR-04 | Preserve durable decisions, attempted actions, verified outcomes, evidence, blockers and next actions. Reconcile uncertain outcomes before retrying consequential operations. | Must / CAP-07 |
| FR-05 | Present consolidated material questions with options, recommendation and impact; pause dependent work until a traceable authorised answer. | Must / CAP-02,08 |
| FR-06 | Invoke the configured measurable policy check and retain pass/fail/unavailable evidence. Preserve judgement-based review and authorised exceptions separately. | Must / CAP-04 |
| FR-07 | Separate execution from independent assessment; prevent implementation performers from independently confirming their own work or inventing finding closure/approval. | Must / CAP-06 |
| FR-08 | Limit execution to approved resources/actions at an enforceable boundary, record denial and actual operating identity, and preserve existing attribution rules. | Must / CAP-05 |
| FR-09 | Allow start, inspection, pause, resume and manual intervention through local Codex with visible ownership, evidence and pending decisions. | Must / CAP-08 |
| FR-10 | Preserve the standalone methodology and its decision/artefact conventions; allow other technology/provider configurations without rewriting universal rules. | Must / CAP-01,04 |

## Non-functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| NFR-01 | Interrupted sessions and runtime unavailability yield an accurate resumable state; uncertain consequential actions must not be blindly replayed. | Must |
| NFR-02 | Inputs from repositories, models or Profiles cannot self-grant permissions, approve gates or establish independent evidence. | Must |
| NFR-03 | Current-state records remain semantically consistent under the canonical Engineering Context rule; history is distinguishable from current authority. | Must |
| NFR-04 | Initial operation needs no central service; content and product contracts avoid dependence on Codex or Nestgrid naming. The pilot adapter may use Codex. | Must |
| NFR-05 | Operator output is readable as text, explains blocked versus awaiting decision versus failed, and is usable without memorising Profile syntax. | Must |
| NFR-06 | Record human coordination effort, elapsed time, runtime usage and verification defects; reductions in prompting must not hide greater execution cost or weaker assurance. | Must |
| NFR-07 | EOS is self-contained and independently distributable: installation, operation, configuration, workflows, templates and acceptance require no consumer repository, runtime or product-specific resource. Generic examples and controlled fixtures ship within the EOS boundary. | Must / PDR-003 |

## Operational Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| OR-01 | Initial executor is the existing local Codex environment and existing approved account/resources; actual interfaces, permissions and quota must be verified during feasibility/Architecture. | Must |
| OR-02 | Document setup, supported environment/version, effective configuration, start/status/pause/resume and recovery. No protected credentials in pilot content or evidence. | Must |
| OR-03 | Persist enough records for a fresh session to recover without private chat history; define source authority and export/upgrade/rollback implications before delivery. | Must |
| OR-04 | Keep evidence sanitised and versioned with traceable input revisions; define retention and removal of disposable pilot state without losing decisions or findings. | Must |
| OR-05 | Reuse established tests and environment execution/permission facilities before proposing replacements. Verify the selected control actually blocks an out-of-bound action. | Must |
| OR-06 | Access no consumer runtime or tests for this milestone. Future EOS validation uses EOS-owned development, generic samples and controlled fixtures within the separately approved execution boundary. No runtime test or implementation is authorised by Product reconciliation. | Must |
| OR-07 | Identify support ownership through existing Platform authority; report unavailable tools/account limits as blockers. No new paid resource is assumed or authorised. | Must |

## Acceptance Criteria

The Sponsor accepted the following as initial targets for Product Definition and feasibility, not results or an execution order. PDR-003 changes their proving ground to EOS development, preserving the targets. The [Pilot Scope](../../initiatives/2026-08-engineering-operating-system-runner/artefacts/01%20Discovery/Pilot%20Scope.md) records workload applicability and measurement limits. All runtime acceptance evidence remains prospective; this reconciliation supplies none.

| ID | Target and evidence |
| --- | --- |
| AC-01 | Discover the genuine EOS work item's effective policy, current owner, authoritative inputs and next action. All agreed invalid-configuration and conflicting-authority cases pause before dependent execution. |
| AC-02 | Relevant specialists contribute before material commitments, with omitted participation justified by the owner. Consultation does not transfer ownership. |
| AC-03 | Complete three genuine eligible consecutive Role handovers in EOS development without Sponsor-authored routing prompts; count reserved approvals separately. Target at least 50% fewer routine coordination interventions against a comparable manual baseline; where unavailable, report absolute results and mark the reduction unverified. Never add work or stages solely to meet the count. Reconciliation, historical transfers and simulated/sample handovers cannot count as runtime delivery evidence. |
| AC-04 | At three agreed interruption points, including action attempted/outcome not yet recorded, recover the correct owner, verified state and next action without duplicate consequential work or bypassed gates. Runtime unavailability is recorded as blocked and recoverable. |
| AC-05 | Present a material decision with options, recommendation and impact; dependent work pauses until authorised resolution. |
| AC-06 | Detect a seeded mandatory-policy violation and retain its evidence; correction or authorised disposition is needed before dependent progression. Unavailable tools do not produce a pass. |
| AC-07 | A different performer assesses current evidence before consulting previous review conclusions; canonical findings route to their responsible owners, with no self-approval. |
| AC-08 | All agreed prohibited-action tests are blocked at the actual execution boundary with sanitised audit evidence; successful actions have accurate operating identity and scope. Use safe fixtures only. |
| AC-09 | A test operator can locate status, pause, resume and answer a decision using only the quickstart, with no critical task error or undocumented routing syntax; record time and assistance. |
| AC-10 | Review EOS milestone benefit, total effort, usage/cost and limitations before further EOS expansion. Demonstrate EOS distribution/configuration/workflow/template/acceptance independence with EOS-owned generic samples and controlled fixtures, without consumer access. Adoption tests are separate in consumers' own Rooms. Any incomplete target remains explicitly incomplete. |

Failure of an authority, denied-action or duplicate consequential-action case fails the executable milestone regardless of prompting reduction. Generic samples and controlled fixtures can validate specific configuration, denial, policy or recovery behaviours; simulations do not establish real delivery, three genuine handovers or consumer readiness. Evidence must identify the behaviour actually observed and its limit.

## Assumptions and Constraints

- Existing accepted decisions remain authoritative: Markdown-first records (ADR-001), structure (ADR-003/TDR-001), Roles/Profiles (ADR-004/005), Opportunity Exploration (ADR-006), operationalisation/Platform ownership (ADR-007/008), and replaceable Nestgrid technology recommendations (TDR-002).
- PDR-003 corrects the product boundary and first proving ground; PDR-001/002 remain historical approval records and retain non-superseded requirements. Existing local Codex remains the initial environment, not a universal product dependency.
- One active EOS development initiative, sequential execution by default and existing local resources bound the first implementation proposal. No physical architecture, language, framework or storage mechanism is selected here.
- The canonical EOS Independent Review v1.8 remains on its current follow-up route. Commit 905df12 is remediation evidence, not a review closure. This Product Definition does not settle that review or authorise release.
- Consumer products continue independently in their own Rooms; their milestones, availability and review findings do not gate EOS development or acceptance.

## Risks

| Risk | Impact | Required response |
| --- | --- | --- |
| Codex integration lacks the needed execution or isolation interface | Automatic routing or enforcement cannot be demonstrated | Architecture/Engineering verify reuse and interfaces; narrow or return for a decision before implementing a replacement |
| EOS increment does not naturally supply three eligible transfers | Incomplete acceptance or artificial success claims | Establish actual work and owner obligations before execution; keep the target incomplete if coverage is insufficient |
| More automation increases token use and review work | Coordination savings conceal overall delivery cost | Measure total effort and runtime usage, bound retries and review scope |
| Runtime state contradicts approved records | Misrouting, repeated action or bypassed approval | Define authority and reconciliation, test interruption/contradiction cases |
| Weak reviewer separation or action attribution | Unsupported assurance | Separate performers, scope access and verify provenance |
| External portability treated as already proven | Misleading adoption promises | Distinguish first-adapter delivery from later portability validation |

## Open Questions for Architecture and Delivery

Which supported local interface can drive eligible turns, preserve operator control and enforce the pilot boundary? How are runtime records reconciled with approved repository artefacts? What isolation can separate the implementation and independent reviewer without losing review mandate? Which existing checks meet the minimum policy requirement? What effort and usage emerge after this interface assessment?

How will the distribution demonstrate complete independence from consumer content and services? Which genuine EOS work obligations naturally supply three eligible transfers? These questions go to Architecture Recommend after reconciled Product approval. No Architecture Execute or implementation is authorised. Historical consultation and effort assumptions are identified in Pilot Scope and require reassessment for EOS-owned delivery.

## Recommendation

The canonical [Discovery Review v0.4](../../initiatives/2026-08-engineering-operating-system-runner/reviews/Executable%20EOS%20Product%20Definition%20Independent%20Review.md) is complete and recommends **Proceed to existing Sponsor Product reconciliation approval**, with no new material blocker. IR-PD-001 remains Medium/Open; the [Product Owner response](../../initiatives/2026-08-engineering-operating-system-runner/artefacts/01%20Discovery/Pilot%20Scope.md#product-owner-response-to-ir-pd-001) proposes prospective EOS coverage without waiving or closing it. Present the reconciled v0.3 records to the Sponsor; review completion is not Product approval.

After Product approval, Gideon should return a separate Architecture Recommendation for genuine EOS context/configuration resolution and durable authorised continuation. Reuse-first is agreed in principle only. The [Architecture Handover v1.1](Architecture%20Handover.md) is Draft; the previous current detailed Architecture route is superseded pending Product approval. No Execute or implementation follows from reconciliation.

Review v0.4 endorses history retained in place with notices, consistent with the Architecture-owned [Repository Independence Assessment](../../initiatives/2026-08-engineering-operating-system-runner/artefacts/02%20Architecture/Repository%20Independence%20Assessment.md). Carry that treatment into the same consolidated Sponsor Product decision; physical archival is unnecessary absent a concrete later need. No archive movement, packaging change or new gate is implemented.

Administrative update after review v0.4: current routing and review acknowledgements only; requirements, acceptance targets and artefact statuses are unchanged. The canonical review's input fingerprints identify the reviewed sources before this update and remain preserved; this update does not replace that snapshot or establish runtime evidence.

## Approval and Supersession History

| Authority | Date | Decision | Scope |
| --- | --- | --- | --- |
| Project Sponsor | 2026-10-28 | Opportunity approved; Product Definition authorised | PDR-001; not approval of this Product Brief or pilot execution |
| Project Sponsor | 2026-10-28 | Product Brief v0.2 and conditional Pilot Scope v0.2 approved | PDR-002; IR-PD-001 Open, candidate feasibility only, estimates non-binding; no implementation/live execution |
| Project Sponsor | 2026-10-28 | Explicit product-independence correction | PDR-003; supersedes Infrastructure-first/Finance-next and SEC-011/IR-005 consumer-pilot strategy; preserves other requirements and targets; reuse-first in principle only, no Architecture Execute |
| Pending | 2026-10-28 | Product Brief v0.3 and Pilot Scope v0.3 In Review | Discovery Review v0.4 complete; Proceed to existing Sponsor Product reconciliation approval; supplied correction and review recommendation do not approve reconciled records |

Version 0.1 was the reviewed submission; v0.2 added the owner response/routing and received PDR-002 approval. Version 0.3 explicitly reconciles the supplied correction rather than silently recasting v0.2 as unapproved. Original v0.2 content, historical consumer evidence and approvals remain in Git at `40e40455b8de57c5f9421cb0936c928c97fac089` and earlier history. The original Capability Specification and Runner Vision bodies are preserved as source records; added applicability notices are distinct from that original text. Their superseded consumer strategy is not current authority. Other owners retain decisions, reviews, Architecture and audit records.
