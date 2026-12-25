"""Sequential local SQLite idempotency example; not a concurrent service or network test."""
import sqlite3
import unittest


class ContentConflict(Exception):
    pass


class SimulatedFailure(Exception):
    pass


def submit(db, key, quantity, *, interruption=None):
    with db:
        prior = db.execute("SELECT quantity, order_id FROM receipts WHERE key=?", (key,)).fetchone()
        if prior is not None:
            if prior[0] != quantity:
                raise ContentConflict(key)
            return prior[1], prior[0]
        order_id = db.execute("INSERT INTO orders(quantity) VALUES (?)", (quantity,)).lastrowid
        if interruption == "before-receipt":
            raise SimulatedFailure("before receipt commit")
        db.execute("INSERT INTO receipts VALUES (?, ?, ?)", (key, quantity, order_id))
    if interruption == "after-commit":
        raise SimulatedFailure("lost response")
    return order_id, quantity


class IdempotencyContract(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE orders(order_id INTEGER PRIMARY KEY, quantity INTEGER NOT NULL);
            CREATE TABLE receipts(key TEXT PRIMARY KEY, quantity INTEGER NOT NULL, order_id INTEGER NOT NULL);
        """)

    def state(self):
        return (self.db.execute("SELECT order_id, quantity FROM orders ORDER BY order_id").fetchall(),
                self.db.execute("SELECT key, quantity, order_id FROM receipts ORDER BY key").fetchall())

    def test_committed_lost_response_replays_original_receipt_and_conflicts(self):
        with self.assertRaisesRegex(SimulatedFailure, "lost response"):
            submit(self.db, "K", 7, interruption="after-commit")
        self.assertEqual(self.state(), ([(1, 7)], [("K", 7, 1)]))
        self.assertEqual(submit(self.db, "K", 7), (1, 7))
        with self.assertRaises(ContentConflict):
            submit(self.db, "K", 9)
        self.assertEqual(self.state(), ([(1, 7)], [("K", 7, 1)]))

    def test_failure_after_write_before_receipt_rolls_back_both(self):
        with self.assertRaisesRegex(SimulatedFailure, "before receipt commit"):
            submit(self.db, "K", 7, interruption="before-receipt")
        self.assertEqual(self.state(), ([], []))
        receipt = submit(self.db, "K", 7)
        self.assertEqual(receipt, (1, 7))
        self.assertEqual(self.state(), ([(1, 7)], [("K", 7, 1)]))

    def test_split_commit_negative_control_leaves_duplicate_effect(self):
        # A non-atomic implementation can commit the effect and lose the receipt.
        with self.db:
            self.db.execute("INSERT INTO orders(quantity) VALUES (7)")
        self.assertEqual(self.state(), ([(1, 7)], []))
        self.assertEqual(submit(self.db, "K", 7), (2, 7))
        self.assertEqual(self.state(), ([(1, 7), (2, 7)], [("K", 7, 2)]))
        self.assertNotEqual(len(self.state()[0]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
