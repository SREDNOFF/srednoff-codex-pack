import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DistributionMetadataTest(unittest.TestCase):
    def test_distribution_manifest_and_catalog_agree(self):
        def read(path):
            return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))
        distribution = read(".srednoff-package.json")
        runtime = read(".codex/srednoff-os/version.json")
        index = read(".codex/skill-index.json")
        self.assertEqual(distribution["kind"], "srednoff-os-distribution")
        self.assertEqual(distribution["schema_version"], 1)
        self.assertEqual(distribution["version"], runtime["version"])
        self.assertEqual(distribution["maintenance_release"], runtime["maintenance_release"])
        self.assertEqual(runtime["installable_skills"], len(index))
        for row in index:
            with self.subTest(skill=row["name"]):
                path = (ROOT / row["path"]).resolve()
                self.assertTrue(path.is_relative_to(ROOT.resolve()))
                self.assertTrue((path / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
