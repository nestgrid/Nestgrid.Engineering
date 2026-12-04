# Decisions

This directory contains decision records for significant choices made for Nestgrid Engineering Operating System.

Decision records preserve context, rationale, alternatives and consequences so future readers can understand why decisions were made.

## Decision Types

- `BDR` - Business Decision Record.
- `PDR` - Product Decision Record.
- `TDR` - Technical Decision Record.
- `ADR` - Architectural Decision Record.

## Decision Status

- `Proposed` - Under consideration.
- `Accepted` - Current agreed direction.
- `Deprecated` - No longer recommended for new work.
- `Superseded` - Replaced by a later decision.
- `Rejected` - Considered but not chosen.

## Records

| ID | Title | Type | Status | Date |
| --- | --- | --- | --- | --- |
| [ADR-001](ADR-001-use-markdown-first-documentation.md) | Use Markdown-First Documentation | Architecture | Accepted | 2026-07-19 |
| [ADR-002](ADR-002-adopt-engineering-operating-system-structure.md) | Adopt Engineering Operating System Structure | Architecture | Superseded | 2026-08-04 |
| [ADR-003](ADR-003-adopt-books-and-workflows-structure.md) | Adopt Books and Workflows Structure | Architecture | Accepted | 2026-08-04 |
| [ADR-004](ADR-004-adopt-role-based-methodology.md) | Adopt Role-Based Methodology | Architecture | Accepted | 2026-08-04 |
| [ADR-005](ADR-005-adopt-roles-and-profiles-separation.md) | Adopt Roles and Profiles Separation | Architecture | Accepted | 2026-08-04 |
| [ADR-006](ADR-006-adopt-opportunity-exploration-workflow.md) | Adopt Opportunity Exploration Workflow | Architecture | Accepted | 2026-08-05 |
| [ADR-007](ADR-007-adopt-operationalisation-as-cross-cutting-concern.md) | Adopt Operationalisation as Cross-Cutting Concern | Architecture | Accepted | 2026-08-06 |
| [ADR-008](ADR-008-record-platform-operations-ownership.md) | Record Platform Operations Ownership | Architecture | Accepted | 2026-10-20 |
| [ADR-009](ADR-009-approve-local-eos-architecture-execution.md) | Approve Local EOS Architecture Execution | Architecture | Accepted; no implementation authority | 2026-10-29 |
| [ADR-010](ADR-010-approve-eos-pack-and-bounded-engineering.md) | Approve EOS Pack and Bounded Engineering | Architecture | Accepted; readiness/conformance before implementation | 2026-10-29 |
| [PDR-001](PDR-001-eos-product-boundary-and-product-definition.md) | EOS Product Boundary and Product Definition | Product | Accepted; consumer-pilot direction superseded by PDR-003 | 2026-10-28 |
| [PDR-002](PDR-002-approve-eos-product-definition.md) | Approve EOS Product Definition and Architecture Feasibility | Product | Accepted v0.2 approval retained; consumer-candidate direction superseded by PDR-003 | 2026-10-28 |
| [PDR-003](PDR-003-eos-product-independence.md) | EOS Product Independence and Initial Milestone Correction | Product | Accepted governing boundary; reconciled Product v0.3 approved by PDR-004 | 2026-10-28 |
| [PDR-004](PDR-004-approve-independent-eos-product-definition.md) | Approve Reconciled EOS Product Definition | Product | Accepted Product approval; subsequent Execute authority in ADR-009 | 2026-10-29 |
| [TDR-001](TDR-001-number-lifecycle-artefact-directories.md) | Number Lifecycle Artefact Directories | Technical | Accepted | 2026-07-22 |
| [TDR-002](TDR-002-establish-technology-baseline.md) | Establish Technology Baseline | Technical | Accepted | 2026-07-24 |
| [TDR-003](TDR-003-local-eos-runtime-and-provider-boundary.md) | Local EOS Runtime and Provider Boundary | Technical | Accepted; Pack approved in ADR-010 | 2026-10-29 |

## Guidance

Use [Decision.Template.md](../../templates/Decision.Template.md) when creating a new decision record.

Decision records should be concise, specific and honest about trade-offs.

---

## Navigation

**Decision Guidance**

- [Decisions](../../books/06%20Decisions/README.md)

**Engineering Lifecycle**

- [Engineering Lifecycle](../../ENGINEERING-LIFECYCLE.md)

**Repository**

- [Nestgrid Engineering Operating System](../../README.md)
