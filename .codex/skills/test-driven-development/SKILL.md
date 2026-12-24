---
name: test-driven-development
description: "Use this skill for unit tests, regression tests, red-green-refactor workflow, testable design."
---

# Test Driven Development

## Decisions

- Start with an observable failure or requirement and a test that discriminates correct behavior.
- Keep tests independent of implementation structure; use the existing test framework and smallest useful scope.

## Acceptance

Demonstrate red/green and run neighboring regressions after the change.

## Regression proof

Run the same behavioral assertion on the original and patched revisions with equivalent fixtures and runner options. Record the exact failing case and expected/observed result. A compiler error, missing dependency, unrelated timeout, removed case or new skip is not valid red-green proof. If a clean baseline cannot be reconstructed, state which causal evidence substitutes for it.

Where the runner exports JUnit, run `python scripts/engineering_evidence.py compare-junit baseline.xml patched.xml` from the Srednoff OS package. Require the target test in the recovered list and disclose any unaffected pre-existing skips. Treat the comparison as artifact analysis, not execution attestation.

If the patched report has zero observed passes, the comparison is BLOCKED even if every skip also existed on the baseline. A green report without the target in `recovered` is not proof of the regression fix. A test added only to the patched revision must also be exercised against the original behavior with the same oracle; do not treat an import or setup error as the intended red result.

Local executable exercise: run [local_red_green.py](references/local_red_green.py) first with `--baseline`, then without that flag. Both runs use the same two independent expected values. The intentional baseline must fail `test_mixed_case_label` while `test_lowercase_label` passes; the corrected run must pass both with no skips. Verify the named failure and both counts, not simply two different exit codes. This toy demonstrates the test method, not proof about a project's production code.

## Fresh verification

Use [Superpowers verification-before-completion](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/verification-before-completion/SKILL.md) as a completion cross-check: identify the exact check that establishes the claim, run it on the current state, read the exit status and failure/skip counts, and narrow the claim if the check does not cover it. Prior success is stale after altering the exercised path.

For Go, consult [Samber's testing playbook](https://github.com/samber/cc-skills-golang/blob/d68d80aec298e1b74b37c2a472c002b5217248b3/skills/golang-testing/SKILL.md) selectively. When using table-driven parallel subtests, verify that each asserts its own case and that mutable fixtures are not shared. Only use synctest on an appropriate Go version, and prefer already-configured leak and race checks over adding a new dependency.

## Constraints

- Do not add brittle tests that only assert implementation details.

For flakes and async ordering, use the local [condition-based regression
guide](references/condition-based-regressions.md), adapted from
[Superpowers' waiting methodology](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/condition-based-waiting.md).
