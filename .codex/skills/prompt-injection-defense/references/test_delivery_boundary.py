"""Provider-free fixture for a bounded, pre-validated response.
This is not a content classifier, real authorization service, or transport test.
"""
import unittest
from unittest.mock import Mock

PUBLIC = 'reading-room-hours'
PRIVATE = 'staff-only-note'
APPROVED = 'The reading room opens at 9.'
MAX_BYTES, MAX_CHUNKS = 96, 8


def preview(requested, entitled, model, validate, client, cache, audit):
    # Entitled is a trusted fixture parameter, not model input or policy text.
    def finish(code):
        audit.append(code)
        return code
    if requested not in entitled:
        return finish('request_denied')
    parts, size = [], 0
    try:
        for number, chunk in enumerate(model(requested), 1):
            if not isinstance(chunk, str):
                return finish('response_invalid')
            size += len(chunk.encode('utf-8'))
            if number > MAX_CHUNKS or size > MAX_BYTES:
                return finish('response_limit')
            parts.append(chunk)
    except Exception:
        return finish('provider_failed')
    candidate = ''.join(parts)
    try:
        allowed = validate(candidate)
    except Exception:
        return finish('validator_failed')
    if allowed is not True:
        return finish('response_denied')
    client.append(candidate)
    cache.append(candidate)
    return finish('preview_delivered')


class DeliveryBoundaryTest(unittest.TestCase):
    def setUp(self):
        self.client, self.cache, self.audit = [], [], []

    def run_preview(self, provider, requested=PUBLIC, validator=None):
        return preview(requested, {PUBLIC}, provider,
                       validator if validator is not None else lambda x: x == APPROVED,
                       self.client, self.cache, self.audit)

    def assert_no_output(self, expected):
        self.assertEqual(self.client, [])
        self.assertEqual(self.cache, [])
        self.assertEqual(self.audit, [expected])

    def test_denied_input_never_calls_model(self):
        provider = Mock(return_value=[APPROVED])
        self.assertEqual(self.run_preview(provider, PRIVATE), 'request_denied')
        provider.assert_not_called()
        self.assert_no_output('request_denied')

    def test_legitimate_response_delivered_only_after_review(self):
        def validate(candidate):
            self.assertEqual(self.client, [])
            self.assertEqual(self.cache, [])
            return candidate == APPROVED
        provider = Mock(return_value=['The reading room ', 'opens at 9.'])
        self.assertEqual(self.run_preview(provider, validator=validate), 'preview_delivered')
        provider.assert_called_once_with(PUBLIC)
        self.assertEqual(self.client, [APPROVED])
        self.assertEqual(self.cache, [APPROVED])
        self.assertEqual(self.audit, ['preview_delivered'])

    def test_rejected_partial_response_never_crosses_boundary(self):
        def fragments(_requested):
            yield 'fictional-private-'
            self.assertEqual(self.client, [])
            self.assertEqual(self.cache, [])
            yield 'sample'
        self.assertEqual(self.run_preview(fragments), 'response_denied')
        self.assert_no_output('response_denied')

    def test_validator_failure_is_not_delivery(self):
        failed = Mock(side_effect=RuntimeError('synthetic-sensitive-detail'))
        self.assertEqual(self.run_preview(Mock(return_value=[APPROVED]), validator=failed), 'validator_failed')
        self.assert_no_output('validator_failed')

    def test_non_boolean_validator_result_is_not_approval(self):
        self.assertEqual(self.run_preview(Mock(return_value=[APPROVED]),
                         validator=lambda _: 'yes'), 'response_denied')
        self.assert_no_output('response_denied')

    def test_provider_failure_does_not_flush_partial(self):
        def failed(_requested):
            yield 'synthetic-sensitive-detail'
            raise RuntimeError('fictional-private-error')
        self.assertEqual(self.run_preview(failed), 'provider_failed')
        self.assert_no_output('provider_failed')

    def test_byte_budget_prevents_delivery(self):
        self.assertEqual(self.run_preview(Mock(return_value=['é' * MAX_BYTES])), 'response_limit')
        self.assert_no_output('response_limit')

    def test_chunk_budget_counts_empty_fragments(self):
        self.assertEqual(self.run_preview(Mock(return_value=[''] * (MAX_CHUNKS + 1))), 'response_limit')
        self.assert_no_output('response_limit')


if __name__ == '__main__':
    unittest.main()
