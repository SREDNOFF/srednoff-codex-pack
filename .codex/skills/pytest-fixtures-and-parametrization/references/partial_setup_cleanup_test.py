"""Local setup failure and cleanup lifetime, without a pytest dependency."""
from contextlib import contextmanager
import unittest


@contextmanager
def first_resource(active):
    active.append("first")
    try:
        yield
    finally:
        active.remove("first")


def second_setup():
    raise RuntimeError("synthetic second acquisition fails")


def leaky_setup_mutant(active):
    active.append("first")
    second_setup()  # No cleanup is registered if this step raises.


class PartialSetupCleanupTests(unittest.TestCase):
    def test_prior_acquisition_is_released_after_later_failure(self):
        active = []
        with self.assertRaisesRegex(RuntimeError, "second acquisition"):
            with first_resource(active):
                self.assertEqual(active, ["first"])
                second_setup()
        self.assertEqual(active, [])

    def test_negative_control_leak_is_detected(self):
        active = []
        with self.assertRaisesRegex(RuntimeError, "second acquisition"):
            leaky_setup_mutant(active)
        with self.assertRaises(AssertionError):
            self.assertEqual(active, [])


if __name__ == "__main__":
    unittest.main()
