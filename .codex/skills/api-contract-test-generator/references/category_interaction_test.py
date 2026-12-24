"""One independent consumer/provider contract; no network or server."""
import unittest


INTERACTION = {"request": {"category": "A"}, "expected_ids": ["A-1"]}


def state():
    return [{"id": "A-1", "category": "A"}, {"id": "B-1", "category": "B"}]


def consumer(transport, category):
    return transport({"category": category})["ids"]


def provider(request):
    return {"ids": [row["id"] for row in state() if row["category"] == request["category"]]}


def ignoring_filter_mutant(request):
    return {"ids": [row["id"] for row in state()]}


class CategoryInteractionTests(unittest.TestCase):
    def verify_provider(self, handler):
        self.assertEqual(handler(INTERACTION["request"])["ids"], INTERACTION["expected_ids"])

    def test_consumer_and_provider_agree_on_independent_interaction(self):
        def fake(request):
            self.assertEqual(request, INTERACTION["request"])
            return {"ids": list(INTERACTION["expected_ids"])}

        self.assertEqual(consumer(fake, "A"), INTERACTION["expected_ids"])
        self.verify_provider(provider)

    def test_provider_ignoring_filter_is_rejected(self):
        with self.assertRaises(AssertionError):
            self.verify_provider(ignoring_filter_mutant)


if __name__ == "__main__":
    unittest.main()
