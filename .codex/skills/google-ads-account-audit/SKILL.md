---
name: google-ads-account-audit
description: "Use this skill for Google Ads account structure, campaigns, keywords, conversion data, waste analysis."
---

# Google Ads Account Audit

## Decisions

- Confirm account scope, currency, date windows, conversion definitions, and reporting lag.
- Reconcile spend, search terms, campaign type, tracking quality, and landing-page fit before recommendations.

## Acceptance

Read-only by default. For [account diagnostics](https://github.com/google/skills/blob/1314e65b4119ad08930ea759af5df8dfb25b13b8/skills/ads/google-ads-api-account-diagnostics/SKILL.md)
use [the offline GAQL planner](scripts/periods.py) with a scoped local fixture.
Never infer the target from a manager login or choose the first accessible
account. Confirm the client, account time zone and two closed comparable
windows. Keep cost separate from conversion-action segmentation. Check fields
against the target API version before any authorized query. Compare cost in
account units (micros / 1,000,000), conversions and tracking changes; report
missing coverage and undefined ratios, not invented zeros. No credentials,
connections, exports or mutations are needed for a fixture.


Produce evidence-linked findings with priorities and draft changes; distinguish missing reports from zeros.

## Constraints

- Do not change budgets, bids, or live campaigns without explicit confirmation.
