# PostgreSQL lock budget: isolated two-session rehearsal

This example exercises a table-level lock and a short DDL timeout. It requires two sessions connected to the same **fresh disposable database**; do not use a shared or production database. Check the installed server's [explicit-locking reference](https://www.postgresql.org/docs/current/explicit-locking.html) and [lock_timeout setting](https://www.postgresql.org/docs/current/runtime-config-client.html#GUC-LOCK-TIMEOUT) for the corresponding major version.

1. In session A, record `SHOW server_version;`, then create and commit a fixture table. With autocommit on:

   ```sql
   CREATE TABLE migration_lock_fixture (id integer PRIMARY KEY);
   INSERT INTO migration_lock_fixture VALUES (1);
   BEGIN;
   LOCK TABLE migration_lock_fixture IN ACCESS SHARE MODE;
   ```

2. Keep A open. In session B, begin a transaction and attempt a schema change:

   ```sql
   BEGIN;
   SET LOCAL lock_timeout = '100ms';
   ALTER TABLE migration_lock_fixture ADD COLUMN label text;
   ```

   Expect `55P03` (`lock_not_available`) due to the lock timeout. Capture the actual SQLSTATE with the test client's error diagnostics. Roll B back; verify the timeout did not leave the column installed.

3. Commit A. Start a fresh B transaction, set the same local timeout, execute the ALTER again, and commit. Verify `SELECT id, label FROM migration_lock_fixture;` returns `(1, NULL)`. A failed attempt cannot be resumed within its aborted transaction.

This is a specific two-session oracle, not a representative-volume benchmark or an interrupted concurrent-index rehearsal. Leave the fixture inside its disposable database; no shared object cleanup is implied. If an engine is unavailable, report the lock check as blocked rather than passing it through static review.
