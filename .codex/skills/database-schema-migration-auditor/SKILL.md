---
name: database-schema-migration-auditor
description: "Review a database migration for data loss, lock duration, backward compatibility, backfill behavior, and rollback feasibility."
---

# Database Schema Migration Auditor
Read the migration and its callers; identify affected tables, current versions, data volume, and concurrent writers.
## Decisions
- Prefer expand/migrate/contract sequencing for rolling deployments.
- Review generated drops/renames manually. Estimate locks and isolate long backfills from schema changes.
- Do not rewrite a migration already applied to shared environments.
## Acceptance
Rehearse against a scratch database with realistic constraints; test upgrade and rollback where reversible. Report irreversibility, lock assumptions, and untested production volume.


Rehearse mixed application versions against the expanded schema. Interleave a paused backfill read with a concurrent application write; resuming the backfill must preserve the newer committed value. Restart after a committed batch and prove the same final state. Drop obsolete columns only after all older readers/writers are retired and the rollback window has closed. Use a disposable database; for example, a backfill reads 7, a newer write changes it to 9, and the final new column must still hold 9 after restart. See [transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html).
