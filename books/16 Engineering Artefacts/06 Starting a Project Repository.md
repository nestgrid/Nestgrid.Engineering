# Starting a Project Repository

> Part of the **[Engineering Artefacts](README.md)**.

## Purpose

This page defines the baseline structure for starting a product or project repository using Nestgrid Engineering.

## Guidance

Start with a lean repository structure before adding detailed content.

The structure should make source code, tests, enduring knowledge, lifecycle artefacts and decision records easy to find.

During pure Discovery and Architecture, a new product repository may remain documentation-first.

`src/` and `tests/` become required when Engineering begins, normally alongside the Implementation Plan.

## Standard Target Structure

This is the expected target structure for an implementation-ready product repository.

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

## What Goes Where

`src/` contains production code.

`tests/` contains automated tests.

`docs/handbooks/` contains enduring product knowledge.

`docs/artefacts/` contains workflow outputs created during delivery.

`docs/decisions/` contains decision records.

`docs/reviews/` contains independent review artefacts.

`docs/initiatives/` contains scoped lifecycle runs for major features, enhancements, migrations, platform work and other engineering initiatives.

`samples/` contains reference examples, sample applications, sample data or demo usage.

`assets/` contains images, diagrams, logos, screenshots and static supporting files.

`scripts/` contains repeatable local or CI helper scripts.

`tools/` contains custom internal tooling.

`.github/` contains GitHub workflows, issue templates, pull request templates and contribution automation.

When GitHub pull request governance is required, copy and adapt the EOS [Pull Request Template](../../templates/contribution/Pull%20Request%20Template.md) to `.github/pull_request_template.md`. Do not create it under `.github/workflows/`, which is reserved for GitHub Actions workflows.

For Nestgrid repositories using EOS, reference the [EOS Commit Conventions](../08%20Engineering%20Standards/14%20Commit%20Conventions.md#eos-co-authorship) from the existing contributor and agent instructions used by the repository. Refer to the same standard even when the repository uses a handbook subset or multiple providers. Include the reference in an authorised commit assignment if the execution environment does not load the engineering context.

## Starting Steps

1. Create `docs/`.
2. Create `docs/handbooks/`, `docs/artefacts/`, `docs/decisions/`, `docs/reviews/` and `docs/initiatives/`.
3. Add a README to each major documentation folder explaining its purpose.
4. Add the initial handbook books needed by the project.
5. Copy standard artefact templates when the first workflow artefacts are produced.
6. Create the decision index under `docs/decisions/README.md`.
7. Use the new product Discovery bootstrap checklist to create the initial Discovery documentation set.
8. Create `src/` and `tests/` when Engineering begins.
9. Add optional folders only when the repository needs them.
10. When GitHub pull request governance is required, add `.github/pull_request_template.md` using the EOS template.

## Key Takeaways

- Start with a lean standard structure before detailed content.
- Discovery and Architecture may remain documentation-first.
- `src/` and `tests/` become required when Engineering begins.
- Keep source code and tests clearly separated.
- Keep handbook pages, artefacts and decision records separate.
- Decision governance belongs in the handbook.
- Decision records belong in `docs/decisions/`.
- Independent Reviews belong in `docs/reviews/`.
- Initiative artefacts belong with the initiative under `docs/initiatives/`.
- Optional folders should be added only when they have a clear purpose.

## Related Reading

- [04 Repository Storage](04%20Repository%20Storage.md)
- [New Product Discovery Bootstrap](08%20New%20Product%20Discovery%20Bootstrap.md)
- [Repository Structure](../07%20Solution%20Structure/01%20Repository%20Structure.md)
- [Lifecycle Mini Sample](../../samples/lifecycle-mini-sample/README.md)

---

## Navigation

**Previous**

- [05 Artefact Lifecycle](05%20Artefact%20Lifecycle.md)

**Next**

- [07 Initiative Artefacts](07%20Initiative%20Artefacts.md)

**Book**

- [Engineering Artefacts](README.md)

**Engineering Lifecycle**

- [Engineering Lifecycle](../../ENGINEERING-LIFECYCLE.md)

**Repository**

- [Nestgrid Engineering Operating System](../../README.md)
