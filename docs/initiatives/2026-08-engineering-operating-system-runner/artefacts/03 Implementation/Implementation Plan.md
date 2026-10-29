# Implementation Plan — Local EOS Capability Delivery

```yaml
title: Local EOS Capability Delivery Implementation Plan
eos_version: 1.3.0
version: 0.1
status: Ready with conditions
owner: Software Engineer
produced_by: Software Engineer
consumed_by: Solution Architect, Independent Reviewer, Quality Engineer, Security Engineer, Platform Engineer
date: 2026-10-29
related_decisions: ADR-010, ADR-009, TDR-003, PDR-003, PDR-004
handover_routing:
  next_stage: Bounded Engineering implementation
  next_role: Software Engineer
  next_profile: Mason
  next_action: Implement ENG-001 first, then the remaining bounded scope; fail closed before genuine dispatch if controls are unverified.
  approval_required: ADR-010 grants bounded implementation; readiness/plan/conformance precede code; genuine dispatch requires independently verifiable effective control evidence.
  blockers: No provider-free blocker; runtime control compatibility unverified. IR-PD-001 remains Open.
```

## Readiness Assessment — Before Implementation

**Ready with conditions.** Read approved Product v0.3, Pack v0.2, TDR-003, ADR-010, canonical Architecture Review v0.2 and Product review v0.7. IR-LA-001/002 are resolved at design level; IR-PD-001 is Open with credible prospective coverage only. Installed Python 3.14.5 and SQLite 3.50.4 are available; the 3.12 floor needs a separate compatibility run where available. No existing source or state migration is required.

Authority/configuration, neutral records, controller protection and conservative recovery have defined semantics. Do not infer readiness for genuine dispatch from design approval. Missing permission or tool controls block dispatch but not context/status delivery. All actions remain EOS-local, no deployment/privilege/consumer/paid resource.

## Scope and Structure

One Python package, with pure rules/contracts/configuration validation in `src/eos/core`, repository readers/SQLite/application service and provider adapters in `src/eos/runtime`, and a thin argparse CLI in `src/eos/interfaces`. Tests exercise meaningful boundaries using standard-library unittest and temporary EOS-owned fixtures. Source-module execution and a standard-library zipapp build supply the CLI entry point and installable local artifact; no downloaded build backend is required. No SDK, ORM, server, second adapter or universal YAML engine. The product-specific Python/SQLite exception is approved in TDR-003/ADR-010.

## Tasks and Sequence

| Task | Deliverable | Verification |
| --- | --- | --- |
| ENG-001 | Provider-free explicit root/initiative configuration, effective values/provenance, strict metadata/authority validation, durable snapshot and context/status CLI | Unit and subprocess integration tests; real EOS metadata; restart and stale/escape/invalid-input cases |
| ENG-002 | Neutral execution records and Codex adapter with fixed argv, event/error/session/cancellation translation | Offline conformance fixtures, no inference or credential access |
| ENG-003 | Enrolment-bound local state, attempts/events, pause/decision/resume, uncertainty and eligible routing | Transaction/restart/replay/concurrency tests; decisions cannot self-grant authority |
| ENG-004 | Effective Codex/macOS control compatibility and safe denial fixtures | Trusted fixture probes only; no genuine dispatch until every required surface is verified; report unsupported controls as blockers |
| ENG-005 | Quickstart, reproducible evidence/Implementation Report and separate Engineering Review | Actual test output and limitations; no acceptance inflation or automatic finding closure |

The first usable delivery is ENG-001. Complete unaffected work when a control blocks ENG-004; do not ship a permission bypass. An early compatibility checkpoint is investigation, not an automatic new Sponsor cycle.

## State, Failure and Tests

Strict versioned JSON rejects unknown/duplicate fields and unsupported types. Scalar current-metadata parser rejects ambiguity. Authority refs hash exact bytes and bind unique sections plus verified commit/sealed snapshots; stale inputs invalidate dependent eligibility. Overrides cannot weaken immutable governance or widen a grant by mere configuration.

SQLite has explicit schema version, durable transactions, protected controller storage outside worker paths and one active initiative attempt. Persist intent before launch, verify outcomes separately and publish eligible handover atomically. Interrupted/unknown effects never replay automatically. Use opaque adapter sessions and explicit continuation; cancellation records uncertainty without claiming rollback. Output and policy checks, not model success, establish verification.

Test safe failures as well as success: path/symlink escape, stale hashes, malformed metadata/JSON/events, unsupported capabilities, forged/replayed decisions, attempted outcome gap and duplicate handover prevention. No real protected resource or consumer is a denial-test target. Offline adapters/fixtures prove only their tested semantics. Independent Review retains a separate performer and canonical finding ownership.

## Delivery and Done

Use the existing local environment, standard-library tests and repository validation. Provide source/module and local installation instructions, neutral configuration examples, temporary-state cleanup/export and compatibility limitations; no publication/install requiring new resources. Forecast remains 8–12 Engineering / 14–23 aggregate person-days, low confidence and not a commitment; reassess material blockers/forecast at the early checkpoint rather than fabricating a budget approval.

Engineering is complete only for implemented/verified scope with assurance and a truthful Implementation Report. All Product acceptance targets remain; no fixture, manual construction handover or this planning counts toward three genuine runtime-routed transfers. IR-PD-001 remains Open. Proceed through Engineering Review/Quality/Security/Platform where eligible; return to Sponsor only for existing reserved decisions or a genuine unresolved control/blocker.

## Architecture Conformance

**Confirmed — Solution Architect, 2026-10-29.** The physical boundaries, standard-library stack, provider-neutral contract, context/status-first sequence, transaction/recovery invariants and live-dispatch control condition conform to Pack v0.2/ADR-010. Conditions are implementation evidence obligations, not another approval gate. No Role authority, Product requirement or architecture direction changes. This confirmation precedes source implementation; Mason may proceed within the supplied authority.
