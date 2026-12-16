---
name: api-contract-test-generator
description: "Use this skill for OpenAPI, JSON schema, typed clients, contract tests, compatibility assertions."
---

# API Contract Test Generator

## Task Decisions

1. Derive request/response cases from the pinned schema, including null versus missing, pagination, validation and compatibility boundaries.
2. Test both producer and consumer behavior; do not update golden snapshots simply to accept an unexpected API change.

Use this skill for Programming tasks focused on OpenAPI, JSON schema, typed clients, contract tests, compatibility assertions.

## Compatibility matrix

For ERP, CRM or seller imports, replay overlapping pages and a repeated
cursor before accepting a sync. Pin tenant, filter, stable order and key.
For [Bitrix24 deals](https://apidocs.bitrix24.com/api-reference/crm/deals/crm-deal-list.html)
pass the returned next as start. For 1C OData verify the published metadata,
key and supported paging options; for Ozon Seller check the exact operation
and version, not an assumed universal offset. Persist the checkpoint only
after durable writes. Replay [A,B],[B,C] after a crash: require three unique
keys per tenant; flag conflicting versions and stop on a non-advancing
continuation. Missing pages or access are not evidence of deletion.

Pin the old consumer, old/new producer, transport/schema version and expected wire outcomes. Run old-client/new-server before accepting an additive contract; inspect strict unknown-field and enum handling, positional or named arguments, defaults, required/optional distinctions and typed errors. Keep compile-time compatibility checks separate from runtime replay.

Include omitted, null, empty, false and zero as separate vectors unless the pinned contract intentionally equates them. When accepting extension fields, test collisions in both insertion orders: custom metadata must not replace authoritative values unless the API explicitly delegates ownership. Do not update a golden file until the changed behavior is approved.

## Guardrails

- Do not generate tests that assert stale or undocumented behavior as a contract.
- Do not perform destructive, paid, production, publishing, account-changing, or externally visible actions without explicit user confirmation.
- Do not expose secrets, private keys, tokens, cookies, private analytics, personal data, or confidential business data.
- If validation is impossible, state why and provide a concrete manual verification path.
