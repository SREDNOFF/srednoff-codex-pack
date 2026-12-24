"""Synthetic application retry controller, not an actual database isolation test."""

import unittest


class SerializationFailure(Exception):
    pass


class UnknownCommitOutcome(Exception):
    pass


def retry_decision(new_attempt, max_attempts):
    if max_attempts < 1:
        raise ValueError("positive attempt limit required")
    for attempt in range(max_attempts):
        try:
            return new_attempt()
        except SerializationFailure:
            if attempt + 1 == max_attempts:
                raise


class TransactionRetryTests(unittest.TestCase):
    def test_serialization_retry_reruns_the_read_and_decision(self):
        observed = []
        current_counts = iter([2, 1])

        def new_attempt():
            count = next(current_counts)  # Simulated fresh transaction snapshot.
            observed.append(count)
            if count > 1:
                raise SerializationFailure("simulated 40001")
            return "declined"  # New read proves the update no longer preserves the invariant.

        self.assertEqual(retry_decision(new_attempt, 2), "declined")
        self.assertEqual(observed, [2, 1])

    def test_attempt_budget_and_unknown_outcome(self):
        failures = []

        def always_conflicts():
            failures.append(1)
            raise SerializationFailure()

        with self.assertRaises(SerializationFailure):
            retry_decision(always_conflicts, 2)
        self.assertEqual(len(failures), 2)

        uncertain = []

        def commit_response_lost():
            uncertain.append(1)
            raise UnknownCommitOutcome()

        with self.assertRaises(UnknownCommitOutcome):
            retry_decision(commit_response_lost, 2)
        self.assertEqual(len(uncertain), 1)


if __name__ == "__main__":
    unittest.main()
