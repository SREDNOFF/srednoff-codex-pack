"""Ordinary release/API/3D profile routing and explicit empty index errors."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("round6_catalog", ROOT / "scripts/skill_catalog.py")
catalog = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(catalog)
SELECTOR = catalog.SKILLS / "quality-cost-skill-kernel/scripts/select_core_capabilities.py"


class SelectorRound6Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.project = self.root / "disposable project"
        self.project.mkdir()
        self.home = self.root / "synthetic home"
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), CODEX_HOME=str(self.home),
                        XDG_CONFIG_HOME=str(self.home / ".config"), PYTHONDONTWRITEBYTECODE="1")

    def tearDown(self):
        self.temp.cleanup()

    def snapshot(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes() if p.is_file() else None
                for p in self.root.rglob("*")}

    def test_bilingual_release_and_api_profiles(self):
        cases = (
            ("Write release notes from the local changelog", "release-notes-changelog-automation"),
            ("Подготовь заметки к релизу из локального changelog", "release-notes-changelog-automation"),
            ("Implement cursor pagination for a REST API list endpoint", "api-interface-design"),
            ("Добавь курсорную пагинацию REST API списка", "api-interface-design"),
            ("Validate local OpenAPI schema and response types", "api-contract-test-generator"),
            ("Проверь локальную схему OpenAPI и типы ответов", "api-contract-test-generator"),
        )
        before = self.snapshot()
        for brief, expected in cases:
            with self.subTest(brief=brief):
                profile = catalog.select_profile(catalog.SKILLS, self.project, brief, "balanced", 4, 8000)
                selected = set(profile["selected"])
                self.assertIn(expected, selected)
                self.assertTrue(selected.isdisjoint({"mcp-security-review", "telegram-mini-app-backend-contract",
                                                     "mobile-e2e-device-testing", "webgl-resource-lifecycle"}), profile["selected"])
                self.assertLessEqual(len(selected), 4)
                self.assertLessEqual(profile["entrypoint_chars"], 8000)
        self.assertEqual(self.snapshot(), before)

    def test_bilingual_local_3d_asset_profiles(self):
        cases = (
            ("Fix Three.js texture and GPU resource leaks when switching models", "webgl-resource-lifecycle"),
            ("Устрани утечки текстур Three.js при смене моделей", "webgl-resource-lifecycle"),
            ("Validate glTF asset before release: missing textures and file size", "gltf-validation-release-gate"),
            ("Проверь glTF перед релизом: отсутствующие текстуры и размер файла", "gltf-validation-release-gate"),
        )
        before = self.snapshot()
        for brief, expected in cases:
            with self.subTest(brief=brief):
                profile = catalog.select_profile(catalog.SKILLS, self.project, brief, "balanced", 4, 8000)
                selected = set(profile["selected"])
                self.assertIn(expected, selected)
                self.assertTrue(selected.isdisjoint({"mcp-security-review", "mobile-e2e-device-testing",
                                                     "app-store-testflight-release", "ci-cd-automation"}), profile["selected"])
                self.assertLessEqual(len(selected), 4)
                self.assertLessEqual(profile["entrypoint_chars"], 8000)
        self.assertEqual(self.snapshot(), before)

    def test_docs_and_react_do_not_route_to_unrelated_specialties(self):
        cases = (
            ("Correct the spelling of OpenAPI in README", "docs-information-architect-agent"),
            ("Исправь опечатку OpenAPI в README", "docs-information-architect-agent"),
            ("Correct the spelling of glTF in README", "docs-information-architect-agent"),
            ("Add three rows to a local table", None),
            ("Render a table with three rows", None),
            ("Render an accessible data table with three rows", None),
            ("Explain REST API pagination in README", None),
            ("Improve React component accessibility", "frontend-ui-engineering"),
        )
        before = self.snapshot()
        excluded = {"api-interface-design", "api-contract-test-generator", "webgl-resource-lifecycle",
                    "gltf-validation-release-gate", "release-notes-changelog-automation"}
        for brief, expected in cases:
            with self.subTest(brief=brief):
                profile = catalog.select_profile(catalog.SKILLS, self.project, brief, "balanced", 4, 8000)
                selected = set(profile["selected"])
                if expected:
                    self.assertIn(expected, selected)
                self.assertTrue(selected.isdisjoint(excluded), profile["selected"])
                if "three rows" in brief:
                    unwanted_3d = {name for name in selected if name.startswith(("3d-", "webgl-", "gltf-", "r3f-", "threejs-"))}
                    self.assertFalse(unwanted_3d, profile["selected"])
        self.assertEqual(self.snapshot(), before)

    def test_explicit_empty_skill_index_fails_without_report(self):
        index = self.root / "empty index.json"
        index.write_text("[]", encoding="utf-8")
        report = self.root / "result.json"
        before = self.snapshot()
        result = subprocess.run([sys.executable, "-B", str(SELECTOR), "--skill-index", str(index),
                                 "--project", str(self.project), "--project-scan", "off", "--brief",
                                 "Python regression test", "--max", "4", "--json-output", str(report)],
                                cwd=self.root, env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("index", result.stderr.lower())
        self.assertIn("empty", result.stderr.lower())
        self.assertFalse(report.exists())
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
