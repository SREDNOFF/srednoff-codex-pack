"""Basic required metadata bounds, independent of filesystem or runtime."""
import importlib.util
from pathlib import Path
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "skill_catalog.py"
spec = importlib.util.spec_from_file_location("skill_catalog", SCRIPT)
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)


def manifest(name, description):
    return f"---\nname: {name}\ndescription: {description}\n---\n# Sample\n"


class SkillMetadataFormatTests(unittest.TestCase):
    def test_valid_boundaries(self):
        for name in ("a", "7", "sample-1", "a" * 64, "a-" + "b" * 62):
            for description in ("x", "é" * 1024):
                with self.subTest(name=name, length=len(description)):
                    values, body = catalog.parse_metadata(manifest(name, description))
                    self.assertEqual(values, {"name": name, "description": description})
                    self.assertEqual(body, "# Sample")

    def test_invalid_names(self):
        for name in ("", "a" * 65, "-sample", "sample-", "sample--skill", "Sample", "sample_skill"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "invalid lowercase skill name"):
                catalog.parse_metadata(manifest(name, "x"))

    def test_invalid_descriptions(self):
        for description in ("", '"  "'):
            with self.subTest(description=description), self.assertRaisesRegex(ValueError, "missing description"):
                catalog.parse_metadata(manifest("sample", description))
        with self.assertRaisesRegex(ValueError, "description exceeds 1024 characters"):
            catalog.parse_metadata(manifest("sample", "x" * 1025))

    def test_decoded_block_and_quoted_description_boundary(self):
        for description in ('"' + "x" * 1024 + '"', ">\n  " + "x" * 512 + "\n  " + "y" * 511):
            with self.subTest(description=description[:10]):
                values, _ = catalog.parse_metadata(manifest("sample", description))
                self.assertEqual(len(values["description"]), 1024)
        with self.assertRaisesRegex(ValueError, "description exceeds 1024 characters"):
            catalog.parse_metadata(manifest("sample", ">\n  " + "x" * 512 + "\n  " + "y" * 512))


if __name__ == "__main__":
    unittest.main()
