# Architecture Recommendation — Minimal Local EOS Execution

```yaml
title: Local EOS Capability Delivery Architecture Recommendation
eos_version: 1.3.0
version: 0.3
status: Proposed
owner: Solution Architect
produced_by: Solution Architect
consumed_by: Project Sponsor, Product Owner, Software Engineer, Independent Reviewer
date: 2026-10-29
supersedes: Recommendation v0.2 supersession-only presentation; former consumer strategy remains withdrawn
related_decisions: PDR-003, PDR-004, ADR-001, ADR-003, ADR-007, ADR-008, TDR-002
related_work_items: IR-PD-001
related_repositories: engineering
related_artefacts: Product Brief v0.3 Approved, Local EOS Capability Delivery Scope v0.3 Approved, Architecture Handover v1.2
handover_routing:
  next_stage: Sponsor Architecture recommendation approval
  next_role: Project Sponsor
  next_profile:
  next_action: Approve or revise the minimal local coordinator direction and product-specific technology exception below, authorising proportionate Architecture Execute only.
  approval_required: Sponsor approval before Architecture Execute; subsequent Architecture Review and Engineering readiness/implementation authority remain required.
  blockers: No blocker to this Recommend decision; runtime/control compatibility and genuine coverage require later verification; IR-PD-001 remains Medium/Open.
```

## Authority and Recommendation

Product v0.3 and retained-history treatment are Approved in [PDR-004](../../../../decisions/PDR-004-approve-independent-eos-product-definition.md). [Architecture Handover v1.2](../../../../artefacts/01%20Discovery/Architecture%20Handover.md) authorises this Recommend work. [PDR-003](../../../../decisions/PDR-003-eos-product-independence.md) governs independence. No consumer work, Architecture Execute, implementation or runtime probe has been authorised or performed.

**Recommend one local command-line coordinator, a transactional local state store and a thin adapter invoking the installed Codex non-interactive interface.** Reuse Codex's agent loop, supported permission enforcement and execution events. Add only EOS-specific configuration resolution, eligibility/routing, durable attempt/outcome reconciliation and readable operator control. No service, dashboard, distributed scheduler, new agent framework, database server or SDK is needed for this increment.

The immediate usable behaviour is: resolve EOS context/effective policy → show owner and permitted next action → execute eligible authorised work sequentially → verify output and eligibility → route the next genuine owner automatically. Start/status/pause/decision/resume must work from local text commands. A fresh session reconstructs state from repository authority plus durable execution facts, without private chat history.

## Concrete Shape and Technology Proposal

Use **one Python 3 package and CLI**, standard-library JSON configuration, SQLite persistence, subprocess invocation and automated tests. Proposed source placement is `src/eos/` with logical core, application coordination and external adapters inside that package; `tests/` owns automated checks/fixtures, and existing `samples/` owns generic examples. CAP numbers do not justify separate physical modules. Dependencies point inward: core eligibility/state rules have no Codex, filesystem or SQLite dependency. CLI, storage, repository readers and Codex adapter call application contracts. The methodology remains independently usable.

This is a proposed **product-specific exception to TDR-002's .NET/C#/PostgreSQL/EF/testing baseline**, not a change to universal EOS rules or the organisation baseline. Existing Python repository automation and CI, a local single-writer workload and built-in transactional storage justify fewer installation/packaging dependencies. No HTTP API, ORM, third-party workflow framework or additional paid service is proposed. Formalise the exception in one technical decision during approved Architecture Execute; select and record a supported Python floor there rather than requiring the workstation's exact version. Distribution documents Python and Codex requirements separately; content/state contracts remain provider-neutral.

Mason initially preferred a .NET CLI/core library for baseline consistency; after assessing this concrete proposal he reported no concrete Python blocker and retained the Engineering estimate. Gideon's recommendation favours the existing repository toolchain and no new storage package/service. The trade-off is maintaining a product-specific language exception and explicit typed/validated contracts. A .NET CLI with local SQLite is the fallback to reassess if Python packaging/support is unsuitable; switching material direction requires the existing authority, not silent implementation choice.

## Reuse Evidence and Limits — 2026-10-29

| Candidate | Evidence | Decision / limit |
| --- | --- | --- |
| Existing Room/Continue, Roles, workflows and artefact conventions | Current repository definitions and approved Product records | Reuse authority/ownership semantics; do not create a second lifecycle or derive approval from a model |
| Existing policy validation | `scripts/check-markdown-links.py` and Markdown validation workflow | Reuse as the first measurable repository policy; link validity proves neither semantic consistency nor runtime safety |
| Codex non-interactive execution | [Official non-interactive documentation](https://learn.chatgpt.com/docs/non-interactive-mode) describes JSON events, structured output and explicit session resume. Fresh local help inspection by Mason/Morgan found these interfaces in installed `0.165.0-alpha.1.2` | Preferred bounded subprocess adapter; documented and installed availability are not observed execution, account capacity or enforcement |
| Codex app-server / SDK | [Official app-server documentation](https://learn.chatgpt.com/docs/app-server) exposes thread/turn lifecycle and approval requests | More lifecycle integration than this first sequential CLI needs; defer unless a verified requirement cannot be served by exec. No custom replacement harness |
| Existing permission facilities | [Permission documentation](https://learn.chatgpt.com/docs/permissions) distinguishes command profiles from connector/browser/MCP controls; [sandbox documentation](https://learn.chatgpt.com/docs/sandboxing) describes OS enforcement | Reuse verified supported facilities; installed-version/configuration compatibility remains a feasibility condition. Current chat access is broader than EOS and is not the proposed worker boundary |

The current documentation and installed alpha can differ (including configuration/approval options). Pin an actually compatible version and effective settings before live delivery. Do not adopt a documented flag merely because it exists on the website. This assessment ran no model, sandbox experiment, provider API or consumer test and read no credentials. Python 3.14.5 is locally available; that is not a distributed compatibility claim.

## Minimal Contracts and Invariants to Carry into Execute

| Responsibility | Required behaviour |
| --- | --- |
| Context/configuration | Explicit EOS root, active initiative and current approved authority references with revisions/content hashes. Resolve organisation defaults, product overrides and initiative exceptions with provenance; reject unknown/invalid fields, unapproved exceptions, path escape and authority conflicts. History remains provenance, not a newest-date authority heuristic |
| Authority | Reviewed runtime configuration names the allowed workflow/actions and approved handover/decision evidence; it cannot grant lifecycle authority. Model-extracted or unsupported metadata is a proposal, never permission. Define deterministic supported metadata/approval validation in the Pack; ambiguous Markdown or changed evidence pauses dispatch. No silent rewriting of existing methodology formats |
| Durable execution | Controller-owned single-writer SQLite transactions record work/Role/performer, input revisions, policy, intent, attempt identifier, executor reference, verified outcome/evidence, decisions/blockers and next action. Readable sanitised export supports audit/recovery; model output is candidate evidence only |
| Dispatch and recovery | Recheck authority/policy before each dispatch and completion/handover. Mark intent/attempt durably before execution; never claim exactly-once external effects. A lost response creates an uncertain outcome; inspect actual effects/evidence before any retry. Resume only the explicit recorded session if suitable; never select the most recent unrelated session |
| Operator control | Start/status/pause/resume/decision show current owner, pending authority, evidence and next action. Pause stops further dispatch and requests current work to stop; an in-flight uncertain effect remains uncertain. Operator decision capture must retain actual identity/evidence and cannot elevate a controller/worker into the Sponsor |
| Assurance | Distinct performer and fresh reviewer context from current criteria; protect canonical review and decision ownership. A separate session alone is not proof of independent identity or evidence. Versioned evidence includes input/output hashes, actual operating account and checks performed, not invented agent authorship |

Runtime configuration/state are implementation necessities within CAP-01/07, not new universal EOS artefacts or approval gates. The repository remains semantic authority for Product, decisions, reviews and handovers; SQLite records execution facts and cannot supersede them. The Pack must specify the exact admissible representation and reconciliation procedure before Engineering implements it.

## Enforceable Boundary and Operations

One active initiative, sequential dispatch and existing approved local account/resources. A pinned coordinator build and its trusted configuration/state must sit outside worker write access, including SQLite sidecars, backups, logs and executable dependencies. Worker-controlled imports, environment and startup configuration must not bypass that protection. Workers cannot replace the running controller, edit approval records, change permission policy or confirm their own review. Assign each Role only its authorised EOS output paths, with read-only approved inputs. Keep controller/runtime identity distinct from participant Role/Profile and preserve the actual authorised Git account. Operating-account attribution alone authenticates neither Sponsor authority nor reviewer independence; the Pack must define trusted decision capture and performer separation.

Use supported filesystem and network controls with explicit effective configuration, not working-directory choice or prompt instructions. Deny non-EOS reads except necessary explicitly enumerated runtime/OS paths, protected credentials/data, writes outside assigned outputs, controller state changes and permission escalation. Disable unused MCP/apps/browser/computer tools, hooks and other inherited execution paths; command network restrictions alone do not constrain them. Keep required model/authentication traffic within the existing trusted runtime, outside worker command access. No worker commits, PRs, remote operations, deployment or consumer access are required by this milestone.

Engineering's first bounded compatibility/control check, **after separate implementation authority**, must establish that every enabled path respects the proposed boundary using safe neutral sentinels and EOS-owned fixtures, never by accessing a real consumer/secret. Include a denied read/write and protected controller/approval mutation, network/alternate-tool denial, identity and absence-of-effect evidence. Missing effective controls fail closed before genuine dispatch. Do not relax permissions, install another runtime or build custom isolation to get a pass; report the unsupported action/control and return for a material direction decision if needed.

Ship a local package, neutral configuration/example, quickstart and sanitised state/evidence export. No central host or dependency on historical consumer records; approved current EOS content/defaults are sufficient. Retain history in place with notices under PDR-004, with optional provenance in distribution. Define schema versioning, backup/export, interrupted-write recovery and rollback before releasing; reject unknown schema versions rather than silently migrating active work. Platform retains support/operations ownership under ADR-008. Documentation/Design/Platform input should focus on CLI usability, installation, recovery and support within existing downstream work.

## Genuine Work and Acceptance Coverage

The deliverable is actual context/configuration resolution plus durable authorised continuation, with policy checks, enforceable execution, recovery tests and operator controls. Engineering must deliver working code, automated boundary/recovery/configuration tests, neutral fixtures, quickstart and an Implementation Report. These obligations create substantive code review, independent acceptance validation and security assessment work.

Mason and Harper identify the existing **Engineering → Independent Reviewer → Quality → Security** route as the prospective first three eligible transfers. Engineering supplies the pinned working increment and assurance; Independent Review assesses actual code/behaviour/evidence and routes resolved eligibility to Quality; Quality validates acceptance, interruption and operator behaviour then hands actual enforcement behaviour to Security. Morgan identifies configuration/action boundaries, approval forgery, audit/identity and outcome replay as genuine Security obligations. Material findings return to their owner; do not skip them to preserve a sequence. Platform and release obligations remain after this prospective route.

Bootstrap/build/manual handovers cannot count retrospectively. Once an appropriately authorised candidate is available and safe for bounded self-use, use a pinned executable, separate from its development workspace, to route real remaining assurance work. Record every source/target owner, input/output revision, eligibility, evidence, elapsed effort and Sponsor routing prompt count. If work has already happened manually or eligibility fails, it does not count. Fixtures validate behaviour only. No invented defect, repeated completed review or extra stage may be added to reach three.

**IR-PD-001 remains Medium/Open.** This supplies a concrete prospective coverage proposal, not reviewer confirmation, a delivered result, waiver or acceptance. Product owns the coverage response; the canonical reviewer must assess the proposal before implementation approval and later genuine completion evidence. Preserve AC-01–10, including three handovers and the 50% coordination-reduction target. Establish a comparable manual observation where practical; otherwise report absolute counts and reduction unverified. Three recovery points cover pre-dispatch, attempted/outcome-unrecorded (effect occurred and did not), and verified outcome/pre-handover. Authority, denial or duplicate consequential-action failure fails the milestone regardless of savings.

## Effort, Risks and Bounded Delivery

Planning ranges from fresh consultation, not commitments: Architecture **1–2 person-days**; Engineering **8–12 person-days**; early Security boundary assessment **1–2 person-days**; subsequent combined Quality/Security/independent assurance **3–5 person-days**; operator/Documentation/Platform **1–2 person-days**, roughly **14–23 aggregate person-days**, excluding waiting and unpredictable remediation. Early Security and subsequent assurance are separated here to expose the full effort; avoid counting the same consultation twice when refining the plan. Confidence is low until interface/control compatibility is observed. Re-estimate after the first **two Engineering person-days** of subsequently authorised work; stop dependent dispatch for failed controls or a material forecast/scope change. This is a delivery checkpoint, not a new lifecycle gate or permission to conduct the work now.

Use existing resources only; record turns/retries, elapsed specialist/operator time, model usage where exposed and quota separately from billed costs. No additional financial cost is proposed. Bound each dispatch and retries; unavailable executor/account capacity becomes a recoverable blocker. Main risks are alpha-interface drift, worker/controller privilege overlap, unsupported authority parsing, self-host bootstrap bias and insufficient genuine transfer coverage. None is represented as verified or silently accepted.

## Requested Decision and Next Route

**Approve this concrete direction, including the Python/SQLite product-specific baseline exception, for Architecture Execute only.** Execute should produce one concise Architecture Pack defining physical boundaries, configuration/authority representation, state transitions, permission/action matrix, recovery/evidence and operational model, plus one technical decision for the exception. Keep the interface compatibility questions and IR-PD-001 coverage in those existing artefacts; no new programme or review series is needed merely to repeat this recommendation.

Then follow the existing Architecture Review and Engineering readiness/conformance process. The present assignment expressly withholds implementation: any later implementation authority must be explicit and must retain Product v0.3/PDR-003 boundaries. No additional Product approval is requested. If this direction is approved, Gideon is the next owner for Architecture Execute; until then the next responsible Role is the Project Sponsor at the existing Recommend gate.

Whole-artefact consistency checked against approved Product v0.3, PDR-003/004, Handover v1.2 and the current workflow. Repository Independence Assessment and navigation are reconciled; Product requirements and reviewer-owned findings are unchanged. Former recommendation v0.1 is preserved at `40e4045`, v0.2 at `207a495` and subsequent history. Their consumer strategy and approval requests remain withdrawn.
