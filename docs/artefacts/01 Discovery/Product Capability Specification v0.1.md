# Nestgrid Engineering Operating System
## Product Capability Specification — Draft v0.1

> Sponsor-provided source direction, preserved on 2026-10-28. Markdown formatting has been normalised from the supplied text; the specification body below is retained. This source draft is not an approved Product Brief. [PDR-001](../../decisions/PDR-001-eos-product-boundary-and-product-definition.md) records the initial opportunity direction; PDR-003 below now governs the corrected boundary. The [Product Brief](Product%20Brief.md) carries the current Product Definition and its approval status.

> Source-provenance notice: [PDR-003](../../decisions/PDR-003-eos-product-independence.md) now governs the product boundary and supersedes this draft's consumer-based proving-ground sequence. The original source wording remains below as historical direction; its capability specification and vision are preserved. The current initial milestone is EOS's own development with generic samples and fixtures, with no consumer dependency. [ADR-010](../../decisions/ADR-010-approve-eos-pack-and-bounded-engineering.md) subsequently approves Pack v0.2 and bounded Engineering implementation after readiness, plan and required conformance; follow the current Product handover and Architecture-owned Pack to Mason. Product v0.3 remains Approved and IR-PD-001 remains Open. This notice does not alter the supplied source text.

### 1. Product Vision

EOS is a provider-neutral engineering operating system that enables humans and AI agents to collaborate across the complete software product lifecycle.

EOS should coordinate engineering work, enforce governance, preserve decisions and evidence, and minimise manual orchestration while supporting different technologies, products, organisations and execution environments.

**Primary objective:** A Sponsor should direct engineering through objectives, priorities and consequential decisions — not repeated prompts, manual handovers or routine coordination.

Nestgrid is the first consumer, not the boundary of the product.

### 2. Product Outcomes

EOS must be:

1. **Understandable** — Participants can discover how to operate without prior knowledge.
2. **Governed** — Roles, authority, permissions and decisions are explicit and enforceable.
3. **Executable** — EOS actively coordinates and supports engineering delivery.
4. **Resumable** — Work survives session changes, interruptions and runtime failures.
5. **Portable** — Different organisations, technologies, models and agent providers are supported.
6. **Low-friction** — Governance is proportionate, and routine work progresses without unnecessary intervention.

### 3. Core Capabilities

**CAP-01 — Product and Initiative Configuration**

- Configure technology stack, architecture conventions, quality policies, workflows and participants per product.
- Support organisation defaults, product overrides and controlled initiative exceptions.
- Preserve non-negotiable EOS governance and safety requirements.
- Validate configuration before execution.

**CAP-02 — Intelligent Engineering Orchestration**

- Discover current work, state, authoritative artefacts and applicable workflow.
- Activate the appropriate participants automatically.
- Coordinate parallel and sequential work with explicit ownership.
- Route handovers without Sponsor-authored prompts.
- Resume interrupted work from durable state.
- Pause for genuine decisions, blockers and reserved approvals.

**CAP-03 — Collaborative Engineering**

- Involve relevant Engineering, Quality, Security, Platform, Design and Documentation specialists early.
- Gather feasibility, testability, security and operational feedback before major commitments.
- Consolidate material Sponsor decisions where appropriate.
- Support iterative Architecture and implementation without rigid waterfall handovers.
- Permit evidence-based challenges to previously approved decisions.

**CAP-04 — Engineering Standards and Quality**

- Provide configurable architectural and coding standards.
- Support quality expectations for code structure, maintainability, testing, coverage, mutation testing and static analysis.
- Distinguish measurable enforcement from judgement-based review.
- Supply technology-specific defaults without embedding them into universal EOS rules.
- Require justified, traceable exceptions to mandatory policies.

**CAP-05 — Agent Identity, Policy and Capabilities**

- Distinguish participant, Role, Profile, execution runtime and operational identity.
- Authorise external operations through enforceable permissions.
- Support least-privilege repository, PR, deployment and integration capabilities.
- Preserve human-controlled reserved decisions.
- Maintain accurate action attribution and audit history.

**CAP-06 — Independent Assurance**

- Separate engineering execution from independent verification.
- Support reviewer isolation across sessions, runtimes and providers.
- Preserve canonical findings, dispositions, evidence and review history.
- Prevent self-approval and unsupported finding closure.
- Make review outcomes actionable through authorised handover routing.

**CAP-07 — Durable Engineering State**

- Track initiatives, tasks, participants, decisions, dependencies, blockers and lifecycle state.
- Preserve authoritative specifications and artefacts.
- Recover progress without relying on conversational memory.
- Detect inconsistent or stale authoritative information.
- Provide visibility into what is complete, active, blocked and awaiting approval.

**CAP-08 — Operator Experience**

- Provide a clear interface for starting, monitoring and controlling engineering work.
- Surface Sponsor decisions with recommendations and trade-offs.
- Show participant activity, review outcomes and workflow progress.
- Allow manual intervention without losing governance or traceability.

### 4. Product Architecture Direction

EOS should support two complementary forms:

- **Portable methodology:** Repository-accessible roles, workflows, standards, policies, specifications and artefacts.
- **Optional execution runtime:** Orchestration, state management, integrations, identity, policy enforcement and operator experience.

The methodology must remain usable without operating a central service.

The runtime should support multiple products, repositories and AI providers.

This is the proposed architecture direction, subject to formal assessment.

### 5. Initial Delivery Scope

The first executable milestone should focus on:

- Product and initiative configuration.
- Durable workflow state.
- Automatic participant selection and routing.
- Early cross-role consultation.
- Sponsor decision collection and approval boundaries.
- Independent Review handover and verification.
- Basic quality-policy validation.
- Local execution through existing coding-agent environments.

Advanced IAM, centralised multi-project management, dashboards and broader integrations may follow incrementally.

### 6. Acceptance Scenarios

EOS must demonstrate the following using real Nestgrid initiatives:

| Scenario | Expected outcome |
| --- | --- |
| Start an initiative | EOS discovers context, applicable policy, participants and required work |
| Prepare Architecture | Relevant specialists contribute before major implementation commitments |
| Execute implementation | Work progresses through authorised participants without repeated manual routing |
| Resume work | A fresh session recovers the correct state and next action |
| Require Sponsor decision | EOS presents the decision, options, recommendation and impact, then pauses |
| Enforce quality | Violations are detected and handled according to configured policy |
| Perform Independent Review | A separate reviewer verifies evidence without inheriting implementation conclusions |
| Restrict an agent action | An unauthorised external action is blocked and auditable |

### 7. Non-Goals

EOS must not:

- Replace human engineering judgement.
- Mandate one language, framework or physical architecture.
- Require every participant for every initiative.
- Produce unnecessary documentation or approval gates.
- Assume that an AI agent's statement constitutes verified evidence.
- Depend on a single AI vendor.
- Require the optional orchestration runtime for basic methodology adoption.

### 8. Delivery Principle

**Every major EOS capability should demonstrate measurable improvement in engineering delivery, governance, quality or operational effort.**

Infrastructure will serve as the initial end-to-end proving ground, followed by Finance.

EOS development must remain bounded so that improving the engineering system does not indefinitely prevent delivery of products using it.
