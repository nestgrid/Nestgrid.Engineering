# Contributing

Thank you for contributing to Nestgrid Engineering Operating System.

This repository defines the engineering methodology, standards and practices used across the Nestgrid ecosystem. Contributions should preserve clarity, consistency and long-term maintainability.

## Contribution Principles

- Follow the structure and tone already established in the handbook.
- Prefer clear, concise guidance over long-form essays.
- Keep content product-neutral unless the document is explicitly a sample.
- Link related documents where it improves discoverability.
- Update templates before propagating a new documentation pattern.
- Record significant decisions when they affect methodology, structure or standards.

## Documentation Changes

Documentation should follow the relevant book or chapter template.

Each chapter should normally include:

- Purpose
- Guidance
- Key Takeaways
- Related Reading
- Navigation

When adding or renaming files, update all affected links.

## Pull Requests

Pull requests should be focused and reviewable.

Product repositories using GitHub should add `.github/pull_request_template.md`, copied and adapted from the EOS [Pull Request Template](templates/contribution/Pull%20Request%20Template.md). Keep product-specific additions proportionate and preserve the links between the change, its evidence and its owning Role.

Before opening a pull request:

- Check that Markdown links resolve.
- Confirm the change follows the established writing style.
- Keep unrelated changes out of the pull request.
- Explain why the change is needed.
- For a material durable-artefact change, check the whole artefact for stale,
  contradictory, superseded or duplicated current-state content and reconcile
  directly affected authoritative artefacts where necessary.

Changes to the Engineering Operating System itself should meet the same
evidence standard expected of adopting products. In proportion to the change,
the contributor should:

- validate links, schemas, scripts or other affected repository behaviour;
- inspect the affected roles, profiles, workflows, templates, decisions and
  reviews for consistency;
- verify representative consumer or product evidence when a change affects
  adoption or portability; and
- record limitations, deferred checks and any required Independent Review or
  Project Sponsor decision.

Markdown link validation alone is not sufficient evidence for a material
methodology, workflow, governance or repository-structure change.

## Commit Messages

Use the EOS commit convention:

```text
[Prefix] Capitalised title
```

Choose the prefix for the responsibility owning the change. Use `[Governance]` for changes to the EOS methodology, workflow, orchestration, templates or policy. See [Commit Conventions](books/08%20Engineering%20Standards/14%20Commit%20Conventions.md).

Keep the human as the Git author and apply the [EOS co-authorship convention](books/08%20Engineering%20Standards/14%20Commit%20Conventions.md#eos-co-authorship) when EOS materially contributed to the change. Check the final commit message, including any squash message, for one qualifying trailer.

## Review Expectations

Reviews should focus on correctness, clarity, consistency and maintainability.

Feedback should be specific, respectful and actionable.
