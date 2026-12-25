"""Synthetic partial-batch retry and reconciliation contract; no external effects."""

import unittest


def retry_plan(outcomes, attempts, *, max_attempts, deadline_open):
    if not deadline_open:
        return []
    return [key for key, state in outcomes.items()
            if state == "retryable" and attempts[key] < max_attempts]


class PartialBatchTests(unittest.TestCase):
    def test_only_eligible_items_retry_and_unknown_requires_reconciliation(self):
        outcomes = {"A": "success", "B": "retryable", "C": "terminal", "D": "unknown"}
        attempts = dict.fromkeys(outcomes, 1)
        ledger = {"A": 1, "D": 1}  # D's durable write succeeded but the response was lost.
        retry = retry_plan(outcomes, attempts, max_attempts=2, deadline_open=True)
        self.assertEqual(retry, ["B"])
        for key in retry:
            ledger[key] = ledger.get(key, 0) + 1
            attempts[key] += 1
            outcomes[key] = "success"
        # Reconciliation reads the outcome ledger; it does not dispatch another write.
        if ledger.get("D"):
            outcomes["D"] = "success"
        self.assertEqual(ledger, {"A": 1, "B": 1, "D": 1})
        self.assertEqual(outcomes, {"A": "success", "B": "success", "C": "terminal", "D": "success"})
        self.assertEqual(retry_plan(outcomes, attempts, max_attempts=2, deadline_open=True), [])

    def test_exhausted_attempt_and_deadline_controls(self):
        self.assertEqual(retry_plan({"B": "retryable"}, {"B": 2}, max_attempts=2, deadline_open=True), [])
        self.assertEqual(retry_plan({"B": "retryable"}, {"B": 1}, max_attempts=2, deadline_open=False), [])

    def test_multiple_retryable_items_use_individual_budgets(self):
        # Distinguish all eligible items from the first eligible item, and
        # distinguish an individual budget from a shared batch counter.
        outcomes = {"A": "success", "B": "retryable", "C": "retryable",
                    "D": "unknown", "E": "retryable", "F": "terminal"}
        attempts = {"A": 1, "B": 2, "C": 3, "D": 1, "E": 1, "F": 1}
        self.assertCountEqual(retry_plan(outcomes, attempts, max_attempts=3, deadline_open=True), ["B", "E"])

    def test_retried_item_loses_ack_after_commit_and_keeps_original_key(self):
        outcomes = {"B": "retryable"}
        attempts = {"B": 1}
        key_by_item = {"B": "request-B-original"}
        dispatched, ledger = [], {}

        for item in retry_plan(outcomes, attempts, max_attempts=3, deadline_open=True):
            key = key_by_item[item]
            dispatched.append((item, key))
            attempts[item] += 1
            ledger[key] = ledger.get(key, 0) + 1  # Local stand-in for a durable effect.
            outcomes[item] = "unknown"  # Response was lost after the commit.

        self.assertEqual(retry_plan(outcomes, attempts, max_attempts=3, deadline_open=True), [])
        self.assertEqual(ledger[key_by_item["B"]], 1)
        # Reconcile the original request key before classifying its final outcome.
        outcomes["B"] = "success" if ledger.get(key_by_item["B"]) == 1 else "unknown"
        self.assertEqual(outcomes, {"B": "success"})
        self.assertEqual(dispatched, [("B", "request-B-original")])


if __name__ == "__main__":
    unittest.main()
