# Documentation

This directory contains durable records for the Nestgrid Engineering Operating System.

The canonical Engineering Handbook is composed of the books in `/books`.

The canonical [Product Review v0.7](initiatives/2026-08-engineering-operating-system-runner/reviews/Executable%20EOS%20Product%20Definition%20Independent%20Review.md) retains IR-PD-001 Medium/Open: prospective Engineering → Independent Reviewer → Quality → Security coverage is credible, completion unproven. The separate [Architecture Review v0.2](initiatives/2026-08-engineering-operating-system-runner/reviews/Local%20EOS%20Architecture%20Independent%20Review.md) confirms owner revision `a3cc206`, resolves IR-LA-001/002 at design level and recommends **Proceed to existing Sponsor Architecture Pack approval**. The current [Architecture Recommendation v0.4](initiatives/2026-08-engineering-operating-system-runner/artefacts/02%20Architecture/Architecture%20Recommendation.md) records ADR-009 approval of the original v0.3 direction; Product approval remains complete.

Approval authority remains [PDR-004](decisions/PDR-004-approve-independent-eos-product-definition.md) for Product v0.3 and [ADR-009](decisions/ADR-009-approve-local-eos-architecture-execution.md) for Architecture Execute only. [Pack v0.2](initiatives/2026-08-engineering-operating-system-runner/artefacts/02%20Architecture/Architecture%20Pack.md) remains **In Review** until Sponsor approval; the current next responsible Role is Project Sponsor. Pack approval and explicit Engineering implementation authority remain pending; mandatory Engineering readiness/conformance follows approved Architecture before implementation. No further Product approval, new gate, implementation or consuming-product work is authorised.

## Contents

`artefacts/01 Discovery/`

The [canonical EOS Product Brief](artefacts/01%20Discovery/Product%20Brief.md) and initiative [Pilot Scope](initiatives/2026-08-engineering-operating-system-runner/artefacts/01%20Discovery/Pilot%20Scope.md) v0.3 are Approved. The [Architecture Handover](artefacts/01%20Discovery/Architecture%20Handover.md) v1.4 reconciles the completed Product handover with the separate confirming review and routes to existing Sponsor Pack approval, retaining explicit Engineering authority and mandatory readiness/conformance. The original [Sponsor Capability Specification v0.1](artefacts/01%20Discovery/Product%20Capability%20Specification%20v0.1.md) body is preserved with separate applicability notices.

[PDR-001](decisions/PDR-001-eos-product-boundary-and-product-definition.md) records historical opportunity authority; [PDR-002](decisions/PDR-002-approve-eos-product-definition.md) preserves the v0.2 Product approval. [PDR-003](decisions/PDR-003-eos-product-independence.md) governs current applicability: EOS is self-contained and independently distributable, with no repository, runtime, configuration, workflow, template or acceptance dependency on consumer products. Its Room performs EOS work only; consumer adoption testing is separate in each consumer's own Room. Original approvals, requirements and targets are preserved except the explicitly superseded consumer-pilot strategy; complete original records remain in Git history.

The approved first delivery priority is EOS context/configuration resolution and durable authorised continuation, supported by generic samples and controlled fixtures. Three genuine eligible handovers remain required; simulations and reconciliation are not runtime acceptance evidence. The Sponsor approved Product v0.3 and retained-history treatment in PDR-004 on 2026-10-29. ADR-009 subsequently approves the original Architecture Recommendation v0.3 direction and Python/SQLite for Architecture Execute only; the confirming Architecture review now returns the Pack to existing Sponsor Pack approval before Engineering. Product remains Approved v0.3; no Discovery reset, Product reopening, new gate or implementation authority follows. The current Approved [Architecture Recommendation v0.4](initiatives/2026-08-engineering-operating-system-runner/artefacts/02%20Architecture/Architecture%20Recommendation.md) and [Repository Independence Assessment](initiatives/2026-08-engineering-operating-system-runner/artefacts/02%20Architecture/Repository%20Independence%20Assessment.md) retain their Architecture ownership and evidence limits; retained-history treatment is approved, runtime independence is unverified.

The reviewed Pack sequences provider-free context/status, validated authority/configuration, provenance and a durable snapshot first, without worker dispatch or consequential decision acceptance. Controlled continuation follows verified controls within the same milestone; all acceptance targets remain unchanged.

`decisions/`

Decision records for significant choices made while evolving the operating system.

`initiatives/`

Scoped lifecycle runs used to improve the operating system.

`reviews/`

Independent Review artefacts for the operating system itself.

---

## Navigation

**Handbook**

- [Engineering Handbook](../books/README.md)

**Workflows**

- [Workflows](../workflows/README.md)

**Repository**

- [Nestgrid Engineering Operating System](../README.md)
