# ADR-008: Record Platform Operations Ownership

> Decision record for **Architecture**.

## Status

Accepted

## Type

Architecture

## Date

2026-10-20

## Owners

- Project Sponsor

## Context

The EOS previously left ongoing operational ownership after release implicit
between Platform readiness and the Operations guidance. The F1 Independent
Review finding identified the resulting ownership seam.

The Project Sponsor approved extending the existing Platform Engineer Role to
retain ongoing operational ownership after release. The decision needs a
durable record separate from the implementation and review-confirmation
commits.

## Decision

The Platform Engineer owns operationalisation, operational readiness and ongoing
Operations after release unless a separate, explicit and approved arrangement
assigns a specific responsibility elsewhere.

The Operations book remains guidance for monitoring, incident response,
maintenance, support expectations and operational learning. Operations is not a
new Role or an additional lifecycle stage.

## Rationale

This is the least structural change that closes the ownership seam. It reuses
existing Platform authority and keeps operational concerns visible through the
current lifecycle, artefact and review-gate model without creating an
unnecessary Role boundary.

## Alternatives Considered

### Create a New Operations Role

This would add a new Role, Profile and workflow boundary before evidence shows
that Platform cannot sustainably own the responsibility.

### Leave Ownership Implicit

This preserves the ambiguity identified by F1 and risks support, maintenance
and operational learning falling between lifecycle responsibilities.

## Consequences

- Platform retains responsibility for ongoing Operations after release.
- Platform Gate and handover artefacts must make support, escalation and
  operational learning explicit.
- A different owner requires an explicit approved arrangement and traceable
  decision.
- This decision does not constitute production release approval.

## Related Decisions

- [ADR-007: Adopt Operationalisation as Cross-Cutting Concern](ADR-007-adopt-operationalisation-as-cross-cutting-concern.md)

## Related Documentation

- [Platform Engineer](../../roles/Platform%20Engineer.md)
- [Operations](../../books/11%20Operations/README.md)
- [Review Gates](../../books/15%20Engineering%20Workflow/05%20Review%20Gates.md)

---

## Navigation

**Decision Index**

- [Decisions](README.md)

**Engineering Lifecycle**

- [Engineering Lifecycle](../../ENGINEERING-LIFECYCLE.md)

**Repository**

- [Nestgrid Engineering Operating System](../../README.md)
