"""Compact selector metadata and everyday CSV-import language regressions."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("round5_catalog", ROOT / "scripts/skill_catalog.py")
catalog = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(catalog)
SELECTOR = catalog.SKILLS / "quality-cost-skill-kernel/scripts/select_core_capabilities.py"


class SelectorRound5Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.project = self.root / "disposable project"
        self.project.mkdir()
        self.active = self.project / ".codex/skills"
        self.passive = self.project / ".codex/srednoff-os/library"
        self.marker = self.passive.parent / "discovery-profile.json"
        self.own_index = self.active.parent / "skill-index.json"
        self.other_index = self.root / "unrelated-index.json"
        self.other_index.write_text(json.dumps([{"name": "unrelated-fixture", "description": "Other fixture", "path": "unused"}]), encoding="utf-8")
        self.home = self.root / "synthetic home"
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), CODEX_HOME=str(self.home),
                        XDG_CONFIG_HOME=str(self.home / ".config"), PYTHONDONTWRITEBYTECODE="1")
        self.selector = catalog.selector_module(catalog.SKILLS)

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def manifest(root, name, description):
        path = root / name / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\nname: {name}\ndescription: {description}\n---\n# Local fixture\n", encoding="utf-8")
        return path.parent.resolve()

    def compact_fixture(self):
        anchor = self.manifest(self.active, "github-research", "Read public development documentation for a synthetic task.")
        passive = self.manifest(self.passive, "data-import-export-pipeline", "Preview and validate local CSV import rows and duplicates.")
        self.marker.write_text(json.dumps({"schema_version": 1, "mode": "compact"}), encoding="utf-8")
        self.own_index.write_text(json.dumps(catalog.index(self.active, self.project)), encoding="utf-8")
        return anchor, passive

    def snapshot(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes() if p.is_file() else None
                for p in self.root.rglob("*")}

    def test_explicit_compact_root_loads_its_own_passive_catalog(self):
        anchor, passive = self.compact_fixture()
        before = self.snapshot()
        rows = self.selector.load_skill_index(self.other_index, self.active)
        paths = {row["name"]: Path(row["path"]).resolve() for row in rows}
        self.assertEqual(paths, {"github-research": anchor, "data-import-export-pipeline": passive})
        result = subprocess.run([sys.executable, "-B", str(SELECTOR), "--skills-root", str(self.active),
                                 "--skill-index", str(self.other_index), "--project", str(self.project),
                                 "--project-scan", "off", "--brief", "Preview invalid rows and duplicate records before CSV import",
                                 "--max", "4", "--format", "ids"], cwd=self.root, env=self.env,
                                 capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("data-import-export-pipeline", result.stdout)
        self.assertNotIn("unrelated-fixture", result.stdout)
        self.assertEqual(self.snapshot(), before)

    def test_compact_missing_or_empty_own_index_is_an_error(self):
        self.compact_fixture()
        for contents in (None, "[]", "{}", "not json"):
            with self.subTest(contents=contents):
                if contents is None:
                    self.own_index.unlink()
                else:
                    self.own_index.write_text(contents, encoding="utf-8")
                before = self.snapshot()
                with self.assertRaises((ValueError, OSError)):
                    self.selector.load_skill_index(self.other_index, self.active)
                self.assertEqual(self.snapshot(), before)

    def test_compact_index_requires_own_manifest_paths_and_valid_marker(self):
        self.compact_fixture()
        external = self.manifest(self.root / "unrelated-skills", "unrelated-fixture", "Other local fixture.")
        self.own_index.write_text(json.dumps([{"name": "unrelated-fixture", "description": "Other fixture", "path": str(external)}]), encoding="utf-8")
        before = self.snapshot()
        with self.assertRaises(ValueError):
            self.selector.load_skill_index(self.other_index, self.active)
        self.assertEqual(self.snapshot(), before)
        for contents in ("not json", '{"schema_version":1,"mode":"unknown"}'):
            self.marker.write_text(contents, encoding="utf-8")
            before = self.snapshot()
            with self.assertRaises(ValueError):
                self.selector.load_skill_index(self.other_index, self.active)
            self.assertEqual(self.snapshot(), before)

    def test_real_compaction_and_restore_keep_global_disposable_catalog(self):
        import shutil
        spec = importlib.util.spec_from_file_location("round5_compact", ROOT / "scripts/compact_skill_discovery.py")
        compact = importlib.util.module_from_spec(spec)
        with patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]), patch.dict(sys.modules, {"skill_catalog": catalog}):
            spec.loader.exec_module(compact)
        package = self.root / "synthetic package"
        source = package / ".codex/skills"
        self.manifest(source, "github-research", "Read public development documentation for a synthetic task.")
        self.manifest(source, "data-import-export-pipeline", "Preview and validate local CSV import rows and duplicates.")
        active = self.home / "skills"
        shutil.copytree(source, active)
        compact.compact(package, package, active, True)
        before = self.snapshot()
        rows = self.selector.load_skill_index(self.other_index, active)
        names = {row["name"] for row in rows}
        self.assertEqual(names, {"github-research", "data-import-export-pipeline"})
        self.assertEqual(self.snapshot(), before)
        compact.restore(active, True)
        before = self.snapshot()
        restored = self.selector.load_skill_index(self.other_index, active)
        self.assertEqual({row["name"] for row in restored}, names)
        self.assertTrue(all(Path(row["path"]).resolve().is_relative_to(active.resolve()) for row in restored))
        self.assertEqual(self.snapshot(), before)

    def test_normal_explicit_root_still_builds_from_manifests(self):
        active = self.manifest(self.active, "data-import-export-pipeline", "Preview and validate local CSV import rows.")
        for marker in (False, True):
            with self.subTest(legacy_marker=marker):
                if marker:
                    self.marker.parent.mkdir(parents=True, exist_ok=True)
                    self.marker.write_text(json.dumps({"schema_version": 1, "mode": "legacy"}), encoding="utf-8")
                before = self.snapshot()
                rows = self.selector.load_skill_index(self.other_index, self.active)
                self.assertEqual({row["name"]: Path(row["path"]).resolve() for row in rows},
                                 {"data-import-export-pipeline": active})
                self.assertFalse(self.own_index.exists())
                self.assertEqual(self.snapshot(), before)

    def test_csv_import_word_order_and_readme_negative(self):
        before = self.snapshot()
        positives = ("Import a CSV file with preview, invalid rows and duplicate records",
                     "Preview invalid rows and duplicate records before CSV import",
                     "Импортируй файл CSV: предпросмотр, невалидные строки и дубли",
                     "XLSX import preview changed before apply", "JSON export preview and audit trail",
                     "Предпросмотр импорта XLSX: файл изменился перед применением",
                     "Предпросмотр экспорта JSON и журнал аудита")
        for brief in positives:
            with self.subTest(brief=brief):
                profile = catalog.select_profile(catalog.SKILLS, self.project, brief, "balanced", 4, 8000)
                self.assertIn("data-import-export-pipeline", profile["selected"])
                self.assertTrue(set(profile["selected"]).isdisjoint({"mcp-security-review", "app-store-testflight-release", "ci-cd-automation"}))
        for brief in ("Fix a typo in README documenting the CSV format", "Исправь опечатку CSV в README",
                      "Python import csv module for README example", "Import JSON module in TypeScript",
                      "Review privacy policy for JSON export"):
            with self.subTest(brief=brief):
                profile = catalog.select_profile(catalog.SKILLS, self.project, brief, "balanced", 4, 8000)
                self.assertNotIn("data-import-export-pipeline", profile["selected"])
                if "typo" in brief or "опечатку" in brief:
                    self.assertIn("docs-information-architect-agent", profile["selected"])
        self.assertEqual(self.snapshot(), before)

    def test_exact_report_exclusion_applies_before_scan_budget(self):
        report = self.project / "a-preview.json"
        report.write_text("generated report", encoding="utf-8")
        real = self.project / "b-source.py"
        real.write_text("value = 7", encoding="utf-8")
        names, extensions, snippets = self.selector.walk_project(self.project, max_files=1, read_snippets=False,
                                                               exclude_paths=[report])
        self.assertEqual(names, [real.name])
        self.assertEqual(extensions[".py"], 1)
        self.assertEqual(snippets, "")

    def test_profile_report_inside_project_does_not_invalidate_itself(self):
        readme = self.project / "README.md"
        readme.write_text("Synthetic project instructions", encoding="utf-8")
        report = self.project / "preview.json"
        command = [sys.executable, "-B", str(ROOT / "scripts/skill_catalog.py"), "profile",
                   "--project", str(self.project), "--brief", "Python regression test", "--max-skills", "4",
                   "--output", str(report)]
        def run(*extra):
            return subprocess.run(command + list(extra), cwd=self.root, env=self.env,
                                  capture_output=True, text=True, timeout=60)
        result = run()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        saved = report.read_bytes()
        result = run("--check")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(report.read_bytes(), saved)
        readme.write_text("Changed synthetic project instructions", encoding="utf-8")
        result = run("--check")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("generated artifact is stale", result.stdout + result.stderr)
        self.assertEqual(report.read_bytes(), saved)


if __name__ == "__main__":
    unittest.main()
