# Artefact Lifecycle

> Part of the **[Engineering Artefacts](README.md)**.

## Purpose

The artefact lifecycle defines how artefacts are drafted, reviewed, approved, revised and superseded.

## Guidance

Artefacts should evolve deliberately.

They should not become stale notes that nobody trusts.

### Draft

An artefact begins as a draft while the responsible role is still gathering context or shaping recommendations.

### Review

An artefact moves to review when it is ready for challenge by the intended consumers or approvers.

### Approval

An artefact is approved when it is accepted as a reliable input for the next lifecycle stage.

### Revision

An artefact may be revised when new understanding emerges.

Revisions should update version, date, owner and related artefacts where needed.

### Check Whole-Artefact Consistency

When a participant materially modifies a durable artefact, the participant must
assess the artefact as a whole before handover or commit. Reconcile stale,
contradictory, superseded or duplicated current-state content, including
status, dates, lifecycle stage, decisions, evidence references, ownership and
next actions.

Historical content may remain where it is needed for traceability, but it must
be clearly identified as historical, superseded or otherwise non-current. A
local edit is not complete if it leaves the same artefact presenting two
different current states.

The Role that owns the artefact remains responsible for its semantic
correctness. Other contributors, including documentation specialists, may
improve structure, clarity and discoverability, and should raise suspected
semantic inconsistencies, but do not become the default owner of another
Role's decisions or correctness.

Where the change materially affects another authoritative artefact, inspect and
reconcile that directly affected artefact as well, or record why reconciliation
is not required. The depth of the check should be proportionate to the scope
and impact of the change; a small edit does not require a repository-wide
reread.

For an Independent Review, revision means updating the canonical review document for the same scope. Keep finding IDs stable, update the current findings and dispositions, and append a row to Review History. The document's repository history preserves the previous exact state.

### Supersession

An artefact is superseded when a newer artefact replaces it.

Superseded artefacts may remain for traceability but should not be treated as current guidance.

## Key Takeaways

- Artefacts should have an explicit status.
- Approved artefacts become handover inputs.
- Revisions should be intentional.
- Material revisions require a whole-artefact consistency check before handover or commit.
- Independent Review revisions should preserve finding identity and disposition history.
- Superseded artefacts should remain traceable.

## Related Reading

- [03 Artefact Metadata](03%20Artefact%20Metadata.md)
- [Review Gates](../15%20Engineering%20Workflow/05%20Review%20Gates.md)

---

## Navigation

**Previous**

- [04 Repository Storage](04%20Repository%20Storage.md)

**Next**

- [06 Starting a Project Repository](06%20Starting%20a%20Project%20Repository.md)

**Book**

- [Engineering Artefacts](README.md)

**Engineering Lifecycle**

- [Engineering Lifecycle](../../ENGINEERING-LIFECYCLE.md)

**Repository**

- [Nestgrid Engineering Operating System](../../README.md)
