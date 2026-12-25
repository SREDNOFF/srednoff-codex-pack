---
name: sql-query-plan-optimizer
description: "Use this skill for SQL query plans, indexes, N+1s, pagination, transactions, performance bottlenecks."
---

# Sql Query Plan Optimizer

## Task Decisions

1. Capture the actual query, bound parameters, row estimates and representative execution plan.
2. Compare index/write cost and lock impact as well as latency; production EXPLAIN ANALYZE requires appropriate approval.

## PostgreSQL only ([Supabase](https://github.com/supabase/agent-skills/blob/c9be0e931b7930f7d02126d04774d904c381e7d7/skills/supabase-postgres-best-practices/SKILL.md))

For a selective, stable predicate, compare a partial index to the baseline on
disposable representative data. Example: `orders(id) WHERE status='pending'`
for pending orders sorted by id. Refresh statistics, compare EXPLAIN nodes,
ordered results and actual workload costs. Replay the application's prepared
query as well: a generic plan with `status=$1` may not imply the predicate.
Do not extrapolate literal plans or planner costs to latency. Record lock
timeout, abort threshold and rollback of only the new index before proposing DDL.

## Keyset pagination

Use a stable unique tie-breaker in the ordering and store every ordering value
in the cursor; a cursor containing only a repeated timestamp can skip rows.
Rehearse a static dataset where a page boundary splits equal timestamps. Require
the complete ordered sequence exactly once, including a final empty page. Include IDs that do not correlate with timestamps and physical storage/index tie order opposite to the required ordering; do not rely on an incidental row order.
Define cursor compatibility with filters and sort direction. For mixed ordering
such as `ORDER BY ts DESC, id ASC`, the after-cursor predicate is
`ts < ? OR (ts = ? AND id > ?)` for non-null ordering columns (SQLite notation:
bind the timestamp twice, then the ID; use the parameter syntax of your driver).
Using `<` for both columns can skip or repeat tied rows. Specify and test null
placement separately for nullable ordering keys. Test concurrent writes separately
according to the reader's consistency contract. See the [source note](references/keyset-sources.md).
Do not infer constant-time performance from the pattern alone; test representative
plans and workload measurements. Run `python references/test_keyset_pagination.py`
for an original stdlib-only ordering rehearsal using Python and in-memory SQLite,
not a PostgreSQL performance or isolation test.

## Guardrails

- Do not add indexes without considering write cost and migration impact.
- Do not perform destructive, paid, production, publishing, account-changing, or externally visible actions without explicit user confirmation.
- Do not expose secrets, private keys, tokens, cookies, private analytics, personal data, or confidential business data.
- If validation is impossible, state why and provide a concrete manual verification path.
