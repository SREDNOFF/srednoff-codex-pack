"""Runnable, intentionally small red/green exercise using only Python stdlib."""
import argparse
import unittest


def baseline(label):
    return label.strip()


def fixed(label):
    return label.strip().casefold()


def suite(implementation):
    class LabelContract(unittest.TestCase):
        def test_mixed_case_label(self):
            self.assertEqual(implementation("  BLUE  "), "blue")

        def test_lowercase_label(self):
            self.assertEqual(implementation("  green  "), "green")

    return unittest.defaultTestLoader.loadTestsFromTestCase(LabelContract)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true", help="Exercise the intentional mixed-case defect")
    args = parser.parse_args()
    result = unittest.TextTestRunner(verbosity=2).run(suite(baseline if args.baseline else fixed))
    raise SystemExit(0 if result.wasSuccessful() and result.testsRun > len(result.skipped) else 1)
