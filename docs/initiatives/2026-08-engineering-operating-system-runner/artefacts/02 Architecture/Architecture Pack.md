# Architecture Pack — Local EOS Capability Delivery

```yaml
title: Local EOS Capability Delivery Architecture Pack
eos_version: 1.3.0
version: 0.1
status: In Review
owner: Solution Architect
produced_by: Solution Architect
consumed_by: Independent Reviewer, Project Sponsor, Software Engineer, Quality Engineer, Security Engineer, Platform Engineer
date: 2026-10-29
related_decisions: PDR-003, PDR-004, ADR-009, TDR-003
related_repositories: engineering
related_work_items: IR-PD-001
handover_routing:
  next_stage: Architecture Review
  next_role: Independent Reviewer
  next_profile: Sentinel
  next_action: Assess this Pack and TDR-003 against approved Product criteria and ADR-009; retain independent finding ownership and return at the existing Sponsor Architecture approval.
  approval_required: Architecture Execute authorised in ADR-009; Pack approval and explicit implementation authority remain pending.
  blockers: Runtime compatibility/enforcement unverified; IR-PD-001 Open; no executable acceptance evidence.
```

## Scope and Authority

[ADR-009](../../../../decisions/ADR-009-approve-local-eos-architecture-execution.md) approves the direction and Python/SQLite exception for Architecture Execute. [Product Brief v0.3](../../../../artefacts/01%20Discovery/Product%20Brief.md), [scope v0.3](../01%20Discovery/Pilot%20Scope.md), PDR-003/004 and all CAP/FR/NFR/OR/AC requirements remain authoritative. This Pack specifies the smallest local implementation: context/configuration resolution, durable authorised continuation, text operator control, one sequential initiative and the Codex adapter. Claude Code is the next intended adapter, particularly for independent review; mapping below tests the abstraction on paper, not a delivered compatibility claim.

No implementation, provider run, consumer work, new spend or publication is authorised. Samples/fixtures are EOS-owned; historical provenance stays in place with applicability notices and is optional to operation/distribution. No service, dashboard, parallel scheduler or second-adapter implementation is included.

## Responsibilities, Physical Organisation and Quality

One installable Python package under `src/eos/`, one CLI entry point, tests under `tests/`, neutral examples in `samples/`. **Python >=3.12** is the initial proposed supported floor; verify the floor and available `sqlite3` module during Engineering before claiming compatibility. Use the standard library initially; no SDK, ORM or database server. [TDR-003](../../../../decisions/TDR-003-local-eos-runtime-and-provider-boundary.md) formalises the product-specific exception.

| Logical responsibility / package | Owns | Dependency rule |
| --- | --- | --- |
| Core / `eos/core` | Validated configuration, authority/eligibility rules, lifecycle transitions, identity/capability/permission types, neutral execution/evidence contract | Pure rules/types; no CLI, provider, filesystem, process or SQLite imports |
| Runtime / `eos/runtime` | Application coordination, repository/configuration readers, protected SQLite ledger, worker lifecycle, policy/evidence validation and `adapters/codex` | Implements Core ports; provider details terminate in adapters. Trusted composition wiring assembles services |
| Interfaces / `eos/interfaces` | First CLI: `context`, `start`, `status`, `pause`, `decision`, `resume`; text/JSON presentation | Calls Runtime application interface using Core types. Cannot write SQLite or call providers directly. Future IDE/desktop/web interfaces use the same interface |

Clean Architecture dependency direction is preserved without separate services or one module per CAP. Recoverability requires transactional intent/outcome records; safety requires fail-closed authority and technical enforcement; portability requires neutral contracts and standalone content; usability requires visible owner, evidence, pending decisions and next action. These qualities outrank prompting reduction. Availability is local/recoverable, not high availability. Platform retains operational ownership under ADR-008.

## Configuration and Authority Resolution

`eos context --root <EOS-root> --initiative <id>` resolves explicit inputs; never search sibling repositories or choose an initiative/session by newest timestamp. JSON configuration has `schema_version`, optional organisation defaults, product values and initiative overrides, typed Role/Profile/adapter bindings, workflow edges/gates, authorised resource/action limits and authority references. Organisation defaults are optional, explicitly selected and packaged neutrally for EOS-only use. Unknown keys/versions, duplicate keys, invalid types, unresolved paths, symlink escapes and missing required values fail validation. Value precedence is organisation → product → initiative; show every effective value's source. Governance invariants cannot be overridden. An override can narrow permissions; widening requires an explicit existing authorised grant, never just a config value.

Repository Markdown remains semantic authority. A trusted operator initially enrols an execution envelope referencing exact EOS root/revision, relative artefact path, current section and content hash, workflow/gates, permitted actions and principal bindings. This is runtime configuration, not a new lifecycle artefact/gate or repeated routing approval. The operator confirms it against supplied approval evidence; model extraction is only a proposal. Core validates the supported representation and exact references before each dispatch and handover. Changed authority invalidates dependent eligibility and pauses for reconciliation; unrelated changes need not invalidate the whole repository.

For this increment, support the first current metadata YAML fence immediately below the artefact title, with scalar top-level fields and a scalar `handover_routing` mapping. Explicitly reject duplicate routing/keys, aliases, folded/multiline values, unsupported syntax or ambiguous blocks rather than guessing or implementing general YAML. Ignore later clearly historical blocks for routing. The envelope's approved workflow edge, `next_role`, `next_profile`, `next_stage` and required approval evidence must agree with that metadata; prose or `status: Approved` alone cannot create authority. Keep current approved section references explicit for decision records without routing metadata. Test this limited parser against real current artefacts and malformed fixtures; unsupported genuine inputs block until reconciled within owner authority.

## Provider-neutral Execution Contract v1

Contract values are validated serialisable records; adapters receive structured arguments, never shell-interpolated provider commands. Provider/session tokens are opaque and private to their adapter. Core does not parse provider flags, messages or model names.

| Operation / record | Required semantics and fields |
| --- | --- |
| `describe()` → capabilities | Adapter ID/version, provider/runtime version, supported contract versions, invocation/event/session/cancellation support, supported resource/tool/network controls. Each capability is `unsupported`, `documented` or `verified` with evidence reference and effective-config hash; an adapter's self-report cannot mark it verified |
| `invoke(request)` → handle | Contract version, work/attempt IDs, owning Role/Profile and distinct performer ID, objective, root/assigned paths, pinned input refs/hashes, required capabilities, permission grant ID/hash, output schema, deadline and usage/retry limits. Runtime writes intent first, validates eligibility and verified required controls, then dispatches once. Handle binds adapter and attempt to an opaque provider session when known |
| `events(handle)` → ordered events | Envelope: version, work/attempt ID, Runtime sequence, timestamp, adapter/session reference, kind, sanitised payload/evidence refs. Kinds: started, progress, action-attempted, permission-denied, evidence-produced, usage, completed, failed, cancelled. Runtime assigns sequence/receipt time; provider event ID/time remain optional provenance, not trusted ordering |
| Identity | Record configured participant, owning Role/Profile, distinct performer, runtime/provider/model identifiers where exposed, actual local account/process and evidence provenance. Report unavailable provider identity honestly; model labels and shared accounts do not authenticate a human or prove independence |
| Permissions | Request names explicit read/write roots, protected paths, permitted actions/tools, command network policy and separately disabled non-command tools/hooks. Adapter must meet all required controls with current verified evidence or refuse. No downgrade, automatic provider fallback, privilege escalation or bypass mode. Denials produce audit evidence and block dependent work |
| `cancel(handle)` | Record cancellation intent, stop further dispatch, request bounded process-group interruption then termination after configured grace. Return requested/confirmed/unknown, never promise rollback. Process exit is insufficient if child/external work may remain; unresolved effects become `outcome_uncertain` |
| `continue(handle, request)` | Same adapter and exact session only, pinned context/authority/policy revalidated; verified support required. Resume preserves transport history only, not action correctness. Across providers start a fresh session using explicit repository/evidence inputs; do not translate or inherit conversation history |
| Evidence / result | Relative permitted path or controller artifact ID, content hash, producer/attempt, input refs and verification method/status. Final result declares outcome and outputs, not approval. Runtime validates schema, reads/hashes outputs, runs configured checks and verifies gate evidence; exit zero/model success alone cannot mark work verified |
| Failure | Normalise invalid-config, unsupported-capability, denied, unavailable/auth/quota, deadline, cancelled, provider-failed, protocol-error and outcome-uncertain. Retain sanitised provider detail separately. Retry only a proven pre-dispatch failure with no possible effect, within configured limit; otherwise reconcile actual effects before a new attempt |

Unknown event kinds are retained as sanitised opaque diagnostics and cannot advance state. Malformed required fields, truncated streams, missing terminal result, mismatched attempt/session or invalid final schema fail/mark uncertainty as appropriate. Event replay is deduplicated by stored receipt/provider identity where available; no external exactly-once guarantee is claimed. Usage may be unavailable or cumulative; store scope and distinguish per-attempt deltas, estimates, account quota and billed cost.

## Codex First; Claude Code Next

| Concern | Codex initial adapter | Claude Code prospective mapping and limit |
| --- | --- | --- |
| Invocation/events | `codex exec` structured events/final schema; translate at adapter boundary | `claude -p` with structured/streaming output maps to the same envelope; differing event payloads stay inside the future adapter |
| Identity/configuration | Record pinned CLI version, configured model, local principal and actual observed session | Record CLI/provider/model/session where exposed. Select provider independently of Role/Profile; unavailable authentication identity remains unknown, not invented |
| Permissions | Map grant to supported effective permission policy; verify all enabled execution surfaces | Tool permissions plus platform sandbox/settings must satisfy the same grant; Bash sandbox alone is not complete tool/credential isolation. Pre-approval flags are not a complete allowlist; built-in tools and MCP need separate controls. Clean startup options may alter authentication, so cannot silently assume credentials or new spend. Unsupported controls refuse the assignment |
| Cancellation | Supervised child/process-group termination; verify no remaining effect before safe continuation | Documented interruption/termination differ; normalise termination with unfinished turn/no result to uncertainty. Background/external work may outlive local control; disable it for this increment |
| Session continuation | Resume exact captured session after revalidation; never `--last` | Future adapter resumes exact recorded session; no latest-session selection. Start an independent review fresh rather than inheriting implementation session/history |
| Evidence/failure | Runtime independently verifies output/check evidence and normalises failures | Structured output can be absent even after a response; reject missing/invalid result. Cost/session reports may be cumulative estimates. No cross-provider event or success equivalence is assumed |

Current primary references: [Codex execution](https://learn.chatgpt.com/docs/non-interactive-mode), [Codex permissions](https://learn.chatgpt.com/docs/permissions), [Claude programmatic execution](https://code.claude.com/docs/en/headless), [Claude sandboxing](https://code.claude.com/docs/en/sandboxing), [Claude CLI reference](https://code.claude.com/docs/en/cli-reference). Retrieved 2026-10-29; documentation and installed versions can differ. Earlier local inspection found Codex `0.165.0-alpha.1.2`; no fresh runtime probe, Claude installation/authentication/entitlement or live adapter conformance is established here. First Engineering work pins compatible settings/version and refuses unavailable controls. The second adapter stays out of implementation; contract fixtures with differing event/result/cancellation shapes validate neutral assumptions without claiming Claude compatibility.

## State, Decisions and Recovery

Runtime is the sole writer of a controller-owned SQLite database, protected with its sidecars/backups/logs, pinned executable/dependencies and effective configuration outside worker write access. Minimum records: authority/configuration snapshots, work/owner/dependencies, attempts/events, evidence/checks, decisions and handovers. Each attempt has a stable ID; one lease permits one in-flight attempt per initiative, with transactional generation checks. Crash/restart never treats a lost lease as permission to repeat an action. Use SQLite transactions and durable commit settings for intent, attempt, result and verified-handover updates; no distributed coordinator.

State path: ready → intent-recorded → dispatched → result-received → verified → handover-ready → next owner. Alternatives are awaiting-decision, blocked, failed, cancelled and outcome-uncertain. Record dispatch intent before process launch; a crash in the launch/acknowledgement gap is uncertain unless absence of effects is proven. A terminal provider event cannot skip independent output/policy/gate validation. Finalise eligible transfer and next-owner assignment atomically, linked to pinned evidence; after restart do not dispatch the same completed transfer again. Revalidate authority at each boundary. Changed files with uncertain effects are inspected, never reset or blindly replayed.

`decision` is available only to a trusted local operator principal authorised in protected configuration, outside worker execution. Capture actual authenticated account, decision ID, question/options/recommendation, explicit response, source evidence and scope/hash. An operating UID/Git name alone is not Sponsor authority: principal binding must be explicitly established by the authorised operator from Sponsor authority during enrolment. Workers cannot access controller state/decision channel or invoke an effective control command. Launch with a sanitised environment and closed inherited control descriptors; keep operator IPC outside worker access and expose no worker-callable decision endpoint. Verify that a worker invoking controller code or replaying an operator request cannot reach or mutate that channel/state; shared UID alone is not containment. Wrong principal, stale question/evidence or worker-supplied approval is rejected. New authority is never inferred from `resume` or a CLI answer. No remote identity system is introduced.

## Permission Boundary and Assurance

| Surface | Initial boundary and required evidence |
| --- | --- |
| Resources | Read only explicit EOS inputs plus enumerated essential runtime paths; write only assigned Role outputs/scratch. Protect approvals, policy, controller executable/state, credentials, Git internals and other Roles' review records. Resolve canonical paths/symlinks before access; safely test outside-root and protected-path refusal |
| Commands/tools | Runtime launches fixed argv without a shell. Worker commands require a verified supported enforcement profile; disable inherited hooks, plugins, MCP/apps/browser/computer surfaces and background/delegation features not in the grant. Deny worker network/escalation; required provider service/auth traffic stays in the trusted runtime |
| Host trust | Threat model is untrusted task/repository/model content and generated actions, not a compromised OS or malicious authorised host administrator. A worktree is change separation, not a security boundary. Shared-account containment and protected controller paths must be proven in the actual supported environment; otherwise no live dispatch |
| Independent review | Separate performer/context, source criteria and evidence first, own permitted review output; implementation worker cannot modify canonical findings. Fresh provider/session may aid separation but cannot attest identity or independence. Claude is intended next; no requirement to install it or new subscription to pass this increment |

No commit/PR, external messaging, deployment, live infrastructure, protected data or consumer access is required. Denial tests use EOS-owned harmless sentinels, not real prohibited data. Before any genuine dispatch, Engineering must verify grant enforcement and absence of prohibited effects across every enabled surface, including controller mutation and forged decision attempts. Failure blocks that action; do not relax permissions or silently replace isolation. Proposed control changes beyond this design require the existing reserved-decision route.

## SwarmForge Bounded Reference Assessment

Reference is Sponsor-confirmed [unclebob/swarm-forge](https://github.com/unclebob/swarm-forge), not the similarly named hosted/VM product. Documentation/source inspection only, no install, execution, source incorporation or dependency. Quinn inspected its [README](https://github.com/unclebob/swarm-forge/blob/main/README.md), [launcher](https://github.com/unclebob/swarm-forge/blob/main/swarmforge/scripts/swarmforge.bb), [handoff protocol](https://github.com/unclebob/swarm-forge/blob/main/swarmforge/handoff-protocol.md) and [board](https://github.com/unclebob/swarm-forge/blob/main/swarmforge/scripts/pack_board.bb) on 2026-10-29. The mutable main snapshots were not pinned to a commit; they establish inspected patterns, not verified behaviour or an EOS dependency.

| Practical idea | EOS disposition |
| --- | --- |
| Explicit role/backend/worktree launch configuration | Reuse the idea of explicit bindings, executable/version preflight and visible launch status; use typed grants and fixed adapter argv rather than arbitrary backend arguments gaining authority |
| Provider selection independent of pipeline role | Keep provider/model in adapter bindings; permit future reviewer provider selection without changing Core/workflow |
| Worktree separation and durable handoff | Protocol patterns include stable IDs, revisions, timestamps and atomic publication. Keep those evidence concepts and explicit owner receipt; no automatic commit/merge authority or exactly-once claim. Worktrees do not enforce access isolation |
| Dashboard start/inspect/clarification/gate/stop controls | Carry those user needs into the first CLI; retain blocked/awaiting-decision/uncertain distinctions. Defer terminal multiplexing/dashboard infrastructure |
| Configuration-ordered routing and shared instructions | Useful predictable coordination, but EOS routes only eligible approved workflow edges/evidence; fixed order or worker text cannot bypass gates, confer authority or replace canonical findings |

The inspected launcher also injects broad approval/bypass options and records project trust. EOS rejects those patterns: launch-time convenience cannot widen grants or establish trust. Mandatory forwarding, repeated submission/audit challenge or a board Done lane cannot replace independent evidence and gate eligibility. No adoption, architecture transplant, parallel swarm, automatic integration or new framework is justified for one sequential local EOS initiative.

## Smallest Engineering Scope, Validation and Handover

1. Build Core configuration/authority resolution and strict neutral contract/state rules; CLI context/status; transactional Runtime ledger and one Codex adapter. Deliver one working vertical path, then pause/decision/recovery controls, existing Markdown policy check and safety/error paths. No second adapter, service or universal YAML engine.
2. Engineer tests configuration/provenance, real metadata parsing, stale/forged authority, denied surfaces, session/version mismatch, malformed/partial events, cancellation and three interruption points: before dispatch, attempted effect before outcome recording (both effect/no effect), verified result before transfer. Unknown outcome never retries blindly. Contract fixtures include non-Codex event shapes and unsupported capabilities.
3. Preserve AC-01–10 and report each result/limit. Real remaining Engineering → Independent Reviewer → Quality → Security obligations are prospective three-transfer coverage: working increment/assurance, separate code/evidence review, independent acceptance/operator validation, then actual permission/identity/security assessment. Use a pinned candidate separate from editable source only after control validation; count only executable-routed eligible transfers of genuinely required work, with source/target/evidence and zero Sponsor routing prompts. Findings may interrupt the sequence. No retrospective manual/fixture/repeated-work credit.
4. IR-PD-001 stays Open. Product owns the prospective coverage response; its canonical reviewer assesses coverage before implementation approval and genuine completion later. Capture manual effort/recovery baseline where practical; retain the 50% reduction target but mark comparative savings unverified if no comparable baseline exists. Authority, denial or duplicate-effect failure fails acceptance regardless of savings.

Planning remains 14–23 aggregate person-days with low confidence, including specialist/operator effort; this is not a commitment. Within later explicitly authorised Engineering, first two Engineering person-days check the fixed interface/control assumptions before dependent live work. Unsupported enforcement or material scope/forecast change returns through existing authority. No new paid resource is proposed or allowed.

Package one local application with neutral defaults/fixtures and quickstart; do not require history/consumer resources. Setup validates Python/SQLite and the pinned first adapter without installing tools or reading credentials. CLI help explains each state's next action. Use sanitised exports, schema-version checks, stop-and-backup before supported upgrade, and reject unknown state versions; no live migration or silent fallback. Rollback uses the last compatible stopped application/state backup and revalidates authority/uncertainty before dispatch. Platform owns support; Documentation/Design help target the quickstart/operator journey within existing work.

This Pack is submitted to **Architecture Review**, not approved for implementation. Sentinel owns review findings; Gideon owns dispositions and revisions. Return at the existing Sponsor Architecture approval/implementation-authority boundary. Mason may advise readiness but must not mark Ready or start implementation before approved Architecture/authority. Whole-artefact consistency and directly affected approval/routing records are reconciled; runtime and distribution claims remain unverified.
