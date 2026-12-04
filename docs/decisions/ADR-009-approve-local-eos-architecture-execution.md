# ADR-009: Approve Local EOS Architecture Execution

## Status

Accepted — supplied Sponsor decision; Architecture Execute only.

## Type

Architecture

## Date

2026-10-29

## Owners

- Project Sponsor

## Context

The Sponsor approved Architecture Recommendation v0.3 after Product v0.3 approval in PDR-004. This records the supplied decision separately from the Architecture implementation of that direction and its subsequent Independent Review.

## Decision

- Approve the reuse-first local CLI coordinator direction and Python/SQLite product-specific technology exception for Architecture Execute only.
- Maintain three logical responsibilities: **Core, Runtime and Interfaces**. They need not be separate deployable components. CLI is the first operator interface; IDE, desktop and web interfaces remain future options.
- Provider-neutrality is fundamental. Codex is the first execution adapter; Claude Code is the next intended supported provider, especially for independent review.
- Define a small neutral execution contract covering invocation, events, identity, capabilities, permissions, cancellation, session continuation, evidence and failure. Keep provider-specific details inside adapters.
- Demonstrate the prospective Claude Code mapping and known limitations in the Architecture Pack without implementing or fully designing that adapter unless necessary to validate the abstraction.
- Assess practical orchestration ideas in **unclebob/swarm-forge**, explicitly confirmed by the Sponsor, covering launching, provider configuration, isolation, handoffs and operator controls. This is bounded reference assessment, not adoption or reproduction.
- Keep the Pack concise and proportionate. Preserve Product boundaries, acceptance criteria, independent assurance and enforceable permissions. Prioritise the smallest justified working capability through existing Architecture Review and Engineering readiness; introduce no unnecessary Role, gate or documentation programme.
- This approval authorises Architecture Execute and the necessary technical decision, **not implementation or consuming-product work**.

## Consequences and Routing

Gideon produces the bounded Architecture Pack and technical decision, then hands it to Sentinel for Architecture Review. Independent Review does not approve implementation. The existing Sponsor Architecture approval before Engineering remains; readiness may inform that decision but cannot substitute for an approved Pack or execution authority. No new Product approval or second-adapter delivery commitment is created.

## Related Records

- [PDR-003](PDR-003-eos-product-independence.md) — governing independence boundary.
- [PDR-004](PDR-004-approve-independent-eos-product-definition.md) — Product approval.
- [Architecture Recommendation](../initiatives/2026-08-engineering-operating-system-runner/artefacts/02%20Architecture/Architecture%20Recommendation.md) — v0.3 approved direction; original snapshot retained in Git at `9f4c708`.
