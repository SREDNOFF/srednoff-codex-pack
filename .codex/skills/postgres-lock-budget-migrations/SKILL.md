---
name: postgres-lock-budget-migrations
description: "Plan PostgreSQL schema or index changes with explicit lock, transaction and rollback budgets."
---

# Postgres Lock Budget Migrations

## Decisions And Evidence

1. Inspect relation size, blockers, target PostgreSQL version and deployment traffic before choosing an operation.
2. Test lock timeout, interrupted concurrent index creation and invalid-index cleanup in a representative disposable database.

## Acceptance rehearsal

Record the target server major version, relation size estimate, lock mode, timeout/deadline, transaction boundary and rollback owner for each statement. In a disposable PostgreSQL instance only, have session A hold a transaction lock on a fixture table; session B attempts the relevant DDL with a short `lock_timeout`. Verify the expected lock-timeout failure (SQLSTATE `55P03` when applicable), roll back the failed transaction, release A and confirm progress in a fresh transaction. Validate the final schema separately from statement completion.

For `CREATE INDEX CONCURRENTLY`, check the version-specific transaction restrictions and rehearse interruption on a scratch index. Inspect `pg_index.indisvalid`/`indisready` before claiming the index is usable; interruption does not universally imply the same catalog state. Document recovery of only the named scratch artifact and never infer cleanup permission for shared objects. Check for invalid indexes after restart, then rerun the migration rehearsal with the original lock budget. If no representative PostgreSQL engine is available, mark lock/concurrent-index verification blocked; an in-memory simulation or static SQL review is not database evidence.

Use the local [two-session lock rehearsal](references/lock-rehearsal.md) for a reproducible scratch-table DDL example. Run only on a fresh disposable PostgreSQL instance; record the actual server version, SQLSTATE and schema outcome. The example is not an assertion that it has been run in the current environment.

## Boundary

Production execution and destructive cleanup require explicit approval; concurrent index operations have transaction restrictions.

## Source

[Current primary reference](https://www.postgresql.org/docs/current/sql-createindex.html). Check the installed version and current contract before execution.
