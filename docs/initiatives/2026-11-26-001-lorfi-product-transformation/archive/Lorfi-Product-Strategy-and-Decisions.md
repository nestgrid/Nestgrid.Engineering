# Lorfi (formerly EOS) — Product Strategy and Agreed Direction

> **Superseded strategy, archived 3 December 2026.** [PDR-005](../decisions/PDR-005-develop-lorfi-independently.md) closed the proposal to transform Nestgrid EOS. The original strategy below documents that proposal and carries no current product, policy or handover authority.

**Publisher:** Nestgrid  
**Preferred product name:** Lorfi (pending final brand approval; Lorifa is the fallback)  
**Product description:** An open-source Engineering Operating System (EOS)  
**Existing repository:** `Nestgrid.Engineering` (retained privately and operationally)  
**Target repository:** a new, initially private Lorfi monorepo; proposed GitHub identity `Nestgrid/lorfi`, conditional on final brand approval  
**Record updated:** 26 November 2026 (original record: 25 November 2026)  
**Status:** Strategic direction agreed for transformation assessment; preliminary Lorfi clearance completed; final brand approval and Engineering Room assessment pending  
**Purpose:** Preserve the product strategy, agreed direction, task catalogue and outstanding decisions from the strategy discussions, ready for a subsequent handover to the EOS Engineering Room.

> This is a strategic decision record, not an implementation specification or an instruction to commence engineering. It captures the intent that the Engineering Room must reconcile with the existing EOS artefacts, architecture and implementation. Existing approved material should be preserved wherever it remains consistent with this direction. Detailed design, migration planning, implementation and validation belong in the Engineering Room.

In the retained strategy sections, **EOS** denotes the existing methodology/product and the capabilities that will evolve into the new public product. Lorfi is the preferred brand for that continuation. It will evolve through progressive migration into a new repository, not through renaming or relocating the live repository and not as a greenfield product. This is an internal strategy record; it is not itself public marketing material.

## 1. Status and interpretation

The following labels are used throughout:

- **Agreed:** A direction explicitly accepted during the discussion, including proposals the user subsequently accepted.
- **Provisional:** A useful working proposal, illustrative structure, role mapping or detail that has not been finally established.
- **Deferred:** An intentional decision not to require a capability or activity for the initial public release.
- **Open:** A decision or investigation that remains outstanding.

The task catalogue and its functional boundaries are agreed, including the final refinements to discovery, delivery autonomy, collaboration, quality and artefacts. The current record supersedes earlier decisions to retain optional profiles and pursue initial external plugin interoperability; consumer-specific adoption references have been removed. The agreed new-repository migration strategy supersedes the earlier repository rename proposal (S27). Individual role titles and responsibility mappings, other than the explicitly retained Independent Reviewer responsibility, are provisional until the existing role catalogue is reconciled. Concrete schemas, command names, repository paths, technical mechanisms and packaging manifests remain engineering decisions, subject to the strategic constraints below.

This record consolidates the discussion rather than claiming to have inspected the current source repository, independently reverified external references or completed a formal architecture review.

## 2. Strategic decision register

| ID | Subject | Status | Direction |
| --- | --- | --- | --- |
| S01 | Product purpose | Agreed | Make good engineering practices accessible to everyone, preserving the value of the existing EOS. |
| S02 | Audience | Agreed | Individual-first and organisation-ready; suitable for solo developers, teams and enterprises. |
| S03 | Public task catalogue | Agreed | Ten discoverable tasks: Explore, Assess, Define, Design, Plan, Implement, Fix, Review, Test and Release. |
| S04 | Product architecture | Agreed | Provider-neutral Core, shared skills, provider-native plugins and optional Orchestrator. |
| S05 | Native plugin scope | Agreed | First-class products capable of supporting a user-coordinated end-to-end SDLC without the Orchestrator. |
| S06 | Methodology | Agreed | Hybrid: protected governance, configurable engineering practices and sensible defaults. |
| S07 | Configuration | Agreed | Layered configuration; protected, locked and configurable settings, including self-imposed locks for individuals. |
| S08 | Roles and professional behaviour | Agreed; supersedes earlier profile model | Remove Profiles as a distinct product concept. Consolidate useful guidance into Roles or shared methodology; keep behavioural preferences configurable, role extensions controlled and specialist expertise distinct. Use the product identity with the assigned role. |
| S09 | Workflows | Agreed | Adaptive and customisable, without bypassing protected governance. |
| S10 | Consumer artefacts and storage | Agreed | Consumer-owned, authoritative artefacts; file-based initially, with storage extensibility. |
| S11 | Orchestration | Agreed | EOS coordinates engineering; existing provider runtimes execute AI work. No proprietary agent execution engine. |
| S12 | Provider runtime management | Agreed | Discover existing compatible runtimes, offer managed installation, avoid fixed runtime/model bundling. ACP-first investigation. |
| S13 | Repository and distribution | Agreed direction | New Lorfi monorepo with separate independently releasable product artefacts and packaging pipelines. Preserve the existing EOS repository separately. |
| S14 | Versioning | Agreed direction | Explicit compatibility, independent component evolution, initially coordinated releases and version pinning. |
| S15 | Commercial model | Agreed | Entire EOS free and open source; no artificial feature restrictions or premium tiers. |
| S16 | Licence | Agreed, subject to verification | Apache License 2.0 across the product, subject to IP and dependency checks. |
| S17 | Public launch and consumer neutrality | Agreed; supersedes named-consumer adoption direction | Public launch is the objective. No named consumer, employer or proprietary project should feature in the product documentation or determine the product design. Public consumer endorsements may be added only with their consent after evaluation. |
| S18 | Quality and evaluation | Agreed | First-class evaluation strategy; controlled and real-world tests, cross-provider validation, evidence and published comparative results. |
| S19 | Comparative benchmarking priority | Agreed | Product readiness first. Competitor evaluation is not a development or release blocker. |
| S20 | Onboarding and usability | Agreed | Smooth, easy onboarding for individuals and organisations; progressive complexity and proportionate ceremony. |
| S21 | Community and stewardship | Agreed direction | Nestgrid stewardship, public contribution and transparent evolution; design for extensions, defer a dedicated extension ecosystem until needed. |
| S22 | Security, privacy and trust | Agreed | Local-first, consumer ownership, least privilege, explicit authorisation and transparency. |
| S23 | Telemetry | Agreed | Opt-in, privacy-preserving telemetry; design for it now, do not block the initial release on implementation. |
| S24 | Branding | Agreed direction; final approval open | Distinctive standalone product name endorsed by Nestgrid. Lorfi is the preferred candidate; Lorifa is the fallback. All eight preliminary checks are reported complete; professional clearance and final personal approval remain open. |
| S25 | Engineering Room handover | Pending | Commission the existing Room with the consolidated direction. Assessment and other authorised engineering work need not wait for final branding, visual identity or domain acquisition. |
| S26 | Product transformation | Agreed working direction; assessment before implementation | Evolve Nestgrid.Engineering into the public product, preserving and reconciling existing assets and approved decisions. Do not start a greenfield product or merely rebrand the existing solution. |
| S27 | Repository identity and migration | Agreed strategy; target name conditional; execution pending | Establish a new, initially private Lorfi monorepo (proposed `Nestgrid/lorfi`). Progressively migrate reviewed, sanitised and traceable assets from `Nestgrid.Engineering`, retaining the original repository, history, filesystem root and operational EOS. Continue using the existing EOS to engineer Lorfi until Lorfi is sufficiently mature to manage its own development. Publication requires an IP, dependency and history audit. This supersedes the earlier rename proposal. |
| S28 | Parallel work | Agreed | Repository/component naming preparation, strategy documentation and Engineering Room commissioning may proceed alongside final brand approval, domain acquisition and visual identity. Avoid irreversible public naming actions until approval. |
| S29 | External plugin interoperability | Deferred | Use supported provider-native tools initially. No mandatory external plugin dependencies, dedicated integrations or external-tool discovery infrastructure in initial scope. Preserve architectural extensibility and investigate interoperability later. |
| S30 | Discovery and requirements clarity | Agreed | Thorough, collaborative questioning and challenge; understand the user, resolve material ambiguities, evaluate existing solutions where relevant, and obtain the necessary decisions before progressing. |
| S31 | Delivery increments and autonomy | Agreed | Default to manageable, reviewable increments with applicable Definition of Done, completion evidence and a user checkpoint before continuing. Permit autonomous execution of an approved and authorised plan by configuration or planning agreement, without bypassing protected gates. |
| S32 | Cross-role collaboration | Agreed | Default to relevant, proportionate specialist collaboration across tasks and native plugins, configurable within protected governance. Preserve actual independent review and disclose unavailable collaboration or independence capabilities. |
| S33 | Feedback and product improvement | Agreed | Make feedback easy and use consented, privacy-preserving telemetry and evaluation to identify friction and improve the product. No raw consumer engineering logs or mandatory telemetry. |
| S34 | Mutation testing | Agreed | Include mutation testing in quality guidance for Implement and Test when appropriate and supported. Technology-specific recommendations such as Stryker are configurable, not universal requirements or dependencies. |
| S35 | Artefact usability | Agreed | Produce sufficiently detailed and durable artefacts, concise human-facing summaries and actionable reports; scale documentation to the task and preserve evidence, decisions and traceability. |

## 3. Product vision, audience and positioning

### 3.1 Purpose and motivation

EOS began as a personal engineering project. Its original purpose was to make the author's engineering approach more effective and then make the resulting methodology available to others who could benefit from it. It was not originally conceived as a commercial product or solely as a marketing vehicle.

The agreed direction returns to that original purpose: make EOS freely available, whilst recognising that a well-regarded public engineering product can also establish Nestgrid's reputation and community for future products.

EOS should support sound engineering judgement, collaboration, evidence, role-based responsibilities and disciplined delivery across the complete software development lifecycle (SDLC). AI is an enabler, not the defining purpose of the methodology.

### 3.2 Primary and secondary audiences

- **Primary:** individual developers and other individual software engineering practitioners. A consumer should be able to install EOS and begin useful work immediately, without having an organisation, administrator, elaborate setup or hosted Nestgrid account.
- **Secondary:** teams, organisations and enterprises that need shared standards, policy, consistent engineering practices, configurable governance and collaboration.
- Both audiences receive the same fundamental methodology and capabilities. Organisational features and configuration must not impose unnecessary complexity on individual consumers.
- The product is consumer-neutral. Consumer-specific standards, private code, policies and project artefacts remain consumer-owned and separate from EOS. Do not name prospective consumers or imply endorsements; publish voluntary feedback or testimonials only with explicit permission after evaluation.

### 3.3 Value and differentiation

Existing products such as BMad and GitHub Spec Kit offer credible overlapping engineering capabilities. Prior investment in EOS is not sufficient justification for continuing it. EOS should demonstrate value through its engineering outcomes, role authority, evidence integrity, independent review, governance, usability and portability.

Reuse established standards and provider capabilities instead of rebuilding them unnecessarily. Preserve the useful methodology, artefacts and decisions already developed; refactor only where doing so serves the public product direction.

Comparative evaluation will help discover where EOS performs well and where it needs improvement. It must not delay getting EOS ready for consumers (see section 12). Naming research uncovered additional overlapping products, including Lori.sh. Their existence signals a crowded and active space, not proven demand for EOS or guaranteed differentiation. Add them to the comparative assessment backlog without reopening product discovery or imposing a competitor-testing release gate.

## 4. Public task catalogue

**Status:** Agreed. The ten public entry points describe what a user wants to achieve rather than exposing the internal engineering methodology as a prerequisite.

| Task | User-facing purpose |
| --- | --- |
| **Explore** | Understand an idea, problem or uncertainty and decide whether and how to pursue it. |
| **Assess** | Understand the current condition of an existing product, system or capability and identify improvement priorities. |
| **Define** | Establish expected outcomes, scope, requirements, constraints and acceptance criteria. |
| **Design** | Develop a solution that can be evaluated and implemented. |
| **Plan** | Organise intended work into manageable steps, dependencies, responsibilities and decision points. |
| **Implement** | Deliver an agreed software or infrastructure change with appropriate verification. |
| **Fix** | Diagnose an observed fault, restore intended behaviour and verify the result. |
| **Review** | Independently evaluate specified work and produce evidence-backed findings and a recommendation. |
| **Test** | Plan, design, implement and execute testing, analyse results and report evidence, defects and gaps. |
| **Release** | Prepare for, assess, deliver and verify an identified change in its intended environment or audience. |

### 4.1 Common task model and invocation

Every task should have a clear purpose, appropriate variations, inputs and outputs, responsibilities, completion criteria and hand-offs. Details should be proportionate to the scope, risk and intended outcome.

- Support direct entry into any task, rather than requiring every consumer to begin with Explore or traverse an entire lifecycle.
- Reuse existing approved decisions, evidence and artefacts. Do not repeat completed activities without a material reason.
- Support natural-language selection and explicit, discoverable shortcuts for common specialisations.
- Variations may be combined where appropriate; they are not necessarily separate workflows, roles or plugins.
- Respect the user's explicit selection. Infer the intended variation where clear, state material inferred scope, and clarify only where ambiguity affects the work.
- Provide a general entry point that can help a user select an appropriate task if they do not know the catalogue.
- Use familiar, understandable language. Prefer **Implement** to the overly broad “Develop”, and **Test** to the less specific “QA” or “Quality”. Quality is a responsibility throughout EOS, not just an isolated task.
- Specialist shortcuts reuse the same authoritative task and variation definitions. No duplicated methodology for different invocation routes.
- Complete professional default behaviour is part of each Role and shared methodology, with permitted communication and working-style settings in configuration. No separate Profile or named persona is required or provided as a product concept.
- Relevant cross-role collaboration is the default, proportionate to scope, complexity and risk. Consumers may configure collaboration preferences without bypassing mandatory governance or independence.
- Engineering artefacts must contain sufficient detail for decisions, execution and review, whilst human-facing summaries and progress reports should be concise and actionable.

Examples: “Design the architecture for this booking service” selects Design / Software architecture; “Design integration tests for this API” selects Test, not Design; “Fix this defect” selects Fix and coordinates supporting capabilities without requiring the user to invoke each underlying step.

The descriptions below retain the agreements from our task-by-task discussions. Role labels and assignments are working mappings unless stated otherwise.

### 4.2 Explore

**Purpose:** Understand an opportunity or uncertainty and recommend whether — and how — it deserves further work.

| Variation | Focus | Provisional lead |
| --- | --- | --- |
| Problem or opportunity | Needs, users, value and alternative problem framings | Product Owner |
| Solution options | Existing solutions, reuse, extension or building something new | Product Owner with relevant specialists |
| Feasibility and research | Resolve specific product or technical uncertainty | Product Owner or relevant engineering role |

**Working boundaries:**

- Begin with thorough collaborative discovery: manageable groups of open and targeted follow-up questions, respectful challenge, reflection of the emerging shared understanding, invitation to correct it, reasoned analysis and alternative framings. The Product Owner must actively understand the user, problem, outcomes, constraints and material ambiguities; do not rush to a recommendation or merely mirror the user’s initial idea.
- Establish whether the user wants research into existing solutions, feasibility work, or evaluation of a proposed change. Investigate reuse, alternatives and the option of not building where relevant; clarify whether the user wishes to proceed with work after the recommendation.
- Resolve material ambiguities before recommending progression; if uncertainty cannot be resolved, explicitly record it and recommend further research, reframing or deferral as appropriate. Avoid repetitive or immaterial questions.
- Read relevant current documentation and approved context before forming conclusions. Where fresh assessment is required, defer previous review findings and narrative until the current assessment has been formed and recorded.
- Use repository context, authorised connected information, research and bounded experiments where they materially reduce uncertainty. Do not invoke tools merely to appear thorough.
- Preserve six valid recommendations:
  1. Pursue as a new product or library.
  2. Pursue as an existing-product change.
  3. Reframe or research further.
  4. Use an existing solution.
  5. Defer.
  6. Stop because nothing should be built.
- Stopping, deferring and choosing an existing solution are successful outcomes when supported by the evidence.
- Use an Opportunity Decision artefact when the rationale, evidence or follow-up needs to endure; do not impose documentation ceremony without value.
- Retain the approval boundary after Recommend. Do not produce a Product Brief before an approved new-product/library direction; subsequent Define work can produce it. Existing-product changes receive proportionate change definitions.

**Completion:** A reasoned recommendation, supporting evidence, outstanding uncertainty and any worthwhile follow-up. Progression beyond Recommend requires approval.

### 4.3 Assess

**Purpose:** Establish the condition of an existing product, system or engineering capability, identifying strengths, risks and improvement priorities.

| Variation | Provisional lead |
| --- | --- |
| Product value and suitability | Product Owner |
| User experience and interface | Product Designer |
| Architecture, code, data and integrations | Software Architect or Software Engineer |
| Platform and operations | Platform Engineer |
| Quality and testing capability | Quality Engineer |

Security, privacy, accessibility, performance and documentation may be focused scopes or concerns across these variations.

**Working boundaries:**

- Establish the assessment scope and intended outcomes.
- Inspect current evidence; distinguish observations, interpretations and unanswered questions.
- Identify valuable existing capabilities and practices to preserve, as well as weaknesses.
- Prioritise recommendations by impact, risk and confidence; include effort estimates only where supported.
- Assess establishes current condition and broader improvement priorities. Review independently evaluates a specified subject, including an assessment or its proposed changes.
- Where the assessment itself requires independence, use a separate Independent Reviewer assignment with relevant expertise.
- Assessment does not automatically authorise remediation.

**Completion:** An evidenced baseline, strengths, gaps, prioritised options and explicit limitations. Follow-up may enter Explore, Define, Fix or another appropriate task.

### 4.4 Define

**Purpose:** Make an intended outcome sufficiently clear to design, implement and evaluate.

| Variation | What it establishes |
| --- | --- |
| Product or library definition | Audience, purpose, value, scope and success measures |
| Feature or change definition | Scenarios, behaviour, business rules, boundaries and acceptance criteria |
| Service or platform capability | Consumers, capabilities, operating expectations and constraints |
| Requirements clarification | Resolution of ambiguities, conflicts, omissions or unclear acceptance criteria |

**Provisional lead:** Product Owner, supported by relevant domain, design and engineering expertise.

**Working boundaries:**

- Reuse approved decisions and existing requirements. Revisit discovery when material uncertainty warrants it.
- The Product Owner actively questions ambiguous requirements, conflicting expectations, assumptions and acceptance criteria. Establish shared understanding before downstream work proceeds; explicitly record and obtain a decision on material residual uncertainty rather than silently guessing.
- Express expected behaviour and relevant quality requirements in verifiable terms.
- Distinguish genuine requirements and constraints from proposed solution choices.
- Scale artefacts to need: a small change may require a short specification; a new product may need a Product Brief.
- Define owns expected outcomes and acceptance criteria. Design owns solution development; Test owns detailed test scenarios and evidence.

**Completion:** A usable definition with scope, requirements, acceptance criteria, assumptions and approval status clear. Material unresolved questions are addressed or explicitly accepted by the appropriate decision-maker before the next task relies on them.

### 4.5 Design

**Purpose:** Turn an agreed need into a solution that can be evaluated and implemented. Identify requirements that need further clarification.

| Variation | Typical outputs | Provisional lead authoring role |
| --- | --- | --- |
| User experience (UX) | User journeys, navigation, interactions and prototypes | Product Designer |
| User interface (UI) | Screen layouts, visual conventions, components and interface states | Product Designer |
| Software architecture | System boundaries, responsibilities, dependencies and major technical decisions | Software Architect |
| Application/component design | Internal structure, behaviour, state management and error handling | Software Engineer |
| Data design | Data models, ownership, storage, consistency and lifecycle decisions | Software Engineer |
| API/integration design | Contracts, interactions, compatibility and failure handling | Software Engineer |
| Platform/infrastructure design | Deployment environments, runtime topology, observability, resilience and recovery | Platform Engineer |

**Working boundaries:**

- Variations can be selected individually or combined. Use relevant specialist input where needed.
- Security, privacy, accessibility, performance and testability are cross-cutting concerns, with focused specialist design available where appropriate.
- Prototypes and technical experiments can validate assumptions and explore trade-offs.
- Design owns making the solution testable: observable behaviour, clear boundaries, controllable dependencies and means of validating important assumptions.
- Test owns testing strategy, test design, automation and execution. Test can begin before implementation, in parallel with requirements and design work.
- Where a testing framework, harness or platform itself requires substantial design, Test establishes the testing needs and draws on application or platform Design capabilities.
- Material missing requirements return to Define or Explore; implementation proceeds against sufficiently established decisions.

**Completion:** A reviewable design, recorded decisions and trade-offs, supporting evidence and identified unresolved questions. The degree of documentation and design detail must be proportionate.

### 4.6 Plan

**Purpose:** Organise intended work into manageable steps, dependencies, responsibilities and decision points.

| Variation | Provisional lead |
| --- | --- |
| Roadmap and priorities | Product Owner |
| Feature or change delivery | Software Engineer or Platform Engineer |
| Technical improvement, upgrade or migration | Relevant engineering role, with architectural input where needed |

**Working boundaries:**

- Begin with the intended outcome, current position, constraints and approved decisions.
- Break work into manageable, coherent delivery increments (for example work items or PBIs), each independently reviewable with clear scope, dependencies, acceptance criteria and applicable Definition of Done. Avoid arbitrary fragmentation or oversized batches.
- Agree the delivery mode, autonomy, review and approval checkpoints during planning. Use incremental delivery with a user checkpoint after each completed increment by default; permit an authorised autonomous mode as described in section 4.7. Respect applicable locked policy and protected governance.
- Identify dependencies, responsibilities, risks, review, testing, delivery checkpoints and outstanding decisions.
- Include milestones or estimates when useful; make assumptions and uncertainty visible.
- Keep small plans small. Maintain larger plans as evidence and circumstances change.
- Plan coordinates specialist work. Design owns solution decisions; Test owns testing strategy; Release owns delivery and recovery procedures.
- Existing authorisation carries forward. A plan does not itself authorise implementation or release.

**Completion:** An actionable plan showing what happens next, why, who is responsible and how progress and completion will be evaluated.

### 4.7 Implement

**Purpose:** Deliver an agreed software or infrastructure change, including appropriate verification and updates to affected documentation.

| Area | Provisional lead |
| --- | --- |
| User interface | Software Engineer, with Product Designer input |
| Application/component behaviour | Software Engineer |
| API/integration | Software Engineer |
| Data/storage | Software Engineer, with specialist input where needed |
| Platform/infrastructure | Platform Engineer |
| Tooling/automation | Software Engineer or Platform Engineer |

A complementary dimension is the **type of change**: new functionality, enhancement, refactoring, upgrade or migration. Initially expose Refactor, Upgrade and Migrate as specialised routes within Implement, with convenient shortcuts where useful. They share implementation capabilities but retain distinct checks; refactoring, for example, should preserve agreed behaviour.

**Working boundaries:**

- Start with sufficient clarity about the intended outcome, scope and acceptance criteria. Small changes do not require a full design document by default.
- Respect approved decisions. Resolve routine implementation details within the assignment; return material requirements or design gaps to Define or Design.
- Create or update appropriate developer tests, reuse existing checks and update affected documentation. Apply suitable quality techniques, including mutation testing where appropriate and supported, to evaluate the effectiveness of tests and address meaningful gaps. Recommend technology-specific tools (e.g. Stryker for supported projects) through configurable standards; do not mandate them for every project.
- Collaborate by default with relevant roles: architecture for conformance and decisions, quality engineering for verification and coverage, security or other specialist expertise where warranted. Keep collaboration proportionate and configurable; it does not replace independent Review.
- Dedicated Test assignments complement developer verification; they should reuse relevant evidence and address gaps.
- Preserve independent Review: the author supplies evidence but does not become their own independent reviewer.
- Defect diagnosis and correction enter through Fix; deployment, package publication and cutover belong to Release.

**Delivery modes — agreed:**

| Mode | Behaviour |
| --- | --- |
| Incremental (default) | Complete one coherent delivery increment before presenting it to the user/designated decision-maker. Complete implementation, appropriate tests, applicable independent reviews, remediation and necessary re-review, affected documentation and a concise completion report. Pause for the user’s decision before commencing the next increment. |
| Autonomous (configurable) | After the Implementation Plan is approved and execution is explicitly authorised, progress through its increments without unnecessary user interruptions. Complete and record applicable verification, review, remediation and documentation for each increment; stop at mandatory approval gates, material deviations, unresolved blockers or work outside the authorised scope. |

Consumers may set a default or agree the mode during planning. Autonomy is not permission to weaken governance, independent review or release authorisation. Where a required review, test or correction is blocked, report the increment as incomplete or blocked, not complete.

**Completion:** A reviewable change or delivery increment satisfying its applicable Definition of Done, supported by verification and review evidence, with affected documentation updated and unmet criteria, limitations and residual risks explicitly recorded. Provide a concise completion report and make the next decision or action clear.

### 4.8 Fix

**Purpose:** Investigate an observed fault, restore intended behaviour and provide evidence of the outcome.

| Dimension | Options |
| --- | --- |
| Activity | Diagnose only; diagnose and repair |
| Urgency | Routine fix; urgent Hotfix |
| Area | Application, integration, data, configuration, infrastructure or security |

**Provisional lead:** Software Engineer or Platform Engineer, supported by relevant specialists.

**Working boundaries:**

- Establish expected versus actual behaviour, impact and affected versions or environments. Attempt reproduction where practicable and distinguish confirmed causes from hypotheses.
- Diagnosis-only work produces findings and recommendations; repair proceeds within the authorised scope.
- Keep the correction focused; avoid unrelated improvement. Route material new requirements and design changes to the appropriate task.
- Reuse implementation and testing capabilities; verify the original failure and relevant regression risks.
- Preserve independent Review and use Release for live delivery or production changes.

**Hotfix:** Retain a directly selectable specialised route within Fix, prioritising urgent restoration, controlled scope, proportionate verification, independent review and recovery. Urgent mitigation need not wait for a complete root-cause analysis. Distinguish temporary restoration from correction of the underlying defect; record outstanding investigation.

**Completion:** A supported diagnosis, mitigation, verified correction or explicitly identified evidence gap, with residual risks and follow-up recorded.

### 4.9 Review

**Purpose:** Evaluate a defined proposal, artefact or change against its objectives, constraints and applicable standards, producing evidence-backed findings and a recommendation.

**Accountable role — agreed:** Independent Reviewer. Specialist expertise informs the review but does not replace the Independent Reviewer or make the original author the independent reviewer.

| Variation | Subject being evaluated |
| --- | --- |
| Product and requirements | Outcomes, scope, requirements and acceptance criteria |
| UX/UI | Journeys, usability, interactions, presentation and accessibility |
| Architecture | Boundaries, dependencies, architectural decisions and trade-offs |
| Technical design and code | Components, behaviour, data models, API contracts and implementation |
| Platform/infrastructure | Environments, deployment, observability, resilience and recovery |
| Testing | Test strategy, scenarios, coverage and adequacy of verification evidence |
| Documentation | Accuracy, clarity, completeness and consistency with the subject |

A general review can span several variations. Focused security, privacy, accessibility or performance reviews remain available, and these concerns should be considered wherever relevant.

**Independence and responsibilities:**

- Preserve the existing Independent Reviewer role, which can cover the full range of subjects. Do not create separate Independent Architecture Reviewer, Independent Code Reviewer and similar roles merely because a review varies by subject.
- Domain knowledge may be supplied through specialist guidance and, where necessary, specialist contributors.
- Independent review is the default public Review behaviour. Authors' own checks remain part of their authoring assignments.
- Assign a reviewer separately from authorship. A different role label or AI persona alone does not establish independence.
- Form and record a fresh current assessment before considering previous review conclusions. Use current artefacts, requirements and evidence.
- Define what is being reviewed, its version and applicable criteria.
- The reviewer owns findings and recommendations. The designated decision-maker owns approval; reviewing does not automatically confer approval authority.
- Default to findings-only. Corrections normally return to the author or another implementer. If a reviewer authors changes, those changes require another independent reviewer where independent review is applicable.
- Preserve original findings and identify required re-review when corrections proceed.

**Completion:** Findings stating significance, supporting evidence, recommended action and any limitations; distinguish required corrections from suggestions. Provide a reasoned recommendation and explicit outstanding decisions. Review examines bounded work; Assess establishes broader condition and priorities; Test produces verification evidence that Review may evaluate.

### 4.10 Test

**Purpose:** Plan, design, implement and perform testing; evaluate results and report evidence, defects and remaining gaps.

Test variations are expressed through combinable dimensions rather than mutually exclusive workflows.

| Dimension | Options |
| --- | --- |
| Activity | Establish strategy, design tests, create automation, execute tests, analyse results |
| Level | Unit/component, integration between components or systems, whole-system, acceptance |
| Focus | Functional behaviour, security/privacy, performance, accessibility/usability, resilience/recovery, compatibility |
| Approach and selection | Exploratory or scripted; smoke checks, regression checks, verification of fixes; manual or automated |

**Responsibilities:**

- Provisional lead: Quality Engineer for dedicated testing assignments.
- Software Engineers contribute test code, automation and technical diagnosis.
- Platform Engineers support environments and operational testing.
- Product representatives or users establish business expectations and own acceptance decisions where assigned.
- Independent Reviewer evaluates adequacy of the testing approach and evidence when review is required.

**Working boundaries:**

- Dedicated testing may occur at any stage; test design can begin before implementation.
- Design owns testability. Test owns testing approach and detailed test design.
- Implement includes appropriate developer tests; dedicated Test reuses existing checks and addresses gaps. Include mutation testing as a technique for assessing test effectiveness where appropriate and supported. Technology-specific tools and thresholds belong in applicable standards/configuration, not protected universal policy.
- Independent testing requires a separate assignment where needed and is distinct from independent review.
- Identify test target, expected outcomes, environment and completion criteria.
- Deliverables match the requested activity: strategy, scenarios/cases, automation, test data, environments or execution evidence, as appropriate.
- Execution reporting distinguishes passed, failed, blocked and unexecuted checks, defects, coverage and limitations.
- Test results inform but do not themselves authorise release.

**Completion:** Appropriate test deliverables and evidence, with clear results, defects, gaps and remaining uncertainty.

### 4.11 Release

**Purpose:** Deliver an identified change to its intended environment or audience, verify the outcome and record what was delivered.

| Dimension | Options |
| --- | --- |
| Activity | Prepare, assess readiness, deliver, verify or recover |
| Delivery type | Application/service deployment, package publication, infrastructure/configuration rollout, migration cutover |
| Urgency | Planned release or hotfix release |

**Provisional lead:** Software Engineer or Platform Engineer depending on delivery. The designated product or service decision-maker retains release authority.

**Working boundaries:**

- Separate readiness, authorisation and successful delivery. A readiness assessment or preparation request does not itself authorise delivery.
- Identify exact artefact/version, destination, scope, prerequisites and intended outcome.
- Use implementation, testing and independent-review evidence as appropriate to establish readiness.
- Respect existing authorisation and seek the outstanding decision where required.
- Define success checks and a recovery approach before execution; recovery may involve rollback or forward correction.
- Verify resulting state, intended version and relevant success checks. Report partial, failed or uncertain outcomes explicitly.
- Route defects discovered during delivery to Fix and substantial new implementation to Implement.
- Hotfix releases use the same underlying responsibilities, with urgency reflected in proportionate checks and coordination.

**Completion:** A release plan or readiness recommendation; a published, deployed or activated change with verification evidence; or a clearly recorded blocked, failed, partial or recovered delivery. Include relevant release notes, operational information and outstanding follow-up.

## 5. Product architecture and existing content

**Status:** Agreed conceptual boundaries. Concrete technical architecture remains for the Engineering Room.

### 5.1 Product components

| Component | Responsibility |
| --- | --- |
| **EOS Core** | Authoritative, standalone, provider-neutral engineering methodology, governance, tasks, variations, workflows, roles, templates and associated definitions. Usable by humans and AI. |
| **Shared EOS skills** | Discoverable capabilities that expose and invoke the authoritative methodology in AI environments. Maximise reuse and portability. |
| **Provider plugins** | Installable distributions of EOS, with provider-specific manifests, adaptations, tools and integrations. One growing EOS plugin per provider, not a plugin per workflow or task. |
| **EOS Orchestrator** | Optional application for persistent coordination, assignments, state, workflow progression, policy enforcement, evidence and multi-participant/multi-provider engineering. |

Core is the foundation; native plugins are the primary adoption mechanism; Orchestrator is an additional coordination experience. The Orchestrator consumes Core directly, rather than depending on an installed OpenAI or Anthropic plugin. The engineering room must establish which shared execution capabilities can be reused by the Orchestrator without introducing provider coupling.

### 5.2 Semantic distinctions

| Concept | Responsibility |
| --- | --- |
| Methodology | How engineering should be conducted. |
| Task | What the consumer wants to achieve. |
| Variation | A specialised form of a task. |
| Workflow | How activities progress, potentially across multiple tasks, roles and approval boundaries. |
| Skill | A capability exposed to an AI application. |
| Role | Responsibilities, accountability, authority, relevant expertise, default professional behaviour, working process and expected outputs. |
| Specialisation | Domain expertise or specialist criteria. |
| Configuration | Permitted preferences and defaults, including communication style and working behaviour, subject to applicable protected and locked policy. |
| Plugin | Installable distribution of skills and supporting resources/integrations. |
| Orchestrator | Coordination, state management, governance enforcement where technically supported, and delegation of execution. |

### 5.3 Existing EOS material

The existing methodology is an asset, not something to discard. Review and reconcile it against the public product direction.

| Existing material | Direction |
| --- | --- |
| Handbook/books | Preserve authoritative methodology; distinguish universal principles, configurable practices and technology-specific guidance. Review all existing books (the discussion referenced 16; confirm the current inventory). |
| Engineering Context and Lifecycle | Retain foundational governance and lifecycle concepts; adapt where required for the public task model. |
| Roles | Retain and reconcile responsibility, authority, outputs, working processes and Definition of Done against the task catalogue. |
| Former profile definitions | Retire as a separate product concept. Preserve reusable guidance in corresponding roles or shared methodology and move permitted individual/organisation preferences into configuration. Remove named persona identities and persona-specific instructions. |
| Workflows | Retain useful processes and governance; refactor as reusable task procedures, specialist routes or multi-task journeys as appropriate. |
| Templates and standards | Preserve and rationalise; make practices and templates configurable where compatible with protected requirements. |
| Existing prompts and agent entry points | Extract reusable guidance into authoritative definitions, expose it through skills and remove unnecessary prompt assembly by consumers. |
| Existing orchestration implementation | Assess for reuse; do not assume a rewrite or that current code already meets the new direction. |

The existing workflows identified in the discussion were Opportunity Exploration, Existing Product Review, Architecture Review, New Product, Engineering Stage, Hotfix and Release. The following mapping is provisional and must be reconciled against their actual contents:

- Opportunity Exploration → Explore.
- Existing Product Review → Assess, retaining independent Review where required.
- Architecture Review → Review / Architecture.
- Hotfix → specialised Fix route, with relevant Release activities.
- Release → Release.
- New Product and Engineering Stage → potentially guided, multi-task workflows.

The Engineering Room must inventory the current implementation and artefacts before making structural changes. Preserve traceability and explain material changes. This strategic discussion has not independently inspected their contents.

### 5.4 Native plugin experience and Custom GPT transition

The previous model involved consumers assembling long prompts with paths to the handbook, role, former persona definitions, workflow, assignment and behavioural instructions. Skills should reduce this to the intended work and optional authorised overrides.

For example, an Explore skill would resolve the relevant workflow, Product Owner responsibilities, Core version, permitted configuration and authorised project context; then conduct thorough collaborative discovery and preserve the six valid recommendations and approval boundary. The user can simply provide the idea.

- Package common resources so consumers need not supply handbook paths or repeat standard behavioural instructions.
- Read the relevant role as authoritative for responsibility, authority and professional working behaviour; apply permitted configuration within that authority. Use a consistent product-and-role identity, for example “Lorfi — Solution Architect: Assessment complete.” The role title is illustrative until the catalogue is reconciled.
- Shared Agent Skills conventions are a promising interoperability foundation. Use provider-specific adaptations only where necessary.
- Support general task routing and specialist shortcuts using the same Core definitions. Exact provider invocation syntax, manifest layout and available execution controls require verification during implementation.
- A single OpenAI distribution for ChatGPT/Codex where supported and a separate Anthropic distribution are the preferred initial packaging model; avoid multiplying plugins by task.
- Provider-native plugins should support an entire user-coordinated SDLC. A provider with weaker execution, storage or multi-agent capabilities may require manual coordination or clearly disclosed limitations; the plugin must not pretend an unavailable control has been enforced.
- Custom GPT-based entry points should be migrated rather than treated as a reason to replace the methodology. The previous discussion noted OpenAI's announced Custom GPT retirement and migration toward skills packaged in plugins. Confirm the then-current retirement schedule, migration process and provider capabilities before relying on them.
- Cross-role collaboration is a first-class capability of native plugins, using supported provider-native participants or subagents where possible. Where unavailable, support user-coordinated hand-offs and disclose limitations rather than simulating separate assignments. See section 9.1.
- External plugin interoperability is deferred; use supported provider-native capabilities without assuming the availability of third-party plugins (section 9.5).
- No mandatory custom settings UI for the first release. Conversational setup, sensible defaults and project configuration are suitable starting points. Additional UI is justified by actual user needs.

## 6. Methodology, governance and configuration

**Status:** Agreed hybrid model. Schemas, validation and technical enforcement are to be designed.

### 6.1 Hybrid methodology

EOS must have a recognisable engineering identity without prescribing every organisational or technical practice. Protect fundamental governance and allow consumers to tailor practical engineering decisions.

Examples of protected concerns: role authority, applicable independent-review requirements, evidence integrity, authorised decisions and approval boundaries. Technology choices, templates, communication style, documentation depth and engineering practices can be configurable within applicable constraints.

The existing handbook must be reviewed for personal preferences. Instructions such as addressing the user by a particular title or using one individual's preferred spelling and tone must not be mandatory EOS behaviour. Suitable professional defaults may be retained where they serve general consumers, with permitted configuration overrides.

### 6.2 Configuration layers

| Layer | Responsibility or examples |
| --- | --- |
| EOS invariants | Non-overridable governance requirements. |
| EOS defaults | Recommended practices, documentation depth and collaboration defaults. |
| Organisation (optional) | Company-wide standards, technology preferences, security policies, approved role extensions and locked settings. |
| Project | Product context, architecture, conventions and permitted project-specific overrides. |
| Individual | Language, tone, working and communication preferences; delivery and collaboration defaults where permitted. |
| Assignment | Current task scope, depth, delivery mode and permitted one-off preferences. |

Lower layers may override only permitted defaults. They cannot weaken protected EOS governance or applicable locked policy. The Engineering Room should establish explicit precedence, ownership, validation and conflict resolution rather than rely on ad hoc prompt interpretation.

EOS works out of the box with no required configuration. Organisation configuration is optional; individuals must not need enterprise infrastructure.

### 6.3 Setting categories

| Category | Individual use | Organisational use |
| --- | --- | --- |
| **Protected** | Cannot override within EOS | Cannot override within EOS |
| **Locked** | Self-imposed or project-level policy | Centrally imposed policy or other authorised locks |
| **Configurable** | Customisable within permitted boundaries | Customisable within permitted boundaries |

Locking is not an enterprise-only feature. An individual policy owner can deliberately amend their own locked settings through the proper configuration process, but an assignment cannot silently override them. Organisations must be able to prevent lower-authority users from overriding mandatory policies.

A distinction is necessary between a policy expressed to the AI, a validated configuration and a technically enforced control. Local files and AI instructions are not an immutable security boundary. Enforcement depends on the execution environment, its permissions and its control capabilities; where unavailable, disclose the limitation rather than claim compliance. The Orchestrator can provide stronger controls than instruction-only native integrations where it owns the relevant execution boundary.

## 7. Roles, workflows and extensibility

### 7.1 Roles and professional behaviour

**Status:** Agreed principles; complete catalogue reconciliation remains open.

- EOS provides a standard role catalogue with complete, professional default behaviour. Roles retain responsibility, authority, expected outputs, working process and Definition of Done; relevant specialist guidance is supplied through roles, specialisations and shared methodology.
- Remove Profiles as a distinct product concept. This supersedes the earlier optional profile collection proposal. Retire named personas; preserve valuable guidance in the appropriate role or shared methodology, and place permissible language, communication and working-style preferences in configuration.
- Use the product identity together with the active role, for example “Lorfi — Solution Architect: Assessment complete.” This makes roles visible without introducing personal identities. Exact presentation may vary with provider capabilities.
- Individuals and organisations may customise permitted behaviour and create or extend roles. No behavioural customisation may grant approval authority or bypass protected governance.
- Support custom specialist roles and controlled composition or inheritance of existing roles from the outset, rather than unrestricted replacement.
- Keep governance, roles, domain specialisations and configuration conceptually distinct.
- Individual consumers may perform multiple roles throughout the SDLC, whilst preserving applicable independence requirements.

**Protected role extensions:** Separate human-readable role definitions from machine-readable governance constraints. Do not depend solely on protected paragraphs embedded in Markdown. A custom Database Architect, for example, could inherit architectural responsibilities and add specialist expertise without granting itself approval authority or bypassing independent review. Validate extensions against protected governance. The specific schema and validation mechanism are engineering decisions.

Working roles raised in the task discussions include Product Owner, Product Designer, Software Architect, Software Engineer, Platform Engineer, Quality Engineer and Independent Reviewer, with designated decision-makers and specialist contributors. These titles are not a final public role catalogue. Retain the existing Independent Reviewer as a distinct accountable role across review variations.

### 7.2 Adaptive and extensible workflows

**Status:** Agreed.

- Ship standard workflows for common engineering journeys.
- Allow consumers to create workflows, combine tasks, assign roles and introduce additional approval points.
- Custom workflows cannot bypass applicable protected governance.
- Workflows are adaptive, not rigid sequences imposed irrespective of context. Determine necessary activities from scope, risk, existing decisions and evidence.
- Enter, pause and resume a workflow without unnecessary repetition. Support iteration, parallel activity and returning to earlier tasks where appropriate.
- A minor enhancement should not receive the same ceremony as a complex new product.

An illustrative New Product journey might coordinate Explore → Define → Design → Plan → Implement → Test and Review → Release, with feedback loops and overlapping activities. This is not a mandatory fixed order. Each activity uses the same task capability available to a user invoking it directly.

### 7.3 Extension ecosystem

**Status:** Agreed architectural extensibility; dedicated distribution and marketplace deferred.

Design EOS so individuals, organisations and future community contributors can supply custom standards, templates, roles, workflows, specialist capabilities and future provider integrations without maintaining a fork of Core. Keep public contracts and compatibility explicit.

A community-maintained technology standards package (e.g. .NET) or cloud specialist capability is a plausible future extension. Do not build a dedicated extension registry or marketplace until genuine demand justifies it. The exact extension packaging and discovery mechanism remain open.

## 8. Consumer workspace, artefacts and execution state

**Status:** Agreed initial file-based scope and storage extensibility.

| Category | Responsibility |
| --- | --- |
| EOS Core | Reusable, versioned methodology and definitions. |
| Consumer workspace | Authoritative product definitions, architecture, requirements, decisions, plans, engineering evidence and consumer configuration. |
| Execution state | Current assignments, workflow progress, participant sessions and orchestration state. |

Approved engineering artefacts remain the authoritative record of work, not transient AI chat history. Consumers should be able to resume assignments or move between providers using accessible artefacts and recorded state, without repeating the SDLC from the beginning. The Orchestrator must not establish a competing source of approved decisions.

**Artefact usability:** preserve detailed requirements, decisions, plans, review findings, verification evidence and operational information wherever necessary for engineering continuity. Keep artefacts proportionate; use concise summaries, meaningful headings and explicit decisions/next actions for human readers. A brief user-facing report complements, rather than replaces, durable evidence. Avoid unnecessary documentation and repetition.

| Arrangement | Initial direction |
| --- | --- |
| Embedded | Supported; engineering artefacts within a software repository. Default arrangement for simple individual use. |
| Dedicated | Supported; a separate engineering directory or repository, potentially serving multiple products. |
| External | Future extension; document management systems, knowledge systems, cloud services or databases. |

Initially implement file-based Markdown artefacts. Design for storage independence, but defer Notion, Confluence, SharePoint and other external storage integrations. Future backends must preserve versioning, traceability, access controls and the authority of approved artefacts.

Exact directory conventions, storage contracts, execution-state persistence and resumption mechanisms are to be established by the Engineering Room. Native plugins may have different file/tool access from the Orchestrator, and those differences must be made visible.

## 9. Orchestration and provider execution

**Status:** Agreed responsibility and runtime-management direction; provider integration and compatibility investigation remains open.

### 9.1 Operating modes

| Mode | Experience |
| --- | --- |
| Manual | Humans follow EOS methodology and carry out engineering activities themselves. |
| Provider-native | Users coordinate their complete SDLC using installed EOS plugins within supported provider applications. |
| EOS Orchestrator | EOS actively coordinates participants, assignments, dependencies, authorisations, workflow progression and execution delegation. |

Native plugins are first-class products, not deliberately limited teasers. An individual can undertake complete product development without the Orchestrator. Multi-role execution, persistence and enforcement depend on the relevant provider capabilities; users can coordinate these manually where necessary.

**Cross-role collaboration — agreed default:** coordinate relevant authoring and specialist responsibilities throughout engineering work, including architecture conformance, quality/coverage, security and other specialist concerns during Implement. Use supported provider-native collaboration, separate assignments or subagents when available. Configure collaboration depth and preferences according to scope, complexity and risk; mandatory protected or locked requirements still apply. Where separate participants or independent review cannot be established, disclose the limitation, use an authorised hand-off or request user assistance; do not claim that a different role label or a simulated discussion establishes independence. The Orchestrator strengthens automation and coordination rather than making collaboration possible for the first time.

The Orchestrator can add persistent Engineering Rooms, automated task delegation, human and AI participants, parallel execution, independent review, cross-provider collaboration, progress tracking, recovery, and stronger governance enforcement where supported.

### 9.2 Execution engine boundary

EOS will **not** build its own agent execution engine. EOS owns engineering coordination, lifecycle, assignments, role authority, policies and evidence. Existing provider runtimes perform AI execution, tool use and internal agent activities through appropriate adapters.

A single Engineering Room could, for example, coordinate a Claude-powered architect, a Codex-powered engineer and a human Independent Reviewer. A provider-created subagent or a different role label does not automatically acquire an EOS role, approval authority or reviewer independence.

### 9.3 Managed provider runtimes

The JetBrains/Rider experience inspired the agreed approach. Consumers should not be required to have provider desktop applications installed manually before they can use EOS Orchestrator.

- Discover and use compatible provider runtimes already installed.
- Offer managed installation of missing runtimes where permitted and supported.
- Manage runtime compatibility and updates independently of EOS product releases.
- Allow consumers to choose providers, available models and supported reasoning levels.
- Allow organisations to restrict approved providers and compatible runtime versions.
- Avoid fixed bundling of provider runtime versions or cloud models with every Orchestrator release. Cloud-hosted models are accessed through provider services, not distributed inside EOS.

### 9.4 Integration investigation

**ACP-first investigation:** Evaluate the Agent Client Protocol as a standardised integration route. Use provider-specific integrations where ACP is insufficient, rather than committing to unnecessary bespoke adapters.

Candidates discussed: ACP, Codex App Server / SDK, and Claude Agent SDK. Evaluate capability coverage, permission and approval handling, state/resumption, runtime discovery, authentication, licensing, redistribution and compatibility. Provider subscription access and third-party application authentication may be restricted by provider terms; do not assume a consumer's existing subscription automatically authorises EOS usage. Verify the then-current terms before implementation and distribution.

The desired consumer experience is installation of EOS Orchestrator, selection of preferred providers, authentication and commencement of engineering, with runtime installation handled where supported. The precise transport, SDK, provider adapter API, application technology and execution isolation are engineering decisions.

### 9.5 External plugin and tool interoperability (deferred)

**Status:** Deferred future initiative; explicitly outside the initial delivery scope.

- Use supported provider-native execution capabilities, including native tool use and collaboration, without assuming additional third-party plugins are installed.
- Do not require Figma, Adobe, issue trackers, external analysis services or other third-party plugins for any initial task. For example, UI/UX design may use available native capabilities for design specifications, wireframes, prototypes or visual assets, with unsupported outputs disclosed.
- Preserve provider-neutral boundaries and future extensibility, but do not build speculative discovery, cross-plugin routing, dedicated integrations or mandatory connector dependencies.
- A later initiative should investigate tool/plugin discovery, capability-based routing, host cross-plugin restrictions and MCP where relevant, permissions, configuration, privacy, fallback behaviour and interoperability across providers. Validate actual provider support before committing to a specific integration.

## 10. Repository, packaging and versioning

**Status:** Agreed new-repository migration strategy and monorepo direction; target name remains conditional, and detailed migration, structure and release mechanics are pending assessment and approval.

### 10.1 Repository strategy

Establish a new Lorfi monorepo with separate logical components and independent packaging/release pipelines. Retain the existing `Nestgrid.Engineering` repository, its history and its local filesystem root privately and operationally. Do not rename or relocate it as part of the transformation.

**Transformation direction (S26–S27; implementation subject to assessment and approval):** Lorfi should evolve from the existing product rather than start from scratch. Reconcile current product and architectural decisions, preserve useful methodology and implementation, and refactor or retire material where the new strategy justifies it. This is a product transformation, not simply a brand change. The Room should validate the transformation approach against the existing solution and obtain approval for the recommended migration and implementation plan.

The agreed approach is to create a separate, initially private target repository, proposed as `Nestgrid/lorfi` subject to final brand approval, and progressively migrate selected content and implementation into it. The target becomes the future public product only after publication readiness is established. The original remains the authoritative migration source and continues supporting existing projects and the Engineering Room.

**Migration principles:**

- Preserve and reconcile existing approved work; copy and adapt useful assets rather than destructively move them or recreate them unnecessarily.
- Migrate in coherent, reviewable increments, with traceability to source artefacts and revisions and a record of material adaptations or superseded decisions.
- Audit intellectual property, third-party material, required notices, secrets, consumer-specific documents and private project artefacts before inclusion. Do not assume that the original repository history may be imported wholesale or published. Preserve that history privately and audit the target repository and its full history before public release.
- Protect existing EOS consumers and workflows from disruption. Continue using the existing EOS to engineer Lorfi until Lorfi is sufficiently mature to manage its own development; propose evidence-based adoption criteria and a transition approach for approval.
- Establish a clear authoritative baseline and migration tracking during the transition to avoid competing definitions. The Room should recommend how to handle relevant source changes during migration.

The new repository does not constitute a new product or justify restarting discovery. The creation of the target repository, migration of assets and public release all require appropriate authorisation. No repository creation, rename, relocation, migration execution, public release or destructive history rewrite is authorised by this record.

Naming preparation and the transformation assessment can proceed in parallel with final brand clearance, without committing to irreversible public names.

The illustrative structure discussed was:

```text
lorfi/
  core/
    books/
    roles/
    tasks/
    workflows/
    templates/
  skills/
    setup/
    explore/
    design/
    review/
    ...
  plugins/
    openai/
    anthropic/
  orchestrator/
    runtime/
    providers/
    interfaces/
  tests/
  docs/
  .github/workflows/
```

This is a conceptual illustration of the target monorepo, not an approved migration specification or a mandate for particular file paths. Reconcile the existing source repository before establishing the actual target structure. Separate repositories for Lorfi components could be justified later by access control, independent development or other material needs, but are not the initial preference.

The Room should produce a proportionate transformation assessment before implementing structural changes. It should identify the current baseline, retained and superseded decisions, content and implementation reuse, gaps against the new direction, dependencies, risks and proposed delivery sequence. Recommend a progressive migration plan into the separate target repository, including traceability, continuity of existing EOS use, publication safeguards and eventual adoption of Lorfi for its own engineering. Do not repeat product discovery as a default step; resolve only material uncertainties that affect the approved strategy.

### 10.2 Distribution artefacts

| Artefact | Intended distribution |
| --- | --- |
| EOS Core | Standalone methodology package via public repository/releases. |
| OpenAI plugin | Supported OpenAI plugin distribution ecosystem; package compatible Core and shared skills. |
| Anthropic plugin | Supported Anthropic plugin distribution ecosystem; package compatible Core and shared skills. |
| EOS Orchestrator | Independently installable application consuming Core directly. |

Generate compatible provider distributions from one versioned source. Each distribution must identify the Core release it uses, without maintaining conflicting copies of the methodology. One plugin per provider grows with the task catalogue and capabilities. Actual marketplace publishing paths, build artefacts and manifests require implementation-time verification.

### 10.3 Versioning and compatibility

- Semantic versioning for Core and its public contracts.
- Independently releasable components with explicit compatibility requirements; coordinated releases initially to simplify maintenance.
- Orchestrator and provider adapters can evolve independently; use tested compatible runtime versions and discover available models from provider capabilities/account entitlements.
- Allow consumers to pin EOS versions, especially where organisations require consistency.
- Active assignments must not silently adopt changed methodology or governance halfway through execution.
- Maintain appropriate public release notes and compatibility documentation. Exact version numbers, channels, migration/version resolution and update mechanisms remain to be designed.

## 11. Open-source strategy, distribution priorities and adoption

### 11.1 Commercial and licensing decision

**Agreed:** the entire EOS product — Core, skills, plugins and Orchestrator — is free and open source. No artificial feature restrictions or premium tiers. Consumers bear their own AI provider and hosting costs. There are no immediate EOS revenue expectations.

The discussion considered free proprietary distribution, open Core with commercial Orchestrator and an entirely open-source product. A private repository would not reliably protect a methodology distributed largely as Markdown and skills. Orchestration could have commercial value independently of Core through coordination, governance, hosting or support, but willingness to pay was unproven. The final agreed direction is the fully free, open-source product, not the open-core proposal.

**Licence — agreed subject to verification:** Apache License 2.0 across EOS, including the Orchestrator. MIT, Apache 2.0 and GPLv3 were considered. Apache 2.0 is preferred for its permissive nature, explicit patent provisions and distinction between software licensing and trademark rights. The user accepts that others may fork, modify and commercialise derivative versions under the licence terms.

Before publication, verify intellectual property ownership, third-party dependency licences, required notices, migrated assets and the target repository's full history for private, proprietary or sensitive material. Preserve the original repository and its history privately; do not expose them by default. Ensure consumer-specific material is not included. This record is not a legal opinion or completed licence clearance.

### 11.2 Release priorities

**Agreed:** public launch is the objective; adoption by any particular consumer is not a release dependency.

1. Prioritise a usable Core and native provider plugins as the first public offering. Do not wait for the Orchestrator to be complete.
2. The product creator continues to use beta releases in their real projects and provide feedback.
3. Optional external beta participants may provide feedback where feasible. No named consumer is a priority or prerequisite, and any public testimonial or endorsement requires that consumer’s consent.
4. Release the Orchestrator independently when sufficiently mature.

**Proposed release maturity channels:** Alpha (experimental), Beta (usable but under real-world validation), Stable (supported release with documented compatibility). The user accepted the release maturity/quality direction; exact channel mechanics and acceptance thresholds are for the Engineering Room.

Success should be assessed through actual usage, retention, contribution and demonstrated engineering outcomes, not merely GitHub star counts.

## 12. Quality, testing and evaluation strategy

**Status:** Agreed strategic commitment. Detailed quality and evaluation strategy is an Engineering Room deliverable.

Testing only file integrity and whether plugins load is insufficient for an AI-enabled engineering methodology. Evaluate actual engineering outcomes, governance compliance and user experience. Establish a reusable EOS evaluation suite as a first-class part of the product.

### 12.1 Testing dimensions

| Dimension | What to validate |
| --- | --- |
| Structural | Definitions, references, templates, configuration, manifests and packaging integrity. |
| Behavioural | Correct selection of all ten tasks and relevant variations, thorough discovery, role responsibilities, proportionate cross-role collaboration, task completion, incremental/autonomous execution and adaptive workflow progression. |
| Governance | Approval boundaries, role authority, reviewer independence, protected/locked policies and attempted overrides; verify autonomy and collaboration cannot bypass required gates, and distinguish instruction adherence from enforced controls. |
| Engineering quality | Accuracy, completeness, usability and correctness of designs, plans, implementations, reviews, test outputs and evidence. |
| Compatibility | Relevant providers, models, execution environments, runtime versions and EOS versions. Expect comparable rigour, not identical wording or results. |
| End-to-end | Complete SDLC journeys, interruptions, resumption, provider switching and artefact continuity. |
| Usability | Installation, onboarding, discoverability, configuration and day-to-day effort for individuals and organisations. |

### 12.2 Test environments and evidence

- **Controlled projects:** synthetic, reproducible scenarios with known expectations, maintained in the public repository where suitable.
- **Real-world projects:** the product creator has multiple projects available for validation, covering new development, legacy modernisation, enhancements and defects. Select them during engineering planning; keep private code, proprietary artefacts and sensitive evidence private.
- **Community testing:** voluntary beta-user feedback and optional real-world external participation, without assuming any particular consumer is involved.

Use a mixture of automated checks, independent expert assessment and repeated runs where appropriate to account for model variability. Evaluate the quality of discovery, completeness of delivery increments, relevant collaboration, evidence and honest disclosure when required capabilities are missing. Include mutation testing of executable Lorfi components where appropriate and supported, and evaluate whether Implement/Test correctly apply configurable mutation-testing guidance. No universal mutation score or tool is mandated by this strategy. The Engineering Room must establish evaluation cases, reproducibility controls, scoring criteria, release gates, automation and handling of limitations.

### 12.3 Effectiveness measures

| Measure | Purpose |
| --- | --- |
| Governance compliance | Determine whether applicable engineering boundaries were respected. |
| Artefact quality | Determine whether outputs are accurate, complete enough and actionable. |
| Engineering correctness | Determine whether changes satisfy their requirements. |
| Human intervention | Understand unnecessary supervision and coordination burden. |
| Consistency | Assess reliability across repeated runs and providers. |
| Efficiency | Assess elapsed time, token consumption and unnecessary process overhead. |

### 12.4 Comparative evaluation and explicit priority

Compare equivalent engineering assignments under comparable starting conditions:

1. Provider baseline: Codex or Claude without EOS.
2. Alternative framework: Codex or Claude with BMad or Spec Kit (or other relevant alternative).
3. EOS: same assignment, comparable model and starting conditions.

**Additional competitive assessment candidate:** [Lori.sh](https://lori.sh/) was identified during the naming exercise and explicitly accepted for later assessment. It was reported to offer an AI coding workspace with Codex/Claude integration, multi-agent coordination and shared skills/workflows. Verify its actual capabilities and current availability before comparing it. Other adjacent candidates identified in the naming research (Keel, Tenet, Journi DevOS and Kavro) may be considered where relevant. These are not commitments to benchmark every product and do not change the readiness-first constraint.

Publish reproducible scenarios, evaluation criteria and results where possible, including weaknesses. Keep historical results, translate weaknesses into prioritised improvement work and publish subsequent results as EOS improves. Avoid optimising benchmark scores at the expense of real engineering value. EOS should eventually use its own methodology to manage its improvement.

**Explicit strategic constraint:** preparation or execution of comparative BMad/Spec Kit testing must not delay EOS development or readiness. Getting EOS ready is the priority. Comparative evaluation is a subsequent/parallel continuous-improvement activity when resources permit, not a release dependency. Product-specific quality and release-readiness checks remain necessary.

## 13. Onboarding and consumer experience

**Status:** Agreed direction; detailed experience design remains for the Engineering Room.

- Smooth, low-friction installation and use in existing provider applications.
- Out-of-the-box professional defaults, with no mandatory organisation, custom role configuration or extensive handbook reading.
- Simple initialisation of new projects and adoption into existing projects, respecting existing artefacts and decisions.
- Natural-language task selection, discoverable task/specialist shortcuts and optional setup capabilities.
- Progressive complexity: simple by default, powerful when needed. A small bug should not be forced through a large enterprise process.
- Equally straightforward organisation setup for shared policies, standards, role extensions, project defaults and permitted locks.
- Configuration and preferences should be persisted at the appropriate scope, with explicit overrides where authorised; avoid repeatedly asking consumers for known settings.
- Make material limitations of a provider environment visible, rather than promising unavailable access or enforcement.

Example of the desired transformation: a long Opportunity Exploration prompt containing handbook paths, role, former persona definitions, workflow and operating instructions becomes a brief request such as “Explore this opportunity: [idea]”. A short summary of selected task, role and material approval boundary may help the user understand what EOS is doing. Use the product-and-role identity consistently. Exact commands and presentation remain provider-specific design decisions.

## 14. Community and product stewardship

**Status:** Agreed direction; contribution process details to be defined.

- Nestgrid retains stewardship of the Core methodology, protected governance and product direction.
- Encourage community contributions to methodology, skills, roles, workflows, technology standards and future provider integrations.
- Permit consumer-created extensions without requiring their inclusion in Core or a Nestgrid-maintained distribution channel.
- Apply EOS's own engineering methodology and independent review to changes to Core.
- Maintain transparent release notes, contribution guidance, public issue tracking and a public roadmap as appropriate.
- Design for independent extensions, but defer the dedicated extension distribution/marketplace until warranted by demand (section 7.3).
- Provide straightforward voluntary feedback and issue-reporting routes. Use feedback, evaluation results and permitted telemetry to prioritise improvements. Do not name or imply endorsement by specific consumers in product documentation; add public testimonials only with explicit consent after evaluation.

## 15. Security, privacy, permissions and telemetry

**Status:** Agreed strategic principles.

### 15.1 Security and consumer trust

| Principle | Position |
| --- | --- |
| Local-first | No mandatory Nestgrid account or hosted service. |
| Consumer ownership | Engineering artefacts and execution data remain under consumer control. |
| Credentials | Use secure provider authentication and credential storage. |
| Permissions | Least privilege, explicit authorisation and controlled execution. |
| Transparency | Clearly communicate what information is shared with AI providers. |
| Nestgrid data access | No consumer engineering data should be received by Nestgrid by default. |

Provider-native plugins operate within the respective provider security and privacy boundaries. The Orchestrator should respect applicable permissions, assignment boundaries and consumer policy, and must not claim to enforce controls beyond its capabilities.

### 15.2 Optional telemetry

**Agreed:** support opt-in, privacy-preserving telemetry as a means of improving EOS adoption, usability, reliability and prioritisation. Disabled by default, enabled only by explicit consent. Design for telemetry now, but its implementation is not a prerequisite for public release.

Candidate permitted events (subject to privacy design and validation):

- Task, variation and feature usage.
- Workflow completion or abandonment.
- Provider and EOS versions.
- Execution duration.
- Sanitised error codes.

Do not collect source code, prompts, conversation content, engineering artefacts, project names, credentials or personally identifiable information. Organisations may centrally disable telemetry and lock the setting. Communicate what is collected, why and where it is sent; verify that any claim of anonymity is justified by the actual design. Native plugin telemetry may face provider-specific restrictions; investigate rather than assume support.

Event schema, consent management, retention, sanitisation, infrastructure, privacy verification and provider restrictions remain engineering matters. No undisclosed consumer-data collection.

### 15.3 Feedback and diagnostic improvement

Make voluntary feedback easy through suitable channels (for example issue reporting or an explicit feedback action). Analyse feedback, sanitised opt-in telemetry and evaluation results for adoption patterns, errors and usability friction; turn findings into prioritised improvements and evaluate subsequent releases. Keep feedback distinct from automatic telemetry. Do not automatically upload raw execution logs or consumer engineering data. If diagnostics are useful for a specific issue, disclose what is shared, sanitise it and require deliberate consumer authorisation before transmission. Consumer endorsements or testimonials are optional, consented and separate from product validation.

## 16. Naming and branding — preferred identity and clearance

**Status:** Lorfi is the preferred candidate as of 26 November 2026. Preliminary clearance is complete based on the user's reports; final personal approval (including the significant-other review) and professional trademark clearance remain outstanding. Lorifa remains the fallback. Proceed with internal documentation and preparation without treating the candidate as irrevocably adopted.

### 16.1 Agreed brand direction

Nestgrid is the company and publisher. Public products should be able to develop distinctive identities of their own, endorsed by Nestgrid (in the spirit of how a product such as Azure has a recognisable identity separate from its publisher). Company-led naming can remain appropriate for libraries such as `Nestgrid.Response`.

Preferred presentation:

> **[Distinctive product name] — by Nestgrid**

Preferred presentation for current documentation:

> **Lorfi — by Nestgrid**  
> Engineering, with purpose.  
> An open-source Engineering Operating System.

“Engineering, with purpose.” is a proposed tagline; the visual identity, logo and exact typography remain open. EOS / Engineering Operating System remains the descriptive term and the historic working name. Initial searches noted other projects already using “Engineering Operating System” and “Engineering OS”. The existing repository remains `Nestgrid.Engineering`, including its filesystem root. The proposed new Lorfi repository identity is conditional on final brand approval.

### 16.2 Naming criteria

- Memorable, distinctive, easy to pronounce, spell and type; ideally a short single word and no more than two syllables where practical.
- Suitable for individuals and enterprises, provider-neutral and independent of a language or technology.
- Represents the full engineering experience, not merely coding, AI agents or orchestration.
- Works naturally as a product, a plugin namespace, a skill prefix, a command and an application name.
- Searchable, with minimal direct conflicts in software, AI, engineering and developer tooling; review trademarks and relevant distribution availability.
- The user's emerging preference is for short, meaningful names with character, rather than unfamiliar invented words.

Illustrative naming/command test (not actual final provider syntax or an approved CLI):

```text
Application:         @Lorfi
Codex skill:         $lorfi-design
Claude Code skill:   /lorfi:design
Standalone CLI:      lorfi design
Product components:  Lorfi Core / Lorfi for Codex / Lorfi for Claude / Lorfi Orchestrator
```

### 16.3 Candidate history

| Candidate or group | Status / feedback |
| --- | --- |
| Nestgrid Engineering; Nestgrid EOS | Company-led and hybrid alternatives. The user now leans towards a distinctive product name endorsed by Nestgrid. |
| Steadward, Aptwright, Wayweft, Evidara, Tessward, SEED | Early evocative/invented/acronym candidates. Not selected; moved towards a shorter abstract direction. |
| Waywright, Methodry | Screened out during earlier discussion for existing AI/software uses. |
| Evarn, Auvren, Velarn, Esvor, Tovrel, Avelun | First short abstract/invented batch. User did not feel Evarn and requested shorter alternatives. |
| Tavun, Edrin, Eshro, Oltan, Sovek | Second short invented batch. User did not feel any of them; shifted to meaningful words. |
| Kavro | Screened out for an existing open-source AI engineering framework. |
| DevOS | User-requested candidate and useful naming benchmark; rejected directionally because of direct existing AI development/governance products, including Journi DevOS. |
| Hew, Tread, EngOS, Mettle, Waymark, Stride | Meaningful candidates from the next batch. None selected; not cleared. |
| Keel | User's favourite from the meaningful-word batch, with concern about sounding too close to “kill”. Direct product conflicts reported; reject. |
| Tenet | User's second preference. Direct product conflicts reported; reject. |
| Plinth, Quoin, Skein, Froe, Rung | Screened out for reported engineering-tool overlaps. |
| EngPact, DevTact, Engstead, Wayrule | Meaningful compounds; not selected. |
| Elnath, Alkes, Tureis, Alzirr, Rukbat, Mebsuta | Astronomy-inspired batch. Tureis was favoured, then Elnath; Alkes had a greater apparent software/AI conflict risk. |
| Alruba, Nahn, Kalyke, Elgafar | Further astronomy-inspired names. Alruba and Nahn were retained as reserves. |
| Lorifa | Introduced by the user, distinctively connected to the user's heritage. Became the preferred name ahead of Tureis, Elnath, Alruba and Nahn; passed preliminary screening. Now the fallback. The personal origin need not appear in public branding. |
| Lori, Lorie, Lorei, Lory, Loria, Lorin | Shorter alternatives screened out for reported existing software/AI uses or trademark overlaps. Lori.sh is a particularly relevant direct competitor. |
| Afirol, Arifol, Lofira, Rilofa, Alfori, Orifa, Lofri, Rafilo | Rearrangements or shortenings of Lorifa; Lofri stood out for ease of pronunciation. |
| Lorif, Lorfi, Lorfa, Rofli | Further short variations; Lorfi and Lorif joined Lorifa and Lofri in the final four. |
| Lorfi | Current preferred candidate after comparative naming checks; final personal approval outstanding. |

The earlier astronomical shortlist was Lorifa, Tureis, Elnath, Alruba and Nahn, in that order after Lorifa was introduced. The latest working shortlist is **Lorfi (preferred), Lorifa (fallback), Lorif and Lofri**. Lorif and Lofri are no longer the focus of clearance.

No candidate is formally trademark-cleared. A prior suggestion is not a reservation, registration or confirmation of name availability.

### 16.4 Reported conflicts and adjacent products

The preceding naming research identified the following direct conflicts. Links and descriptions below preserve the findings reported during the conversation; they have not been reverified in preparing this record.

**Keel — reject:**

- [Keel — Software Factory](https://github.com/OyadotAI/keel): reported open-source desktop engineering orchestration product with role-based agents and Claude Code/Codex integration.
- [KEEL](https://keel.to/): reported engineering documentation standard distributed through skills and plugins.
- [Keel Engineering](https://keel.engineer/): reported architectural enforcement for AI coding agents, using the `keel` command.

**Tenet — reject:**

- [Tenet](https://github.com/JeiKeiLim/tenet): reported specification-driven engineering, orchestration and independent evaluation using Claude Code/Codex.
- [TENET](https://10et.ai/): reported persistent context, policies and agent coordination.
- [Tenet Skills](https://github.com/inceptyon-labs/tenet-skills): reported Claude Code plugin for software quality assessment.
- The previous search also reported an international Tenet trademark application covering AI/software services with UK designation. No formal trademark opinion or independent verification is recorded here; direct product conflicts were already sufficient to reject the name.

Other adjacent products mentioned in naming discussions include Journi DevOS and Kavro. They may be useful inputs to later market and comparative evaluation, but naming-conflict discovery does not create a competitor-testing release dependency.

**Final-four conflict screening (reported findings; not independently reverified for this document):**

| Candidate | Findings and assessment |
| --- | --- |
| Lorifa | No exact competing engineering product identified. Similarity to Lorify/Loreify and Lori.sh warrants review. Preliminary official register and marketplace searches were completed by the user; TMview returned some similar names and Lorify marks, particularly in China. No exact Lorifa match was reported. |
| Lorfi | No direct competing engineering product identified in preliminary research. Some unrelated business and pharmaceutical uses were reported. UK IPO returned Lorfy; TMview returned Lorfin, Lorfir and Lorfit, but no exact Lorfi. These similarities were assessed as lower apparent concern, subject to checking the actual registrations, goods/services and jurisdictions. |
| Lorif | Reported LoRIF AI research naming overlap (Low-Rank Influence Functions), abandoned pharmaceutical trademark, and visual similarity to Lori.sh. |
| Lofri | Reported Czech business with IT-related registered activities, historic expired/cancelled trademark and phonetic similarity to Lofree, an established keyboard brand with Class 9 marks. |

**Lori.sh** is a newly identified competitor to add to section 12.4. Its product overlap is particularly relevant to the Orchestrator. The discovery of additional competitors does not itself invalidate the product direction. Actual differentiation should be validated through product-specific quality and later comparative evaluation.

### 16.5 Lorfi preliminary clearance — reported complete

The user confirmed on 26 November 2026 that all eight requested checks had been completed and that only the checks with notable findings had been reported individually. The table preserves those findings and distinguishes the user's general confirmation from individually reported search results. No formal legal opinion is recorded.

| Check | Result / evidence status |
| --- | --- |
| UK IPO | User reported no exact Lorfi match; similar Lorfy found. |
| TMview / EU and participating registers | User reported no exact Lorfi match; similar Lorfin, Lorfir and Lorfit found. |
| USPTO | User confirmed completed without a concerning result; individual results not supplied. |
| WIPO Global Brand Database | User confirmed completed without a concerning result; individual results not supplied. |
| OpenAI Marketplace | User confirmed completed without a concerning result; individual results not supplied. |
| Anthropic Marketplace | User confirmed completed without a concerning result; individual results not supplied. |
| Companies House | User confirmed completed without a concerning result; individual results not supplied. |
| Domain availability | User reported `lorfi.com` and `lorfi.co.uk` taken; `lorfi.ai` available at the time of checking; `lorfi.nestgrid.uk` an option under the existing Nestgrid domain. |

**Limitations:** Preliminary name screening does not establish legal availability, registration rights, domain ownership, package namespace reservation or future marketplace publication eligibility. Exact trademark searches do not resolve confusing similarity or unregistered rights. The existing `.com` and `.co.uk` domains' use was not established. Live GitHub/package-name checks were not completed; no identifiers have been reserved. A professional trademark clearance check before public launch is recommended, particularly for software and technology services (Classes 9 and 42; consider 41 if relevant to educational offerings). Final legal and publication decisions remain with Nestgrid.

### 16.6 Proposed naming conventions

| Surface | Working proposal (conditional on final brand approval) |
| --- | --- |
| Public product | Lorfi |
| Publisher / endorsement | Nestgrid / Lorfi — by Nestgrid |
| Existing repository | `Nestgrid.Engineering` — retained privately, with its name, history and filesystem root unchanged |
| Target GitHub repository | `Nestgrid/lorfi` — a new, initially private monorepo, subject to final brand approval and authorised creation |
| Standalone methodology | Lorfi Core |
| OpenAI plugin | Lorfi (one growing package across supported OpenAI surfaces) |
| Anthropic plugin | Lorfi (one growing package across supported Anthropic surfaces) |
| Standalone application | Lorfi Orchestrator |
| CLI | `lorfi` |
| Website | `lorfi.nestgrid.uk` preferred working proposal; `lorfi.ai` optional brand-protection/redirect domain, subject to acquisition and renewal costs |
| Tagline | Engineering, with purpose. (proposed) |

These names transpose the previous Lorifa naming proposal to the preferred Lorfi identity for planning purposes. Actual package IDs, versioning, marketplace namespaces and CLI availability remain to be verified. The tagline, logo and domain strategy are proposals, not final approved brand assets. No domain acquisition or registration has been performed.

### 16.7 Outstanding branding activities

- Final personal approval of Lorfi, including the significant-other review; retain Lorifa as fallback until settled.
- Professional trademark clearance and decision on registration before public launch.
- Confirm website, domain purchase if appropriate, visual identity and tagline.
- Verify and reserve the required package/CLI/plugin namespaces as appropriate; the engineering team can plan the naming approach while final clearance proceeds.
- Update final public documentation and repository/package identifiers only when authorised.

Branding and final clearance should run in parallel with internal strategic documentation, naming preparation and Engineering Room commissioning. Do not let domain acquisition or logo design delay the transformation assessment; public launch and irreversible brand-specific changes remain subject to the applicable approval and clearance.

## 17. Engineering Room handover and remaining work

**Status:** Strategic direction consolidated, including final refinements; commissioning pending. The existing EOS Engineering Room is responsible for detailed assessment, design, planning, implementation and validation after an authorised handover. No assignment is commissioned by this record alone.

Provide a coherent Product Direction and Strategic Decisions brief rather than fragmented implementation instructions. The user has agreed that repository/component naming preparation, documentation and commissioning can run in parallel with branding, domain acquisition and visual identity. The preferred working name is Lorfi; final approval need not precede assessment of the existing solution.

**Recommended first assignment: Product Transformation Assessment.** Treat the evolution-not-greenfield direction as the working strategic baseline, use the existing Engineering Room and its current approved governance, read the current authoritative artefacts and reconcile them against this record. Return an evidence-based assessment and recommended transformation plan for approval before implementing changes. Identify decisions to preserve, adapt or supersede; assess reuse of the existing Core and orchestration assets; establish publication and migration risks; recommend a progressive, traceable migration into a new, initially private Lorfi monorepo without renaming, relocating or disrupting the existing EOS; recommend priorities for the first usable Core and native plugins. Do not assume that earlier approved decisions have been invalidated wholesale. Resolve material conflicts explicitly, and do not restart product discovery simply because the product has a new identity.

The following activities reflect agreed direction and unresolved engineering details. Their order and implementation breakdown are for the Room to propose, not an authorisation to commence work.

| Area | Expected next work | Status / priority constraint |
| --- | --- | --- |
| Brand | Final approval of Lorfi; professional clearance, domain/visual identity and distribution naming verification. | Preliminary screening complete; remaining work in parallel. Public brand adoption still conditional. |
| Product transformation / existing EOS reconciliation | Assess continuation of existing product; inventory current books, roles, former profile definitions, workflows, templates, code and approved decisions; identify what to retain, adapt or supersede and explain material changes. | Recommended first Room assignment; assessment and approval before implementation. |
| Task catalogue | Translate the ten agreed tasks, variations, responsibilities, outputs and boundaries into consistent reusable definitions. | Strategic scope agreed; detailed definitions pending. |
| Role catalogue | Reconcile existing roles and formalise responsibilities, authority, independence, specialisations, controlled role extensions and migration of useful former persona guidance. | Principles agreed; exact catalogue and schemas pending. |
| Core and governance | Determine canonical formats, configuration precedence, protected constraints, validation, workflow adaptation and artefact contracts. | Strategy agreed; design pending. |
| Repository and packaging | Assess and recommend the new target monorepo layout, dependency boundaries, shared skills, provider distributions, version compatibility and release pipelines. Propose incremental, reviewed migration, source traceability, continuity of existing EOS use and eventual Lorfi self-adoption. | New repository and progressive migration agreed; proposed target name `Nestgrid/lorfi` conditional on brand approval. Creation, migration and implementation pending authorisation. |
| Native plugins | Verify current provider capabilities, design task routing, specialist invocation, onboarding and user-coordinated SDLC experience. | Initial public release priority. |
| Storage and state | Implement file-based arrangements and define future storage extension contracts and state/resumption mechanisms. | File-based initial scope; external backends deferred. |
| Quality and evaluation | Establish detailed test strategy, controlled test projects, real-world trials, evaluation criteria, gates and automation. | Product quality/readiness priority. |
| Comparative benchmarks | Execute fair comparisons and publish results, then improve EOS. | Non-blocking continuous improvement; never delay readiness for competitor testing. |
| Open-source readiness | Verify IP, dependencies, notices, migrated content, target repository history, consumer artefact separation and public contribution/release material; keep the original EOS repository and history private. | Publication prerequisite. |
| Orchestrator | Assess existing implementation, investigate ACP/provider SDKs, runtime installation, permissions, authentication and orchestration architecture. | Independently released; not a blocker for Core/plugins. |
| Telemetry | Design opt-in privacy-preserving collection, verify provider restrictions and implement when appropriate. | Implementation deferred as a release requirement. |
| Consumer-neutral documentation | Audit all existing product documentation and reusable artefacts; remove named-consumer references, consumer-specific policies and personal addressing from public-facing and reusable product material. Preserve required legal attribution and historical records safely outside the public product where needed. | Required before publication; no named-consumer pilot or endorsement is a release prerequisite. |
| Extension ecosystem | Design compatible extension points. Dedicated distribution/marketplace only when demand justifies it. | Extensibility agreed; dedicated ecosystem deferred. |
| External storage | Consider additional storage backends through extension contracts when justified. | Deferred. |
| External plugin interoperability | Investigate tool discovery, capability routing, host restrictions and permissions only in a future initiative. | Deferred; native capabilities only for initial release, no dedicated third-party integrations. |
| Delivery and collaboration | Define coherent delivery increments, Definition of Done, incremental/autonomous modes, default collaboration and provider-supported independence. | Agreed direction; detailed workflow, configuration and validation pending. |
| Feedback and artefact usability | Establish easy voluntary feedback, concise human-facing summaries and detailed durable evidence; apply privacy constraints to diagnostics and telemetry. | Agreed direction; telemetry implementation not a release blocker. |

### 17.1 Strategic constraints to carry into the Room

- Preserve the valuable existing EOS methodology and approved decisions unless a change is justified by the public product direction; do not start from a blank slate merely because the distribution model or brand changes. Confirm the transformation approach in the first assignment; maintain traceability and seek approval for material changes.
- Progressively migrate into a separate, initially private Lorfi monorepo rather than rename or relocate `Nestgrid.Engineering`. Keep the existing repository, history, filesystem root and EOS operation intact; maintain traceability, migrate only reviewed and sanitised content, and continue using the existing EOS until Lorfi is ready to engineer itself. Assess and propose the migration and transition plan before seeking authorisation to create or populate the target.
- Treat Lorfi as a working preferred identity until final approval; keep Lorifa as fallback. Do not make public or irreversible brand commitments or expose private repository history based solely on this record.
- Build for individuals and organisations without tailoring the product to its creator or a named consumer. Remove all consumer-specific references and personal persona instructions from existing product documentation and reusable artefacts; review all other documents for public-release safety. Do not imply endorsement.
- Keep Core authoritative and provider-neutral. Separate methodology, tasks, workflows, skills, plugins and orchestration responsibilities.
- Native plugins must support an end-to-end user-coordinated SDLC. Do not artificially withhold capabilities to promote Orchestrator adoption.
- Preserve the hybrid governance model, reviewer independence, evidence integrity, approved authority and consumer-owned artefacts. Retire Profiles as a separate concept, retaining useful professional guidance within Roles and shared methodology, and permitted preferences in configuration.
- Make Explore and Define thorough and collaborative; resolve material uncertainty before progression. Plan and Implement coherent delivery increments with applicable Definition of Done and default user checkpoints, with configurable autonomous execution after plan approval and authorisation.
- Default to proportionate cross-role collaboration in native plugins and Orchestrator; disclose limitations and preserve independent review. Use appropriate verification including configurable mutation-testing guidance, and keep summaries concise without sacrificing engineering evidence.
- Support sensible defaults, customisation and extensibility without requiring unnecessary setup or excessive ceremony.
- Build on existing provider execution runtimes; investigate standard integration protocols before bespoke implementations.
- Release the entire product free and open source under the agreed licensing direction, subject to publication readiness.
- Prioritise EOS product readiness over comparative evaluation, optional telemetry, any external beta pilot, external storage, dedicated external plugin interoperability, extension marketplace and Orchestrator completion. Do not make third-party plugins a dependency.
- Disclose technical enforcement limitations, uncertainty and unsupported provider capabilities rather than presenting them as guaranteed.

### 17.2 Record limitations

This document captures the strategy discussed to date and is deliberately comprehensive enough to maintain continuity. It does not certify current provider APIs, marketplace policies, competitor claims, trademark availability, repository contents, or dependency licences. No repository changes, code, packages, formal tests or migration plans have been produced as part of this record. The final public role catalogue, concrete schemas, implementation designs and delivery plan remain for the Engineering Room.

**Current strategic status:** proceed with final brand approval and publication clearance in parallel with Engineering Room handover preparation. Lorfi is the preferred candidate, not yet the final approved public identity. The strategic record is ready to support commissioning the Product Transformation Assessment once the user authorises it. The transformation direction and progressive migration into a new repository are the agreed strategic baseline, superseding the rename proposal. Detailed migration, final target naming, repository creation, implementation and publication remain subject to evidence, assessment and approval.
