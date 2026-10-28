# Local EOS Orchestration Pilot — Bounded Initiative Scope

```yaml
title: Local EOS Orchestration Pilot Scope
eos_version: 1.3.0
version: 0.2
status: Approved
owner: Product Owner
produced_by: Product Owner
consumed_by: Independent Reviewer, Project Sponsor, Solution Architect, Software Engineer
date: 2026-10-28
related_decisions: PDR-001, PDR-002
related_repositories: engineering, infrastructure
handover_routing:
  next_stage: Architecture assessment and Recommend
  next_role: Solution Architect
  next_profile: Gideon
  next_action: Assess SEC-011 candidate suitability with Product, Engineering, Quality and Security; recommend genuine real-work coverage without changing the three-handover target. Follow PDR-002 and the Architecture Handover.
  approval_required: Conditional scope v0.2 approved under PDR-002 for Architecture assessment only; Architecture Execute and implementation/pilot execution approvals remain required.
  blockers: SEC-011 lacks a qualifying local runtime executor; invocation/permission controls unverified; three real handovers are not established for this work item.
```

## Authority and Objective

[PDR-001](../../../../decisions/PDR-001-eos-product-boundary-and-product-definition.md) authorised Product Definition. [PDR-002](../../../../decisions/PDR-002-approve-eos-product-definition.md) approves Product Brief v0.2 and this conditional scope v0.2 for Architecture assessment. The [canonical Product Brief](../../../../artefacts/01%20Discovery/Product%20Brief.md) owns product requirements and acceptance targets. SEC-011 remains a candidate, not the selected executable pilot. No code, runtime test, deployment or orchestration implementation is authorised here.

Use the existing local Codex environment to prove reliable routing, durable recovery, controlled execution and reduced Sponsor intervention. External adoption remains a requirement for the product; the first adapter is allowed to be Codex-specific without making Codex part of universal methodology.

## Proposed Real Work Item

**Complete the outstanding SEC-011 isolated PostgreSQL runtime assurance and route verified Quality evidence to Security.**

Repository inspection on 2026-10-28 found:

- Infrastructure Engineering Report v5.6 records corrected PostgreSQL role diagnostics and Finance Runtime Contract v1.1 healthcheck integration.
- The later Quality Assessment v5.0 and Security Assessment v4.6 accept those repository-level corrections with runtime conditions. Security routes the outstanding runtime verification back to Harper. Engineering's older Quality routing must not override those later authoritative handovers.
- SEC-011 remains Medium/Open because real fresh-volume PostgreSQL initialization, migration, role attributes and privilege denials have not been verified. The last recorded local executor had an unsuitable active context and socket access denial. Present executor availability is unverified.
- The unchanged `infrastructure/tests/postgres-finance-role-runtime.sh` requires an explicit opt-in, local default Unix-socket Docker context, isolated synthetic state, a public image pull and guarded image/container cleanup. The existing diagnostic-double regression does not prove PostgreSQL behaviour.

The real next path is **Harper / blocked on qualifying executor → Quality evidence if eligible → Morgan after a successful retained result**. Rowan/Platform and deployment remain gated. A failure returns the defect to Engineering through its normal authority; no failure is invented to lengthen the workflow.

Source records, all in the separate Infrastructure repository:

- `docs/artefacts/03 Engineering/Implementation Report.md`, v5.6.
- `docs/artefacts/04 Quality/Quality Assessment.md`, v5.0, including SEC-011 reassessments dated 2026-10-21 through 2026-10-28.
- `docs/artefacts/05 Security/Security Assessment.md`, v4.6.
- `tests/postgres-finance-role-runtime.sh` and `tests/postgres-finance-role-runtime-contract.sh`.

These are evidence identifiers rather than absolute workstation links so the EOS record remains portable. Resolve them in the approved Infrastructure checkout and pin its revision at pilot start. No Infrastructure source, artefact or state was changed during this Product Definition.

### Why This Candidate

It is required by existing product work and has clear ownership, acceptance and a real blocker. It tests whether EOS can recover the current state despite older routing fields, distinguish synthetic checks from runtime evidence, pause before an unavailable/unauthorised action and hand over a verified outcome. It does not require a new feature solely for the EOS demonstration.

It is **conditionally suitable, not execution-ready**. Product endorsement does not provide Docker access or allow an executor/context change. Those actions and image-pull/network permissions must be specified in the later implementation proposal. If the item completes independently before pilot start, select another real outstanding Infrastructure item through Product/Sponsor review; do not replay it as new delivery.

### Coverage Limitation

This item may yield only one additional successful Quality-to-Security handover. Preserve Product Brief AC-03's three-consecutive-handover target; report it as incomplete until real eligible work establishes it. Replayed history and synthetic fixtures do not count. No acceptance target is waived by this proposal. If full milestone coverage needs a broader real work item, return that scope change for decision before implementation approval.

The first slice can validate blocked-state recovery without starting Docker. It cannot on that basis be called a completed executable pilot or SEC-011 closure.

## In Scope for the Future Implementation Proposal

- One active initiative and sequential routing in local Codex using existing resources.
- Effective policy/authority discovery, current owner and evidence references, status and pending decisions.
- Relevant specialist consultation before material decisions; return loops only when work actually requires them.
- Durable intent/attempt/result/blocker state and reconciliation after interruption.
- Existing Role-specific validation and a minimum mandatory-policy check with failure evidence.
- Controlled actions and audit evidence at the selected execution boundary.
- Independent review by a performer separate from implementation, with authoritative finding/disposition routing.
- Text-based operator journeys and a task-oriented quickstart.

Existing repository-level synthetic tests may be reused for safe acceptance fixtures after approval. Real Docker execution is a separate eligibility question within the proposed work item, not a consequence of test-double success.

## Exclusions and Execution Controls

- No live infrastructure, remote Docker, SSH targets, production deployment, protected credentials, operator environment files, authoritative database volumes or production data.
- No commissioning or use of `dev-01`, `test-01` or other live targets, permission relaxation, context switching, credential acquisition or background runtime installation to bypass an unavailable executor.
- No API purchase, subscription change, central service, multi-organisation capability, advanced IAM, dashboard or parallel initiative scheduler.
- No automatic commits, PR creation/merge or release as an acceptance prerequisite. Any proposed repository operation requires existing permissions, approval, human account attribution and branch protections.
- No expansion into Finance until Infrastructure results justify it and the Sponsor chooses continuation.

Architecture must identify whether the selected environment can enforce these exclusions. Model instructions alone do not establish enforcement. Docker access is particularly material: workspace filesystem restrictions alone do not constrain daemon side effects. If controls are insufficient, exclude the action or return with a revised proposal.

## Manual Coordination Baseline

### Observed Repository Evidence

The Quality record documents at least three historical directed Role transfers in the SEC-011 correction cycle on 2026-10-21: Quality returned defects to Engineering, Engineering's correction (`5d62fc6`) returned to Quality, and Quality handed its conditional acceptance to Security. These establish a real feedback loop, not a measured baseline of elapsed time, Sponsor intervention or confirmed transition completion.

The later 2026-10-26 executor assessment records a blocked runtime attempt before test invocation. Quality v5.0 and Security v4.6 retain the runtime limitation. Recovery required reading multiple artefacts and distinguishing their current handovers from older instructions. No active test, executor probe or intervention was performed for this baseline.

| Metric | Baseline available now | Collection for an approved pilot |
| --- | --- | --- |
| Role handovers | At least three historical directed transfers; current candidate has only one clearly eligible future successful handover | Count actual eligible completed transfers and source/target owners; separate review, consultation and reserved approval |
| Sponsor routing interventions | Not reliably recoverable from repository records | Record each routing-only prompt; count consequential decisions separately |
| Sponsor minutes | Not recorded | Operator records time answering/routing and time spent reconstructing state |
| Recovery effort | Multiple records and stale routing visible; no timed manual sample | Same starting snapshot/task for timed manual and executable recovery; list records read and assistance |
| Runtime cost | No task-attributed usage or billing baseline | Record model/settings, turns, retries, tokens if available, elapsed validation time and quota consumption; actual billed spend only where attributable |
| Quality/regression cost | Historical review returns documented; no comparable effort total | Record defect returns, repeat runs and reviewer effort to detect shifted coordination cost |

Before execution, capture a manual continuation/recovery observation on the agreed work snapshot where practical, without rerunning completed work or manufacturing approvals. Historical counts alone cannot support the 50% reduction claim. If no comparable baseline is possible, preserve the absolute results and explicitly report the reduction target as unverified. Do not infer zero cost or zero intervention from absent data.

## Early Specialist Consultation

These are feasibility inputs within Product Definition, not Architecture execution or independent assurance. Current Roles/Profiles were refreshed. Evelyn owns the Product synthesis.

- **Gideon — Solution Architect:** SEC-011 is a real but blocked candidate. Current Quality/Security routing supersedes older Engineering instructions. Assess durable state authority, flat versus nested routing interpretation, reliable interruption recovery, permission enforcement and distinct review performers. No architecture or technology is selected.
- **Mason — Software Engineer:** reuse Room rules, artefact metadata, Markdown validation and existing Infrastructure fixture patterns. Link checks do not prove routing semantics. Prefer supported local Codex execution facilities before writing an adapter. Exclude the SSH-based Infrastructure synthetic test dispatcher from this local pilot. Estimates below depend on a verified integration surface.
- **Harper — Quality Engineer:** keep real-work acceptance distinct from the controlled failure fixtures. Cover invalid routing/configuration, attempted-but-unrecorded actions, executor unavailability, denied actions and independent review. A skipped test is not a pass; the historical Quality results are evidence to inspect, not results of this consultation. Three handovers cannot be manufactured from one remaining transfer.
- **Morgan — Security Engineer:** enforce exclusions at execution boundaries; retain actual identity and sanitised evidence. Docker/image/network permissions and any account data access need a concrete later boundary. Keep credentials and production data excluded; no reviewer/performer self-approval.
- **Iris — Product Designer:** start/status/pause/decision/resume/recovery are the initial experience. Expose owner, blocker, supporting evidence and required operator choice in accessible text; record assistance and task time rather than claiming usability from document existence.
- **Quinn — Technical Writer:** keep the original capability draft, accepted opportunity, Product Brief and proposed pilot scope distinguishable. Test quickstart and recovery examples during delivery; capability availability must match evidence. Domain correctness stays with its owning Role.

## Feasibility, Reuse, Resources and Indicative Effort

Official [Codex app-server documentation](https://learn.chatgpt.com/docs/app-server) describes resumable threads, turns, execution events, interruption and approval handling. These are candidates for reuse, not proof of EOS workflow authority, independent review or availability in this installed environment. Architecture must compare supported automation interfaces and existing host facilities before choosing an integration.

The local bundled CLI reports `codex-cli 0.165.0-alpha.1.2`. This identifies the executable only; no thread, integration or permission experiment was run. The version query also reported it could not create PATH aliases because of filesystem permissions, so no environment repair or installation is assumed.

Official [authentication documentation](https://learn.chatgpt.com/docs/auth) distinguishes subscription access from usage-based API access. This assessment did not inspect credentials, establish the billing route or verify quota/installed-interface compatibility. Use non-secret account information during feasibility; never expose tokens to document cost.

| Work/alternative | Indicative effort | Basis and limit |
| --- | --- | --- |
| Architecture feasibility/reuse recommendation | 2–4 architect working days | One environment, one workflow; early Engineering, Quality and Security input; no full runtime platform design |
| Manual EOS baseline/invocation refinement only | 1–2 engineering person-days | Comparison/fallback; cannot satisfy automatic orchestration by relabelling manual prompts |
| Reuse existing local Codex facilities plus narrow EOS routing/policy support — preferred candidate | 5–8 engineering person-days | Includes an initial two-engineering-day interface feasibility checkpoint, engineering verification and recovery instructions; assumes supported invocation, permissions and evidence capture |
| Custom thin integration if host facilities leave gaps | 10–15 engineering person-days | Alternative engineering total, not additive to 5–8; requires a revised scope/investment proposal before commitment |
| Independent Quality/Security/review contribution | 2–3 person-days for executable option | Distinct performers/assurance; Product, operator and brief Design/Documentation participation also required |

Ranges are consultation judgements, low-to-moderate confidence and not commitments, a purchased budget or elapsed calendar duration. For the preferred executable option, Architecture plus Engineering plus assurance indicates **9–15 specialist person-days**, before unestimated operator/Product/Design/Documentation time and approval or executor waiting. Availability and parallel participation affect elapsed time; avoid scheduling promises from that sum.

Required resources: existing workstation/repositories, approved local Codex access, one Engineering owner, Architecture consultation and separate Quality/Security/review performers; an operator for decisions, observation and any later executor eligibility. The real runtime path additionally needs a qualifying disposable local Docker engine, image download and temporary disk/memory capacity; no new machine, paid service or resource purchase is proposed.

Runtime usage is unknown until a representative run. Record per-task usage where supported; account-wide totals may include concurrent work. Report subscription quota consumption separately from billed spend. No new financial cost is proposed and no monetary budget is requested. Any later additional purchase or billable integration must be disclosed for decision before use.

Proposed delivery control for later approval: checkpoint after the first two Engineering days; stop and re-estimate if controls/recovery fail, a custom integration is necessary, or forecast exceeds eight Engineering days plus three assurance days. Architecture's 2–4 day range is separate. This is a proposed effort bound, not present authority to spend or execute.

## Acceptance Application and Exit

Use Product Brief AC-01–10 without weakening the Sponsor-accepted targets. Retain each target as met, failed, blocked or unverified with evidence. The single work item's handover limitation is explicitly unresolved; controlled fixtures may test denial/recovery but cannot close the real-work target. A blocked correct route is evidence of correct state recovery, not full pilot success.

Revalidate the Infrastructure input revision and work status immediately before any authorised execution. Stop for stale/contradictory routing, uncertain action outcome, unavailable permitted executor, new privileged requirement, unbounded retry/cost or effort beyond the agreed ceiling. Preserve completed independent work rather than replaying it.

At pilot exit, review all acceptance results, Sponsor effort, total specialist effort, runtime usage and product delay. Recommend continue, reduce/rework or stop; Finance needs a separate positive continuation decision.

## Product Approval Recommendation

The separate [Discovery Review](../../reviews/Executable%20EOS%20Product%20Definition%20Independent%20Review.md) recommends Proceed with conditions. The Sponsor approved this conditional scope v0.2 under PDR-002, endorsing SEC-011 only as a feasibility candidate. This is not a complete executable milestone proposal. Architecture must return a concrete approach, indicative effort and eligibility/evidence plan; if the candidate cannot naturally demonstrate the accepted requirements, recommend a more suitable genuine Infrastructure item through Product/Sponsor authority. Preserve all targets and boundaries until an explicit decision changes them.

## Product Owner Response to IR-PD-001

**Owner disposition (2026-10-28): address through a required coverage proposal before implementation approval; finding remains Open.** Product agrees with the evidenced gap, not a weakening of AC-03. Carry this condition into the Architecture Handover after Product approval. Product and Architecture must identify genuine remaining work supporting the target, recommend a replacement candidate, or return any material scope/target change to the Sponsor. Do not manufacture stages, count replayed historical transfers or claim fixture tests as real handovers. No risk acceptance or formal deferral is inferred.

The Sponsor has approved Product Definition and conditional candidate feasibility with this dependency explicit (PDR-002). Implementation approval must wait for a concrete coverage proposal and necessary review. Gideon will consult Product, Engineering, Quality and Security before recommending the final executable pilot. Effort estimates are acknowledged for planning only; no monetary budget is required unless additional expenditure is proposed.

Version 0.2 adds this owner response, review reference and current Sponsor routing to the reviewed v0.1 scope. It does not change the candidate, acceptance targets, boundaries, estimates or authorised actions. Review v0.1 preserves the original inspected fingerprints.

Subsequent approval/routing update: PDR-002 approves the conditional v0.2 scope for Architecture assessment and preserves IR-PD-001 Open. The approved targets and scope limits are unchanged; no implementation/execution authority is added.
