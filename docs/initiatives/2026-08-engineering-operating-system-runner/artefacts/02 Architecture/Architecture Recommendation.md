# Architecture Recommendation — Supersession and Product Reconciliation

```yaml
title: Local EOS Orchestration Architecture Recommendation
eos_version: 1.3.0
version: 0.2
status: Superseded
owner: Solution Architect
produced_by: Solution Architect
consumed_by: Product Owner, Independent Reviewer, Project Sponsor
date: 2026-10-28
related_decisions: PDR-003
related_repositories: engineering
related_work_items: IR-PD-001
handover_routing:
  next_stage: Sponsor Product reconciliation approval
  next_role: Project Sponsor
  next_profile:
  next_action: Consider reconciled Product Brief and milestone scope v0.3 with correction review v0.4; after Product approval return to a separate Architecture recommendation. Reuse-first remains endorsed in principle only.
  approval_required: Revised Product records require existing Product approval. Reuse-first is endorsed in principle only; Architecture Execute and implementation remain unauthorised.
  blockers: Former consumer-work-item pilot recommendation withdrawn; genuine EOS milestone coverage and historical distribution treatment require reconciliation.
```

## Current Authority

[PDR-003](../../../../decisions/PDR-003-eos-product-independence.md) is the supplied Sponsor correction. It supersedes the previous pilot strategy and the request to authorise Architecture Execute in this document's v0.1. Consumer work items are not candidates for the EOS milestone. The EOS Engineering Room develops EOS only.

The previously approved capability requirements, Product vision and measurable targets stand. Product owns the revised Product Definition and scope; the current [Product Brief](../../../../artefacts/01%20Discovery/Product%20Brief.md) and [initial milestone scope](../01%20Discovery/Pilot%20Scope.md) must pass through the existing independent review and Product approval boundary before detailed Architecture.

## Retained Architectural Direction

The Sponsor endorsed reuse-first in principle: assess existing execution capabilities and add minimal EOS-specific orchestration only where justified. The local initial adapter must preserve portability, repository authority, enforceable permissions, durable state, automatic routing, interruption recovery and separate assurance. This endorsement is not approval of an interface, language, implementation, physical structure or Architecture Execute.

The repository must be self-contained: no sibling checkout, consumer task identifier, account, credential, service, schema, validation script or review is required to define, execute or accept EOS. Generic samples and controlled fixtures support reproducible tests; only genuine EOS delivery handovers count toward the three-handover target.

## Repository Independence Assessment

The [Repository Independence Assessment](Repository%20Independence%20Assessment.md) identifies current reusable references, Product dependencies, historical provenance, decision applicability and independent review ownership. It recommends a proportionate archive/distribution treatment for Sponsor consideration. It does not relocate independent evidence, rewrite Git history or claim that the repository already contains no historical references.

## Historical Recommendation and Evidence Integrity

The exact previous v0.1 recommendation is preserved in Git commit `40e4045` at this same repository-relative path. It assessed consumer work and requested Architecture Execute; those recommendations are withdrawn under PDR-003 and must not be used for continuation. Its historical estimates and observations are not revalidated or reused as EOS milestone evidence.

This v0.2 replaces the current presentation with the explicit supersession and owner routing. It does not retrospectively alter the original commit or any Independent Review. Earlier review input fingerprints identify the earlier content, not this supersession record.

## Required Return

Product reconciliation is complete for consideration and [correction review v0.4](../../reviews/Executable%20EOS%20Product%20Definition%20Independent%20Review.md) recommends proceeding to the existing Sponsor Product approval. After that approval, Architecture may reassess and return a revised recommendation through its existing Recommend gate. No additional Role or lifecycle gate is created. Architecture Execute, code implementation and consumer execution remain unauthorised.

Current routing was updated administratively after the reviewed supersession record; this does not change the supersession, proposed direction, Product requirements or review findings.
