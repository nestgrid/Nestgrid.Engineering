# Repository Independence Assessment — EOS Product Correction

> Current authority: [ADR-010](../../../../decisions/ADR-010-approve-eos-pack-and-bounded-engineering.md) approves Pack v0.2 and bounded Engineering. Earlier approval-pending statements below describe the prior Architecture checkpoint, now complete; use the Pack and current routing for continuation.


```yaml
title: EOS Repository Independence Assessment
eos_version: 1.3.0
version: 0.2
status: Approved
approval_scope: Retained-provenance treatment only; no runtime/distribution acceptance
owner: Solution Architect
produced_by: Solution Architect
consumed_by: Product Owner, Technical Writer, Independent Reviewer, Project Sponsor
date: 2026-10-29
related_decisions: PDR-003, PDR-004
related_repositories: engineering
handover_routing:
  next_stage: Engineering readiness and bounded implementation
  next_role: Software Engineer
  next_profile: Mason
  next_action: Follow approved Pack v0.2 and ADR-010 through readiness, plan and conformance, then provider-free functionality and controlled continuation.
  approval_required: Pack and implementation approved in ADR-010; no new routine gate; effective controls required before genuine dispatch.
  blockers: IR-PD-001 Open; live enforcement and acceptance evidence remain prospective.
```

## Approved Applicability — 2026-10-29

[PDR-004](../../../../decisions/PDR-004-approve-independent-eos-product-definition.md) approves Product v0.3 and the retained-history treatment below. The static audit baseline and limits remain unchanged; this update does not rerun the audit, approve implementation or demonstrate distribution/runtime independence. [Architecture Recommendation v0.3](Architecture%20Recommendation.md) has received directional approval in ADR-009; the resulting revised Pack has passed separate design review v0.2 and awaits existing Sponsor approval.

## Mandate and Method

[PDR-003](../../../../decisions/PDR-003-eos-product-independence.md) is the supplied Sponsor correction. Audit baseline: EOS commit `40e4045`, 284 tracked files. Read-only searches covered the repository, including hidden configuration except Git internals, for named consumer products, sibling checkout paths, workstation paths, former pilot finding identifiers, and bare consumer names in Product/review evidence. Relevant matches were inspected by responsibility; generic engineering terms such as infrastructure, identity, events and responses are not automatically consumer references.

This assessment concerns EOS content only. No consumer repository was read or changed for this correction; no consumer test, runtime, credential, network operation or adoption test was performed. It is a static reference/coupling assessment, not proof of implemented runtime independence.

## Audit Findings and Current Disposition

| Area | Observed issue or evidence | Disposition and owner |
| --- | --- | --- |
| Product Brief, Pilot Scope, Architecture Handover | Current related repositories, success conditions, acceptance work items, baseline and continuation depended on consumers | Product reconciled current v0.3 records under PDR-003; Sponsor approved them in PDR-004; capability IDs/targets and historical v0.2 approval preserved |
| Architecture Recommendation v0.1 | Recommended a consumer regression and requested Architecture Execute | Route withdrawn in historical v0.2; current v0.3 recommends EOS-only delivery; exact original retained in commit `40e4045` |
| Capability Specification source v0.1 | Original Sponsor source includes a consumer-based proving-ground sequence | Preserve exact source body; add explicit applicability notice pointing to PDR-003. Source content is provenance, not current reusable acceptance |
| PDR-001/PDR-002 | Earlier supplied approvals contain consumer-pilot and candidate instructions | Add partial-supersession notices and decision-index applicability; retain original supplied decision text. PDR-003 overrides conflicting instructions |
| TDR-001 | Original Context names the product usage that prompted numbered directories | Historical origin only; retain context and add applicability notice. Numbering remains consumer-independent |
| TDR-002 | Original optional organisation baseline names a consumer result library | Preserve original decision, mark the named-library prescription superseded in current reusable applicability under PDR-003. Architecture owns decision applicability; Documentation may genericise equivalent concepts |
| Technology Baseline / Application Response Model chapters | Current reusable handbook names a consumer package as the standard response abstraction | Technical Writer editorial revision to a generic result/response abstraction, preserving the architectural separation and optional baseline principle; no replacement product dependency |
| Reusable workflows, templates, prompt samples and lifecycle sample | Search and inspection distinguish generic domains from named consumer requirements | Genericise any named example found; retain generic business/domain vocabulary where it creates no actual consumer dependency |
| Configuration/automation | `.github/workflows/markdown-validation.yml`, `scripts/check-markdown-links.py`, `.gitignore`; no runtime/config package implementing consumer integration exists | No consumer integration or sibling-checkout requirement found in this checked automation. This is not evidence that an unimplemented runtime already enforces independence |
| Product Definition Independent Review | Historical mandate, fingerprints, observations and IR-PD-001 refer to the former candidate | Independent Reviewer alone revises current scope/routing for correction and preserves historical findings/evidence. Product/Architecture must not redact or silently rewrite it |
| EOS-wide Independent Review | Scope, observations and strengths cite operational evidence from neighbouring consumers | Preserve reviewer-owned evidence unchanged. References are provenance, not requirements; archival or later self-contained reassessment belongs to the Independent Reviewer and Sponsor |
| Completed initiative records and earlier proposed exploration | Historical source feedback and examples mention consumers | Retain historical classification, avoid propagating it into current reusable docs; use the archival recommendation below rather than rewriting every past report |

### Historical Reference Inventory

The initial named-product/path/finding scan identified the following record families (broader bare-name checks additionally found the original capability source, PDR-001 and EOS-wide review evidence):

- `docs/initiatives/2026-08-diagnostics-lifecycle-refinement/README.md` and its Implementation Report.
- `docs/initiatives/2026-08-engineering-planning-refinement/README.md` and its Implementation Report.
- `docs/initiatives/2026-07-engineering-standards-refinement/README.md` and its Implementation Report.
- `docs/initiatives/2026-07-new-product-discovery-bootstrap/README.md` and its Implementation Report.
- The historical Commandable EOS Discovery Note and earlier Extensibility proposal examples.
- The Runner Opportunity Decision's clearly historical v0.1 assessment, previous Product approval/architecture snapshots in Git, and the two canonical review series described above.
- Original Context/applicability in TDR-001/TDR-002 and original Sponsor source/approval records.

The original names and exact observations are preserved within those historical records or their Git revisions. This inventory is not an instruction to open, route or remediate consumer work. Historical references that remain are explicit exceptions to removal from current reusable content, under the approved retained-provenance treatment; they are not hidden completeness claims.

## Initial EOS Milestone and Evidence Integrity

The initial milestone must deliver actual EOS capability: independent product/configuration resolution, durable authorised continuation, accurate status/recovery and the selected local execution integration. Generic sample projects and controlled fixtures can validate happy/failure paths, stale records, permission refusal and interrupted actions without requiring a sibling product.

Fixtures are test inputs, not delivery work or authentic handovers. The three-handover target requires actual eligible transfers while delivering EOS itself through the existing Role workflow. Product, Engineering, Quality, Security and Independent Review must contribute only where work warrants them. This correction's document routing, consultation and historical review cycles do not demonstrate runtime orchestration; the future implementation evidence must show continuation without Sponsor routing prompts. IR-PD-001's original candidate evidence remains historical; its underlying coverage concern is not automatically closed by selecting EOS work.

This assessment implements no source code. Product v0.3 now approves the EOS milestone outcomes under PDR-004; the current Architecture Recommendation proposes their minimal executable approach before Architecture Execute.

## Approved Provenance Treatment and Distribution Implications

**PDR-004 approves an explicit separation of current reusable content and historical provenance, using existing record types. Retain historical source records in place for this reconciliation; treat them as provenance rather than current reusable requirements.** Do not rewrite Git history, anonymise reviewed evidence in place, or copy a rewritten report over the canonical review.

1. **Now:** current Product/Architecture/routing use only EOS context; original approval/source records have applicability notices; independent review owners update current conclusions separately. Clearly distinguish supplied source/history from current directions. Retain existing historical record paths as approved.
2. **Historical source treatment:** retain original decision/source text, completed feedback records and canonical review history at stable paths with explicit applicability/history boundaries. A physical archive subtree is an alternative only where it improves distribution enough to justify link and evidence migration. For reviews, the Independent Reviewer owns that decision's assessment and the series continuity; no relocation is performed or required now. Preserve original content/revision and finding identity if a later move is approved.
3. **For independent distribution:** define a current reusable distribution view comprising methodology, Roles/Profiles, workflows, templates, generic samples, approved current specifications and self-contained execution/configuration. Historical provenance is optional to current use and may be supplied separately or as an explicitly historical part of the source distribution. A source checkout may retain the original records, but current usage and acceptance must work without them or any external consumer checkout. Choose exact packaging/exclusion in normal delivery/release work if needed, not a new lifecycle gate. Do not claim a reference-free distribution until its checks establish it.

Retaining history in place is approved. Any optional later archive subtree/distribution exclusion remains unimplemented and requires a concrete need within normal delivery authority. No files or reviews were moved/deleted in this turn. Current links continue to resolve. An archive manifest would be justified only when movement/distribution is approved, to preserve source/evidence identity; no new mandatory lifecycle artefact is proposed.

### Alternatives and Trade-offs

| Option | Benefit | Cost/limit |
| --- | --- | --- |
| Retain history in place with clear applicability plus independent current distribution view — recommended | Smallest immediate change; preserves links and canonical review identity; current use has no historical dependency | Historical names remain in a full source checkout; a reference-free reusable bundle requires explicit later selection and checks |
| Physically separate optional archive | More visible separation of historical records from current material | Requires justified migration, preserved evidence identity, updated links and reviewer ownership; moving files alone does not remove names from the repository |
| Remove/redact historical references or rewrite Git | Superficially removes names | Destroys decision/review integrity; rejected under the supplied Sponsor direction |

This does not propose moving reusable optional technology baselines out merely because they are organisation defaults. They may remain as explicitly optional recommendations if they introduce no consumer package or repository requirement. The generic methodology does not require them.

## Decision Recorded and Current Route

PDR-003 governs independence, exclusion of consumer pilots and unchanged targets. PDR-004 approves Product Brief/scope v0.3 and history retained in place with notices, separate from current reusable requirements/distribution. These decisions need no repeat approval. A later physical relocation is unnecessary absent a concrete distribution need. No packaging implementation, review redaction, detailed Architecture or runtime development is approved by this assessment.

The Product Architecture Handover is complete; Architecture direction/Execute are approved in ADR-009; Architecture Review v0.2 recommends proceeding with the revised Pack at the existing Sponsor Pack/implementation boundary. Runtime independence and actual acceptance remain prospective.

## Documentation Consultation and Current Reference Check

Quinn's scoped editorial audit enumerated 202 reusable-content/configuration files and reported no residual named-consumer/package/path matches after seven small edits. The edits cover the two response/baseline chapters, a domain example, review filename/path examples, applicable-baseline wording and a sample package example. Domain independence, success/failure semantics and optional technology recommendations remain. Main-agent targeted searches over the same reusable surfaces also returned no named-consumer findings; generic engineering concepts were retained.

Quinn recommends retaining historical sources in place to avoid broken links and fragmented evidence; this is adopted for the current reconciliation. An independently distributable current content view remains the design objective. Neither a zero name-search result nor editorial revision proves runtime isolation or complete distribution readiness.

Residual organisation-scoped guidance (such as published-library package-consumption conventions) contains no named consumer requirement. It remains applicable as scoped guidance where relevant; this correction does not reopen every technology recommendation or convert optional examples into universal requirements.

## Verification and Limitations

Validate current reusable content by targeted searches for named products, former pilot identifiers and sibling/workstation paths, inspect exceptions by owner, and check local Markdown links. No repository-wide semantic claim follows from a zero-result name search. Source decision text, immutable review evidence and original source direction intentionally remain in historical provenance; implementation-level isolation and independent distribution are still to be proven after their normal approvals.

This is a bounded static audit with an approved provenance treatment. No mandatory new Role, gate, process framework or implemented tool is introduced. The separate [correction review v0.4](../../reviews/Executable%20EOS%20Product%20Definition%20Independent%20Review.md) recommends proceeding to the existing Sponsor Product approval. The Sponsor acted on that recommendation in PDR-004; canonical review v0.5 records administrative approval/routing continuity with IR-PD-001 Open. Original inspected-source fingerprints remain evidence of the pre-routing snapshot, not runtime acceptance.
