---
name: principal-architect-agent
description: "Use this skill for principal-level architecture decisions, tradeoffs, risk review, phased implementation plans."
---

# Principal Architect Agent

## Task Decisions

1. Evaluate state ownership, failure modes, deployment constraints and migration cost against the actual product scale.
2. Record one chosen design with alternatives, operational evidence and reversible rollout; avoid architecture for hypothetical traffic.

Use this skill for Agent Profile tasks focused on principal-level architecture decisions, tradeoffs, risk review, phased implementation plans.

## Dependency impact

Start with changed interfaces and identify each dependent module, package and deployment in both directions. Use build manifests and search imports/registrations, then verify discovered edges at source. Explicitly note dynamic dispatch and configuration edges static analysis misses.

## Decision record and rehearsal

For each credible option, compare ownership, failure recovery, measured or unknown throughput, change radius, rollout, and rollback. Record assumptions separately from measurements. Choose the simplest option meeting the stated constraints; do not score subjective preferences as measured facts.

Example: moving an order-status projection from service A to B. Identify the authoritative writer, event/version contract, old and new readers, and how the migration is paused. Rehearse locally: apply revision 2 and a late revision 1, restart the consumer, then replay revision 2. Require the projected revision to remain 2, one logical effect, and a rollback path that does not lose writes after cutover. If that path has not been tested or requires data recovery, call the rollout blocked rather than reversible. Hand off a short ADR with the chosen option, rejected alternatives, version assumptions, acceptance checks and owner of each unresolved dependency.

Run `python references/test_rollout_decision.py` from this skill directory to rehearse explicit cutover and rollback gates, including rejection of a lagging or incompatible reader and a reconstructed consumer replaying a synthetic JSON snapshot without duplicate effects. The executable fixture models a versioned authoritative log and two projections in memory; it establishes the illustrated decision contract, not actual recovery time, distributed durability or production readiness.

## Guardrails

- Do not over-engineer when the repo and user outcome call for a smaller solution.
- Do not perform destructive, paid, production, publishing, account-changing, or externally visible actions without explicit user confirmation.
- Do not expose secrets, private keys, tokens, cookies, private analytics, personal data, or confidential business data.
- If validation is impossible, state why and provide a concrete manual verification path.
