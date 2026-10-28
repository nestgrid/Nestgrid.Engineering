# Standard Artefacts

> Part of the **[Engineering Artefacts](README.md)**.

## Purpose

Standard artefacts define the expected outputs of each engineering workflow stage.

## Guidance

The standard artefact set should be used as the default across Nestgrid product repositories.

Teams may add specialist artefacts when needed, but should not bypass the standard set without a clear reason.

## Artefact Set

| Stage | Owner Role | Primary Artefact | Main Consumer Role |
| --- | --- | --- | --- |
| Opportunity Exploration | Product Owner | Opportunity Decision | Project Sponsor |
| Discovery | Product Owner | Product Brief / Architecture Handover | Solution Architect |
| Product Experience (where applicable) | Product Designer | User Journeys / Information Architecture / Experience Handover Notes | Product Owner, Solution Architect, Software Engineer, Quality Engineer |
| Architecture | Solution Architect | Architecture Recommendation / Architecture Pack | Software Engineer |
| Implementation | Software Engineer | Implementation Plan / Report, with Engineering Assurance where appropriate | Quality Engineer, Security Engineer |
| Quality | Quality Engineer | Quality Assessment / Test Strategy / Release Readiness Report | Project Sponsor, Software Engineer |
| Security | Security Engineer | Security Assessment | Project Sponsor, Software Engineer, Platform Engineer |
| Platform and Operations | Platform Engineer | Deployment Guide / Operational Readiness Review | Project Sponsor, operational owners |
| Documentation (where applicable) | Technical Writer | Tutorials, API/Reference Guides, Operational or Contributor Documentation, Release Notes | Users, Consumers, Contributors, Operations |
| Release | Project Sponsor | Release Report | Stakeholders, operational owners |

### Feedback Artefacts

Feedback artefacts should be used when a role cannot proceed confidently.

Common examples:

- Product Feedback
- Architecture Feedback
- Engineering Feedback
- Quality Feedback
- Security Feedback
- Operational Feedback

### Review Artefacts

Review artefacts should be used when independent review adds useful lifecycle evidence.

Independent Review is the standard artefact for independent reviews.

Independent Reviews are recognised but not mandatory.

They may review a lifecycle stage, repository, product, decision, implementation, release readiness or handbook compliance.

Relevant Independent Reviews should be read by downstream roles during their Review step.

Use one canonical Independent Review document per review scope or review series. Follow-up reviews update that document, increment its version and preserve the current findings register and review history. Do not create multiple competing "latest" review files.

Findings should have stable IDs and be resolved, accepted, deferred, marked not applicable or superseded by the responsible role. The responsible role owns the disposition; the Independent Reviewer owns the finding and recommendation.

Separate findings, dispositions, decisions, actions and evidence. Link material dispositions to the relevant decision, initiative, work item or lifecycle artefact.

All material durable-artefact changes, including Independent Review updates,
follow the whole-artefact consistency rule in [Artefact Lifecycle](05%20Artefact%20Lifecycle.md).
The owning Role remains responsible for semantic correctness; review,
documentation and other contributors may improve structure and identify
inconsistencies without acquiring that ownership.

### Template Location

Reusable templates live in:

```text
templates/artefacts/
```

Completed project artefacts should live in the relevant product repository, not in this methodology repository.

### Discovery Approval and Handover

Opportunity Exploration may produce an Opportunity Decision before a Product Brief exists.

The Opportunity Decision answers:

> Does this opportunity deserve engineering work?

It is optional for informal brainstorming and should be created when the evidence, rationale or follow-up should endure.

The Product Brief is the Product Definition approval artefact.

It answers:

> What have we discovered?

Once the Product Brief is approved, the Product Owner should produce an Architecture Handover as the final act of Discovery.

The Architecture Handover answers:

> What should Architecture do next?

The Solution Architect should receive both artefacts:

- Product Brief
- Architecture Handover

The Architecture Handover should be concise and should not repeat the full Product Brief.

Where relevant, it may carry the Product Brief's product-shape observation forward so Architecture can assess physical organisation without requiring Discovery to make a technical decision.

### Architecture Recommendation

Architecture Recommendation is a lightweight checkpoint before Architecture executes substantial documentation work.

It answers:

> Are we comfortable with this architectural direction before Architecture produces the full artefact set?

It should include proposed architectural direction, key architectural decisions, principal risks and trade-offs, proposed Architecture artefacts and approval to Execute.

Once approved, Architecture should produce the Architecture Pack and related Architecture Decision Records where needed.

The Architecture Pack should distinguish logical responsibilities from physical solution organisation and should document qualified capability modules where applicable.

### Release Approval

Release recommendations do not equal release approval.

Quality, Security and Platform provide evidence and recommendations from their respective perspectives.

The Project Sponsor owns the final release decision.

The Release Report records the decision, evidence, known issues, accepted risks, version and outcome.

### Operationalisation Artefacts

Operationalisation is a cross-cutting concern rather than a separate lifecycle stage.

The approved default ownership of ongoing Operations is recorded in [ADR-008:
Record Platform Operations Ownership](../../docs/decisions/ADR-008-record-platform-operations-ownership.md)
and is reflected in the Platform and Operations artefacts below.

Its evidence appears across standard artefacts:

- Product Brief captures Operational Requirements.
- Architecture Pack defines the Operational Model.
- Implementation Plan explains how Engineering will implement the operational model.
- Test Strategy validates operational scenarios.
- Security Assessment reviews operational security.
- Deployment Guide and Operational Readiness Review realise and assess the final operational package.

## Key Takeaways

- Each lifecycle stage has a primary artefact.
- Opportunity Decision is optional but recognised before Product Definition.
- The Product Brief is the Product Definition approval artefact.
- The Architecture Handover is the final Discovery handover to Architecture.
- Engineering Readiness Assessment confirms that implementation can be planned without inventing material Architecture or Product intent.
- Engineering Assurance records whether implementation obligations and evidence are sufficient for downstream review.
- Architecture Recommendation provides approval before Architecture Execute.
- Operationalisation is evidenced across multiple artefacts rather than isolated in one document.
- The Release Report records release approval; it is not owned by Platform.
- Feedback artefacts make concerns explicit.
- Engineering Assurance may be recorded in the Implementation Report or provided as a standalone artefact for Extended or high-risk work.
- Independent Reviews provide independent review history where used.
- Templates provide consistent structure.
- Completed artefacts belong with the product repository.

## Related Reading

- [04 Repository Storage](04%20Repository%20Storage.md)
- [Templates](../13%20Templates/README.md)

---

## Navigation

**Previous**

- [01 Artefact Purpose](01%20Artefact%20Purpose.md)

**Next**

- [03 Artefact Metadata](03%20Artefact%20Metadata.md)

**Book**

- [Engineering Artefacts](README.md)

**Engineering Lifecycle**

- [Engineering Lifecycle](../../ENGINEERING-LIFECYCLE.md)

**Repository**

- [Nestgrid Engineering Operating System](../../README.md)
