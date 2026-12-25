---
name: data-import-export-pipeline
description: "Use this skill for CSV/XLSX/JSON import/export, validation, preview, dedupe, rollback, audit logs."
---

# Data Import Export Pipeline

## Task Decisions

1. Define schema, encoding, locale, identifiers and row-level validation before committing imported records.
2. Preview errors and deduplication, test resumability and formula injection, and make partial success distinguishable from a complete import.

Use this skill for Programming tasks focused on CSV/XLSX/JSON import/export, validation, preview, dedupe, rollback, audit logs.

## Preview consistency proof

Bind each approved preview to the input and normalized import-plan revision. If the input, schema, mapping or validation rules change before apply, require a fresh preview; resumed batches use the same validated plan or stop. In an isolated fixture, preview item A with quantity 7, replace the input with quantity 9, then assert applying the stale preview performs no durable writes. Verify a fresh preview separately before applying the new plan.

## Lossless field proof

Distinguish identifiers from quantities and preserve identifier text through import, storage and export. Exercise an isolated fixture with IDs `0012` and `9007199254740993`, a zero quantity, a quoted comma and a quoted multiline cell. Verify exactly two records, exact identifier text and cell values after round-trip; reject unsupported or lossy conversions rather than silently repairing them. Use the actual format parser and consumer contract; a CSV split or passing source-only type check is not round-trip evidence.

For streamed text imports, exercise the same Unicode fixture in whole-buffer and one-byte chunks; split a multibyte character and a quoted record across chunks. Preserve decoder/parser state through chunk boundaries and flush at EOF. Under a strict encoding contract, truncated final bytes must fail rather than report a complete import. See [Python incremental decoding](https://docs.python.org/3/library/codecs.html#incrementaldecoder-objects) and the [Encoding Standard](https://encoding.spec.whatwg.org/#interface-textdecoder).

From this skill's directory, run `python -B references/streamed_text_fixture.py` for three synthetic checks, including CSV export/re-import with exact record and field-text assertions for whole-buffer and one-byte decoding. The fixture buffers decoded text before parsing; it does not prove bounded-memory streaming, application persistence or a production import pipeline.

## Guardrails

- Do not bulk import, overwrite, or delete user data without explicit confirmation.
- Do not perform destructive, paid, production, publishing, account-changing, or externally visible actions without explicit user confirmation.
- Do not expose secrets, private keys, tokens, cookies, private analytics, personal data, or confidential business data.
- If validation is impossible, state why and provide a concrete manual verification path.
