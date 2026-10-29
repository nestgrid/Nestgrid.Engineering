# TDR-003: Local EOS Runtime and Provider Boundary

## Status

Accepted. Pack v0.2 and associated technical decisions approved under ADR-010, with bounded implementation subject to readiness/plan/conformance.

## Type

Technical

## Date

2026-10-29

## Owners

- Solution Architect

## Context

Approved Product v0.3 prioritises context/configuration resolution and durable authorised continuation. ADR-009 approves the local CLI/Python/SQLite direction and requires provider-neutral Core, Runtime and Interfaces. The methodology must work independently of this optional application and any consuming product.

## Decision

- Build one local Python package with **Core**, **Runtime** and **Interfaces** logical responsibilities. Core contains rules/types and neutral ports; Runtime coordinates application work and implements storage/repository/provider adapters; Interfaces initially exposes the CLI. Dependency direction points towards Core. No separate deployables or CAP-by-CAP modules.
- Use Python's standard library and local SQLite for a sequential, single-initiative, single-writer controller. JSON configuration/export remain inspectable. Proposed support floor is Python 3.12, to be validated during Engineering; do not infer support from the developer workstation. Use standard-library tests initially; isolate process/storage adapters from pure rule tests.
- This explicitly records the Sponsor-approved product-specific departure from TDR-002's C#/.NET/PostgreSQL/EF/testing defaults. Existing Python automation/CI and a small local application justify avoiding a database service and new runtime libraries. It changes no universal EOS technology rule or other product baseline.
- Codex is the first adapter. Core's versioned contract defines invocation, events, identity, capabilities, permissions, cancellation, exact-session continuation, evidence and failure. Provider-specific flags, credentials, payloads and sessions remain adapter details. Claude Code is the next intended supported adapter, particularly for independent review, but is not implemented in this increment.
- The controller remains repository-authority-aware and records execution facts in protected transactional storage. Model output and provider success are candidate evidence, never lifecycle approval. Capability claims require current control evidence before dispatch; unsupported enforcement fails closed.
- The initial executable environment is the existing local macOS host using supported native Codex enforcement, a granular eos-worker profile and a protected controller ledger/direct local operator CLI. Unsupported controls block live dispatch; methodology/contracts remain portable, and other OS runtime support is not yet claimed. The Pack defines initial enrolment, principal/approval binding and typed authority/grant records.
- Preserve approved role ownership, authentic decision capture and separate assurance. A different provider, shared account, worktree or new session does not itself establish independence or technical isolation.

## Alternatives and Consequences

The .NET baseline would improve organisation consistency but add a separate toolchain/storage package for this repository's first small local executable. A hosted database, workflow service or agent framework adds operational dependencies without a current need. Shell-only coordination makes typed state, recovery and contract validation harder. These alternatives are not selected.

Python support/packaging and the approved exception become explicit maintenance obligations. SQLite does not supply identity, worker isolation or exactly-once external effects. Installed provider interfaces/permissions remain unverified until later authorised Engineering. Failed compatibility must not trigger automatic fallback, permission relaxation, custom isolation or a new paid resource.

## Related Records

- [ADR-009](ADR-009-approve-local-eos-architecture-execution.md) — supplied approval and limits.
- [TDR-002](TDR-002-establish-technology-baseline.md) — organisation baseline, unchanged.
- [Architecture Pack](../initiatives/2026-08-engineering-operating-system-runner/artefacts/02%20Architecture/Architecture%20Pack.md) — exact contract, boundary, evidence and recovery obligations.
