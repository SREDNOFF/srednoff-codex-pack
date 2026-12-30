"""Synthetic, provider-free test of a model-output acceptance boundary.

This is not a general JSON Schema validator or a provider contract test.
The fictional library's stock count is an authoritative input; a candidate
model answer cannot change it or introduce an unapproved evidence reference.
"""

import json
import unittest

MAX_BYTES = 1024
EXPECTED_FIELDS = {"item", "count", "evidence"}
KNOWN_ITEM = "library-card-7"
KNOWN_EVIDENCE = "fixture-record-3"
KNOWN_COUNT = 12


class InvalidCandidate(ValueError):
    """Stable error code, deliberately excluding the rejected content."""


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise InvalidCandidate("duplicate_key")
        obj[key] = value
    return obj


def _invalid_constant(_value):
    raise InvalidCandidate("nonfinite_number")


def accept_candidate(body):
    """Return the checked value; callers must separately handle tool/LLM refusal and failure."""
    if not isinstance(body, str):
        raise InvalidCandidate("invalid_text")
    try:
        byte_count = len(body.encode("utf-8"))
    except UnicodeEncodeError:
        raise InvalidCandidate("invalid_text") from None
    if byte_count > MAX_BYTES:
        raise InvalidCandidate("too_large")
    try:
        obj = json.loads(body, object_pairs_hook=_unique_object,
                         parse_constant=_invalid_constant)
    except InvalidCandidate:
        raise
    except (ValueError, RecursionError):
        raise InvalidCandidate("invalid_json") from None
    if not isinstance(obj, dict) or set(obj) != EXPECTED_FIELDS:
        raise InvalidCandidate("invalid_shape")
    if not isinstance(obj["item"], str) or not isinstance(obj["evidence"], str):
        raise InvalidCandidate("invalid_type")
    if type(obj["count"]) is not int or not 0 <= obj["count"] <= 1000:
        raise InvalidCandidate("invalid_count")
    if obj["item"] != KNOWN_ITEM or obj["evidence"] != KNOWN_EVIDENCE:
        raise InvalidCandidate("unverified_reference")
    if obj["count"] != KNOWN_COUNT:
        raise InvalidCandidate("contradictory_count")
    return obj


class StructuredOutputBoundaryTests(unittest.TestCase):
    good = '{"item":"library-card-7","count":12,"evidence":"fixture-record-3"}'

    def assert_rejected(self, body, expected):
        with self.assertRaises(InvalidCandidate) as result:
            accept_candidate(body)
        self.assertEqual(str(result.exception), expected)

    def test_exact_complete_object_is_accepted(self):
        self.assertEqual(accept_candidate(self.good), {
            "item": KNOWN_ITEM, "count": KNOWN_COUNT, "evidence": KNOWN_EVIDENCE,
        })

    def test_duplicate_keys_are_never_last_wins(self):
        self.assert_rejected(self.good.replace('"count":12', '"count":0,"count":12'),
                             "duplicate_key")

    def test_trailing_document_or_truncated_body_is_rejected(self):
        for malformed in (self.good + " {}", self.good[:-1]):
            with self.subTest(case=malformed):
                self.assert_rejected(malformed, "invalid_json")

    def test_numeric_type_is_not_coerced(self):
        for candidate in ('"12"', "true", "12.0", "-1", "null", "1001"):
            with self.subTest(case=candidate):
                self.assert_rejected(self.good.replace('"count":12', '"count":' + candidate),
                                     "invalid_count")

    def test_nonfinite_json_constants_are_rejected(self):
        for value in ("NaN", "Infinity", "-Infinity"):
            self.assert_rejected(self.good.replace('"count":12', '"count":' + value),
                                 "nonfinite_number")

    def test_extra_missing_or_non_object_shape_is_rejected(self):
        for body in (self.good[:-1] + ',"debug":true}', '{"count":12}', '[]', 'null'):
            self.assert_rejected(body, "invalid_shape")

    def test_exact_shape_does_not_prove_truth_or_source_access(self):
        self.assert_rejected(self.good.replace(KNOWN_EVIDENCE, "unverified-record"),
                             "unverified_reference")
        self.assert_rejected(self.good.replace('"count":12', '"count":13'),
                             "contradictory_count")

    def test_response_byte_limit_precedes_parsing(self):
        self.assert_rejected(" " * MAX_BYTES + self.good, "too_large")
        self.assert_rejected("☀" * MAX_BYTES, "too_large")


if __name__ == "__main__":
    unittest.main()
