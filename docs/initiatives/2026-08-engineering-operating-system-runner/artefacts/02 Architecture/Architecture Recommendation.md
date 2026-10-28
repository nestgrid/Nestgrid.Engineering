# Architecture Recommendation — Local EOS Orchestration

```yaml
title: Local EOS Orchestration Architecture Recommendation
eos_version: 1.3.0
version: 0.1
status: Proposed
owner: Solution Architect
produced_by: Solution Architect
consumed_by: Project Sponsor, Product Owner, Software Engineer, Quality Engineer, Security Engineer
date: 2026-10-28
related_decisions: PDR-001, PDR-002, ADR-001, ADR-003, ADR-004, ADR-005, ADR-007, ADR-008, TDR-002
related_work_items: IR-PD-001; Infrastructure IR-005 (proposed alternative); SEC-011 (assessed candidate)
related_repositories: engineering, infrastructure
related_artefacts: Product Brief v0.2, Pilot Scope v0.2, Architecture Handover v1.0, Executable EOS Product Definition Independent Review
handover_routing:
  next_stage: Architecture Recommend approval
  next_role: Project Sponsor
  next_profile:
  next_action: Decide whether to approve this reuse-first direction for detailed Architecture, and endorse the IR-005 repository regression as the alternative candidate to develop into a concrete pilot proposal. Preserve IR-PD-001 and all accepted targets; no implementation/execution approval is requested.
  approval_required: Sponsor approval before Architecture Execute. Implementation and pilot execution remain separately gated after Architecture review and Engineering readiness/plan.
  blockers: IR-PD-001 remains Open; candidate route, installed integration and enforced permissions require detailed confirmation. No final executable pilot or implementation commitment exists.
```

## Purpose and Authority

Recommend the smallest architecture direction supporting the approved [Product Brief](../../../../artefacts/01%20Discovery/Product%20Brief.md) and [Architecture Handover](../../../../artefacts/01%20Discovery/Architecture%20Handover.md) under [PDR-002](../../../../decisions/PDR-002-approve-eos-product-definition.md). The [conditional Pilot Scope](../01%20Discovery/Pilot%20Scope.md) remains approved v0.2; this recommendation proposes an alternative candidate and does not rewrite it. The source Capability Specification remains preserved direction.

This is the existing Architecture Recommend checkpoint. No Architecture Pack, implemented runtime, pilot test or Infrastructure operation is produced by this recommendation.

## Clarification Summary

| Question | Established position | Source |
| --- | --- | --- |
| One product or separate Runner product? | One product; standalone methodology plus optional execution | PDR-001/002 |
| Initial environment and actions? | Existing local Codex; approved repository content and authorised local changes/validation; existing commit/PR permissions; no live Infrastructure, production deployment, protected credentials or production data | PDR-001/002 |
| Are the targets and effort committed? | Requirements/targets approved; three consecutive eligible handovers preserved; estimates acknowledged for planning only | PDR-002 |
| Is SEC-011 selected? | Candidate feasibility only; compare with a more suitable genuine item through Product/Sponsor authority | PDR-002 |
| What does this stage authorise? | Assessment and a recommendation; approval to Execute Architecture is the next boundary | Solution Architect Role; Architecture Handover |

## Reuse Assessment and Evidence

The local bundled executable reports `codex-cli 0.165.0-alpha.1.2`. Read-only help exposes `exec`, JSON event output, structured output, explicit session resume, sandbox choices and an experimental app-server. Node and Python executables are present. No SDK dependency, runtime connection, account entitlement, event compatibility or permission enforcement was tested; help/installation is not behavioural evidence. The CLI reported it could not create PATH aliases because of filesystem permissions; no repair was attempted.

Official [Codex SDK documentation](https://learn.chatgpt.com/docs/codex-sdk) describes programmatic local agent control and recommends the SDK for job automation. The [non-interactive interface](https://learn.chatgpt.com/docs/non-interactive-mode) supports session continuation. [App-server documentation](https://learn.chatgpt.com/docs/app-server) covers richer approval/history/event integration. These establish reuse candidates, not compatibility with this installed alpha release or EOS assurance guarantees.

| Option | Assessment | Recommendation |
| --- | --- | --- |
| Existing Room/Continue and Markdown alone | Preserves methodology and is the manual baseline; current instructions do not establish unattended scheduling, enforced state transitions or reliable recovery | Retain as independent operating mode and comparison baseline |
| Local Codex SDK/CLI execution adapter plus minimal EOS coordination | Reuses the model execution engine, sessions and event/permission facilities; EOS supplies only Role routing, durable evidence reconciliation and operator decisions | Preferred direction for detailed Architecture, conditional on compatibility and enforcement |
| App-server client | Richer bidirectional operator/approval surface, but larger integration and experimental local tooling | Assess only if the supported job interface cannot preserve necessary approvals/events; return if effort/scope materially increases |
| Custom agent runtime or central service | Reimplements execution and expands support/identity/operations before evidence warrants it | Do not pursue for this milestone |

No new paid service, dependency installation or runtime development has occurred. Reuse must be demonstrated before a custom fallback is proposed. Existing local task tools also require explicit authorisation for messaging/creation and do not automatically provide a durable EOS controller merely because they are available in this conversation.

## Proposed Architectural Direction

Use a local, single-initiative coordinator around an existing supported Codex execution interface. Repository artefacts and approved decision records remain authoritative. Runtime records preserve execution facts and resumable references; they cannot approve product scope, overwrite decisions or close reviewer findings.

Prefer the already-present `codex exec --json` job interface for the first sequential integration assessment, using explicit session identities and structured outputs. Compare the SDK before implementing invocation glue; use it where it reduces maintained code and preserves the controls. If the SDK is selected, its TypeScript interface is a scoped reuse option rather than a universal EOS technology rule. Detailed Architecture should confirm compatibility and record any justified Nestgrid-baseline deviation in a TDR before implementation. No package, language or architecture technology is treated as already approved by this document.

### Product Shape and Proposed Physical Organisation

Preserve the existing repository structure. Propose one optional local tool with responsibility-based separation of operator input, EOS orchestration policy/state, evidence access and provider execution adapter; no eight-capability module structure or distributed service topology. If new source is justified, use one bounded `tools/` area with corresponding tests under the existing repository convention, without relocating the handbook, Roles, Profiles, templates or authoritative `docs/` records.

Logical responsibilities remain separate: workflow rules depend on EOS authority and evidence contracts, not SDK objects; adapters map provider events/identities into those contracts; presentation exposes state/decisions; persistence is replaceable. The methodology has no dependency on any executable package. Detailed file layout and persistence choice belong in the Architecture Pack after approval, proportionate to a local tool.

## Key Architectural Decisions to Formalise

| Area | Proposed direction and required proof |
| --- | --- |
| Durable state | Persist initiative/input revisions, Role and performer, action intent, attempt identity, verified result/evidence, blocker and next owner. Keep approvals in their authoritative records. Re-read inputs before transition; pause on superseded/conflicting authority. Use one writer initially; select the simplest local atomic persistence in detailed design. |
| Automatic routing | A deterministic transition check validates required inputs, owner, evidence and gate decision before invoking the next Role. Model recommendations are inputs, not transition authority. Consultation is recorded separately. Recognise legacy flat routing explicitly or pause when interpretation is ambiguous. |
| Controlled execution | Use existing enforceable permission facilities for a dedicated approved-content workspace and bounded commands. Constrain worker filesystem/network/tools and environment; do not inherit access to arbitrary connectors, operator files, live sockets or credentials. Trusted provider authentication must remain outside model-readable task content. Prove restrictions on safe fixtures rather than attempting prohibited live actions. |
| Recovery | Record an attempt before dispatch and a verified result before advancing. On interruption with unknown outcome, inspect authoritative evidence before retry. Resume by explicit saved identity, never by whichever session is most recent. Pause for unknown consequential outcomes; do not claim exactly-once external execution. |
| Independent assurance | Invoke a performer separate from implementation with fresh review context and authoritative criteria; restrict write access to its own review output. Pass evidence, not implementation conclusions as the framing. Keep approval, findings, owner responses and reviewer confirmation distinct. A fork inheriting implementation history is not an isolation proof. |
| Operator control | Text-based start/status/pause/resume and consolidated decision display; show current owner, input revisions, evidence, uncertain attempts and blocked actions. Preserve manual intervention as a traceable event. |
| Evidence and portability | Sanitised evidence identifies command/input revision, operating account, outcome and limits. Provider thread/token metadata stays behind an adapter. Version configuration, reject invalid overrides and test a non-Nestgrid configuration before claiming broad adoption. |

Workspace-write permission alone is insufficient for excluding Docker/SSH effects or protected reads. If the existing host cannot enforce the required boundary without relaxing policy, the action is ineligible: narrow it or return for a decision before execution. Model-provider transport may need network access; that does not grant worker tools network access. Authentication/billing uses existing approved account facilities, with no credential inspection in this assessment.

## Genuine Infrastructure Work-Item Assessment

### SEC-011 — Do Not Select as the Complete Pilot

Latest inspected Infrastructure Engineering Report v5.6, Quality Assessment v5.0 and Security Assessment v4.6 show that repository-level diagnostic and Finance probe corrections are already accepted with runtime conditions. Current work is Harper obtaining a qualifying disposable local Docker executor, then Morgan after successful retained PostgreSQL evidence. No current runtime availability was probed. It offers one clear future handover, carries Docker/image-pull permissions, and does not naturally supply the accepted three transfers. Keep it as a recovery/blocker case and on its existing owner route; do not reopen completed Engineering to lengthen it.

### Recommended Alternative Candidate — IR-005 Compatibility-Entrypoint Regression

**Propose the actual missing committed regression for refusal through Infrastructure's compatibility `scripts/deploy.sh` entrypoint when required remote SSH inputs are absent.**

Evidence in the approved Infrastructure canonical review v3.5 assigns IR-005 to Engineering, calls for refusal-asserting tests through Quality and Security, and requests corrected-guard evidence in a later review. More recent owner evidence distinguishes the existing guard correction from missing exact-entrypoint coverage: Quality Assessment around its 2026-10-21 M1 assessment, Security Assessment's M1 disposition, and Implementation Report's IR-005 reconciliation. Current tests inspect runtime-context/guard behaviour, but that specific entrypoint refusal remains a documented regression gap. These records must be rechecked for freshness before selection.

The bounded proposal is to extend the isolated repository-fixture regression through the real compatibility entrypoint, asserting missing SSH user/key refusal, absence of downstream deployment calls and absence of successful deployment evidence, while retaining valid-target control cases. Reuse `tests/runtime-docker-context.sh`, its Docker double and the isolated-copy approach in `tests/development-deploy-order.sh`. All inputs are synthetic; real Docker/SSH/network/operator configuration and deployment are excluded. If a product-code defect appears, return it to Engineering within existing scope or escalate any material design change; no extra defect is presumed.

The existing responsibilities justify **Engineering → Quality → Security → targeted Independent Review**: Engineering supplies the regression/evidence; Quality checks it independently; Security checks the wrong-target/refusal control; the reviewer reassesses its canonical finding. Those are three potential eligible transfers, not three claimed completions. Current top-level Infrastructure routing covers other increments, so scoped owner handovers and a targeted review mandate must be established before execution. The final executable work item remains a Product/Sponsor selection, and IR-PD-001 remains Open until the plan and evidence are independently assessed. This recommendation proposes a candidate substitution, not a change to the accepted targets or protected boundaries.

IR-028 was considered but not selected merely because its register is Open: current tests already contain key-membership checks and corrected provenance details, so source evidence does not justify reimplementing that completed work. Historical open findings alone are not proof of new Engineering work.

## Consultation and Ownership

- **Evelyn — Product Owner:** the alternative fits the approved Infrastructure proving-ground boundary if confined to existing real regression obligations. Preserve the approved scope v0.2 and targets; request Sponsor endorsement of the alternative rather than silently replacing the candidate. Product retains IR-PD-001's response and material scope/acceptance decisions.
- **Mason — Software Engineer:** identified the documented IR-005 gap, existing fixture reuse and owner route. Estimates 0.5–1.5 additional Engineering days for the bounded regression increment; re-estimate if a production defect needs correction. Existing CLI help strengthens reuse feasibility but proves no enforcement.
- **Harper — Quality Engineer:** SEC-011 supplies only one clear future transfer; current IR-028 corrections do not justify another remediation cycle. IR-005 is a credible remaining regression gap: later validation must assert refusal before any Docker action or success record, with a valid-target control. Cover stale/conflicting routing, denied execution and interrupted unknown outcomes. These are test recommendations, not freshly executed results.
- **Morgan — Security Engineer:** wrong-target/refusal controls justify Engineering, Quality, Security and targeted Independent Review for IR-005 if the candidate is selected. Enforce filesystem/network/tool limits outside model instructions; handle inherited configuration, connectors, environment and grants explicitly on start/resume/fork. Missing enforcement blocks execution. A distinct performer and fresh read-only review snapshot are required; a renamed Profile or implementation fork does not prove independence. SEC-011 remains Medium/Open on its own route.

## Principal Risks, Effort and Trade-offs

Retain the early 2–4 Architecture, 5–8 Engineering and 2–3 assurance person-day ranges as uncommitted planning inputs. The IR-005 regression allowance is an additional 0.5–1.5 Engineering days if not included in the later integrated plan; identify that explicitly to avoid double-counting. Product/operator/Design/Documentation participation and waiting are additional. A custom integration previously estimated at 10–15 Engineering days is an alternative requiring re-estimation and a decision, not an automatic extension.

No monetary budget is requested and no extra expenditure is proposed. Existing subscription quota still has opportunity cost; detailed planning must record attributable usage, retries, elapsed time and Sponsor minutes, distinguishing account totals from pilot usage. No measured baseline or savings claim is fabricated. After approval to Execute Architecture, refine the smallest plan and resource needs; before implementation, retain the proposed two-Engineering-day checkpoint and return if forecast exceeds the preferred scope or controls cannot be enforced.

Main uncertainties: SDK/CLI compatibility, enforceable isolation with existing account access, evidence reconciliation under interruption, review independence, and current work-item eligibility. This recommendation is feasible in concept but not runtime-verified. A broad custom platform is not the fallback for an unmet control.

## Open Questions and Proposed Architecture Artefacts

During approved Architecture Execute: verify supported interface contracts and effective permissions without running the Infrastructure pilot; select local persistence and final physical organisation; define the input/state/action/evidence contracts and failure/recovery matrix; obtain scoped Role handovers for the proposed candidate; refine acceptance coverage, resources and effort with Product and Engineering.

Produce one proportionate Architecture Pack with those contracts, operating model and validation plan. Add ADR/TDR records only for enduring decisions, including any local runtime baseline deviation. Then use the existing Architecture Review and Engineering readiness/plan process before requesting implementation. No additional Role or lifecycle gate is proposed.

## Approval Gate and Required Sponsor Decision

**Recommend approval to Execute detailed Architecture on the reuse-first local adapter direction, with IR-005 endorsed as the alternative feasibility candidate and SEC-011 retained separately.** This would permit the Architecture Pack and concrete pilot proposal, not implementation, Infrastructure validation or a final executable pilot selection. Preserve IR-PD-001 Open until real coverage is established and reviewed.

| Authority | Date | Decision | Boundary |
| --- | --- | --- | --- |
| Project Sponsor | Pending | Architecture Recommend decision required | Approve/revise direction and candidate assessment; no implementation/live execution or new expenditure requested |

Whole-artefact consistency was checked against approved Product inputs and the issued handover. The approved Product definition and canonical Independent Reviews are not modified by this recommendation.
