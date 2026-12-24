"""Finite exhaustive examples, an independent oracle and a replay case."""
from itertools import product
import unittest


def stable_unique(values):
    seen = set()
    result = []
    for value in values:
        if value not in seen:
            result.append(value)
            seen.add(value)
    return result


def oracle(values):
    # First occurrence index is independent of the production set algorithm.
    return [value for position, value in enumerate(values) if values.index(value) == position]


def dropped_last_mutant(values):
    return stable_unique(values)[:-1]


class StableUniquePropertyTests(unittest.TestCase):
    def test_finite_domain_matches_independent_oracle(self):
        for length in range(5):
            for values in product(("a", "b"), repeat=length):
                with self.subTest(values=values):
                    self.assertEqual(stable_unique(values), oracle(values))

    def test_permanent_replay_detects_dropped_distinct_item(self):
        values = ("a", "a", "b")
        expected = ["a", "b"]
        self.assertEqual(oracle(values), expected)
        self.assertEqual(stable_unique(values), expected)
        with self.assertRaises(AssertionError):
            self.assertEqual(dropped_last_mutant(values), expected)


if __name__ == "__main__":
    unittest.main()
