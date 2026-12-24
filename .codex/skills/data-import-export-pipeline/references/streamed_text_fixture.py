"""Local synthetic UTF-8/CSV boundary checks; no application or external I/O."""

import codecs
import csv
import io
import unittest


SOURCE = 'id,quantity,note\n0012,0,"Ёж🍐\nхвост"\n9007199254740993,3,"a,b"\n'


class StreamedTextFixture(unittest.TestCase):
    def test_one_byte_chunks_preserve_logical_records(self):
        decoder = codecs.getincrementaldecoder("utf-8")("strict")
        text = "".join(decoder.decode(bytes([byte])) for byte in SOURCE.encode())
        text += decoder.decode(b"", final=True)
        self.assertEqual(text, SOURCE)
        self.assertEqual(list(csv.DictReader(io.StringIO(text))), [
            {"id": "0012", "quantity": "0", "note": "Ёж🍐\nхвост"},
            {"id": "9007199254740993", "quantity": "3", "note": "a,b"},
        ])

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
