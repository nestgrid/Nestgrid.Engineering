# Handover Process

> Part of the **[Engineering Workflow](README.md)**.

## Purpose

The handover process defines how one role passes work to another without losing context.

Engineering Room participation, Profile activation and consultation do not constitute handover. Handover remains an explicit transition based on the applicable workflow and durable artefacts.

## Guidance

A handover should provide enough context for the next role to act without reading the full conversation, meeting notes or private working history.

### Use the Latest Approved Artefact

The latest approved artefact is the primary handover input.

Drafts may be shared for review, but downstream work should normally begin from approved or explicitly accepted artefacts.

### Separate Approval From Handover

Some lifecycle stages have both an approval artefact and a handover artefact.

For Discovery, the Product Brief is the approval artefact.

Once approved, Product should produce an Architecture Handover for Architecture.

The handover should explain what the next role should do, not repeat every detail already captured in the approved artefact.

### Include Metadata

Each artefact should identify its title, version, status, owner, date, related artefacts and routing metadata.

This supports traceability and review.

### Confirm Artefact Consistency

Before handover or commit after a material durable-artefact change, the
responsible participant should confirm that the whole artefact has been
checked. The check should reconcile stale, contradictory, superseded or
duplicated current-state content, including status, dates, lifecycle stage,
decisions, evidence references, ownership and next actions.

Where the change materially affects another authoritative artefact, the
handover must confirm that the directly affected artefact was reconciled, or
state why reconciliation was not required. This is a proportionate check, not
a requirement to reread the repository for every small edit. The artefact
owning Role remains accountable for semantic correctness; documentation
support does not transfer that ownership. This is the handover application of
the whole-artefact rule in [Artefact Lifecycle](../16%20Engineering%20Artefacts/05%20Artefact%20Lifecycle.md).

### Include Routing Metadata

Handover artefacts should include a concise routing block that tells the next participant how to continue without inferring ownership from conversation history.

The routing block should identify, where known:

- the next lifecycle stage;
- the next responsible Role;
- the expected Profile, if a named Profile is being used;
- the required next action;
- whether Sponsor approval or another gate is required before continuation; and
- blockers, dependencies or unresolved decisions that affect routing.

Routing metadata directs work but does not grant authority, approve a stage or replace the applicable workflow.

### Capture Open Questions

Open questions should be visible.

The next role should not have to rediscover uncertainty by accident.

### Escalate With Feedback Artefacts

When a downstream role cannot proceed confidently, it should produce feedback.

Feedback should explain the concern, impact and recommended next action.

### Include Review History

Where Independent Reviews exist, they should be treated as part of the handover context.

The next responsible role should not need review comments copied from a chat.

Relevant Independent Reviews should live in `docs/reviews/` or in the relevant initiative's `reviews/` folder.

Use the canonical review document for the review scope. Downstream roles should read its current findings register, dispositions and recommendation rather than relying on a copied summary or a date-stamped chat export.

Open findings should be resolved, accepted or explicitly deferred before a downstream handover depends on them. The responsible role owns the disposition; the Independent Reviewer may perform a follow-up review and update the same review series.

### Separate Remediation, Confirmation and Approval

The role or session that performs remediation must not author an Independent
Reviewer's confirmation or a Project Sponsor decision about that remediation in
the same working session or commit. A material Sponsor decision, including a
Role or authority change or a review-finding closure, should be recorded in a
separate decision artefact before a later independent review relies on it.

The Independent Reviewer should perform the confirming review in a subsequent,
genuinely separate review pass and should preserve the distinction between
owner evidence, reviewer recommendation and Sponsor approval.

## Key Takeaways

- Handovers should not rely on memory.
- Approved artefacts are the primary handover input.
- Approval artefacts and handover artefacts may be separate.
- Metadata supports traceability.
- Handover confirms whole-artefact consistency and directly affected artefact reconciliation where needed.
- Remediation, reviewer confirmation and Sponsor approval remain separate.
- Routing metadata makes the next responsible participant and action explicit.
- Independent Reviews should be included in handover context where they exist.
- Review findings should be consumed from their canonical document.
- Feedback artefacts make blockers visible.

## Related Reading

- [Engineering Artefacts](../16%20Engineering%20Artefacts/README.md)
- [06 Handover Commands](06%20Handover%20Commands.md)

---

## Navigation

**Previous**

- [03 Lifecycle Flow](03%20Lifecycle%20Flow.md)

**Next**

- [05 Review Gates](05%20Review%20Gates.md)

**Book**

- [Engineering Workflow](README.md)

**Engineering Lifecycle**

- [Engineering Lifecycle](../../ENGINEERING-LIFECYCLE.md)

**Repository**

- [Nestgrid Engineering Operating System](../../README.md)
