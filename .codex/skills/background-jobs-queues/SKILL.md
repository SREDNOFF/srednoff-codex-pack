---
name: background-jobs-queues
description: "Use this skill for queues, retries, idempotency, cron, dead-letter queues, background processing."
---

# Background Jobs Queues

## Task Decisions

1. Define delivery semantics, idempotency key ownership, retryable failures, visibility timeout and dead-letter recovery.
2. Test duplicate delivery, worker interruption and exhausted retries; do not equate queue acceptance with completed work.

Use this skill for Programming tasks focused on queues, retries, idempotency, cron, dead-letter queues, background processing.

## Recovery proof

Use a disposable local fixture with controlled time and a durable outcome ledger. Interrupt a worker after persisting an effect but before acknowledgement; restart and redeliver the same job. If leases are supported, exercise expiry while another worker completes the job and reject stale completion according to the ownership contract. Verify one logical durable effect, unchanged idempotency key and correct acknowledgement across both worker lifetimes. Unknown outcomes require reconciliation before a retry; do not claim exactly-once behavior for an external effect without proof from that provider's contract.

## Snapshot ordering proof

For snapshot events, distinguish delivery identity from the entity's authoritative revision. Do not let a late older snapshot overwrite a newer projection. If the source has no reliable revision, reconcile with an authoritative record rather than inferring order from arrival time. In a disposable local fixture, apply revision 2, then a distinct event for revision 1, then replay revision 2; assert that the projected revision stays at 2. Keep ordered delta-event semantics separate.

## Guardrails

- Do not create jobs that can double-charge, double-send, or corrupt state on retry.
- Do not perform destructive, paid, production, publishing, account-changing, or externally visible actions without explicit user confirmation.
- Do not expose secrets, private keys, tokens, cookies, private analytics, personal data, or confidential business data.
- If validation is impossible, state why and provide a concrete manual verification path.
