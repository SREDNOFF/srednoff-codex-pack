"""Local synthetic UTF-8/CSV boundary and round-trip checks; no external I/O."""

import codecs
import csv
import io
import unittest


SOURCE = 'id,quantity,note\n0012,0,"Ёж🍐\nхвост"\n9007199254740993,3,"a,b"\n'


class StreamedTextFixture(unittest.TestCase):
    def test_whole_and_chunked_decoding_preserve_round_trip_records(self):
        decoder = codecs.getincrementaldecoder("utf-8")("strict")
        text = "".join(decoder.decode(bytes([byte])) for byte in SOURCE.encode())
        text += decoder.decode(b"", final=True)
        self.assertEqual(text, SOURCE)
        expected = [
            {"id": "0012", "quantity": "0", "note": "Ёж🍐\nхвост"},
            {"id": "9007199254740993", "quantity": "3", "note": "a,b"},
        ]
        fields = ["id", "quantity", "note"]
        for decoded in (SOURCE.encode("utf-8").decode("utf-8"), text):
            reader = csv.DictReader(io.StringIO(decoded, newline=""))
            self.assertEqual(reader.fieldnames, fields)
            rows = list(reader)
            self.assertEqual(rows, expected)
            # Use a real CSV writer rather than comparing decoder strings alone.
            exported = io.StringIO(newline="")
            writer = csv.DictWriter(exported, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
            persisted = exported.getvalue().encode("utf-8")
            reimported = csv.DictReader(io.StringIO(persisted.decode("utf-8"), newline=""))
            self.assertEqual(reimported.fieldnames, fields)
            self.assertEqual(list(reimported), expected)

    def test_truncated_eof_is_not_complete(self):
        decoder = codecs.getincrementaldecoder("utf-8")("strict")
        decoder.decode("🍐".encode()[:-1])
        with self.assertRaises(UnicodeDecodeError):
            decoder.decode(b"", final=True)

    def test_independent_chunk_decoder_fails_negative_control(self):
        with self.assertRaises(UnicodeDecodeError):
            "".join(bytes([byte]).decode("utf-8") for byte in SOURCE.encode())


if __name__ == "__main__":
    unittest.main()
