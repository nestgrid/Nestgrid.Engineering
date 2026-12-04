# ADR-010: Approve EOS Architecture Pack and Bounded Engineering

## Status

Accepted — supplied Sponsor approval and bounded implementation authority.

## Type

Architecture

## Date

2026-10-29

## Owners

- Project Sponsor

## Decision

- Approve Architecture Pack v0.2 and its associated technical decisions.
- Authorise bounded Engineering implementation of the approved EOS milestone after Mason completes the existing readiness assessment, Implementation Plan and required conformance checks.
- Deliver provider-free context/configuration resolution, durable snapshots and status CLI first, with working code and automated tests. Then implement the Codex adapter, authorised routing, pause/decision/resume and recovery within the approved Architecture.
- Verify effective permissions/security using safe EOS-owned fixtures before genuine agent dispatch. Unsupported controls fail closed. Preserve Core/Runtime/Interfaces separation, the neutral contract, independent assurance, accurate evidence and all accepted requirements. Claude Code remains the next intended provider; its implementation is excluded from this increment.
- IR-PD-001 remains Open until verified. The early compatibility checkpoint identifies material blockers or incompatibilities; it is not an automatic Sponsor approval cycle.
- Prioritise working functionality and tests over documentation expansion. Use existing workflow, returning only for reserved decisions, material scope/Architecture change, additional expenditure, unresolved security controls or other existing governance requirements. No consuming-product work, deployment or privileged execution is authorised.

## Routing and Limits

Gideon records approval and completes handover through the approved Pack to **Mason / Software Engineer**. Readiness, plan and conformance precede implementation; they do not add another approval gate. Implementation authority is bounded by Product v0.3, PDR-003/004, ADR-009 and approved Pack v0.2/TDR-003. Safe fixture evidence is not genuine handover evidence. Provider availability or a model assertion cannot establish control verification, gate approval or independent assurance.

Architecture Review v0.2 resolved IR-LA-001/002 at design level; this decision does not claim runtime compatibility, enforcement, delivery acceptance or closure of IR-PD-001. Engineering Review and subsequent Quality/Security/Platform obligations remain within the existing lifecycle.

## Related Records

- [Architecture Pack](../initiatives/2026-08-engineering-operating-system-runner/artefacts/02%20Architecture/Architecture%20Pack.md).
- [Architecture Review](../initiatives/2026-08-engineering-operating-system-runner/reviews/Local%20EOS%20Architecture%20Independent%20Review.md).
- [TDR-003](TDR-003-local-eos-runtime-and-provider-boundary.md).
- [PDR-003](PDR-003-eos-product-independence.md).
