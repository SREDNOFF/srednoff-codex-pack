---
name: data-table-grid-ux
description: "Use this skill for tables, grids, filters, sorting, density, keyboard navigation, responsive behavior."
---

# Data Table Grid UX

## Task Decisions

1. Specify selection, sorting and filtering semantics across pagination and virtualized rows.
2. Test keyboard movement, accessible headers, empty/error states and stable column sizing with the largest expected cell values.

Use this skill for Web Design tasks focused on tables, grids, filters, sorting, density, keyboard navigation, responsive behavior.

## Selection identity proof

Keep selection and row actions attached to stable entity IDs, not the current visual index. In a synthetic fixture, select row A, then reorder [A, B] to [B, A]; verify selection still identifies A. Filter A out and change pages: honor the documented hidden-selection or clear-selection policy without transferring selection to B. For virtualized grids, scroll out and back and verify keyboard focus and selection remain consistent with that policy.

## Guardrails

- Do not make data tables unusable on narrow viewports or with keyboard only.
- Do not perform destructive, paid, production, publishing, account-changing, or externally visible actions without explicit user confirmation.
- Do not expose secrets, private keys, tokens, cookies, private analytics, personal data, or confidential business data.
- If validation is impossible, state why and provide a concrete manual verification path.
