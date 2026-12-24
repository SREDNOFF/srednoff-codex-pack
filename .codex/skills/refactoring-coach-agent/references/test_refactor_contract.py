"""A small characterization/differential example using integer amounts."""

import unittest


def old_price(quantity):
    if quantity < 0:
        raise ValueError("negative quantity")
    if quantity >= 10:
        return quantity * 90
    return quantity * 100


def unit_price(quantity):
    if quantity < 0:
        raise ValueError("negative quantity")
    return 90 if quantity >= 10 else 100


def refactored_price(quantity):
    return unit_price(quantity) * quantity


def observe(function, quantity):
    try:
        return ("returned", function(quantity))
    except ValueError as exc:
        return ("raised", type(exc), str(exc))


def old_checkout(quantity, events):
    total = old_price(quantity)
    events.append(("quoted", total))
    events.append(("accepted", quantity))
    return total


def accept_quote(quantity, total, events):
    events.append(("quoted", total))
    events.append(("accepted", quantity))


def new_checkout(quantity, events):
    total = refactored_price(quantity)
    accept_quote(quantity, total, events)
    return total


class RefactorContractTests(unittest.TestCase):
    def test_characterization_and_differential(self):
        expected = {-1: ("raised", ValueError, "negative quantity"), 0: ("returned", 0),
                    1: ("returned", 100), 9: ("returned", 900), 10: ("returned", 900),
                    11: ("returned", 990)}
        for quantity, contract in expected.items():
            with self.subTest(quantity=quantity):
                self.assertEqual(observe(old_price, quantity), contract)
                self.assertEqual(observe(refactored_price, quantity), contract)

    def test_wrong_threshold_is_detected(self):
        def incorrect(quantity):
            return quantity * (90 if quantity > 10 else 100)
        self.assertNotEqual(observe(incorrect, 10), observe(old_price, 10))

    def test_return_and_observable_effect_order_are_both_preserved(self):
        for quantity in (-1, 0, 10):
            old_events, new_events = [], []
            old_result = observe(lambda q: old_checkout(q, old_events), quantity)
            new_result = observe(lambda q: new_checkout(q, new_events), quantity)
            self.assertEqual(new_result, old_result)
            expected = [] if quantity < 0 else [("quoted", old_result[1]), ("accepted", quantity)]
            self.assertEqual(new_events, expected)
            self.assertEqual(old_events, expected)


    def test_reordered_events_are_detected_even_when_return_is_equal(self):
        expected_events, reordered_events = [], []
        total = old_checkout(10, expected_events)
        changed_total = refactored_price(10)
        reordered_events.extend([("accepted", 10), ("quoted", changed_total)])
        self.assertEqual(changed_total, total)
        self.assertNotEqual(reordered_events, expected_events)


if __name__ == "__main__":
    unittest.main()
