"""Direct compaction validates ordinary current metadata before any mutation."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import compact_skill_discovery as compact
import skill_catalog as catalog


class CompactPreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.package = root / "package"
        self.home = root / "home"
        self.active = self.home / "skills"
        self.active.mkdir(parents=True)
        self.manifest = "---\nname: owned-skill\ndescription: Sample workflow.\n---\n# Sample\n"
        self.write(self.package / ".codex/skills/owned-skill/SKILL.md", self.manifest)

    @staticmethod
    def write(path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def snapshot(self):
        return {p.relative_to(self.home).as_posix(): p.read_bytes() if p.is_file() else None
                for p in self.home.rglob("*")}

    def assert_rejected_unchanged(self, message):
        before = self.snapshot()
        for apply in (False, True):
            with self.subTest(apply=apply), self.assertRaisesRegex(ValueError, message):
                compact.compact(self.package, self.package, self.active, apply)
            self.assertEqual(self.snapshot(), before)

    def test_duplicate_active_names_are_rejected_before_copy_or_retirement(self):
        self.write(self.active / "owned-skill/SKILL.md", self.manifest)
        self.write(self.active / "another-copy/SKILL.md", self.manifest)
        self.assert_rejected_unchanged("duplicate skill name")

    def test_malformed_retained_manifest_is_rejected_before_copy(self):
        self.write(self.active / "owned-skill/SKILL.md", self.manifest)
        self.write(self.active / "private-draft/SKILL.md", "ordinary incomplete draft\n")
        self.assert_rejected_unchanged("missing frontmatter")

    def test_empty_active_root_can_be_populated_from_package(self):
        before = self.snapshot()
        result = compact.compact(self.package, self.package, self.active)
        self.assertEqual(result["public_library_skills"], 1)
        self.assertEqual(self.snapshot(), before)
        compact.compact(self.package, self.package, self.active, True)
        self.assertEqual([row["name"] for row in catalog.index(self.active)], ["owned-skill"])

    def test_incompatible_generated_outputs_are_rejected_before_writes(self):
        for restoring in (False, True):
            for output in ("skill-index.json", "srednoff-os/discovery-profile.json"):
                with self.subTest(restoring=restoring, output=output):
                    self.home = self.package.parent / f"output-{restoring}-{Path(output).name}"
                    self.active = self.home / "skills"
                    self.write(self.active / "owned-skill/SKILL.md", self.manifest)
                    if restoring:
                        compact.compact(self.package, self.package, self.active, True)
                    target = self.home / output
                    if target.is_file():
                        target.unlink()
                    target.mkdir(parents=True)
                    before = self.snapshot()
                    for apply in (False, True):
                        with self.subTest(apply=apply), self.assertRaisesRegex(ValueError, "destination"):
                            if restoring:
                                compact.restore(self.active, apply)
                            else:
                                compact.compact(self.package, self.package, self.active, apply)
                        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
