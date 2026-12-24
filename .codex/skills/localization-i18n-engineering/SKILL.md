---
name: localization-i18n-engineering
description: "Use this skill for i18n architecture, locale routing, ICU messages, formatting, translation QA."
---

# Localization i18n Engineering

## Task Decisions

1. Define locale routing/fallback, translation keys and ICU plural/select behavior without concatenating translated fragments.
2. Test extraction, missing-key behavior, text expansion, RTL and timezone/currency formatting.

Use this skill for Programming tasks focused on i18n architecture, locale routing, ICU messages, formatting, translation QA.

## Local-time proof

Distinguish an instant, a calendar date and a local wall time. For time entry or conversion, use the configured time zone and define how repeated and nonexistent local times are rejected or disambiguated. Test `2024-11-03 01:30` in `America/New_York`: the two occurrences map to `05:30Z` and `06:30Z`; they must not be collapsed into one instant. Test `2024-03-10 02:30` in the same zone against the documented gap policy. Verify the round trip in the installed runtime and time-zone data, not just the displayed label. See [Python zoneinfo](https://docs.python.org/3/library/zoneinfo.html#using-zoneinfo) and [PEP 495](https://peps.python.org/pep-0495/).

From this skill's directory, run `python -B references/local_time_fixture.py` (two synthetic checks; skips if IANA time-zone data is unavailable). This does not test the application's disambiguation policy.

## Guardrails

- Do not concatenate translated strings in ways that break grammar or RTL.
- Do not perform destructive, paid, production, publishing, account-changing, or externally visible actions without explicit user confirmation.
- Do not expose secrets, private keys, tokens, cookies, private analytics, personal data, or confidential business data.
- If validation is impossible, state why and provide a concrete manual verification path.
