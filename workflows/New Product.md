# New Product

## Purpose

Define the standard workflow for taking a new product from initial discovery through release readiness.

New Product begins after a positive Opportunity Decision or an explicit Project Sponsor decision that the opportunity should be formally defined as a product or library.

## Participants

1. Product Owner
2. Independent Reviewer
3. Solution Architect
4. Independent Reviewer
5. Software Engineer
6. Independent Reviewer
7. Quality Engineer
8. Security Engineer
9. Platform Engineer
10. Independent Reviewer
11. Project Sponsor

Optional specialist participants:

- Product Designer, where the product has user journeys or experience surfaces.
- Technical Writer, where users, consumers, operators or contributors need dedicated documentation.

## Flow

```text
Opportunity Decision
  -> Discovery, with Product Designer input where applicable
  -> Discovery Review
  -> Architecture, with Technical Writer planning where applicable
  -> Architecture Review
  -> Engineering
  -> Engineering Review
  -> Quality
  -> Security
  -> Platform
  -> Operational ownership and support handover
  -> Release Readiness Review
  -> Project Sponsor Approval
  -> Ongoing Operations owned by Platform Engineer
```

## Required Inputs

- Positive Opportunity Decision, or explicit Project Sponsor direction to define a new product or library.
- Engineering Operating System.
- Relevant existing organisational constraints.

## Expected Outputs

- Product Brief.
- Architecture Handover.
- Architecture Recommendation.
- Architecture Pack.
- Decision records where required.
- Implementation Plan.
- Implementation Report.
- Test Strategy.
- Security Assessment.
- Deployment Guide or Operational Readiness Review.
- Release Report.
- Independent Reviews where review evidence is required.

## Approval Gates

- Product Definition approval before Architecture.
- Architecture recommendation approval before Architecture execution.
- Discovery identifies the product shape where relevant; Architecture selects and documents the physical solution organisation before Engineering begins.
- Product Designer and Technical Writer participate conditionally according to product experience and documentation needs. Their input is carried through the relevant existing stage and handover; it does not create a lifecycle gate.
- Platform must make post-release operational ownership, support expectations and escalation explicit before the release gate.
- Engineering Readiness Assessment and, where applicable, Architecture conformance confirmation before implementation. Sponsor approval is required only for a reserved decision or where the assignment explicitly requires it.
- Final release approval by the Project Sponsor.

## Notes

Not every new product requires every artefact at full depth. Artefact depth should be proportionate to product complexity and risk.
