# Commit Conventions

> Part of the **[Engineering Standards](README.md)**.

## Purpose

Commit messages should make the owning engineering responsibility and any applicable co-authorship visible in the repository history.

## Standard Format

Use:

```text
[Prefix] Capitalised title
```

The prefix represents the engineering responsibility owning the change, not merely the Profile or person performing the commit.

## Responsibility Prefixes

| Responsibility | Prefix |
| --- | --- |
| Product | `[Product]` |
| Architecture | `[Architecture]` |
| Engineering | `[Engineering]` |
| Quality | `[Quality]` |
| Security | `[Security]` |
| Platform | `[Platform]` |
| Independent Review | `[Review]` |
| EOS governance, methodology, workflow, orchestration, templates and policy | `[Governance]` |

## Examples

```text
[Architecture] Record package dependency decision
[Engineering] Clarify serializer support boundary
[Quality] Extend result mapping regression coverage
[Security] Document dependency provenance risk
[Platform] Add release validation workflow
[Review] Update release readiness findings
[Governance] Add Engineering Room orchestration model
```

## Guidance

- Use one responsibility prefix per commit.
- Choose the responsibility that owns the change's purpose.
- Use `[Governance]` for changes to the EOS itself.
- Keep the title concise, specific and capitalised.
- Do not use a Profile name as the prefix.

## EOS Co-authorship

For commits in Nestgrid repositories managed under EOS, retain the responsible human as the Git author. Keep the authorised committer and signing identities in use. If the environment cannot preserve the correct human author, resolve the mismatch with the responsible human before committing.

When EOS-assisted work materially shaped the committed change, credit the dedicated GitHub account `nestgrid-engineering` once. Apply the same rule whether the human or an authorised agent creates the commit, across providers and execution environments. Routine coordination or recording someone else's work is insufficient for co-authorship. Use this account for Nestgrid EOS-managed repositories. Other adopters may establish their own attribution identity by explicit authorisation.

Put the following exact trailer on its own line at the end of the commit message, in a trailer block separated from the subject or body by a blank line:

```text
Co-authored-by: Nestgrid Engineering <364927328+nestgrid-engineering@users.noreply.github.com>
```

- Check the final message for an existing EOS trailer using the account email, even if its display name differs. Keep one canonical entry. Preserve other genuine co-authors. Omit provider, model, Role and Profile credits for the same EOS contribution.
- When an authorised squash combines qualifying changes, retain the EOS trailer once in the resulting commit. Introduction of this convention applies to new commits. Published history remains as recorded.
- The account is for attribution only. The trailer requires no credentials for that account and confers no access, execution, approval or signing authority. Use the existing authorised Git authentication, configuration and repository permissions.

Check the recorded author and trailers locally with `git show -s --format=fuller HEAD`. For the initial adoption check, verify that GitHub links the human author and the `nestgrid-engineering` co-author to their respective accounts on the exact commit. Use the normal authorised repository workflow and repeat the check on the landed commit if a squash or rebase changes its SHA.

## Key Takeaways

- Commit history should reveal who owns the change by responsibility.
- EOS maintenance uses `[Governance]`.
- Keep human authorship and credit a qualifying EOS contribution once.

## Related Reading

- [Contribution Guidance](../../CONTRIBUTING.md)
- [Roles and Responsibilities](../15%20Engineering%20Workflow/02%20Roles%20and%20Responsibilities.md)
- [GitHub guidance on creating a commit with multiple authors](https://docs.github.com/en/pull-requests/how-tos/commit-changes/creating-a-commit-with-multiple-authors)

---

## Navigation

**Previous**

- [13 Implementation Planning](13%20Implementation%20Planning.md)

**Next**

- [Testing](../09%20Testing/README.md)

**Book**

- [Engineering Standards](README.md)
