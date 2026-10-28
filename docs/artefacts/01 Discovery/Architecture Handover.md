# Architecture Handover — Nestgrid.Engineering

```yaml
title: Nestgrid.Engineering Architecture Handover
eos_version: 1.3.0
version: 1.0
status: Approved
owner: Product Owner
produced_by: Product Owner
consumed_by: Solution Architect
date: 2026-10-28
related_decisions: PDR-001, PDR-002, ADR-001, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007, ADR-008, TDR-001, TDR-002
related_repositories: engineering, infrastructure, finance
related_artefacts: Product Brief v0.2, Pilot Scope v0.2, Executable EOS Product Definition Independent Review
handover_routing:
  next_stage: Architecture assessment and Recommend
  next_role: Solution Architect
  next_profile: Gideon
  next_action: Assess reuse-first local execution feasibility and genuine Infrastructure pilot coverage with Product, Engineering, Quality and Security; produce an Architecture Recommendation for Sponsor approval before Architecture Execute.
  approval_required: PDR-002 authorises assessment/Recommend only. Approval to Execute Architecture, pilot implementation and Infrastructure execution remain downstream.
  blockers: IR-PD-001 Open; no final pilot selected; control compatibility, recovery and actual resource requirements remain to assess. These constrain recommendation, not read-only assessment.
```

## Purpose and Approval Basis

Complete Discovery handover under the supplied Sponsor approval in [PDR-002](../../decisions/PDR-002-approve-eos-product-definition.md). The [Product Brief v0.2](Product%20Brief.md) and [conditional Pilot Scope v0.2](../../initiatives/2026-08-engineering-operating-system-runner/artefacts/01%20Discovery/Pilot%20Scope.md) are approved inputs. This handover is issued within that approval; it is not a separate approval of design or implementation.

## Problem Summary and Approved Vision

Reduce routine Sponsor orchestration while preserving decisions, Role authority, evidence and independent assurance. One EOS product comprises an independently usable portable methodology and optional execution. External adoption remains required; initial execution environment is existing local Codex. Infrastructure proves the approach first; Finance follows only where justified.

## Approved Scope and Capabilities

CAP-01–08 remain as defined in the Product Brief: effective configuration, automatic eligible routing, early consultation, measurable quality policy and judgement, accurate identity/permissions, independent assurance, durable state and usable operator controls. Initial delivery is one bounded real workflow with sequential execution and existing resources. The full acceptance set is authoritative, including three consecutive eligible handovers, interruption recovery, denied-action evidence, independent review and measured Sponsor effort.

Excluded: implementation at this stage, live Infrastructure operations, production deployment, protected credentials/data, broad integrations, advanced commercial/multi-organisation capabilities and material boundary changes. Commits/PR operations retain existing permissions, approvals, attribution and branch protection. No new expenditure is authorised or required to produce a recommendation.

## Product Shape Observation

The capabilities support one cohesive outcome of governed engineering delivery. They do not prescribe technical modules, services, repositories or language. Preserve the current Markdown-first authority and Roles/Profiles distinction. A Codex-specific adapter must not turn provider conventions into universal EOS policy.

## Outstanding Architectural Decisions

| Area | Required assessment |
| --- | --- |
| Reuse/invocation | Establish what existing local Codex/CLI/automation facilities support before proposing custom runtime development; distinguish documented capability, installed availability and verified behaviour |
| State authority | Reconcile durable runtime state with approved repository records; handle stale/flat/nested handovers, input revisions and conflicting authority |
| Automatic routing | Map Role ownership, consultation, completion evidence and approvals without deriving approval from model output or chat history |
| Permissions | Identify enforceable local action/filesystem/network boundaries, audit identity and denied actions; scrutinise Docker daemon effects separately |
| Recovery | Distinguish proposed, attempted, verified and uncertain outcomes; prevent blind retries and duplicate consequential actions after interruption |
| Assurance | Preserve a separate performer and independent evidence formation; separate a reviewer session from proof of identity/isolation |
| Pilot coverage | Assess SEC-011 with Product, Engineering, Quality and Security; recommend a suitable genuine item if it cannot naturally cover the accepted orchestration requirements |

## Known Risks, Assumptions and Open Questions

- IR-PD-001 remains Open: SEC-011 currently offers only one clear future Quality-to-Security transfer, not the accepted three. Do not replay completed work, invent failures/stages or expand scope merely to reach the count.
- Latest inspected Infrastructure Quality/Security records accept repository corrections but require real isolated PostgreSQL evidence. Candidate eligibility and current work may change independently; refresh at assessment and execution boundaries.
- Local Codex presence and official interfaces do not prove workflow enforcement or integration compatibility. No runtime experiment or protected input is authorised by this handover.
- Baseline evidence includes historical directed handovers, but reliable Sponsor minutes and task-level cost remain unavailable. Preserve this limit, propose practical collection and retain targets as unverified where comparison is impossible.
- Effort ranges are indicative only. Identify all specialist/operator effort, quota use and additional costs if proposed; do not impose a monetary budget for existing resources.
- EOS-wide review findings retain their separate owners/routes; this Product approval does not close them.

## Recommended Priorities and Required Return

1. Assess reuse and enforceable limits using safe read-only evidence, and compare local execution options against manual EOS operation.
2. Establish whether a real candidate naturally covers the accepted requirements, preserving Product/Sponsor ownership of material scope or target changes.
3. Recommend an approach to state, routing, permission enforcement, recovery and independent assurance; state uncertainties, alternatives, resource/effort implications and the smallest necessary Architecture artefacts.
4. Return at the Architecture Recommend gate for Sponsor approval to Execute Architecture. Do not produce an implemented runtime, run the pilot or treat this handover as approval of a physical architecture.

Whole-artefact consistency and directly affected Product records were checked. [Discovery Review](../../initiatives/2026-08-engineering-operating-system-runner/reviews/Executable%20EOS%20Product%20Definition%20Independent%20Review.md) and the Product response remain required context; consultation is not handover or approval.
