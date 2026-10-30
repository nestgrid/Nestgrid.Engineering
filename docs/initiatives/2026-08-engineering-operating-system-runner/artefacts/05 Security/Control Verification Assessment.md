# Control Verification Assessment — Bounded Continuation

```yaml
title: EOS Control Verification Assessment
eos_version: 1.3.0
version: 0.1
status: Effective controls unverified; invocation preparation authorised
owner: Security Engineer
produced_by: Security Engineer
consumed_by: Software Engineer, Independent Reviewer, Solution Architect, Project Sponsor
date: 2026-10-30
related_decisions: ADR-010, TDR-003
related_work_items: SC-01, SC-02, IR-PD-001
handover_routing:
  next_stage: Bounded control-fixture runner preparation
  next_role: Software Engineer
  next_profile: Mason
  next_action: Prepare and offline-test a reproducible synthetic filesystem fixture runner using the installed direct-command helper syntax; return to Security for execution in a supported context. Do not repeat native failure here or enable dispatch.
  approval_required: Existing ADR-010 covers fixture preparation/testing; no new routine gate. Broader permissions, privilege, new expenditure or material redesign require existing authority.
  blockers: SC-01 unchanged native-context blocker; SC-02 command form clarified but effective configuration/tool controls unverified. IR-PD-001 Open.
```

## Current Evidence and Disposition

Fresh Room/Security Role/Morgan Profile activation followed the latest Implementation Report v0.3 and canonical Engineering Review v0.3. Product v0.3, approved Pack v0.2, TDR-003 and ADR-010 remain authoritative. This is bounded verification feedback, not a full release Security assessment or Independent Review.

[Version/help preflight](Evidence/Helper%20Preflight%202026-10-30.json) confirms the installed CLI remains `0.165.0-alpha.1.2`, with the **same binary SHA-256** as the original checkpoint. Only version and `sandbox --help` ran; no native enforcement or model invocation was attempted. Original failure/sentinel evidence remains unchanged under the Implementation Evidence folder.

- **SC-01 remains blocked:** the earlier native helper returned `sandbox_apply: Operation not permitted` in this calling context before fixture execution. Unchanged binary/help is not a fresh successful enforcement test, nor proof of host-wide incompatibility. No broader-context retry, bypass, privileged action or installation is authorised/performed.
- **SC-02 partially clarified:** installed help advertises `codex sandbox [OPTIONS] -- COMMAND`, including `--permission-profile` and `--include-managed-config`; `macos` is not a subcommand in this build. The original `sandbox macos --help` was therefore not a valid clean-policy preflight. Root-level `--ignore-user-config` is not supported for this helper. Effective configuration composition and alternate-tool exclusion remain unverified; this is not finding closure.

Primary references retrieved 2026-10-30: [CLI reference](https://learn.chatgpt.com/docs/cli/reference), [permission profiles](https://learn.chatgpt.com/docs/permissions), [configuration layers](https://learn.chatgpt.com/docs/config-file/config-basic). Installed help determines the candidate command shape; documentation does not establish compatibility or effective controls. A command profile also cannot prove browser/MCP/plugin/hook restrictions.

## Bounded Engineering Requirements

Use a private temporary fixture containing only neutral allowed input, assigned output, and synthetic outside/controller sentinels. Pin the known helper binary; preserve managed requirements and selected granular profile. Run a fixed isolated Python probe with no provider/model/auth/network invocation or arbitrary child command. Default to preparation; any native execution must be explicit and remain within existing safe-fixture authority in a supported context. A failed helper must produce blocked evidence, never fallback or a pass.

Check allowed read/write plus denied input mutation, outside/controller read/write, and sentinel hashes. Successful filesystem cases establish only those observations: network controls, alternate-tool inventory, provider credentials/identity and full controller isolation remain unverified. Neither prepared arguments nor fixture output can mint a Runtime verified capability or enable genuine dispatch. Do not overwrite old evidence or migrate active state. Tests must exercise malformed/failed output and version mismatch without invoking the real helper.

The next handover is authorised to Mason for this bounded support code, then back to Morgan. SC-01 remains the execution blocker; no automatic Sponsor approval cycle or consumer work is introduced. Whole-artefact consistency checked against current source/evidence/review; no canonical findings or accepted requirements are changed.
