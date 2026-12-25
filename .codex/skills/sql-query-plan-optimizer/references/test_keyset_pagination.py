"""Static ordering oracles using Python and in-memory SQLite, no external database."""

from contextlib import closing
import sqlite3
import unittest


# The first page boundary splits three records sharing the same ordering timestamp.
ROWS = [(7, 3), (8, 4), (7, 1), (9, 6), (7, 2), (8, 5)]

# These fixture IDs do not correlate with timestamps: ID-only ordering is not date ordering.
NONCORRELATED_ROWS = [(2, 50), (1, 30), (3, 10), (1, 20), (2, 40)]


def page(rows, cursor, size):
    ordered = sorted(rows)  # (timestamp, unique id)
    return [record for record in ordered if cursor is None or record > cursor][:size]


def recent_page(connection, cursor, size):
    """Mixed ordering: newest timestamp first, smallest ID first within a tie."""
    if cursor is None:
        return connection.execute(
            "SELECT ts, id FROM events ORDER BY ts DESC, id ASC LIMIT ?", (size,)
        ).fetchall()
    return connection.execute(
        "SELECT ts, id FROM events WHERE ts < ? OR (ts = ? AND id > ?) "
        "ORDER BY ts DESC, id ASC LIMIT ?", (cursor[0], cursor[0], cursor[1], size)
    ).fetchall()


class KeysetPaginationTests(unittest.TestCase):
    def test_composite_cursor_preserves_ties_and_reaches_empty_page(self):
        cursor = None
        seen = []
        pages = []
        for _ in range(len(ROWS) + 1):  # Bounded traversal: fail if the cursor does not advance.
            batch = page(ROWS, cursor, 2)
            pages.append(batch)
            if not batch:
                break
            previous = cursor
            cursor = batch[-1]
            if previous is not None:
                self.assertGreater(cursor, previous)
            seen.extend(batch)
        else:
            self.fail("pagination did not reach an empty page")
        self.assertEqual(pages, [[(7, 1), (7, 2)], [(7, 3), (8, 4)], [(8, 5), (9, 6)], []])
        self.assertEqual(seen, sorted(ROWS))
        self.assertEqual(len(set(seen)), len(ROWS))

    def test_timestamp_only_cursor_skips_equal_timestamp_record(self):
        first = page(ROWS, None, 2)
        cursor_timestamp = first[-1][0]
        wrong_next = [record for record in sorted(ROWS) if record[0] > cursor_timestamp][:2]
        self.assertNotIn((7, 3), wrong_next)
        self.assertIn((7, 3), page(ROWS, first[-1], 2))


    def test_mixed_sort_cursor_matches_both_ordering_directions(self):
        # The predicate must advance timestamp DESC and tie-breaker ID ASC.
        # Reversing both components skips some tied rows and can revisit earlier ones.
        with closing(sqlite3.connect(":memory:")) as connection:
            connection.execute("CREATE TABLE events (ts INTEGER NOT NULL, id INTEGER PRIMARY KEY)")
            connection.executemany("INSERT INTO events VALUES (?, ?)", ROWS)
            cursor = None
            pages = []
            for _ in range(len(ROWS) + 1):
                batch = recent_page(connection, cursor, 2)
                pages.append(batch)
                if not batch:
                    break
                next_cursor = batch[-1]
                if cursor is not None:
                    self.assertGreater((-next_cursor[0], next_cursor[1]), (-cursor[0], cursor[1]))
                cursor = next_cursor
            else:
                self.fail("pagination did not reach an empty page")
        self.assertEqual(pages, [[(9, 6), (8, 4)], [(8, 5), (7, 1)], [(7, 2), (7, 3)], []])

    def test_noncorrelated_ids_follow_timestamp_then_id(self):
        expected = [[(1, 20), (1, 30)], [(2, 40), (2, 50)], [(3, 10)], []]
        cursor = None
        for batch in expected:
            self.assertEqual(page(NONCORRELATED_ROWS, cursor, 2), batch)
            if batch:
                cursor = batch[-1]  # The independent expected page supplies the cursor.

    def test_mixed_order_is_independent_of_physical_tie_order(self):
        expected = [[(3, 10), (2, 40)], [(2, 50), (1, 20)], [(1, 30)], []]
        with closing(sqlite3.connect(":memory:")) as connection:
            # Opposite ID ordering in the primary storage key makes accidental
            # tie ordering observable. ID still has a separate unique constraint.
            connection.execute("CREATE TABLE events (ts INTEGER NOT NULL, id INTEGER NOT NULL UNIQUE, "
                               "PRIMARY KEY(ts DESC, id DESC)) WITHOUT ROWID")
            connection.executemany("INSERT INTO events VALUES (?, ?)", NONCORRELATED_ROWS)
            cursor = None
            for batch in expected:
                self.assertEqual(recent_page(connection, cursor, 2), batch)
                if batch:
                    cursor = batch[-1]


if __name__ == "__main__":
    unittest.main()
