"""A deterministic local acceptance exercise; no browser, network or real account."""
import argparse
import unittest


def submit_label(form, store):
    label = form.get("label", "").strip()
    if not label:
        return {"status": "invalid", "field": "label"}
    store["label"] = label
    return {"status": "saved", "label": label}


def mutated_submit_label(form, store):
    # Deliberate toy defect: an invalid form must not alter stored state.
    store["label"] = form.get("label", "").strip()
    return submit_label(form, store)


def suite(submit):
    class LocalFormContract(unittest.TestCase):
        def setUp(self):
            self.store = {"label": "Original"}

        def test_invalid_submission_preserves_existing_value(self):
            before = self.store.copy()
            self.assertEqual(submit({"label": " "}, self.store), {"status": "invalid", "field": "label"})
            self.assertEqual(self.store, before)

        def test_corrected_submission_observably_saves_value(self):
            self.assertEqual(submit({"label": " "}, self.store)["status"], "invalid")
            self.assertEqual(submit({"label": " Revised "}, self.store), {"status": "saved", "label": "Revised"})
            self.assertEqual(self.store, {"label": "Revised"})

    return unittest.defaultTestLoader.loadTestsFromTestCase(LocalFormContract)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mutant", action="store_true", help="Exercise the intentional invalid-state defect")
    args = parser.parse_args()
    result = unittest.TextTestRunner(verbosity=2).run(suite(mutated_submit_label if args.mutant else submit_label))
    if not result.wasSuccessful():
        raise SystemExit(1)
    raise SystemExit(0 if result.testsRun == 2 and not result.skipped else 2)
