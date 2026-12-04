# Changelog

All notable changes to the Nestgrid Engineering Operating System are recorded here.

The format follows the principles of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), with release versions aligned to the repository's canonical [`VERSION`](VERSION) file and Git tags.

## [Unreleased]

### Changed

- Clarified Platform Engineer ownership of ongoing Operations after Sponsor approval of the F1 remediation.
- Recorded the EOS changes made since v1.3.0: F1 operations ownership and ADR-008; the stronger EOS evidence and portability guidance; Product Designer and Technical Writer integration across the New Product workflow, Review Gates and Standard Artefacts (F2); the Quality Assessment artefact (F4); generic prompt samples and documentation-density guidance (F5/F6); the Architectural Style wording clarification (F7); handbook-subset guidance in the repository README (F8); initiative attribution cleanup (F12); F3 technology scoping; the whole-artefact consistency rule; and the follow-up Independent Review series.
- Added the whole-artefact consistency requirement as a canonical universal rule with proportionate applications in artefact lifecycle, documentation review, review gates, handover, contributor guidance, templates and Standard Artefacts guidance.
- Added the separation control requiring remediation, Independent Reviewer confirmation and Project Sponsor approval to remain distinct across sessions, commits and decision artefacts where applicable.
- Defined provider-neutral EOS commit co-authorship through Nestgrid Engineering while retaining human authorship.

## [1.3.0] - 2026-09-11

### Added

- Product Designer role and Iris profile for user journeys, information architecture, interaction design, usability and accessibility.
- Technical Writer role and Quinn profile for tutorials, API guides, reference documentation, examples, onboarding and release notes.
- Governed `@Continue` Engineering Room orchestration for progressing authorised work from the latest handover until the next lifecycle boundary, blocker or Sponsor decision.
- Handover routing metadata identifying the next stage, responsible Role, optional Profile, required action, approval requirement and blockers.
- Normative independent-assessment-first sequencing for Sentinel, with previous review history deferred until the current assessment is recorded.

### Changed

- Specialist Product Design and Technical Writing participants are explicitly activatable but remain outside the existing `@Engineers` group alias.
- Handover guidance now distinguishes routing direction from authority, approval and lifecycle transition.

## [1.2.0] - 2026-09-08

### Added

- Reusable pull request governance guidance for product repositories, including scope, evidence, documentation, validation and EOS responsibility ownership.
- Engineering Room context-refresh guidance for newly introduced or changed orchestration syntax.
- A reusable Engineering Room prompt for continuing an approved lifecycle from the latest authoritative handover while preserving gates, authority and Sponsor decision points.

## [1.1.0] - 2026-08-28

This release contains the substantial refinement work completed after the `v1.0.0` milestone at [`b8aece6`](https://github.com/nestgrid/Nestgrid.Engineering/commit/b8aece69a35fdc492b629a97fd0443c3d6f85410). It is intentionally broad; future releases will be kept more focused.

### Added

- Opportunity Exploration as a dedicated, conversational workflow with explicit no-build and reuse outcomes.
- Operationalisation as a cross-cutting concern spanning Product, Architecture, Engineering, Quality, Security and Platform.
- Engineering artefact lifecycle guidance, metadata conventions and initiative-level artefacts.
- Independent Review as a canonical review series with stable findings, dispositions and review history.
- API Usage Guide guidance for documenting consumer workflows alongside OpenAPI.
- OpenAPI and Scalar development guidance.
- Bounded autonomy, Engineering Assurance and explicit approval-boundary guidance.
- Product-shape guidance distinguishing cohesive products from composed capability-oriented products.
- Logical versus physical architecture guidance, including qualified capability-module criteria and naming principles.
- Canonical EOS versioning through [`VERSION`](VERSION) and `eos_version` artefact metadata.
- Engineering Room orchestration for persistent, attributed multi-profile collaboration.
- The `@Engineers` orchestration alias for attributed engineering-wide panel assessments, excluding Product and Independent Review.
- Responsibility-based commit conventions, including the `[Governance]` prefix for EOS-owned changes.

### Changed

- Strengthened Product Owner discovery behaviour so conversation, evidence and shared understanding precede formal artefacts.
- Clarified the Product Brief and Architecture Handover as distinct Discovery outputs and approval responsibilities.
- Clarified Architecture's Recommend and Execute checkpoints.
- Clarified that Clean Architecture remains the logical discipline while physical solution organisation is an Architecture decision.
- Clarified Engineering responsibilities for implementing approved physical organisation without inventing boundaries.
- Clarified release approval ownership and the responsibilities of Quality, Security and Platform.
- Standardised development database migration guidance and API endpoint documentation expectations.
- Formalised role-based methodology and separated canonical Roles from execution Profiles.
- Expanded lifecycle, handover, template, sample and repository-structure guidance.
- Added workflow, prompt-sample and Sentinel guidance for independent review and multi-role collaboration.

## [1.0.0] - 2026-08-04

Initial tagged release of the Nestgrid Engineering Operating System, ending at [`b8aece6`](https://github.com/nestgrid/Nestgrid.Engineering/commit/b8aece69a35fdc492b629a97fd0443c3d6f85410).

### Added

- The initial Engineering Handbook covering philosophy, language, Discovery, Domain Modelling, Architecture, Decisions, Solution Structure, Engineering Standards, Testing, Deployment, Operations, Documentation, Templates, Samples, Engineering Workflow and Engineering Artefacts.
- Repository guidance, contribution guidance, security and conduct documentation.
- Markdown-first decision records, decision indexes and decision templates.
- Lifecycle mini-sample documentation demonstrating the methodology.
- Markdown link validation workflow and supporting repository validation.
- Standard engineering workflow and artefact books.
- Numbered lifecycle artefact directories and initiative-level artefact structure.
- Engineering Standards replacing the earlier Coding Standards organisation.
- Role-based methodology with canonical roles and named profiles.

### Changed

- Established the initial repository structure for the Engineering Operating System and its product-repository conventions.
- Expanded documentation, workflow, handover and artefact guidance through the initial release milestone.

[1.2.0]: https://github.com/nestgrid/Nestgrid.Engineering/releases/tag/v1.2.0
[1.3.0]: https://github.com/nestgrid/Nestgrid.Engineering/releases/tag/v1.3.0
[1.1.0]: https://github.com/nestgrid/Nestgrid.Engineering/releases/tag/v1.1.0
[1.0.0]: https://github.com/nestgrid/Nestgrid.Engineering/releases/tag/v1.0.0
