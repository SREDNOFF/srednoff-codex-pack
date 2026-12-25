---
name: api-interface-design
description: "Design or revise an HTTP/API contract, including errors, validation, pagination, retries, and backward compatibility."
---

# API Interface Design
Start from callers and ownership boundaries. Record request/response schemas and expected error semantics.
## Decisions
- Specify identifiers, nullability, authorization/tenant scope, pagination ordering, idempotency, timeout, and retry policy.
- Use machine-readable schemas where the stack supports them. Preserve large integer identifiers without precision loss.
- Version breaking changes or provide a migration path; do not silently reinterpret existing fields.
## Protocol states

List legal transitions and who owns them. Specify initialization, negotiated capabilities, ready/draining, cancellation, terminal closure and which messages are legal in each state. Assert late or repeated messages cannot reopen terminal states; distinguish transport and application errors.

## Acceptance
Test valid and invalid input, auth failures, empty pages, duplicate retries, and old-client behavior. Confirm implementation matches the documented schema.

For operations supporting an idempotency key, define its scope and how the contract handles reuse with changed request content. In an isolated fixture, submit key K with quantity 7, replay the identical request, then reuse K with quantity 9. Verify the replay causes no second write; incompatible reuse returns the documented conflict or other explicit outcome without silently treating 9 as the original successful 7. Check the original durable state and the response separately.

Keep a local business effect and its idempotency receipt in the same transaction when they share one datastore. Rehearse an interruption after writing the effect but before recording the receipt (neither commits), then a lost response after commit (the replay returns the original receipt, no second effect). If effects span stores/services, a single local transaction is not enough; design reconciliation/outbox and test the actual boundaries. Run `python -B references/test_idempotency_transaction.py` from the skill directory: three sequential in-memory SQLite transaction-state controls (rollback, committed replay/conflict, split-commit duplication), not process-crash durability, concurrent-request, distributed or provider evidence.
