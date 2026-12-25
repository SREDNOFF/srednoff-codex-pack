"""Disposable SQLite example of an app-level revision predicate, not a PostgreSQL test."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


def backfill(connection, record_id, observed_value, observed_revision):
    with connection:
        result = connection.execute(
            "UPDATE items SET new_value=? WHERE id=? AND revision=? AND new_value IS NULL",
            (observed_value, record_id, observed_revision),
        )
    return result.rowcount


class BackfillRevisionTests(unittest.TestCase):
    def test_old_column_only_write_invalidates_stale_backfill(self):
        """A compatible older writer may advance the revision while new_value stays NULL."""
        with closing(sqlite3.connect(":memory:")) as connection:
            with connection:
                connection.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, old_value INTEGER, "
                                   "new_value INTEGER, revision INTEGER NOT NULL)")
                connection.execute("INSERT INTO items VALUES (1, 7, NULL, 1)")
            query = "SELECT old_value,new_value,revision FROM items WHERE id=1"
            observed = connection.execute("SELECT old_value,revision FROM items WHERE id=1").fetchone()
            with connection:
                connection.execute("UPDATE items SET old_value=9,revision=2 WHERE id=1")
            # NULL alone is insufficient: this stale read must not fill the new column with 7.
            self.assertEqual(backfill(connection, 1, *observed), 0)
            self.assertEqual(connection.execute(query).fetchone(), (9, None, 2))
            refreshed = connection.execute("SELECT old_value,revision FROM items WHERE id=1").fetchone()
            self.assertEqual(backfill(connection, 1, *refreshed), 1)
            self.assertEqual(connection.execute(query).fetchone(), (9, 9, 2))
            self.assertEqual(backfill(connection, 1, *refreshed), 0)

    def test_stale_backfill_and_restart_preserve_newer_application_write(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "backfill.sqlite3"
            with closing(sqlite3.connect(path)) as connection:
                connection.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, old_value INTEGER, "
                                   "new_value INTEGER, revision INTEGER NOT NULL)")
                connection.executemany("INSERT INTO items VALUES (?, ?, NULL, 1)", [(1, 7), (2, 4)])
                connection.commit()
                stale = connection.execute("SELECT old_value, revision FROM items WHERE id=1").fetchone()
                # The application commits a newer revision while the logical backfill is paused.
                with connection:
                    connection.execute("UPDATE items SET old_value=9,new_value=9,revision=2 WHERE id=1")
                self.assertEqual(backfill(connection, 1, *stale), 0)
                self.assertEqual(backfill(connection, 2, 4, 1), 1)
            # Reopen the persisted database from a fresh connection after the committed batch.
            with closing(sqlite3.connect(path)) as restarted:
                expected = [(1, 9, 2), (2, 4, 1)]
                query = "SELECT id,new_value,revision FROM items ORDER BY id"
                self.assertEqual(restarted.execute(query).fetchall(), expected)
                self.assertEqual(backfill(restarted, 1, *stale), 0)
                self.assertEqual(backfill(restarted, 2, 4, 1), 0)
                self.assertEqual(restarted.execute(query).fetchall(), expected)

    def test_zero_backfill_persists_and_replay_is_a_noop(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "zero.sqlite3"
            query = "SELECT id,old_value,new_value,revision FROM items ORDER BY id"
            with closing(sqlite3.connect(path)) as connection:
                with connection:
                    connection.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, old_value INTEGER, "
                                       "new_value INTEGER, revision INTEGER NOT NULL)")
                    # A zero needing backfill and a legitimate zero already populated.
                    connection.executemany("INSERT INTO items VALUES (?, ?, ?, ?)",
                                           [(1, 0, None, 1), (2, 0, 0, 2)])
                self.assertEqual(backfill(connection, 1, 0, 1), 1)
                self.assertEqual(backfill(connection, 2, 0, 2), 0)
            with closing(sqlite3.connect(path)) as restarted:
                expected = [(1, 0, 0, 1), (2, 0, 0, 2)]
                self.assertEqual(restarted.execute(query).fetchall(), expected)
                self.assertEqual(backfill(restarted, 1, 0, 1), 0)
                self.assertEqual(backfill(restarted, 2, 0, 2), 0)
                self.assertEqual(restarted.execute(query).fetchall(), expected)


if __name__ == "__main__":
    unittest.main()
