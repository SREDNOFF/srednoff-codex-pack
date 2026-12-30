# Flyway upgrade evidence

Reconcile the repository's migration locations and configured history with the supported deployment sequence. Review validation before treating the target as migrated. A versioned migration that reached a permanent database is an immutable historical artifact; do not edit it or realign checksums merely to make validation green.

In a disposable target database, rehearse both creation at the new version and the supported upgrade path with representative synthetic historical records. Record which migrations ran, check schema and application invariants, and repeat to verify no unintended additional migration or mutation. Use the existing database-schema-migration-auditor and postgres-lock-budget-migrations for lock, nontransactional DDL, backfill, rollback-window and mixed-version reasoning.

A shared-environment history repair, cleanup or real migration is not authorized by an ordinary review. The evidence from a fresh database is not a substitute for the historical upgrade.

Primary references for the installed Flyway version: [validation](https://documentation.red-gate.com/flyway/reference/commands/validate), [versioned migrations](https://documentation.red-gate.com/flyway/flyway-concepts/migrations/versioned-migrations), [repair semantics](https://documentation.red-gate.com/flyway/reference/commands/repair).
