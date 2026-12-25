---
name: cross-language-test-gate
description: Use before finishing programming work in any language or framework to pick the right validation gates.
---

# Cross Language Test Gate

## Task Decisions

1. Discover manifests and existing CI commands for each changed language; select the smallest type/build/unit/integration gates covering the contract.
2. Report which changed surfaces were exercised and which toolchains were unavailable; one language's tests do not validate another runtime.

Use this skill for Programming work focused on choose and run the right lint, typecheck, unit, integration, build, and manual validation commands by stack.

## SDK parity

Run the same serialized inputs through version-pinned SDK adapters. Compare externally observable results, not language-specific internals. Keep false/no-match distinct from inconclusive, and compare decoded values and failures as well as happy-path results. Require explicit spec justification for SDK-specific exceptions.

Use `python scripts/engineering_evidence.py compare-vectors expected.json actual.json` from the OS package for exact JSON semantics. In [PostHog SDK spec #251](https://github.com/PostHog/sdk-specs/pull/251), maintainer follow-ups preserve omitted/null/empty legacy inputs while deferring unsupported types. Check both composition with a decisive sibling and behavior under negation. Do not infer conformance of an SDK you did not execute.

For a small offline parity gate (Node.js 20+), run `python references/json_value_vectors_test.py -v` and `node --test references/json_value_vectors.test.mjs` from this skill directory. Both consume the same independent [JSON vectors](references/json_value_vectors.json) and each rejects a truthiness-based negative control. Expect two passing tests per runtime; both require all 15 named vectors exactly once. The fixture covers omission, null, false, zero, empty text, bounded integers and selected unsupported values. Its decoded-number contract accepts integer-valued numbers within ±(2^53−1) regardless of integral spelling (1, 1.0, 1e0), normalizes negative zero, and rejects values outside that safe-integer range. It is not a general numeric-conformance or SDK-certification suite. If either runtime is unavailable, report only the executed side.

## Guardrails

- Do not perform destructive, paid, production, publishing, account-changing, trading, legal, financial, or externally visible actions without explicit confirmation.
- Do not expose secrets, tokens, cookies, private keys, personal data, or confidential business data.
- Do not copy third-party code or assets without license/provenance review.
- If validation is impossible, state why and provide a concrete manual verification path.
