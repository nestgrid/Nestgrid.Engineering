# Local EOS Architecture Independent Review

```yaml
title: Local EOS Architecture Independent Review
eos_version: 1.3.0
review_series_id: local-eos-architecture
version: 0.1
status: Review complete; owner response pending
owner: Independent Reviewer
produced_by: Review
consumed_by: Solution Architect, Product Owner, Software Engineer, Quality Engineer, Security Engineer, Project Sponsor
date: 2026-10-29
supersedes: None; separate Architecture scope from the canonical Product Definition review
review_scope: Local EOS Architecture Pack v0.1, TDR-003 and Recommendation v0.4 under ADR-009
review_stage: Architecture Review
review_type: Initial
recommendation: Revise
next_review_trigger: Separately committed owner response to IR-LA-001 and IR-LA-002, or explicit Sponsor disposition
related_decisions: PDR-003, PDR-004, ADR-009, TDR-003
related_repositories: engineering
handover_routing:
  next_stage: Architecture feedback and revision
  next_role: Solution Architect
  next_profile: Gideon
  next_action: Disposition the two findings and revise the bounded Pack; return for separate confirmation and the existing Sponsor Pack approval.
  approval_required: Existing Sponsor Architecture Pack approval and explicit implementation authority remain pending; Engineering readiness remains required.
  blockers: IR-LA-001 High/Open; IR-LA-002 Medium/Open; no implementation authority.
```

## Mandate and Criteria Established First

Fresh Sentinel / Independent Reviewer activation read Engineering Room, Role, Profile, ENGINEERING-CONTEXT 1.3.0, New Product, Architecture Review, Engineering Stage and the handover process. This is a genuinely separate documentation assurance pass. The reviewer performed no Architecture remediation. No executable EOS code exists in the submitted source snapshot; none is authorised by ADR-009. No provider invocation, runtime/permission probe, consumer access, credential inspection or external messaging was performed.

The following criteria were established from approved Product Brief/scope v0.3 and ADR-009 **before inspecting the Pack/TDR/current Recommendation**. Previous Product/EOS review documents were excluded from initial judgement. Owner references to earlier findings in Product/Architecture sources were treated as claims, not evaluation criteria.

| Criterion | Approved basis | Architecture question |
| --- | --- | --- |
| Correct authority and configuration | FR-01/02/05, NFR-02/03, AC-01/05 | Are current inputs, permitted overrides, supported authority format, trusted approval capture and stale/conflicting authority handling deterministic enough to implement? |
| Enforceable control and assurance | FR-07/08, OR-01/05, AC-07/08 | Is there a supported technical design for worker permissions, controller protection, operating identity and a separate reviewer, rather than instructions or self-approval? |
| Durable continuation | FR-03/04, NFR-01, OR-03/04, AC-03/04 | Are intent, attempt, outcome, uncertainty, cancellation, eligibility and atomic handover/recovery coherent without blind replay? |
| Small independent product | FR-09/10, NFR-04/05/07, OR-02/06/07, AC-09/10 | Is the CLI/application/distribution/support design self-contained, understandable and independent of consumer resources? |
| Real delivery and measurement | FR-06, NFR-06, AC-02/03/06/10 | Do actual prospective obligations support three eligible transfers without fabricated work, while preserving policy, effort and acceptance targets? |
| Approved architecture direction | ADR-009 | Are Core/Runtime/Interfaces, CLI first, Python/SQLite, all ten neutral contract concerns, Codex first/Claude Code next and the confirmed bounded unclebob/swarm-forge assessment represented? |

This gate assesses implementability of the design. It does **not** require implemented controls, three completed transfers, a working second adapter or runtime acceptance results now. Later verification is an Engineering obligation within separately granted authority, not an additional approval gate.

## Overall Assessment

**Revise before recommending approval of the complete continuation design.** The logical boundaries, technology decision, small application shape, recovery invariants, contract coverage and prospective assurance work are credible. Two decisions remain insufficiently specified for Engineering to implement without inventing material authority/security behaviour: the actual supported control and operator enrolment boundary, and the machine representation that binds approval evidence to allowed work.

This is a design completeness finding, not a claim that Codex cannot enforce the requirements. A fail-closed future experiment limits exposure but does not choose the missing architecture. No runtime proof is requested to resolve this review. A concise documented mapping/schema and explicit owner disposition are sufficient inputs for a separate confirming review.

The Sponsor may consider an explicitly bounded **provider-free context/status first slice** through the existing Pack/implementation-authority decision and Engineering readiness. It must not dispatch workers, accept consequential decisions or claim live continuation acceptance. Live continuation remains part of the same approved Product milestone; first-slice sequencing neither removes its obligations nor creates another gate. This review grants no implementation permission.

## Reviewed Snapshots and Evidence

Architecture source commit: `32a960469373c6a405f6fb369e41a14fdca47e7a` (`[Architecture] Define local EOS boundaries and neutral execution contract`). Pack v0.1 In Review, TDR-003, Recommendation v0.4 and ADR-009 matched that commit byte-for-byte during assessment. Later decision-index formatting commit `f5ce888c9594d7c3efbb4c83015254e869af969f` changed none of these inputs. No later owner draft/remediation is assessed here.

| Input | Version / snapshot | SHA-256 |
| --- | --- | --- |
| [Architecture Pack](../artefacts/02%20Architecture/Architecture%20Pack.md) | v0.1 at `32a9604` | `e9fbc9d7305cbae6524be74df091cda5808f3900023b7553d3d89d49d1c1b88b` |
| [TDR-003](../../../decisions/TDR-003-local-eos-runtime-and-provider-boundary.md) | Architecture Execute decision at `32a9604` | `63a85417c6fad497105875201d04201bc77f2af8042660be7b1ae8bbed72e4a8` |
| [Architecture Recommendation](../artefacts/02%20Architecture/Architecture%20Recommendation.md) | v0.4 at `32a9604`; v0.3 direction approved | `ee51321e90d80b5868b014c8fd6249f6015a23ba31e3b7af9ad53a66e61b85c2` |
| [ADR-009](../../../decisions/ADR-009-approve-local-eos-architecture-execution.md) | Accepted, Execute only, at `32a9604` | `407be3657d6b46f9f85c0f7dc6172d8766337c4b16d2a2d0b078c36a243946cf` |
| [Product Brief](../../../artefacts/01%20Discovery/Product%20Brief.md) | Approved v0.3 at `32a9604`; initial criteria | `a712331e592c3f6e7a80478bd0599069b199e2abb1bcc12665d0cc2520642ddf` |
| [Scope](../artefacts/01%20Discovery/Pilot%20Scope.md) | Approved v0.3 at `32a9604`; initial criteria | `66682fdc2918f33e5083f1e371b95f757adb02b437c34eb2603137b398a1df3d` |
| Product Brief concurrent administrative snapshot | v0.3; routing applicability only | `91818d213aed97e7c2ccc9858818058925f6e85513ae90849c1f8ffc1e388bda` |
| Scope concurrent administrative snapshot | v0.3; prospective Product owner coverage response | `879dd197626ba720d99da4cb94bbe613dea6f14892c397164f6fc9075b11af94` |
| [Architecture Handover](../../../artefacts/01%20Discovery/Architecture%20Handover.md) concurrent administrative snapshot | v1.3; ADR-009 route | `5395a0e9f63e4d46de6e6a39a83f3a4caf9b168dbfd60d7cb27aa59c864e5c37` |

Concurrent Product snapshots were read for current routing and the prospective owner response only; they do not replace the committed Product requirements used to establish criteria or any earlier review fingerprint. Their content was initially identified by hash while uncommitted, then confirmed in Product commit `39e4beee1981fc9e296ec9b5a9ff861cdea40690` (`[Product] Reconcile Architecture Execute authority and genuine coverage response`). This later commit is provenance for the administrative inputs, not the Architecture source commit.

Additional source evidence: current Room/Role/workflows; `scripts/check-markdown-links.py` and `.github/workflows/markdown-validation.yml`; submitted Repository Independence Assessment v0.2 for distribution design limits. The existing checker is a reusable measurable policy, not a semantic/authority validator. Repository inspection found no submitted `src/` or `tests/` runtime tree. Historical consumer evidence was not used to prove this design.

Primary documentation/source was inspected read-only on 2026-10-29. These are mutable documentation snapshots, not installed-version or observed-runtime proof:

- [Codex non-interactive execution](https://learn.chatgpt.com/docs/non-interactive-mode) supports the proposed subprocess/event/result direction. [Codex permissions](https://learn.chatgpt.com/docs/permissions) separates command enforcement from other tool/service controls and describes profile/configuration interactions; this supports the need for an explicit effective control mapping.
- [Claude programmatic execution](https://code.claude.com/docs/en/headless), [sandboxing](https://code.claude.com/docs/en/sandboxing) and [CLI reference](https://code.claude.com/docs/en/cli-reference) support prospective structured invocation and exact-session reuse, with separate tool permissions and startup/authentication limitations. No Claude installation, entitlement or invocation was inspected.
- Sponsor-confirmed [SwarmForge README](https://github.com/unclebob/swarm-forge/blob/main/README.md), [launcher](https://github.com/unclebob/swarm-forge/blob/main/swarmforge/scripts/swarmforge.bb), [handoff protocol](https://github.com/unclebob/swarm-forge/blob/main/swarmforge/handoff-protocol.md) and [board](https://github.com/unclebob/swarm-forge/blob/main/swarmforge/scripts/pack_board.bb) support bounded pattern assessment. The launcher includes permissive launch flags and project-trust writes; rejecting those is appropriate. No source was incorporated, installed or executed. Mutable references limit reproducibility; they are not an adoption dependency or an additional blocker.

## Current Findings Register

| ID | Severity | Finding | Impact / required response | Owner Role | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| IR-LA-001 | High | Required worker/controller and trusted-operator separation has no selected supported control mapping | Specify the supported platform/profile and effective tool/process boundaries, plus concrete enrolment/principal binding and operator-channel isolation. Resolve or explicitly disposition before approval depends on live continuation. Runtime verification remains later. | Solution Architect, with Security/Engineering input; Sponsor for reserved changes or risk disposition | Open | Pack lines 46, 60, 74, 83, 87, 91–98; Recommendation lines 71–75; TDR-003 lines 29–36 |
| IR-LA-002 | Medium | Authority envelope and approval/grant binding are semantic descriptions without a deterministic machine schema | Specify the minimum versioned representation and validation/reconciliation rules, mapped to real current metadata and decision sections, so Engineering need not invent authority semantics. | Solution Architect | Open | Pack lines 44–48, 56–64, 83–87; Recommendation lines 60–67 |

### IR-LA-001 — Supported enforcement and trusted approval capture

The Pack correctly requires controller files/state/configuration outside worker write access, closed inherited control descriptors, an inaccessible decision channel, verified grants and no escalation. It also correctly states that a shared UID, a worktree or a fresh session is insufficient. However, it does not select the mechanism that makes these claims implementable. “Supported effective permission policy” and “keep operator IPC outside worker access” leave open the actual protection against worker commands invoking the controller as the same account, contacting its operator interface, or forging enrolment. The operator who establishes the initial binding is itself described as authorised, without specifying the concrete trusted entry and how that authorisation is bound to Sponsor evidence and subsequent command identity.

The official permission documentation distinguishes command controls from MCP/connector/browser/computer/service paths. A command profile therefore cannot by itself substantiate the entire boundary. The missing mapping matters even though all live dispatch is correctly conditional on later verification: failed Engineering compatibility would otherwise require a new architectural choice rather than verification of a chosen design.

**Required owner response:** document one supported initial platform and effective profile/control composition, including loading precedence and inherited tool/startup exclusions; identify what process holds provider/auth access and how worker commands are separated; define protected controller/approval paths and operator transport/access checks; state the initial trusted enrolment/principal-binding procedure and rejection of worker-originated/replayed control requests. Equivalent concise architecture guidance is sufficient; no flags catalogue, new identity service or custom isolation programme is requested. If supported facilities cannot supply a required control, exclude the affected action and route any material change/risk decision to the Sponsor. Engineering subsequently verifies the selected design with the already-required safe fixtures before genuine dispatch.

### IR-LA-002 — Deterministic authority representation

The limited YAML reader is a reasonable proportionate choice. Exact input references, hashes and explicit approval evidence are also sound. But the Pack has no concrete versioned envelope/approval/grant record shape connecting those elements: required keys/types, identity and authority-reference binding, scope of the approved actions/edge, or deterministic section/hash interpretation. Naming a `schema_version` and rejecting unsupported syntax does not define the schema being validated. The Recommendation expressly requires the exact admissible representation and reconciliation procedure before Engineering.

**Required owner response:** supply a small normative schema or field table with a representative current EOS input mapping. Define approval/principal/grant references, revision/section selection and hashing, required/unknown/duplicate-field behaviour, agreement with current routing and invalidation/re-enrolment when relevant authority changes. Preserve Markdown as semantic authority and keep operator-confirmed configuration distinct from permission to approve a gate. Detailed parser code, database DDL and a general YAML engine are unnecessary. This is an existing Architecture deliverable, not a new universal artefact or gate.

## Contract, Implementability and Coverage Assessment

| Area | Assessment of submitted v0.1 |
| --- | --- |
| Core / Runtime / Interfaces | Clear inward dependency rule, one package/CLI, no unjustified services or CAP modules. Python/SQLite exception is traceable to ADR-009/TDR-003; support-floor verification belongs to Engineering. |
| Invocation, events, capabilities | Work/attempt IDs, structured requests/results, controller sequencing, capability states/evidence and malformed/unknown event handling cover ADR-009. Non-Codex fixtures are appropriate; no second adapter is required now. |
| Identity and permissions | Identity dimensions are honest about unknowns. Contract fields exist; binding them to actual enforceable grants/trusted approval remains IR-LA-001/002. |
| Cancellation and session continuation | Requested/confirmed/unknown cancellation, possible surviving effects, exact-session revalidation and fresh cross-provider context avoid false rollback or transport-as-authority claims. |
| Evidence and failure | Runtime validation rather than exit-zero success, pinned evidence, normalised failures, bounded pre-dispatch retry and uncertain-effect reconciliation are coherent. |
| Recovery and transactions | Single writer/lease, intent before launch, uncertainty in acknowledgement gaps and atomic next-owner publication provide implementable invariants without promising external exactly-once execution. |
| Claude Code, especially review | Prospective mapping covers all contract concerns. Fresh reviewer context and distinct performer remain necessary; changing provider alone proves neither independence nor permission safety. Tool pre-approval is not tool availability restriction; Bash sandbox does not cover built-in file/web tools or startup processes. Minimal startup can change authentication. These limitations are acknowledged sufficiently for this direction; precise future adapter controls and live compatibility are unverified. |
| Reuse and SwarmForge | Room/Continue semantics, repository policy checker and supported provider facilities are assessed before custom work. Confirmed reference assessment covers launch/configuration, separation, handoffs and operator controls; it rejects bypass/trust patterns and framework adoption. No dependency, reproduction or parallel scheduling is justified. |
| Operations and independent distribution | Neutral defaults/examples, standalone content, sanitised export, schema rejection, stopped backup/rollback and Platform support are proportionate. Packaging, quickstart usability and runtime independence remain future evidence. |
| Prospective three handovers | Engineering → Independent Reviewer → Quality → Security has substantive prospective owner obligations within the existing workflow. It is a credible coverage proposal, subject to safe authorised self-use and genuinely remaining eligible work; it supplies zero completed transfers. |

For coverage, Engineering owes working context/configuration and durable continuation code, tests, neutral fixtures, quickstart and Implementation Report. The Independent Reviewer owes separate code/behaviour/evidence assessment. Quality owes independent acceptance, interruption/recovery and operator validation. Security owes assessment of actual configuration/action boundaries, approval forgery, identity/audit and replay. These are naturally required by the approved capability, not added merely to reach a count. Product's prospective owner response accepts those obligations; each execution owner still owns its actual handover evidence.

A pinned authorised candidate separate from mutable development must be available before runtime-routed assurance transfers can count. Bootstrap/manual work, this Architecture review, consultations, samples and repeated completed assessments count as none. Material findings return to their owner even if that breaks consecutiveness. AC-03 and the 50% coordination-reduction target remain unchanged; unavailable comparison remains unverified. All runtime AC-01–10 results remain prospective, including genuine decisions and operator observations.

## Initial Assessment Record and Independence

The above recommendation, findings and coverage assessment were formed and recorded before opening prior Product/EOS review documents. A concurrent owner message reported similar pre-readiness concerns and future provider-free sequencing after the reviewer's material finding had already been communicated; it is consultation context, not independent proof or remediation. Pack v0.1 remains the reviewed submission. No owner draft, disposition or completed remediation is inferred from that message.

Only after recording that assessment in this file, read the canonical [Product Definition review v0.5](Executable%20EOS%20Product%20Definition%20Independent%20Review.md) and bounded continuity portions of the [EOS-wide review v1.8](../../../reviews/Engineering%20Operating%20System%20Independent%20Review.md). IR-PD-001 is the continuing Product coverage concern, distinct from the two Architecture design findings here. The credible prospective three-transfer response warrants a v0.6 coverage/applicability update in the same Product review, with its ID, Medium severity, Open status, historical evidence and owner disposition preserved. No completion, closure, waiver, acceptance or deferral is inferred. The EOS-wide review retains its own F11/F14/F15 route and all statuses; none is reassessed or changed here. No duplicate Product review or EOS-wide scope is created.

## Owner Dispositions, Lifecycle Feedback and Return

No dispositions, risk acceptance or deferrals are recorded by the reviewer. Gideon owns response and revisions; relevant lifecycle owners supply evidence. Sponsor owns reserved risk/direction decisions and the existing Pack approval. Review findings and later independent confirmation remain separate from remediation and Sponsor approval in both session and commit history.

1. Gideon records owner dispositions and separately commits a bounded revision addressing IR-LA-001/002, or identifies the precise decision needed from the Sponsor. Product's unchanged scope does not need reapproval.
2. A genuinely separate confirming review assesses that pinned revision against the same criteria and updates this canonical series. No runtime/probe is required at Architecture Review; no owner remediation is independently confirmed in this pass.
3. Return the Pack, TDR, current review and owner dispositions to the **existing Sponsor Architecture Pack approval / explicit implementation-authority boundary**, retaining Engineering readiness/conformance. If the Sponsor chooses a provider-free initial slice or accepts/defers a material finding, record that specific boundary and authorised disposition there; do not imply full continuation approval.
4. Within later authorised Engineering, verify supported interfaces/effective controls using safe EOS fixtures before any dependent live dispatch; stop unsupported actions or material forecast/direction changes through existing authority. Continue to measure genuine remaining transfers and preserve incomplete targets.

No EOS-wide finding reassessment, consumer work or Handbook change is proposed. This review adds no Role, gate, runtime proof prerequisite or documentation programme.

## Whole-Artefact Consistency and Validation

Checked current metadata, source versions/hashes, findings, ownership, recommendation, evidence limits and return route as one artefact. The source Pack remains v0.1 In Review and is not represented as approved. Product v0.6 carries only current applicability/routing and prospective coverage reassessment; historical sections and review history remain preserved. Local Markdown links and review-file whitespace are checked before commit. Only these two reviewer-owned files belong to the review commit; source remediation and any later confirming pass remain separate.

## Review History

| Version | Date | Review Type | Scope / evidence | Finding changes | Recommendation |
| --- | --- | --- | --- | --- | --- |
| 0.1 | 2026-10-29 | Initial | Separate ADR-009 Architecture review of frozen `32a9604` Pack v0.1/TDR-003/Recommendation v0.4; approved Product criteria established first; concurrent Product routing distinguished by hashes | IR-LA-001 High/Open and IR-LA-002 Medium/Open; prospective three-transfer coverage credible, no completion evidence | Revise; return through owner response and existing Sponsor Pack approval |

## Overall Recommendation

**Revise.** Preserve the accepted direction and complete the two bounded architecture definitions. Return owner dispositions and a separately assessed revision at the existing Sponsor approval boundary. Provider-free sequencing can be considered there; implementation, live continuation and runtime acceptance are not authorised or established by this review.
