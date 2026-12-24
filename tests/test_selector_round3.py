"""Ordinary engineering briefs must select usable entrypoints, not merely labels."""
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("round3_catalog", ROOT / "scripts/skill_catalog.py")
catalog = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(catalog)


class SelectorRound3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selector = catalog.selector_module(catalog.SKILLS)
        cls.kernel = cls.selector.load_json(catalog.SKILLS / "quality-cost-skill-kernel/references/core-3000-capabilities.json")

    def test_bilingual_ordinary_profiles(self):
        cases = (
            ("Python regression test", "test-driven-development"),
            ("регрессионный тест Python", "test-driven-development"),
            ("rename variable", "refactoring-coach-agent"),
            ("переименуй переменную", "refactoring-coach-agent"),
            ("README typo", "docs-information-architect-agent"),
            ("опечатка README", "docs-information-architect-agent"),
            ("TypeScript unit test", "test-driven-development"),
            ("Go unit test", "test-driven-development"),
            ("CSS button", "frontend-ui-engineering"),
            ("кнопка CSS", "frontend-ui-engineering"),
            ("Pydantic response", "python-dataclasses-pydantic-validation"),
            ("ответ Pydantic", "python-dataclasses-pydantic-validation"),
            ("PostgreSQL backfill", "database-schema-migration-auditor"),
            ("бэкфилл PostgreSQL", "database-schema-migration-auditor"),
            ("RAG retrieval", "search-indexing-rag"),
            ("поиск RAG", "search-indexing-rag"),
            ("OpenTelemetry", "observability-instrumentation"),
            ("npm package exports", "node-package-release-engineering"),
            ("queue redelivery", "background-jobs-queues"),
            ("CSV import preview invalid rows", "data-import-export-pipeline"),
            ("Импорт CSV предварительный просмотр дублей", "data-import-export-pipeline"),
            ("React accessible data table keyboard navigation", "data-table-grid-ux"),
            ("Compare LLM model evals paired runs and grader disagreement", "ai-evals-regression-suite"),
            ("PostgreSQL rolling deployment backfill concurrent updates", "database-schema-migration-auditor"),
            ("Update SDK README with a minimal runnable example", "docs-information-architect-agent"),
            ("Добавь примеры использования SDK в README", "docs-information-architect-agent"),
            ("Only fix spelling in README, no CI changes", "docs-information-architect-agent"),
        )
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            for brief, expected in cases:
                with self.subTest(brief=brief):
                    result = catalog.select_profile(catalog.SKILLS, project, brief, "balanced", 4, 8000)
                    selected = result["selected"]
                    self.assertIn(expected, selected)
                    self.assertLessEqual(len(selected), 4)
                    self.assertLessEqual(result["entrypoint_chars"], 8000)
                    self.assertEqual(len(selected), len(set(selected)))
                    self.assertFalse((project / ".agents").exists())
                    self.assertFalse((project / ".agent").exists())

    def test_negative_documentation_context(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            for budget in ("lean", "balanced"):
                for brief in ("README typo, no CI failure", "Only fix spelling in README, no CI changes",
                              "Update SDK README with a minimal runnable example"):
                    with self.subTest(budget=budget, brief=brief):
                        profile = catalog.select_profile(catalog.SKILLS, project, brief, budget, 4, 8000)
                        self.assertIn("docs-information-architect-agent", profile["selected"])
                        self.assertNotIn("ci-failure-triage", profile["selected"])
                        self.assertNotIn("ci-cd-automation", profile["selected"])
                        self.assertNotIn("mcp-security-review", profile["selected"])

    def test_positive_capability_limit_required(self):
        for maximum in (-2, -1, 0):
            with self.subTest(maximum=maximum), self.assertRaises(ValueError):
                self.selector.select_records(self.kernel, "", "", [], "balanced", maximum)
        for maximum in (1, 2, 4):
            with self.subTest(maximum=maximum):
                result = self.selector.select_records(self.kernel, "", "", [], "balanced", maximum)
                self.assertGreater(len(result), 0)
                self.assertLessEqual(len(result), maximum)

    def test_exact_expected_any_does_not_pass_substring(self):
        spec = importlib.util.spec_from_file_location("round3_evaluator", ROOT / "scripts/selector_eval.py")
        evaluator = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"skill_catalog": catalog}):
            spec.loader.exec_module(evaluator)
        self.assertFalse(evaluator.matches_any(["mobile"], {"mobile-ux-platform-parity"}))
        self.assertTrue(evaluator.matches_any(["mobile-apps"], {"mobile-apps"}))
        self.assertTrue(evaluator.matches_any([], set()))

    def test_read_budget_is_actual_stream_limit(self):
        stream = io.StringIO("abcdefghijklmnopqrstuvwxyz")
        with patch.object(Path, "open", return_value=stream):
            with patch.object(stream, "read", wraps=stream.read) as read:
                self.assertEqual(self.selector.safe_read(Path("synthetic.txt"), 4), "abcd")
                read.assert_called_once_with(4)
        with patch.object(Path, "open") as open_file:
            self.assertEqual(self.selector.safe_read(Path("synthetic.txt"), 0), "")
            open_file.assert_not_called()

    def test_zero_file_limit_performs_no_walk(self):
        with patch.object(self.selector.os, "walk") as walk:
            self.assertEqual(self.selector.walk_project(ROOT, max_files=0), ([], {}, ""))
            walk.assert_not_called()

    def test_checkout_selector_uses_local_index_not_unrelated_home(self):
        script = catalog.SKILLS / "quality-cost-skill-kernel/scripts/select_core_capabilities.py"
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            home = base / "home"
            home.mkdir()
            (home / "skill-index.json").write_text(json.dumps([
                {"name": "unrelated-home-fixture", "path": "unused", "description": "Unrelated synthetic index"}
            ]), encoding="utf-8")
            env = dict(os.environ, CODEX_HOME=str(home), HOME=str(home), USERPROFILE=str(home),
                       XDG_CONFIG_HOME=str(home / ".config"), PYTHONDONTWRITEBYTECODE="1")
            output = base / "result.json"
            result = subprocess.run([sys.executable, "-B", str(script), "--project", str(base),
                       "--project-scan", "off", "--brief", "Pydantic response", "--max", "4",
                       "--json-output", str(output)], env=env, cwd=base, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            rows = json.loads(output.read_text(encoding="utf-8"))
            names = {skill["name"] for row in rows for skill in row["mapped_skills"]}
            self.assertIn("python-dataclasses-pydantic-validation", names)
            self.assertNotIn("unrelated-home-fixture", names)

    def test_stable_mapping_path_length_does_not_affect_rank(self):
        record = next(row for row in self.kernel if row["id"] == "repo-intake-context.context-map")
        skills = [{"name": "alpha", "path": "/long/checkout/alpha", "description": "repository context map"},
                  {"name": "beta", "path": "/short/beta", "description": "repository context map"}]
        def rank(rows):
            with patch.object(self.selector, "score_skill_mapping", return_value=8):
                return [item["name"] for item in self.selector.map_existing_skills(record, rows)]
        original = rank(skills)
        skills[0]["path"], skills[1]["path"] = "/a/alpha", "/much/longer/checkout/beta"
        self.assertEqual(original, rank(skills))

    def test_checkout_ancestor_names_do_not_change_mapping_score(self):
        record = next(row for row in self.kernel if row["id"] == "repo-intake-context.context-map")
        skill = {"name": "codebase-map-indexer", "description": "repository context map"}
        scores = []
        for path in ("/root/plain/skills/codebase-map-indexer", "/root/claude-imported/upstream/skills/codebase-map-indexer"):
            prepared = self.selector.prepare_skill_index([dict(skill, path=path)])[0]
            scores.append(self.selector.score_skill_mapping(record, prepared, set()))
        self.assertEqual(scores[0], scores[1])


if __name__ == "__main__":
    unittest.main()
