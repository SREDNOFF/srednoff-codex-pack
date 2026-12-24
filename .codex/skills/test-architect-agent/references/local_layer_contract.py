"""Separate a pure unit oracle from a deterministic in-process integration check."""
import unittest


def total(values):
    return sum(values)


def refresh_summary(fetch, keys, store):
    # Compute fully before publishing. The injectable fetch is a local boundary.
    values = [fetch(key) for key in keys]
    if any(type(value) is not int for value in values):
        raise ValueError("expected integer from local adapter")
    value = total(values)
    store["summary"] = value


class LocalLayerContract(unittest.TestCase):
    def test_pure_total_has_independent_expected_values(self):
        self.assertEqual(total([2, 0, 5]), 7)
        self.assertEqual(total([]), 0)

    def test_failed_fetch_does_not_publish_partial_summary(self):
        source = {"a": 2, "b": 5}
        store = {"summary": 9}
        visited = []

        def fail_second(key):
            visited.append(key)
            if key == "b":
                raise LookupError("synthetic dependency unavailable")
            return source[key]

        with self.assertRaisesRegex(LookupError, "synthetic dependency unavailable"):
            refresh_summary(fail_second, ["a", "b"], store)
        self.assertEqual(visited, ["a", "b"])
        self.assertEqual(store, {"summary": 9})
        refresh_summary(source.__getitem__, ["a", "b"], store)
        self.assertEqual(store, {"summary": 7})

    def test_adapter_shape_mismatch_is_not_hidden_by_happy_path_fake(self):
        store = {"summary": 9}
        source = {"a": 2, "b": True}
        # bool is an int subclass and would silently add 1 without the boundary contract.
        with self.assertRaisesRegex(ValueError, "expected integer from local adapter"):
            refresh_summary(source.__getitem__, ["a", "b"], store)
        self.assertEqual(store, {"summary": 9})


if __name__ == "__main__":
    unittest.main(verbosity=2)
