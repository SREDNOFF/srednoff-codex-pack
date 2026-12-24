"""Deterministic operation counts for compaction, without timing assertions."""
from collections import Counter
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import compact_skill_discovery as compact


class CompactEfficiencyTests(unittest.TestCase):
    def test_public_manifests_are_indexed_once_in_dry_run(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            package = root / "package"
            source = package / ".codex/skills"
            active = root / "home/skills"
            active.mkdir(parents=True)
            for name in ("first-skill", "second-skill"):
                path = source / name / "SKILL.md"
                path.parent.mkdir(parents=True)
                path.write_text(f"---\nname: {name}\ndescription: Sample workflow.\n---\n# Sample\n", encoding="utf-8")

            reads = Counter()
            original = Path.read_text

            def record(path, *args, **kwargs):
                if path.name == "SKILL.md" and path.is_relative_to(source):
                    reads[path.relative_to(source).as_posix()] += 1
                return original(path, *args, **kwargs)

            with patch.object(Path, "read_text", record):
                result = compact.compact(package, package, active, False)

            self.assertFalse(result["applied"])
            self.assertEqual(result["public_library_skills"], 2)
            self.assertEqual(reads, {"first-skill/SKILL.md": 1, "second-skill/SKILL.md": 1})
            self.assertFalse((active.parent / "srednoff-os").exists())
            self.assertFalse((active.parent / "skill-index.json").exists())


if __name__ == "__main__":
    unittest.main()
