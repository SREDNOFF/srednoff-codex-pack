---
name: mutation-testing-strategy
description: "Use this skill for mutation testing ideas, weak assertion detection, test suite hardening, critical logic coverage."
---

# Mutation Testing Strategy

## Task Decisions

1. Choose behavioral assertions on the changed contract and compare surviving mutants with uncovered outcomes.
2. Improve meaningful tests rather than chasing a global score or asserting implementation details.

Use this skill for Programming tasks focused on mutation testing ideas, weak assertion detection, test suite hardening, critical logic coverage.

## Mutation evidence

Run the unchanged baseline first. Limit mutation work to the changed behavior and distinguish an assertion that detects a valid mutant from a survivor, uncovered code, timeout, invalid mutation or broken runner. Report these outcomes separately; a non-executing mutant is not behavioral evidence. Consult [PIT outcome definitions](https://pitest.org/quickstart/basic_concepts/) when interpreting that tool's reports. Do not install a mutation engine for a small regression if an isolated, hand-written negative control is sufficient.

Inspect survivors for a missing boundary or observable assertion; do not assume equivalence from survival alone. Exclude an equivalent mutant only with a documented proof or explicitly bounded exhaustive domain, and retain inconclusive cases separately. For a covered, viable assertion-only strength report, state the numerator and denominator `killed / (killed + survived)` alongside uncovered, timeout, invalid and justified-equivalent counts. Do not silently drop uncovered code or label runner failure as a kill. If the denominator is zero, report the measure as undefined. When using a tool's own score, preserve its actual definition rather than substituting this one.

Run `python references/boundary_mutation_test.py -v` from this skill directory. Expect five passing tests: the baseline table, detected capacity-boundary mutant, a survivor killed by an additional behavior case, a finite report separating unexercised work, and a bounded equivalence check. The example's 1/2 assertion-strength numerator/denominator is not a global mutation score or mutation-engine run; no timeout or invalid-mutant execution is claimed.

## Guardrails

- Do not chase 100 percent mutation scores where risk does not justify cost.
- Do not perform destructive, paid, production, publishing, account-changing, or externally visible actions without explicit user confirmation.
- Do not expose secrets, private keys, tokens, cookies, private analytics, personal data, or confidential business data.
- If validation is impossible, state why and provide a concrete manual verification path.
