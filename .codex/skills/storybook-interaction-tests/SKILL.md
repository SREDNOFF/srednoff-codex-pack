---
name: storybook-interaction-tests
description: "Use this skill for Storybook play functions, interaction tests, component states, accessibility checks."
---

# Storybook Interaction Tests

## Task Decisions

1. Exercise component play states with realistic providers, focus and async data boundaries.
2. Assert user-visible outcomes and inspect visual states; isolated stories do not validate full-page integration.

Use this skill for Web Design tasks focused on Storybook play functions, interaction tests, component states, accessibility checks.

## Controlled-state proof

When a component receives its value from a parent, use a story with a realistic local state owner (or the installed Storybook args mechanism). In an isolated checkbox story, activate the unchecked control, verify the expected change callback and the updated accessible checked state, then toggle it back. A callback spy alone must not pass if the displayed state remains unchanged. This proves story integration, not the full application's state management. See [Storybook args](https://storybook.js.org/docs/writing-stories/args#setting-args-from-within-a-story).

From this skill's directory, using Node.js 20+, run `node --test references/controlled_state_model.test.cjs` (two pure state-model checks, not a component/Storybook/browser run).

## Guardrails

- Do not add stories that cannot run in CI or local review.
- Do not perform destructive, paid, production, publishing, account-changing, or externally visible actions without explicit user confirmation.
- Do not expose secrets, private keys, tokens, cookies, private analytics, personal data, or confidential business data.
- If validation is impossible, state why and provide a concrete manual verification path.
