"""Local mutable-alias fixture. Python 3.10+; checker verification is separate."""
from collections.abc import Callable
from typing import TypeGuard
import unittest


def all_strings(values: tuple[object, ...]) -> TypeGuard[tuple[str, ...]]:
    return all(isinstance(value, str) for value in values)


def normalized_labels(values: list[object], after_validation: Callable[[], None]) -> tuple[str, ...] | None:
    snapshot = tuple(values)
    if not all_strings(snapshot):
        return None
    after_validation()
    return tuple(value.strip() for value in snapshot)


class NarrowingSnapshotTests(unittest.TestCase):
    def test_alias_mutation_does_not_invalidate_snapshot(self):
        values: list[object] = [" Alpha ", " Beta "]

        def mutate_alias():
            values[0] = 123

        self.assertEqual(normalized_labels(values, mutate_alias), ("Alpha", "Beta"))
        self.assertEqual(values[0], 123)

    def test_invalid_input_rejected_before_callback(self):
        called = []
        self.assertIsNone(normalized_labels(["Alpha", 123], lambda: called.append(True)))
        self.assertEqual(called, [])


if __name__ == "__main__":
    unittest.main()
