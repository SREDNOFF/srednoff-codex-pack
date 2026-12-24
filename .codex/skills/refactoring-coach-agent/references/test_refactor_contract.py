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


def checkout(price_function, quantity, events):
    total = price_function(quantity)
    events.append(("quoted", total))
    events.append(("accepted", quantity))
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
            old_result = observe(lambda q: checkout(old_price, q, old_events), quantity)
            new_result = observe(lambda q: checkout(refactored_price, q, new_events), quantity)
            self.assertEqual(new_result, old_result)
            expected = [] if quantity < 0 else [("quoted", old_result[1]), ("accepted", quantity)]
            self.assertEqual(new_events, expected)
            self.assertEqual(old_events, expected)


if __name__ == "__main__":
    unittest.main()
