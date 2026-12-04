# Review Gates

> Part of the **[Engineering Workflow](README.md)**.

## Purpose

Review gates define the points where work should be checked before moving to the next lifecycle stage.

## Guidance

Review gates should improve clarity and confidence without becoming unnecessary bureaucracy.

Where Independent Reviews exist, review gates should consider unresolved independent review findings.

Findings do not automatically block progress, but they should be resolved, accepted or explicitly deferred.

The gate should use the current version of the canonical review document for the relevant scope. It should not infer current status from an older report, chat message or filename date.

When a gate artefact is materially changed, apply the canonical [whole-artefact consistency rule](../../ENGINEERING-CONTEXT.md#durable-state) before handover or commit. Reconcile directly affected authoritative artefacts where necessary; this remains proportionate and does not create an additional gate.

### Discovery Gate

The Discovery Gate has two distinct checkpoints. Do not use the Product Definition checkpoint to force an early idea into a Product Brief.

Where a product has user journeys or experience surfaces, the Discovery Gate should include Product Designer input on journeys, information architecture, usability and accessibility requirements. Where documentation needs are material, Technical Writer input should establish the intended audiences, documentation scope and authoritative sources. These are specialist checks within the existing gate, not additional approval gates.

#### Checkpoint 1: Opportunity Decision

Opportunity Exploration is ready to conclude when the idea, problem, affected users, desired change, assumptions, uncertainty and relevant alternatives have been explored proportionately.

Valid outcomes:

- Pursue as a new product or library.
- Pursue as an existing-product change.
- Reframe or research further.
- Use an existing solution.
- Defer.
- Stop because nothing should be built.

Only the first outcome proceeds to New Product Discovery. The final five outcomes do not require a Product Brief or Architecture Handover.

Record an Opportunity Decision only when durable rationale or follow-up is useful.

Primary artefact:

- Opportunity Decision

#### Checkpoint 2: Product Definition

Product Definition is ready for Architecture when product intent, goals, scope, requirements, constraints and open questions are documented.

Primary artefact:

- Product Brief

Final handover artefact:

- Architecture Handover

### Architecture Gate

Architecture is ready for Engineering when system boundaries, key decisions, risks, trade-offs and implementation guidance are documented.

Architecture should normally pass through a lightweight Recommend checkpoint before Execute.

The recommendation should summarise the proposed architectural direction, key architectural decisions, principal risks and trade-offs, proposed Architecture artefacts and approval to proceed.

Primary artefact:

- Architecture Pack

Pre-execution checkpoint:

- Architecture Recommendation

### Engineering Gate

Engineering is ready for Quality and Security when the implementation is complete enough to validate and the implementation decisions are documented.

The Software Engineer should complete an Engineering Readiness Assessment before substantial implementation and Engineering Assurance before handover.

The readiness outcome should be **Ready**, **Ready with conditions** or **Not ready**. The assurance outcome should be **Assured**, **Assured with conditions** or **Not assured**.

The gate should confirm that Architecture obligations, important execution paths, failure behaviour, compatibility, data, security and operational concerns have been assessed proportionately and that evidence gaps are explicit.

Primary artefact:

- Implementation Report
- Engineering Assurance, recorded in the Implementation Report or provided as a standalone artefact for Extended or high-risk work

### Quality Gate

Quality is ready for release consideration when requirements have been validated, regression risk is understood and a release recommendation exists.

Primary artefact:

- Release Readiness Report

### Security Gate

Security is ready for release consideration when significant security risks have been identified, mitigated or accepted.

Primary artefact:

- Security Assessment

### Platform Gate

Platform is ready for release consideration when operationalisation, deployment, monitoring, rollback and support procedures are documented and repeatable.

The Platform Gate should also identify the post-release operational owner, support expectations, escalation path and operational learning route. Platform remains the default responsible role unless an approved arrangement explicitly assigns those responsibilities elsewhere. The approved default ownership decision is recorded in [ADR-008: Record Platform Operations Ownership](../../docs/decisions/ADR-008-record-platform-operations-ownership.md).

Primary artefact:

- Operational Readiness Review

### Release Gate

Release is ready to proceed when Quality, Security and Platform recommendations are available, unresolved findings are dispositioned and the Project Sponsor has approved release.

Primary artefact:

- Release Report

## Key Takeaways

- Review gates should protect delivery quality.
- Each gate should have a clear primary artefact.
- Gates should scale with risk and complexity.
- Review should produce clear approval, feedback or deferral.
- Release approval belongs to the Project Sponsor.
- Independent review findings should have clear disposition where they affect stage readiness.

## Related Reading

- [03 Lifecycle Flow](03%20Lifecycle%20Flow.md)
- [Engineering Artefacts](../16%20Engineering%20Artefacts/README.md)

---

## Navigation

**Previous**

- [04 Handover Process](04%20Handover%20Process.md)

**Next**

- [06 Handover Commands](06%20Handover%20Commands.md)

**Book**

- [Engineering Workflow](README.md)

**Engineering Lifecycle**

- [Engineering Lifecycle](../../ENGINEERING-LIFECYCLE.md)

**Repository**

- [Nestgrid Engineering Operating System](../../README.md)
