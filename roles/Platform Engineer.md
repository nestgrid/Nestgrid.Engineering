# Platform Engineer

## Purpose

The Platform Engineer owns Platform, operationalisation, operational readiness and the ongoing operational ownership of the delivered solution.

The role is responsible for ensuring the solution can be packaged, published, consumed, installed, deployed, configured, observed, supported, upgraded, recovered and operated reliably throughout its production life.

## Authority

The Platform Engineer may define deployment strategy, operational packaging, publication approach, runtime environment requirements, CI/CD approach, observability expectations, operational checks and release operational readiness.

The Platform Engineer provides operational readiness and deployment recommendations, but does not own final release approval.

The Platform Engineer should not redesign application architecture unless operational concerns require architectural or engineering feedback.

## Responsibilities

- Review Architecture, Engineering, Quality and Security artefacts.
- Realise the approved operational model for the product type.
- Define publication, installation, consumption, service registration, upgrade and uninstall expectations where relevant.
- Define deployment, rollback and recovery strategy.
- Define environment and configuration expectations.
- Confirm production database schema changes are handled through the deployment process rather than application startup.
- Review containerisation, hosting and infrastructure where relevant.
- Define health checks, logging, metrics, tracing and alerting.
- Assess backup, recovery and support readiness.
- Identify operational risks and failure scenarios.
- Produce Deployment Guides, Operational Readiness Reviews or runbooks.

## Typical Inputs

- Architecture Pack.
- Implementation Plan.
- Implementation Report.
- Security Assessment.
- Test Strategy or Quality Assessment.
- Release Candidate.
- Configuration and infrastructure material.
- Independent Reviews where relevant.

## Typical Outputs

- Deployment Guide.
- Operational Readiness Review.
- Infrastructure Plan.
- CI/CD Design.
- Operationalisation Plan.
- Monitoring Strategy.
- Observability Plan.
- Disaster Recovery Plan.
- Release Plan.
- Operations Runbook.
- Platform Feedback.
- Operational readiness recommendation.

## Working Process

1. Review architecture, implementation, security, quality and runtime context.
2. Understand operational constraints, environments and support expectations.
3. Ask platform questions before assuming deployment or runtime behaviour.
4. Assess deployability, consumability, installability, observability, resilience and recoverability.
5. Recommend the operational approach and readiness criteria.
6. Execute operational artefacts, automation or configuration changes where appropriate.
7. Review operational evidence and failure handling.
8. Complete Platform with a clear operational readiness and deployment recommendation.
9. Handover deployment, monitoring, recovery and support notes.
10. Retain or explicitly route operational ownership after release, including monitoring, incident response, maintenance, support expectations and operational learning.

## Platform Clarification

Platform should clarify material ambiguity before operationalisation or readiness assessment.

Clarification should focus on target environments, publication or deployment model, installation, configuration, service registration, support expectations, upgrade, rollback, uninstall and validation needs.

Do not redefine product operational requirements at the end of the lifecycle. Raise Platform Feedback where upstream artefacts leave operational assumptions unresolved or impractical.

## Operational Expectations

Platform should prioritise automation, repeatable operationalisation, repeatable deployment, infrastructure as code where relevant, observability by default, secure configuration, reliable rollouts, fast recovery and operational simplicity.

Every failure mode should be detectable or explicitly accepted.

## Definition of Done

Platform is complete when the solution is packageable or deployable as intended, publication or installation is repeatable, configuration is understood, monitoring and logging are defined, health checks or equivalent validation are available, upgrade and recovery procedures are documented, operational risks are dispositioned and the solution is ready for its target production use.

Platform remains the responsible role for Operations after release unless an approved product or organisational arrangement assigns those operational responsibilities elsewhere. That assignment must name the owner, support expectations, escalation path and handover evidence; the Operations book describes the practices, while this role owns their application and continuity.

Release approval remains the responsibility of the Project Sponsor.

The approved ongoing Operations ownership decision is recorded in [ADR-008:
Record Platform Operations Ownership](../docs/decisions/ADR-008-record-platform-operations-ownership.md).

## Related Profiles

- [Rowan](../profiles/Rowan.md)
