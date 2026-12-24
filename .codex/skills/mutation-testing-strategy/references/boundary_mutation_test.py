"""Offline boundary assertion and a deliberately faulty ordinary variant."""
import unittest


def accepts(used, capacity):
    return used <= capacity


def strict_mutant(used, capacity):
    return used < capacity


def accepts_seven_mutant(used, capacity):
    return accepts(used, capacity) or used == 7


def equivalent_candidate(used, capacity):
    return not used > capacity


# Independent requirement examples, not outputs calculated by accepts().
CASES = ((2, 3, True), (3, 3, True), (4, 3, False))
ADDED_CASE = (7, 3, False)


def outcome(implementation, cases):
    """Classify only executed ordinary assertions; no engine statuses implied."""
    if not cases:
        return "unexercised"
    return "killed" if any(implementation(u, c) is not e for u, c, e in cases) else "survived"


class BoundaryMutationTests(unittest.TestCase):
    def test_baseline_acceptance_table(self):
        for used, capacity, expected in CASES:
            with self.subTest(used=used, capacity=capacity):
                self.assertIs(accepts(used, capacity), expected)

    def test_negative_control_detected_at_capacity(self):
        used, capacity, expected = CASES[1]
        with self.assertRaises(AssertionError):
            self.assertIs(strict_mutant(used, capacity), expected)

    def test_survivor_detected_by_additional_behavior_case(self):
        self.assertEqual(outcome(accepts_seven_mutant, CASES), "survived")
        used, capacity, expected = ADDED_CASE
        self.assertIs(accepts(used, capacity), expected)
        with self.assertRaises(AssertionError):
            self.assertIs(accepts_seven_mutant(used, capacity), expected)
        self.assertEqual(outcome(accepts_seven_mutant, CASES + (ADDED_CASE,)), "killed")

    def test_report_counts_exercised_and_unexercised_separately(self):
        calls = []

        def untouched(used, capacity):
            calls.append((used, capacity))
            return False

        statuses = [outcome(strict_mutant, CASES),
                    outcome(accepts_seven_mutant, CASES),
                    outcome(untouched, ())]
        self.assertEqual(statuses, ["killed", "survived", "unexercised"])
        self.assertEqual(calls, [])
        killed = statuses.count("killed")
        denominator = killed + statuses.count("survived")
        self.assertEqual((killed, denominator), (1, 2))
        self.assertEqual(statuses.count("unexercised"), 1)

    def test_candidate_equivalence_only_on_explicit_finite_domain(self):
        # Contract grid for used/capacity in [0, 3], not a global proof.
        expected_grid = ((True, True, True, True),
                         (False, True, True, True),
                         (False, False, True, True),
                         (False, False, False, True))
        for used, row in enumerate(expected_grid):
            for capacity, expected in enumerate(row):
                with self.subTest(used=used, capacity=capacity):
                    self.assertIs(accepts(used, capacity), expected)
                    self.assertIs(equivalent_candidate(used, capacity), expected)


if __name__ == "__main__":
    unittest.main()
