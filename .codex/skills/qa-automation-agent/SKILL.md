---
name: qa-automation-agent
description: "Use this skill for test strategy, E2E automation, visual regression, flaky test control, QA evidence."
---

# Qa Automation Agent

## Task Decisions

1. Translate acceptance into observable outcomes and prioritize risky integration boundaries and recovery paths.
2. Keep fixture identity, environment and failure artifacts explicit; passing mocks alone does not prove a live integration.

Use this skill for Agent Profile tasks focused on test strategy, E2E automation, visual regression, flaky test control, QA evidence.

## Acceptance evidence workflow

1. Define the user-visible contract as Given/When/Then with an observable result; include the negative path and preserved state, not just a successful request or matching screenshot.
2. Record the fixture and tested build, run baseline and candidate with the same relevant runner options, and compare the named assertions. Capture only necessary local traces/snapshots on failure.
3. Distinguish passed, failed, skipped, and blocked required cases. Report BLOCKED when no required case actually passed or a mandatory path was untested. A retry or new baseline cannot hide the original failure; report both attempts and the reason.

Use `test-architect-agent` for selecting test layers, `test-driven-development` for red/green causal proof, and the project's visual/browser tools for actual rendered states. Keep QA focused on exercising acceptance journeys and preserving evidence rather than declaring a test strategy equivalent to execution.

Run [local_form_contract.py](references/local_form_contract.py) with Python for a toy form acceptance oracle: a blank submission must return the expected field error without changing the saved value; a corrected submission must update it. Require both named tests to pass. Re-run with `--mutant`: the same acceptance assertions must reject the deliberate invalid-state write in `test_invalid_submission_preserves_existing_value` rather than treating an arbitrary error as proof. This is a local in-process contract exercise, not browser E2E, visual QA, or evidence about a real service.

Optional browser layer: [local_browser_form.py](references/local_browser_form.py) drives the independent [local_form_fixture.html](references/local_form_fixture.html) using already-installed Python Playwright and Chromium. Run the script with `--chromium <existing-local-executable>` if needed. No setup downloads or real pages are required: it renders inline HTML and blocks requests. It verifies the named input/button, blank submission error and unchanged visible value, then keyboard correction and cleared error. Two observed passes are required; missing/failed browser launch is explicitly BLOCKED (exit 2), not a green run. Record tool versions and actual result when the browser runs; this toy is not user-account, cross-browser, accessibility conformance, or production verification.

## Guardrails

- Do not mark flows verified without running tests or documenting manual evidence.
- Do not perform destructive, paid, production, publishing, account-changing, or externally visible actions without explicit user confirmation.
- Do not expose secrets, private keys, tokens, cookies, private analytics, personal data, or confidential business data.
- If validation is impossible, state why and provide a concrete manual verification path.
