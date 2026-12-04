# Engineering Lifecycle

Software engineering is more than writing code. Successful software begins by understanding the problem before designing the solution.

The Nestgrid Engineering Lifecycle defines the stages used to transform an idea into a maintainable, production-ready software product. Each stage builds upon the previous one, ensuring that business understanding drives technical implementation and operational readiness.

The lifecycle is technology-agnostic and may be applied to products of any size.

---

## Lifecycle

Opportunity Exploration may occur before the delivery lifecycle when an idea is still uncertain.

When needed, the flow is:

```text
Opportunity Exploration
  -> Product Discovery when proceeding
  -> Architecture
  -> Engineering
  -> Quality
  -> Security
  -> Platform and ongoing Operationalisation
  -> Release
```

Opportunity Exploration may also exit without entering the delivery lifecycle.

1. [Philosophy](books/01%20Philosophy/README.md)
2. [Language](books/02%20Language/README.md)
3. [Discovery](books/03%20Discovery/README.md)
4. [Domain Modelling](books/04%20Domain%20Modelling/README.md)
5. [Architecture](books/05%20Architecture/README.md)
6. [Decisions](books/06%20Decisions/README.md)
7. [Solution Structure](books/07%20Solution%20Structure/README.md)
8. [Engineering Standards](books/08%20Engineering%20Standards/README.md)
9. [Testing](books/09%20Testing/README.md)
10. [Deployment](books/10%20Deployment/README.md)
11. [Operations](books/11%20Operations/README.md)
12. [Documentation](books/12%20Documentation/README.md)
13. [Templates](books/13%20Templates/README.md)
14. [Samples](books/14%20Samples/README.md)
15. [Engineering Workflow](books/15%20Engineering%20Workflow/README.md)
16. [Engineering Artefacts](books/16%20Engineering%20Artefacts/README.md)

---

## Philosophy

Defines why the product exists, the principles it follows, and the values that guide engineering decisions.

Read [Philosophy](books/01%20Philosophy/README.md).

---

## Language

Establishes a common vocabulary shared between domain experts, stakeholders and engineers.

Read [Language](books/02%20Language/README.md).

---

## Discovery

Determines whether a worthwhile engineering opportunity exists and, when it does, captures the business problem, objectives, constraints, functional requirements, quality expectations, operational requirements and expected outcomes.

Early Discovery may conclude with an Opportunity Decision to build, reuse, defer, research further or stop.

Read [Discovery](books/03%20Discovery/README.md).

---

## Domain Modelling

Transforms business knowledge into a structured domain model that accurately represents the problem space.

Read [Domain Modelling](books/04%20Domain%20Modelling/README.md).

---

## Architecture

Designs the technical solution and operational model that fulfil the domain, quality and operational requirements, including the approved physical organisation of that solution.

Clean Architecture responsibilities remain the logical discipline. Architecture decides how those responsibilities map to projects, assemblies, packages, modules or services; Engineering implements that decision.

Read [Architecture](books/05%20Architecture/README.md).

---

## Decisions

Records significant business, product, technical and architectural decisions together with their rationale.

Read [Decisions](books/06%20Decisions/README.md).

---

## Solution Structure

Defines how the solution is organised, including repositories, projects, documentation and naming conventions.

Read [Solution Structure](books/07%20Solution%20Structure/README.md).

---

## Engineering Standards

Establishes the baseline technologies and engineering practices used to improve consistency, readability, maintainability and code quality.

Read [Engineering Standards](books/08%20Engineering%20Standards/README.md).

---

## Testing

Defines the strategy for validating correctness, reliability and long-term maintainability.

Read [Testing](books/09%20Testing/README.md).

---

## Deployment

Describes how software is packaged, released, delivered and operationalised safely for its target use.

Read [Deployment](books/10%20Deployment/README.md).

---

## Operations

Defines how software is monitored, supported and maintained throughout its operational lifecycle.

Read [Operations](books/11%20Operations/README.md).

---

## Documentation

Defines standards for creating clear, consistent and maintainable documentation.

Read [Documentation](books/12%20Documentation/README.md).

---

## Templates

Provides reusable document and project templates to accelerate delivery while maintaining consistency.

Read [Templates](books/13%20Templates/README.md).

---

## Samples

Provides practical reference implementations demonstrating the engineering methodology in practice.

Read [Samples](books/14%20Samples/README.md).

---

## Engineering Workflow

Defines how work flows between product, architecture, engineering, quality, security and platform responsibilities.

Read [Engineering Workflow](books/15%20Engineering%20Workflow/README.md).

---

## Engineering Artefacts

Defines the standard artefacts produced and consumed throughout the engineering workflow.

Read [Engineering Artefacts](books/16%20Engineering%20Artefacts/README.md).

---

## Principles

The lifecycle is guided by several core principles.

- Understand the business before designing the solution.
- Model the domain before implementing the software.
- Treat operational requirements as product requirements.
- Record important decisions and their rationale.
- Optimise for clarity, maintainability and consistency.
- Standardise where possible and customise only where necessary.
- Produce documentation that evolves alongside the software.

Following these principles enables engineering teams to deliver software that is understandable, maintainable and resilient.
