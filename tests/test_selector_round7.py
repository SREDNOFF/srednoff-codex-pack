"""Selector evaluation integrity, score hoisting parity and local webhook routing."""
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
SPEC = importlib.util.spec_from_file_location("round7_catalog", ROOT / "scripts/skill_catalog.py")
catalog = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(catalog)
EVAL_SPEC = importlib.util.spec_from_file_location("round7_evaluator", ROOT / "scripts/selector_eval.py")
evaluator = importlib.util.module_from_spec(EVAL_SPEC)
with patch.dict(sys.modules, {"skill_catalog": catalog}):
    EVAL_SPEC.loader.exec_module(evaluator)


class SelectorRound7Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selector = catalog.selector_module(catalog.SKILLS)
        cls.kernel = cls.selector.load_json(catalog.SKILLS / "quality-cost-skill-kernel/references/core-3000-capabilities.json")

    def test_malformed_fixtures_fail_before_selector_load(self):
        valid = {"id": "case", "brief": "Python regression test", "expectedAll": ["test-driven-development"]}
        cases = ([], {}, ["not an object"], [dict(valid, id=" ")], [dict(valid, brief="")],
                 [valid, dict(valid)], [{"id": "empty", "brief": "Ordinary local task"}],
                 [dict(valid, expectedAll=[])], [dict(valid, expectedAll="test-driven-development")],
                 [dict(valid, expectedAll=[" "])], [dict(valid, expectedAll=[42])], [dict(valid, budget="unknown")])
        for fixtures in cases:
            with self.subTest(fixtures=fixtures), patch.object(evaluator, "selector_module") as loader:
                with self.assertRaises(ValueError):
                    evaluator.evaluate(fixtures, catalog.SKILLS, ROOT, project_scan="off")
                loader.assert_not_called()

    def test_negative_only_fixture_remains_meaningful(self):
        fixtures = [{"id": "docs-only", "brief": "Correct a documentation typo in a command example.",
                     "budget": "lean", "excludedSkills": ["webgl-resource-lifecycle"]}]
        result = evaluator.evaluate(fixtures, catalog.SKILLS, ROOT, project_scan="off")
        self.assertEqual((result["total"], result["passed"], result["failed"]), (1, 1, 0))
        bundled = json.loads((ROOT / "evals/srednoff-os-selector-fixtures.json").read_text(encoding="utf-8-sig"))
        evaluator.validate_fixtures(bundled)

    def test_empty_fixtures_cli_returns_error_not_green_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture = root / "empty.json"
            fixture.write_text("[]", encoding="utf-8")
            home = root / "synthetic home"
            home.mkdir()
            env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), CODEX_HOME=str(home),
                       XDG_CONFIG_HOME=str(home / ".config"), PYTHONDONTWRITEBYTECODE="1")
            result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/selector_eval.py"),
                                     "--fixtures", str(fixture), "--project-scan", "off"], cwd=root, env=env,
                                    capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("nonempty list", result.stderr)
            self.assertEqual(result.stdout.strip(), "")
            self.assertEqual(list(home.iterdir()), [])

    def test_hoisted_context_term_scan_preserves_order_and_scores(self):
        selector = self.selector
        group3 = sum(row["group"] == 3 for row in self.kernel)
        self.assertGreater(group3, 0)
        original_score = selector.score_record

        def reference_score(record, brief, project, files, budget, intent, risk_present=None, **matches):
            # Reproduce the old per-record context calculation without depending on wall clock.
            return original_score(record, brief, project, files, budget, intent, risk_present=None, **matches)

        cases = (("Python regression test", "", []),
                 ("Write a database migration test", "", []),
                 ("Write a Python unit test", "database local migration", ["schema.sql"]))
        for brief, project, files in cases:
            for budget in ("lean", "balanced", "deep", "turbo"):
                with self.subTest(brief=brief, project=project, budget=budget):
                    brief, project = selector.normalize(brief), selector.normalize(project)
                    with patch.object(selector, "context_has_risk_signal", wraps=selector.context_has_risk_signal) as scan:
                        current = selector.select_records(self.kernel, brief, project, files, budget, 12)
                        self.assertEqual(scan.call_count, 1)
                    with patch.object(selector, "score_record", side_effect=reference_score), \
                         patch.object(selector, "context_has_risk_signal", wraps=selector.context_has_risk_signal) as scan:
                        reference = selector.select_records(self.kernel, brief, project, files, budget, 12)
                        self.assertEqual(scan.call_count, group3 + 1)
                    self.assertEqual(current, reference)

    def test_mapping_terms_are_normalized_once_without_changing_scores(self):
        selector = self.selector
        record = dict(next(row for row in self.kernel if row["domain_id"] == "testing-qa-quality"))
        record["selection_terms"] = ["Regression test", "regression test", "tiny", "test fixtures"]
        skills = selector.prepare_skill_index(catalog.index(catalog.SKILLS))
        tokens = selector.tokenize(selector.record_mapping_text(record))
        expected = [selector.score_skill_mapping(record, skill, tokens) for skill in skills]
        terms = selector.mapping_terms(record)
        self.assertEqual(terms, ("regression test", "regression test", "test fixtures"))
        self.assertEqual([selector.score_skill_mapping(record, skill, tokens, terms) for skill in skills], expected)
        original = selector.score_skill_mapping
        def reference(rec, skill, rec_tokens, normalized_terms=None):
            return original(rec, skill, rec_tokens)
        with patch.object(selector, "score_skill_mapping", side_effect=reference):
            reference_mapping = selector.map_existing_skills(record, skills)
        with patch.object(selector, "mapping_terms", wraps=selector.mapping_terms) as normalize_terms:
            actual_mapping = selector.map_existing_skills(record, skills)
        self.assertEqual(normalize_terms.call_count, 1)
        self.assertEqual(actual_mapping, reference_mapping)

    def test_local_webhook_validation_ordering_and_narrow_documentation(self):
        cases = (
            ("Validate webhook invalid payload", "api-interface-design", {"telegram-bot-api-reliability", "mcp-security-review"}),
            ("Проверь невалидный payload вебхука", "api-interface-design", {"telegram-bot-api-reliability", "mcp-security-review"}),
            ("Reject an invalid webhook payload", "api-interface-design", {"telegram-bot-api-reliability", "mcp-security-review"}),
            ("Отклоняй невалидные данные вебхука", "api-interface-design", {"telegram-bot-api-reliability", "mcp-security-review"}),
            ("Webhook reverse-order snapshots and stale events", "background-jobs-queues", {"telegram-bot-api-reliability", "mcp-security-review"}),
            ("Вебхук: события снимков в обратном порядке и устаревшие состояния", "background-jobs-queues", {"telegram-bot-api-reliability", "mcp-security-review"}),
            ("Handle webhook snapshots delivered in reverse order and stale snapshots", "background-jobs-queues", {"telegram-bot-api-reliability", "mcp-security-review"}),
            ("Обработай снимки вебхука в обратном порядке и устаревшие снимки", "background-jobs-queues", {"telegram-bot-api-reliability", "mcp-security-review"}),
            ("Обрабатывай запоздалые снимки вебхука, не перезаписывая новую версию старой", "background-jobs-queues", {"telegram-bot-api-reliability", "mcp-security-review"}),
            ("Correct spelling in README webhook retry documentation", "docs-information-architect-agent", {"background-jobs-queues", "api-interface-design"}),
            ("Исправь опечатку в README о повторах webhook", "docs-information-architect-agent", {"background-jobs-queues", "api-interface-design"}),
            ("Fix README typo in webhook retry documentation", "docs-information-architect-agent", {"background-jobs-queues", "api-interface-design"}),
            ("Fix a README typo in the webhook retry documentation; no implementation change", "docs-information-architect-agent", {"background-jobs-queues", "api-interface-design"}),
            ("Telegram webhook redelivery", "telegram-bot-api-reliability", {"background-jobs-queues"}),
        )
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            for brief, expected, excluded in cases:
                for budget in ("lean", "balanced"):
                    with self.subTest(brief=brief, budget=budget):
                        profile = catalog.select_profile(catalog.SKILLS, project, brief, budget, 4, 8000)
                        selected = set(profile["selected"])
                        self.assertIn(expected, selected)
                        self.assertTrue(selected.isdisjoint(excluded), profile["selected"])
                        self.assertLessEqual(len(selected), 4)
                        self.assertLessEqual(profile["entrypoint_chars"], 8000)
            self.assertEqual(list(project.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
