# Application Response Model

> Part of the **[Engineering Standards](README.md)**.

## Purpose

The application response model defines how Application-layer operations communicate outcomes to API and presentation layers.

## Guidance

Application responses should use a stable, transport-neutral outcome model
appropriate to the product's language and framework, with consistent success,
failure, status and error handling. No consumer package is required by EOS.

It should be introduced when the Application layer is implemented.

### Keep Domain Independent

The Domain layer must remain independent of the selected Application-layer response abstraction.

Domain code should express business behaviour through state changes, return values, domain events and domain-specific failures.

### Translate in Application

The Application layer is responsible for translating domain outcomes into the
selected application outcome type for consumers, for example a result type
with or without a value.

This keeps transport concerns out of the Domain while giving API layers a consistent response contract.

### Avoid API Leakage

Application responses should not depend on HTTP concepts.

API layers should map application results to HTTP responses, status codes and problem details.

## Key Takeaways

- Use the product's selected, transport-neutral Application-layer response model.
- Represent success, failure, status and errors consistently.
- Domain code must not depend on an application response library.
- Application code translates domain outcomes into the selected outcome type.
- API layers map application responses to transport-specific responses.

## Related Reading

- [Application Use Case Structure](../07%20Solution%20Structure/06%20Application%20Use%20Case%20Structure.md)
- [04 Error Handling](04%20Error%20Handling.md)

---

## Navigation

**Previous**

- [06 Code Review](06%20Code%20Review.md)

**Next**

- [08 Logging](08%20Logging.md)

**Book**

- [Engineering Standards](README.md)

**Engineering Lifecycle**

- [Engineering Lifecycle](../../ENGINEERING-LIFECYCLE.md)

**Repository**

- [Nestgrid Engineering Operating System](../../README.md)
