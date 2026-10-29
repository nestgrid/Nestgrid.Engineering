# Engineering Operating System Runner

This initiative develops the optional execution capability within the self-contained, independently distributable EOS product. [PDR-003](../../decisions/PDR-003-eos-product-independence.md) governs the current independence boundary. Product Brief and Pilot Scope v0.3 remain Approved. The Sponsor approved Product v0.3 and retained-history treatment in PDR-004 on 2026-10-29. ADR-009 approved Architecture Execute; ADR-010 subsequently approves Pack v0.2 and bounded Engineering implementation after readiness, plan and required conformance checks. No Discovery reset, Product reopening or new gate is required. Mason owns Engineering through the Architecture Pack handover.

The canonical [Product Review v0.7](reviews/Executable%20EOS%20Product%20Definition%20Independent%20Review.md) retains IR-PD-001 Medium/Open: prospective Engineering → Independent Reviewer → Quality → Security coverage is credible, completion unproven. The separate [Architecture Review v0.2](reviews/Local%20EOS%20Architecture%20Independent%20Review.md) confirms owner revision `a3cc206`, resolves IR-LA-001/002 at design level and recommended **Proceed to existing Sponsor Architecture Pack approval**, now supplied in ADR-010. The current [Architecture Recommendation v0.4](artefacts/02%20Architecture/Architecture%20Recommendation.md) records ADR-009 approval of the original v0.3 direction; Product approval remains complete.

Approval authority remains PDR-004 for Product v0.3 and ADR-009 for Architecture Execute. [ADR-010](../../decisions/ADR-010-approve-eos-pack-and-bounded-engineering.md) supplies Sponsor approval of Pack v0.2 and bounded implementation authority. **Mason / Software Engineer** is responsible through the Architecture-owned Pack handover; readiness assessment, Implementation Plan and required conformance checks precede implementation. Engineering owns current progress and evidence in its [Implementation Plan](artefacts/03%20Implementation/Implementation%20Plan.md) and Implementation Report when issued. Effective controls must pass safe EOS-owned fixture verification before genuine agent dispatch; unsupported controls fail closed. Existing reserved decisions and downstream gates remain; consuming-product work, deployment and privileged execution are excluded.

## Context

EOS has no repository, runtime, configuration, workflow, template or acceptance dependency on consumer products. The EOS Room develops EOS only. The initial milestone must deliver genuine EOS capabilities, supported by generic samples and controlled fixtures; adoption tests belong separately in each consumer's own Room.

[PDR-001](../../decisions/PDR-001-eos-product-boundary-and-product-definition.md) is historical opportunity authority and [PDR-002](../../decisions/PDR-002-approve-eos-product-definition.md) preserves the v0.2 Product approval. PDR-003 supersedes their consumer-pilot strategy while preserving the original capability intent and other approved requirements and targets. Existing local Codex remains the initial environment, not a universal product dependency. ADR-009 approves the reuse-first local CLI/Python/SQLite direction for Architecture Execute only. Keep Core, Runtime and Interfaces as logical responsibilities and the execution contract provider-neutral: Codex first, Claude Code next intended, with prospective mapping/limitations in the Pack and no second-adapter delivery commitment. Assess the Sponsor-confirmed unclebob/swarm-forge only as a bounded reference; no adoption or reproduction is authorised.

## Objective and Approved First Delivery Priority

Deliver EOS context/configuration resolution and durable authorised continuation for EOS itself: effective policy, authoritative inputs, current owner, eligible next action, attempted/verified outcomes, interruption recovery and reserved decisions. Product outcomes and acceptance remain unchanged. The reviewed Pack sequences provider-free context/status, validated authority/configuration, provenance and a durable snapshot first, without worker dispatch or consequential decision acceptance. Controlled continuation follows verified controls within the same milestone; all acceptance targets remain unchanged. ADR-010 supplies bounded Engineering authority after readiness, plan and conformance.

Preserve the target of three genuine eligible consecutive Role handovers without Sponsor routing prompts. Simulations, generic sample handovers, historical transfers and this document reconciliation do not count as runtime delivery evidence. IR-PD-001 remains Medium/Open. Product accepts the prospective Engineering → Independent Reviewer → Quality → Security obligations in the [owner response](artefacts/01%20Discovery/Pilot%20Scope.md#product-owner-response-to-ir-pd-001); prospective coverage is not a delivered result or finding closure.

The [first-slice Implementation Report](artefacts/03%20Implementation/Implementation%20Report.md) is the current Engineering progress/handover record: provider-free CLI delivered, 82 local tests pass, code findings confirmed resolved, genuine dispatch blocked on effective controls. The [quickstart](../../guides/Local%20EOS%20CLI.md) provides working commands. IR-PD-001 remains Open; no genuine runtime handovers are claimed.

## Artefacts

- [Runner Vision](Runner%20Vision.md) — original historical proposal body preserved; current applicability follows PDR-003/004 and ADR-009/010.
- [Opportunity Decision](artefacts/01%20Discovery/Opportunity%20Decision.md) — v1.2; approved opportunity, reconciled current routing, original historical assessment retained.
- [Pilot Scope](artefacts/01%20Discovery/Pilot%20Scope.md) — v0.3 Approved; genuine EOS milestone, independence boundary and prospective evidence plan.
- [Product Definition Independent Review](reviews/Executable%20EOS%20Product%20Definition%20Independent%20Review.md) — canonical v0.7 routing follow-up; prospective coverage credible, completion unproven, IR-PD-001 Medium/Open.
- [Product Brief](../../artefacts/01%20Discovery/Product%20Brief.md) — canonical v0.3 Approved; non-superseded capability requirements/targets preserved.
- [Architecture Handover](../../artefacts/01%20Discovery/Architecture%20Handover.md) — v1.5; Product handover reconciled to ADR-010 and Mason through the Architecture-owned Pack; readiness, plan and conformance precede implementation.
- [Architecture Recommendation](artefacts/02%20Architecture/Architecture%20Recommendation.md) — current v0.4 Approved, recording ADR-009 approval of the original v0.3 direction for Execute only; original Recommend snapshot retained; former consumer strategy remains withdrawn.
- [Architecture Pack](artefacts/02%20Architecture/Architecture%20Pack.md) — v0.2 **Approved** under ADR-010; bounded Engineering authority follows readiness, plan and required conformance.
- [Architecture Independent Review](reviews/Local%20EOS%20Architecture%20Independent%20Review.md) — canonical v0.2; IR-LA-001/002 resolved at design level; its Sponsor Pack approval recommendation was subsequently acted on in ADR-010.
- [Repository Independence Assessment](artefacts/02%20Architecture/Repository%20Independence%20Assessment.md) — v0.2; retained-history treatment approved under PDR-004; no archive movement, packaging implementation or runtime independence proof.
- [Sponsor Capability Specification v0.1](../../artefacts/01%20Discovery/Product%20Capability%20Specification%20v0.1.md) — original source body preserved; applicability notices distinguish PDR-001 history from PDR-003 current direction.

## Approval and Current Route

PDR-002's approval of Product Brief and conditional Pilot Scope v0.2 remains in approval history. Complete original Product records and historical consumer evidence are preserved in Git at `40e40455b8de57c5f9421cb0936c928c97fac089` and earlier history. They do not supply current acceptance inputs, consumer access or continuation authority.

The Sponsor approved Product Brief and Local EOS Capability Delivery Scope v0.3 and retained-history treatment under PDR-004; PDR-003 remains governing. ADR-009 supplied Architecture Execute authority, and ADR-010 subsequently approves Pack v0.2 and bounded Engineering implementation after readiness, plan and required conformance. Architecture Handover v1.5 routes through Gideon's Architecture-owned Pack to Mason. Current progress and evidence belong in Engineering's [Implementation Plan](artefacts/03%20Implementation/Implementation%20Plan.md) and Implementation Report when issued; Product remains Approved v0.3 and IR-PD-001 remains Open.

## Navigation

**Initiatives**

- [Initiatives](../README.md)

**Repository**

- [Nestgrid Engineering Operating System](../../../README.md)
