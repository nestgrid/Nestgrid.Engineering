# PDR-003: EOS Product Independence and Initial Milestone Correction

> Current applicability — 2026-10-29: the supplied decision body and subsequent approval text below are preserved verbatim. Their Execute-unauthorised or Recommend-only statements record authority at those original approval points, not the current state. [ADR-009](ADR-009-approve-local-eos-architecture-execution.md) subsequently authorises Architecture Execute only for the approved v0.3 direction/Python/SQLite. The PDR-003 Product boundary, approved Product v0.3 requirements and acceptance targets remain unchanged. Use the latest [Architecture Pack](../initiatives/2026-08-engineering-operating-system-runner/artefacts/02%20Architecture/Architecture%20Pack.md), [canonical Architecture review](../initiatives/2026-08-engineering-operating-system-runner/reviews/Local%20EOS%20Architecture%20Independent%20Review.md) and [canonical Product review](../initiatives/2026-08-engineering-operating-system-runner/reviews/Executable%20EOS%20Product%20Definition%20Independent%20Review.md) for current findings and routing. The existing Sponsor Pack approval, explicit Engineering implementation authority and mandatory readiness/conformance remain required; no further Product approval or new gate is created. No implementation or consuming-product work is authorised.

## Status

Accepted — supplied Sponsor correction; Architecture Execute remains unauthorised.

## Type

Product

## Date

2026-10-28

## Owners

- Project Sponsor

## Context

The Sponsor explicitly corrected the pilot strategy and established a firm independence boundary after considering the Architecture Recommendation. This records the supplied decision. It partially supersedes PDR-001/PDR-002's consumer-based proving-ground direction and the former candidate recommendations, while preserving the EOS vision, capability requirements, priorities and measurable acceptance targets.

## Decision

- Nestgrid.Engineering is a self-contained, portable product. Its repository, methodology, configuration, runtime, workflows, templates and acceptance requirements must not depend on or couple to consuming products.
- The EOS Engineering Room develops EOS only. Consumer work belongs in each consumer's repository and Engineering Room. No consumer work item is an EOS pilot candidate.
- Develop and validate the initial milestone through genuine EOS development, generic sample projects and controlled fixtures. Preserve three genuine eligible handovers without Sponsor routing prompts. Do not manufacture work or count simulated handovers as delivery evidence.
- Future consumer adoption testing is separate and uses the consumer's own engineering context; it is not a prerequisite for developing or accepting the initial EOS milestone.
- Assess references throughout EOS, including approved decisions, Product records, Architecture, reviews, examples, templates and configuration. Eliminate consumer coupling/references from current reusable content. Preserve history and independent evidence; recommend proportionate archival or supersession rather than silently rewriting records or rewriting documentation wholesale.
- Endorse reuse-first Architecture in principle: prefer existing execution capabilities, with minimal custom orchestration where justified. This is not authorisation to Execute Architecture.
- Gideon coordinates the correction with the Product Owner, who owns Product Definition/scope reconciliation, and consults Documentation and affected Roles. Reconcile material changes through existing ownership, independent review and approval boundaries before detailed Architecture.
- Preserve the existing capability specification and vision; do not restart Discovery or add lifecycle gates. No implementation, consumer execution or material expansion beyond this correction is authorised.
- Consolidate material decisions for the Sponsor and stop at the next appropriate approval boundary.

## Consequences and Authority

This decision overrides conflicting consumer-pilot instructions in earlier records. The correction is approved; revised Product artefact versions still pass through the existing review/Product approval process. Historical approval and review evidence remain historical evidence, not current continuation routes. Detailed Architecture and implementation remain blocked until their existing approvals.

The current Runtime/CLI choice remains a scoped initial execution environment rather than a universal EOS dependency. No new dependency, paid service or change to Role authority is approved.

## Related Records

- [PDR-001](PDR-001-eos-product-boundary-and-product-definition.md) — earlier opportunity direction, partially superseded.
- [PDR-002](PDR-002-approve-eos-product-definition.md) — earlier Product approval and candidate direction, partially superseded.
- [Product Brief](../artefacts/01%20Discovery/Product%20Brief.md) — Product-owned reconciliation.
- [Initial Milestone Scope](../initiatives/2026-08-engineering-operating-system-runner/artefacts/01%20Discovery/Pilot%20Scope.md) — Product-owned reconciliation.

## Subsequent Product Approval — 2026-10-29

[PDR-004](PDR-004-approve-independent-eos-product-definition.md) records Sponsor approval of Product Brief/scope v0.3 and retained provenance in place with notices. This fulfils the Product reconciliation approval referenced above. PDR-003 remains the governing boundary; IR-PD-001 remains Open. Product handover now permits Architecture Recommend only; Execute and implementation remain unauthorised.
