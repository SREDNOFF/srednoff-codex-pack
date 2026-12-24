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


if __name__ == "__main__":
    unittest.main()
