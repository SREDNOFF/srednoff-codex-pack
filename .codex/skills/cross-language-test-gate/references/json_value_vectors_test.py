"""Bounded JSON semantics contract; independent expected vectors."""
import json
from pathlib import Path
import unittest


VECTORS = json.loads(Path(__file__).with_name("json_value_vectors.json").read_text(encoding="utf-8"))


EXPECTED_VECTOR_IDS = ("missing", "null", "false", "zero", "empty", "integer", "integral-decimal",
                       "integral-exponent", "negative-zero", "largest-safe-integer", "smallest-safe-integer",
                       "positive-overflow", "negative-overflow", "fraction", "array")


def classify(payload):
    if "value" not in payload:
        return {"kind": "missing"}
    value = payload["value"]
    if value is None:
        return {"kind": "null"}
    if (type(value) is int or (type(value) is float and value.is_integer())) and abs(value) <= 2**53 - 1:
        return {"kind": "integer", "value": int(value)}
    kinds = {bool: "boolean", str: "text"}
    kind = kinds.get(type(value))
    return {"kind": kind, "value": value} if kind else {"kind": "error", "code": "unsupported-value"}


def truthiness_mutant(payload):
    return classify({"value": payload.get("value") or None})


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


class JsonValueVectorTests(unittest.TestCase):
    def test_shared_contract(self):
        self.assertCountEqual([row["id"] for row in VECTORS], EXPECTED_VECTOR_IDS, "shared vector inventory changed")
        for vector in VECTORS:
            with self.subTest(vector=vector["id"]):
                self.assertEqual(canonical(classify(vector["input"])), canonical(vector["expected"]))

    def test_truthiness_mutant_rejected(self):
        vector = next(row for row in VECTORS if row["id"] == "zero")
        with self.assertRaises(AssertionError):
            self.assertEqual(canonical(truthiness_mutant(vector["input"])), canonical(vector["expected"]))


if __name__ == "__main__":
    unittest.main()
