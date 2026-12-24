"""Synthetic ascending keyset ordering oracle, no database or network required."""

import unittest


# The first page boundary splits three records sharing the same ordering timestamp.
ROWS = [(7, 3), (8, 4), (7, 1), (9, 6), (7, 2), (8, 5)]


def page(rows, cursor, size):
    ordered = sorted(rows)  # (timestamp, unique id)
    return [record for record in ordered if cursor is None or record > cursor][:size]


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


if __name__ == "__main__":
    unittest.main()
