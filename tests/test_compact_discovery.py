import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import compact_skill_discovery as compact
import skill_catalog as catalog
import update_installed_library as updater


class CompactTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.package = self.root / "package"
        self.home = self.root / "home"
        self.active = self.home / "skills"
        self.active.mkdir(parents=True)
        self.source = self.package / ".codex/skills/owned-skill"
        self.source.mkdir(parents=True)
        (self.package / "AGENTS.md").write_text("public")
        (self.source / "SKILL.md").write_text("---\nname: owned-skill\ndescription: Own one contract.\n---\n# Owned\n")
        shutil.copytree(self.source, self.active / "owned-skill")

    def tearDown(self):
        self.temp.cleanup()

    def apply(self):
        return compact.compact(self.package, self.package, self.active, True)

    def test_dry_run_never_retires(self):
        result = compact.compact(self.package, self.package, self.active)
        self.assertEqual(result["manifests_to_retire"], 1)
        self.assertTrue((self.active / "owned-skill/SKILL.md").is_file())
        self.assertFalse((self.home / "srednoff-os").exists())

    def test_compact_keeps_catalog_and_is_reversible(self):
        self.apply()
        self.assertFalse((self.active / "owned-skill/SKILL.md").exists())
        self.assertEqual(catalog.index(self.active)[0]["name"], "owned-skill")
        self.assertEqual(catalog.audit(self.active)["errors"], [])
        compact.restore(self.active, True)
        self.assertTrue((self.active / "owned-skill/SKILL.md").exists())
        self.assertIsNone(catalog.passive_library(self.active))

    def test_compact_audit_accepts_legacy_passive_layout(self):
        self.apply()
        folder = self.home / "srednoff-os/library/agentic-seo-skill"
        folder.mkdir()
        (folder / "SKILL.md").write_text("---\nname: seo\ndescription: Legacy layout.\n---\n# Example\n", encoding="utf-8")
        report = catalog.audit(self.active)
        self.assertEqual(report["errors"], [])
        self.assertEqual({row["name"] for row in report["records"]}, {"owned-skill", "seo"})

    def test_custom_workflow_remains_active_and_wins(self):
        local = self.active / "owned-skill/SKILL.md"
        local.write_text(local.read_text() + "\nprivate extension")
        result = self.apply()
        self.assertEqual(result["preserved_custom_skills"], ["owned-skill"])
        selected = Path(catalog.index(self.active)[0]["path"])
        self.assertTrue(selected.samefile(local.parent), f"{selected} is not the active skill {local.parent}")

    def test_extra_user_resource_prevents_retirement(self):
        (self.active / "owned-skill/user.txt").write_text("user")
        self.assertEqual(self.apply()["manifests_to_retire"], 0)

    def test_timestamped_backups_are_retained_but_not_deployed(self):
        backup = self.active / "owned-skill/SKILL.md.bak.20261116-120000"
        backup.write_text("old public manifest")
        self.assertEqual(self.apply()["manifests_to_retire"], 1)
        self.assertTrue(backup.is_file())
        self.assertFalse((self.home / "srednoff-os/library/owned-skill" / backup.name).exists())

    def test_owned_update_does_not_reactivate_catalog(self):
        self.apply()
        (self.source / "SKILL.md").write_text((self.source / "SKILL.md").read_text() + "\nnext")
        # Use an intact previous package for the update's three-way comparison.
        previous = self.root / "previous"
        shutil.copytree(self.package, previous)
        old = previous / ".codex/skills/owned-skill/SKILL.md"
        old.write_text(old.read_text().removesuffix("\nnext"))
        updater.update(self.package, previous, self.home, True)
        self.assertFalse((self.active / "owned-skill/SKILL.md").exists())
        self.assertIn("next", (self.home / "srednoff-os/library/owned-skill/SKILL.md").read_text())

    def test_project_update_refreshes_both_anchor_copies_without_overwriting_custom_files(self):
        project = self.root / "project"
        active = project / ".codex/skills"
        anchor = Path("github-research/SKILL.md")
        source = self.package / ".codex/skills" / anchor
        source.parent.mkdir()
        source.write_text("---\nname: github-research\ndescription: Check sources.\n---\n# Source\n")
        previous = self.root / "previous"
        shutil.copytree(self.package, previous)
        shutil.copytree(previous / ".codex/skills", active)
        compact.compact(self.package, previous, active, True)
        passive = project / ".codex/srednoff-os/library" / anchor
        old = passive.read_text()
        source.write_text(old + "updated")
        plan = updater.update(self.package, previous, project, project=True)
        self.assertFalse(plan["applied"])
        self.assertEqual(passive.read_text(), old)
        result = updater.update(self.package, previous, project, apply=True, project=True)
        self.assertEqual(passive.read_text(), source.read_text())
        self.assertEqual((active / anchor).read_text(), source.read_text())
        self.assertEqual((Path(result["backup"]) / passive.relative_to(project)).read_text(), old)
        self.assertFalse((active / "owned-skill/SKILL.md").exists())
        passive.write_text(old + "local change")
        conflict = updater.update(self.package, previous, project, apply=True, project=True)
        self.assertIn(passive.relative_to(project).as_posix(), conflict["preserved_conflicts"])
        self.assertEqual(passive.read_text(), old + "local change")

    def test_second_compaction_is_idempotent(self):
        self.apply()
        self.assertEqual(self.apply()["manifests_to_retire"], 0)

    def test_restore_collision_is_not_overwritten(self):
        self.apply()
        (self.active / "owned-skill/SKILL.md").write_text("user")
        with self.assertRaises(ValueError):
            compact.restore(self.active, True)
        self.assertEqual((self.active / "owned-skill/SKILL.md").read_text(), "user")

    def test_portable_project_index_resolves_passive_paths(self):
        project = self.root / "project"
        active = project / ".codex/skills"
        shutil.copytree(self.active, active)
        compact.compact(self.package, self.package, active, True)
        rows = json.loads((project / ".codex/skill-index.json").read_text())
        self.assertEqual(rows[0]["path"], ".codex/srednoff-os/library/owned-skill")
        relative = catalog.index(active, active)[0]["path"]
        self.assertTrue(relative.startswith("../srednoff-os/library/"))

    def test_real_selector_profile_can_read_passive_library(self):
        real = Path(__file__).resolve().parents[1]
        active = self.root / "real-home/skills"
        shutil.copytree(real / ".codex/skills", active, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        compact.compact(real, real, active, True)
        profile = catalog.select_profile(active, self.root, "Blender product model", "balanced", 3)
        self.assertIn("blender-web-asset-authoring", profile["selected"])
        destination = self.root / "destination"
        destination.mkdir()
        catalog.install_profile(active, destination, profile)
        self.assertTrue((destination / ".agents/skills/blender-web-asset-authoring/SKILL.md").is_file())


    def assert_restore_blocked_without_changes(self, message):
        def snapshot():
            return {p.relative_to(self.home): p.read_bytes()
                    for p in self.home.rglob("*") if p.is_file()}
        before = snapshot()
        for apply in (False, True):
            with self.assertRaisesRegex(ValueError, message):
                compact.restore(self.active, apply)
            self.assertEqual(snapshot(), before)

    def test_restore_refuses_stale_manifest_after_update(self):
        self.apply()
        previous = self.root / "previous"
        shutil.copytree(self.package, previous)
        manifest = self.source / "SKILL.md"
        manifest.write_text(manifest.read_text() + "\nnext")
        updater.update(self.package, previous, self.home, True)
        self.assert_restore_blocked_without_changes("restore would downgrade")

    def test_restore_refuses_changed_resources_after_update(self):
        reference = self.source / "guide.md"
        reference.write_text("original")
        (self.active / "owned-skill/guide.md").write_text("original")
        self.apply()
        previous = self.root / "previous"
        shutil.copytree(self.package, previous)
        reference.write_text("updated")
        updater.update(self.package, previous, self.home, True)
        self.assert_restore_blocked_without_changes("restore would downgrade")

    def test_restore_refuses_new_passive_skill_after_update(self):
        self.apply()
        previous = self.root / "previous"
        shutil.copytree(self.package, previous)
        added = self.package / ".codex/skills/added"
        added.mkdir()
        (added / "SKILL.md").write_text(
            "---\nname: added\ndescription: A new skill.\n---\n# Added\n")
        updater.update(self.package, previous, self.home, True)
        self.assert_restore_blocked_without_changes("restore would omit")

    def test_restore_preserves_existing_active_override(self):
        local = self.active / "owned-skill/SKILL.md"
        local.write_text(local.read_text() + "\nprivate extension")
        before = local.read_bytes()
        self.apply()
        self.assertEqual(compact.restore(self.active, True)["manifests_to_restore"], 0)
        self.assertEqual(local.read_bytes(), before)
        self.assertIsNone(catalog.passive_library(self.active))

    def test_restore_refuses_duplicate_name_in_another_active_folder(self):
        self.apply()
        override = self.active / "custom-folder"
        override.mkdir()
        (override / "SKILL.md").write_text((self.source / "SKILL.md").read_text())
        self.assert_restore_blocked_without_changes("restore would activate a duplicate skill")


    def test_restore_covers_nested_retired_manifests(self):
        nested = self.source / "nested"
        nested.mkdir()
        (nested / "SKILL.md").write_text(
            "---\nname: nested\ndescription: A nested skill.\n---\n# Nested\n")
        (nested / "guide.md").write_text("nested resource")
        shutil.copytree(nested, self.active / "owned-skill/nested")
        self.assertEqual(self.apply()["manifests_to_retire"], 2)
        result = compact.restore(self.active, True)
        self.assertEqual(result["manifests_to_restore"], 2)
        self.assertEqual({row["name"] for row in catalog.index(self.active)},
                         {"owned-skill", "nested"})
        self.assertEqual((self.active / "owned-skill/nested/guide.md").read_text(),
                         "nested resource")


if __name__ == "__main__":
    unittest.main()
