"""Updater preservation contracts in disposable synthetic installations."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update_installed_library as updater
from preflight_global_install import preflight


class UpdatePreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.previous = self.root / "previous"
        self.current = self.root / "current"
        self.home = self.root / "home"
        for package, version in ((self.previous, "old"), (self.current, "new")):
            self.write(package / "AGENTS.md", "public instructions")
            self.write(package / "scripts/helper.py", version)
            self.write(package / ".codex/skills/sample/SKILL.md", self.manifest("sample", version))
        self.write(self.home / "AGENTS.md", "private instructions")
        self.write(self.home / "scripts/helper.py", "old")
        self.write(self.home / "skills/sample/SKILL.md", self.manifest("sample", "old"))

    @staticmethod
    def write(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    @staticmethod
    def manifest(name, body):
        return f"---\nname: {name}\ndescription: Sample testing workflow.\n---\n# Sample\n{body}\n"

    def snapshot(self):
        return {path.relative_to(self.home).as_posix(): path.read_bytes() if path.is_file() else None
                for path in self.home.rglob("*")}

    def test_retained_malformed_manifest_blocks_before_writes(self):
        self.write(self.home / "skills/private-draft/SKILL.md", "ordinary incomplete draft\n")
        before = self.snapshot()
        for apply in (False, True):
            with self.subTest(apply=apply), self.assertRaisesRegex(ValueError, "catalog preflight failed"):
                updater.update(self.current, self.previous, self.home, apply)
            self.assertEqual(self.snapshot(), before)

    def test_prospective_duplicate_name_blocks_before_writes(self):
        self.write(self.home / "skills/private-copy/SKILL.md", self.manifest("future-workflow", "local"))
        self.write(self.current / ".codex/skills/future-workflow/SKILL.md",
                   self.manifest("future-workflow", "public"))
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "duplicate skill name: future-workflow"):
            updater.update(self.current, self.previous, self.home, True)
        self.assertEqual(self.snapshot(), before)

    def test_planned_bundled_manifest_repair_is_allowed(self):
        self.write(self.previous / ".codex/skills/sample/SKILL.md", "obsolete bundled draft")
        self.write(self.home / "skills/sample/SKILL.md", "obsolete bundled draft")
        result = updater.update(self.current, self.previous, self.home, True)
        self.assertTrue(result["index_rebuilt"])
        self.assertEqual((self.home / "skills/sample/SKILL.md").read_text(encoding="utf-8"),
                         self.manifest("sample", "new"))

    def test_fresh_preflight_rejects_malformed_retained_manifest(self):
        for root in updater.ROOTS:
            (self.current / root).mkdir(parents=True, exist_ok=True)
        self.write(self.current / "code_review.md", "public review guidance")
        self.write(self.current / ".srednoff-package.json", "{}")
        self.write(self.current / ".codex/skill-index.json", "[]")
        self.home = self.root / "fresh-home"
        self.write(self.home / "skills/private-draft/SKILL.md", "ordinary incomplete draft\n")
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "catalog preflight failed"):
            preflight(self.current, self.home)
        self.assertEqual(self.snapshot(), before)

    def test_compact_active_override_is_retained_and_passive_copy_updated(self):
        self.home = self.root / "compact-home"
        marker = self.home / "srednoff-os/discovery-profile.json"
        marker.parent.mkdir(parents=True)
        marker.write_text('{"mode":"compact"}', encoding="utf-8-sig")
        active = self.home / "skills/custom-copy/SKILL.md"
        passive = self.home / "srednoff-os/library/sample/SKILL.md"
        self.write(active, self.manifest("sample", "private"))
        self.write(passive, self.manifest("sample", "old"))
        before = active.read_bytes()
        updater.update(self.current, self.previous, self.home, True)
        self.assertEqual(active.read_bytes(), before)
        self.assertEqual(passive.read_text(encoding="utf-8"), self.manifest("sample", "new"))
        rows = json.loads((self.home / "skill-index.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 1)
        self.assertEqual(Path(rows[0]["path"]).resolve(), active.parent.resolve())

    def test_unknown_discovery_marker_refuses_update_without_mutation(self):
        for project in (False, True):
            for invalid in (
                [],
                {"schema_version": 1, "mode": "future"},
                {"schema_version": 2, "mode": "compact"},
                {"schema_version": True, "mode": "legacy"},
                {"mode": "future"},
            ):
                with self.subTest(project=project, marker=invalid):
                    self.home = self.root / ("project-layout" if project else "global-layout")
                    marker = self.home / (".codex/" if project else "") / "srednoff-os/discovery-profile.json"
                    self.write(marker, json.dumps(invalid))
                    self.write(self.home / "scripts/helper.py", "old")
                    before = self.snapshot()
                    for apply in (False, True):
                        with self.assertRaisesRegex(ValueError, "unrecognized discovery"):
                            updater.update(self.current, self.previous, self.home, apply, project)
                        self.assertEqual(self.snapshot(), before)

    def test_discovery_marker_directory_refuses_update_without_mutation(self):
        for project in (False, True):
            with self.subTest(project=project):
                self.home = self.root / ("project-directory" if project else "global-directory")
                marker = self.home / (".codex/" if project else "") / "srednoff-os/discovery-profile.json"
                marker.mkdir(parents=True)
                self.write(self.home / "scripts/helper.py", "old")
                before = self.snapshot()
                for apply in (False, True):
                    with self.assertRaisesRegex(ValueError, "unrecognized discovery"):
                        updater.update(self.current, self.previous, self.home, apply, project)
                    self.assertEqual(self.snapshot(), before)

    def test_index_backup_and_repeated_update_noop(self):
        for project in (False, True):
            with self.subTest(project=project):
                # The two installation layouts are independent fixtures.
                self.home = self.root / ("project-home" if project else "global-home")
                index_path = self.home / (".codex/skill-index.json" if project else "skill-index.json")
                index_path.parent.mkdir(parents=True)
                old_index = b"[]\r\n"
                index_path.write_bytes(old_index)
                result = updater.update(self.current, self.previous, self.home, True, project)
                self.assertTrue(result["index_rebuilt"])
                backup_index = Path(result["backup"]) / index_path.relative_to(self.home)
                self.assertEqual(backup_index.read_bytes(), old_index)
                self.assertEqual(json.loads(index_path.read_text(encoding="utf-8"))[0]["name"], "sample")
                before = self.snapshot()
                dry_run = updater.update(self.current, self.previous, self.home, False, project)
                self.assertFalse(dry_run["applied"])
                self.assertEqual(dry_run["changed_files"], 0)
                self.assertEqual(self.snapshot(), before)
                second = updater.update(self.current, self.previous, self.home, True, project)
                self.assertEqual(second["changed_files"], 0)
                self.assertFalse(second["index_rebuilt"])
                self.assertEqual(self.snapshot(), before)

    def test_incompatible_index_destination_blocks_before_writes(self):
        for project in (False, True):
            with self.subTest(project=project):
                self.home = self.root / ("invalid-parent" if project else "invalid-index")
                self.write(self.home / "scripts/helper.py", "old")
                if project:
                    self.write(self.home / ".codex", "ordinary file")
                else:
                    (self.home / "skill-index.json").mkdir()
                before = self.snapshot()
                with self.assertRaisesRegex(ValueError, "index destination"):
                    updater.update(self.current, self.previous, self.home, True, project)
                self.assertEqual(self.snapshot(), before)

    def test_incompatible_planned_file_parent_blocks_before_writes(self):
        self.write(self.current / "docs/readme.md", "ordinary documentation")
        self.write(self.home / "docs", "ordinary file")
        before = self.snapshot()
        for apply in (False, True):
            with self.subTest(apply=apply), self.assertRaisesRegex(ValueError, "update destination parent"):
                updater.update(self.current, self.previous, self.home, apply)
            self.assertEqual(self.snapshot(), before)

    def test_incompatible_backup_parent_blocks_before_writes(self):
        self.write(self.home / "backups", "ordinary file")
        before = self.snapshot()
        for apply in (False, True):
            with self.subTest(apply=apply), self.assertRaisesRegex(ValueError, "backup destination parent"):
                updater.update(self.current, self.previous, self.home, apply)
            self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
