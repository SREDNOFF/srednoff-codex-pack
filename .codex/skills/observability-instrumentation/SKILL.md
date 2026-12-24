---
name: observability-instrumentation
description: "Use this skill for structured logs, metrics, traces, alerts, production diagnostics, privacy-safe telemetry."
---

# Observability Instrumentation

## Decisions

- Define actionable signals, service boundaries, correlation IDs, and failure budgets.
- Separate metrics/logs/traces; bound cardinality, sampling, overhead, and sensitive fields.

## Acceptance

Trigger a controlled failure and verify trace correlation and alert usefulness.

For in-flight counters, record start/end using the same stable attribute set and confirm balance returns to zero on success, error and cancellation. Check exported metric names, units and bounded dimensions with the real exporter in a local fixture; unique request IDs belong in traces, not metric labels. Verify duration units agree between instrumentation and dashboards. Exercise three synthetic requests (success, error, cancellation); expect a zero balance per route and no new metric series from unique IDs. See [OpenTelemetry metric conventions](https://opentelemetry.io/docs/specs/semconv/general/metrics/).

## Constraints

- Do not log secrets, tokens, cookies, private keys, or unnecessary PII.
