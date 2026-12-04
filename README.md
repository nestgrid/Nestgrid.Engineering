# Nestgrid Engineering Operating System

Nestgrid Engineering Operating System is a self-contained, independently distributable portable product defining the methodology, standards, roles, templates and lifecycle practices for designing, building and maintaining software.

**EOS Version:** `1.3.0` ([`VERSION`](VERSION))

It captures the complete engineering lifecycle, from understanding a business problem through to designing, implementing, testing, reviewing, deploying and operating production software.

The process layer is technology-agnostic and may be adopted by any engineering team seeking a structured and consistent approach to software engineering. The repository also contains a separate Nestgrid Technology Baseline, which provides defaults for Nestgrid products and is not a universal EOS requirement; adopters should replace or omit that baseline according to their own context.

The current [Sponsor correction, PDR-003](docs/decisions/PDR-003-eos-product-independence.md), preserves one EOS product with independently usable methodology and optional executable orchestration. EOS has no repository, runtime, configuration, workflow, template or acceptance dependency on consumer products. The EOS Room develops EOS only; consumer adoption tests belong separately in consumers' own Rooms. Genuine EOS capability delivery, generic samples and controlled fixtures form the initial milestone. Simulations and this reconciliation cannot count as real runtime delivery handovers.

[PDR-001](docs/decisions/PDR-001-eos-product-boundary-and-product-definition.md) records historical opportunity authority and [PDR-002](docs/decisions/PDR-002-approve-eos-product-definition.md) preserves the v0.2 Product approval. PDR-003 supersedes the consumer-pilot strategy while retaining other requirements and measurable targets. The reconciled [Product Brief](docs/artefacts/01%20Discovery/Product%20Brief.md) and [Pilot Scope](docs/initiatives/2026-08-engineering-operating-system-runner/artefacts/01%20Discovery/Pilot%20Scope.md) v0.3 are Approved, prioritising EOS context/configuration resolution and durable authorised continuation. The Sponsor approved Product v0.3 and retained-history treatment in PDR-004 on 2026-10-29. ADR-009 approved Architecture Execute; ADR-010 subsequently approves Pack v0.2 and bounded Engineering implementation after readiness, plan and required conformance checks. Product remains Approved v0.3; no Discovery reset, Product reopening or new gate follows. Original approved versions remain in Git and explicit approval history.

The canonical [Product Review v0.7](docs/initiatives/2026-08-engineering-operating-system-runner/reviews/Executable%20EOS%20Product%20Definition%20Independent%20Review.md) retains IR-PD-001 Medium/Open: prospective Engineering → Independent Reviewer → Quality → Security coverage is credible, completion unproven. The separate [Architecture Review v0.2](docs/initiatives/2026-08-engineering-operating-system-runner/reviews/Local%20EOS%20Architecture%20Independent%20Review.md) confirms owner revision `a3cc206`, resolves IR-LA-001/002 at design level and recommended **Proceed to existing Sponsor Architecture Pack approval**, now supplied in ADR-010. The current [Architecture Recommendation v0.4](docs/initiatives/2026-08-engineering-operating-system-runner/artefacts/02%20Architecture/Architecture%20Recommendation.md) records ADR-009 approval of the original v0.3 direction; Product approval remains complete.

Approval authority remains PDR-004 for Product v0.3 and ADR-009 for Architecture Execute. [ADR-010](docs/decisions/ADR-010-approve-eos-pack-and-bounded-engineering.md) supplies Sponsor approval of Pack v0.2 and bounded implementation authority. **Mason / Software Engineer** is responsible through the Architecture-owned Pack handover; readiness assessment, Implementation Plan and required conformance checks precede implementation. Engineering owns current progress and evidence in its [Implementation Plan](docs/initiatives/2026-08-engineering-operating-system-runner/artefacts/03%20Implementation/Implementation%20Plan.md) and Implementation Report when issued. Effective controls must pass safe EOS-owned fixture verification before genuine agent dispatch; unsupported controls fail closed. Existing reserved decisions and downstream gates remain; consuming-product work, deployment and privileged execution are excluded.

The reviewed Pack sequences provider-free context/status, validated authority/configuration, provenance and a durable snapshot first, without worker dispatch or consequential decision acceptance. Controlled continuation follows verified controls within the same milestone; all acceptance targets remain unchanged.

## Versioning

The canonical EOS version is recorded in [`VERSION`](VERSION) and released using a matching Git tag, such as `v1.1.0`. Reusable engineering artefacts record the governing release through `eos_version` where traceability is useful.

See [`CHANGELOG.md`](CHANGELOG.md) for the history of EOS releases.

## Engineering Lifecycle

The methodology follows a structured engineering lifecycle.

1. [Philosophy](books/01%20Philosophy/README.md)
2. [Language](books/02%20Language/README.md)
3. [Discovery](books/03%20Discovery/README.md)
4. [Domain Modelling](books/04%20Domain%20Modelling/README.md)
5. [Architecture](books/05%20Architecture/README.md)
6. [Decisions](books/06%20Decisions/README.md)
7. [Solution Structure](books/07%20Solution%20Structure/README.md)
8. [Engineering Standards](books/08%20Engineering%20Standards/README.md)
9. [Testing](books/09%20Testing/README.md)
10. [Deployment](books/10%20Deployment/README.md)
11. [Operations](books/11%20Operations/README.md)
12. [Documentation](books/12%20Documentation/README.md)
13. [Templates](books/13%20Templates/README.md)
14. [Samples](books/14%20Samples/README.md)
15. [Engineering Workflow](books/15%20Engineering%20Workflow/README.md)
16. [Engineering Artefacts](books/16%20Engineering%20Artefacts/README.md)

See [Engineering Lifecycle](ENGINEERING-LIFECYCLE.md) for an overview.

See [Engineering Context](ENGINEERING-CONTEXT.md) for universal authority, bounded-autonomy and collaborative-reasoning rules.

## Repository Structure

The operating system is organised into four conceptual areas.

### Knowledge

Knowledge defines the standards, reusable artefacts and reference examples used by the operating system.

`/books`

The Engineering Handbook. The handbook is the concept; the numbered directories under `books/` are the individual handbook books.

`/templates`

Reusable documentation and engineering templates.

`/templates/artefacts`

Reusable templates for standard engineering workflow artefacts.

`/templates/guides`

Reusable templates for durable product, consumer and contributor documentation.

`/samples`

Reference samples demonstrating the methodology in practice.

### Practice

Practice defines how engineering work is performed, reviewed and repeated.

`/roles`

Canonical engineering disciplines, responsibilities, inputs, outputs and handover expectations.

`/profiles`

Named implementations of roles for agent-based execution.

`/workflows`

Repeatable operating paths that describe which roles participate, in what order, and which artefacts or review gates are expected.

`/orchestration`

Collaboration models for coordinating Roles and Profiles without replacing lifecycle workflows, approval gates or handovers.

Reviews are first-class engineering artefacts, but they remain outputs rather than a top-level operating-system folder. Product-level reviews should live in product repositories under `docs/reviews/`. Initiative-specific reviews should live inside the relevant initiative's `reviews/` folder.

### Records

`/docs/decisions`

Decision records for the Nestgrid Engineering Operating System.

`/docs/initiatives`

Lifecycle initiatives used to evolve the Nestgrid Engineering Operating System.

### Automation

Automation contains repository scripts and the optional local EOS CLI in `src/eos/`. The provider-free context/snapshot/status slice is implemented with automated tests; genuine dispatch remains disabled pending effective control verification. See the [CLI quickstart](docs/guides/Local%20EOS%20CLI.md) and [current Implementation Report](docs/initiatives/2026-08-engineering-operating-system-runner/artefacts/03%20Implementation/Implementation%20Report.md) for working commands, evidence and limits.

`/scripts`

Repository automation and validation scripts.

## Product Repository Convention

Product repositories should separate enduring handbook knowledge from lifecycle artefacts.

Recommended structure:

```text
src/
tests/
docs/
  handbooks/
    01 Philosophy/
    02 Language/
    03 Discovery/
    04 Domain Modelling/
    05 Architecture/
    06 Decisions/
    07 Solution Structure/
    08 Engineering Standards/
    09 Testing/
    10 Deployment/
    11 Operations/
    12 Documentation/
  guides/
  artefacts/
    01 Discovery/
    02 Architecture/
    03 Implementation/
    04 Quality/
    05 Security/
    06 Platform/
    07 Release/
  decisions/
  reviews/
  initiatives/
samples/        optional
assets/         optional
scripts/        optional
tools/          optional
.github/        optional
```

This is the standard target structure for a product repository.

During pure Discovery and Architecture, a repository may remain documentation-first and omit `src/` and `tests/` until Engineering begins.

`src/` contains production code.

`tests/` contains automated tests.

`docs/handbooks/` contains long-lived product knowledge.

Product repositories should normally copy the handbook books that apply to their product and retain the canonical book names and numbering. The process, role, workflow and artefact books are the minimum methodological core. Add Domain Modelling, Architecture, Solution Structure, Engineering Standards, Testing, Deployment, Operations and Documentation where the product's risks and delivery model require them; record deliberate omissions or local adaptations in the product's engineering context.

`docs/artefacts/` contains lifecycle outputs produced during engineering work.

`docs/decisions/` contains decision records.

`docs/reviews/` contains independent review artefacts.

`docs/initiatives/` contains lifecycle artefacts and decisions for scoped engineering initiatives such as major features, enhancements, migrations and platform work.

Artefacts should use the standard templates from `/templates/artefacts`.

Standard artefact flow:

```text
Product Brief
  -> Architecture Handover
  -> Architecture Recommendation
  -> Architecture Pack
  -> Implementation Plan / Implementation Report
  -> Test Strategy
  -> Security Assessment
  -> Deployment Guide / Operational Readiness Review
  -> Release Report
```

Chats are for thinking. Artefacts are for engineering.

## Contributing

Contributions should follow the standards described in this repository.

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidance.

## Security

Security issues should be reported responsibly.

See [SECURITY.md](SECURITY.md) for security guidance.

## License

This repository is licensed under the [MIT License](LICENSE).
