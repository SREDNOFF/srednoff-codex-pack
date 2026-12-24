"""Focused ordinary engineering profiles verified via actual selected skills."""
import importlib.util
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("round9_smoke_catalog", ROOT / "scripts/skill_catalog.py")
catalog = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(catalog)


class SelectorRound9SmokeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def test_explicit_coding_and_documentation_profiles(self):
        docs = "docs-information-architect-agent"
        writer = "technical-writer-agent"
        cases = (
            ("Prepare an npm package release with package exports and correct build", {"node-package-release-engineering"}),
            ("Подготовь релиз npm-пакета с экспортами и сборкой", {"node-package-release-engineering"}),
            ("Prevent duplicate inserts in PostgreSQL when two workers concurrently write the same record", {"database-engineer-agent"}),
            ("Не допускай дублирующих вставок в PostgreSQL, когда два воркера одновременно записывают одну запись", {"database-engineer-agent"}),
            ("Write a regression test that fails before fixing a rounding bug", {"test-driven-development"}),
            ("Напиши регрессионный тест, который падает до исправления округления", {"test-driven-development"}),
            ("Add Pydantic field validation and serialize the validated settings model", {"python-dataclasses-pydantic-validation"}),
            ("Добавь валидацию поля Pydantic и сериализацию модели", {"python-dataclasses-pydantic-validation"}),
            ("Migrate a TypeScript module to strict mode and fix nullable types", {"typescript-strictness-migration"}),
            ("Исправь режим strict mode в TypeScript и nullable типы", {"typescript-strictness-migration"}),
            ("Refactor a TypeScript function to remove redundant conditions", {"code-simplification"}),
            ("Отрефактори TypeScript функцию: убери лишние условия", {"code-simplification"}),
            ("Add a runnable usage example to the README for a local CLI", {docs, writer}),
            ("Добавь исполняемый пример использования CLI в README", {docs, writer}),
            ("Document REST API response examples and error contracts without changing implementation", {writer}),
            ("Документируй примеры ответов REST API и контракты ошибок без изменений кода", {writer}),
        )
        for brief, expected in cases:
            for budget in ("lean", "balanced"):
                with self.subTest(brief=brief, budget=budget):
                    p = catalog.select_profile(catalog.SKILLS, self.project, brief, budget, 4)
                    self.assertEqual(set(p["selected"]), expected)
                    self.assertLessEqual(len(p["selected"]), 4)
        self.assertEqual(list(self.project.iterdir()), [])

    def test_doc_only_and_combined_intent_controls(self):
        docs = "docs-information-architect-agent"
        pydantic = "python-dataclasses-pydantic-validation"
        cases = (
            ("Fix a README typo in the npm package release build section; no implementation change", {docs}),
            ("Fix a README typo in Pydantic field validation; no implementation change", {docs}),
            ("Fix a README typo about concurrent duplicate inserts in PostgreSQL; no code change", {docs}),
            ("Correct spelling in README about regression tests", {docs}),
            ("Fix README typo and add Pydantic field validation", {docs, pydantic}),
            ("Fix README typo and implement webhook retry", {docs, "background-jobs-queues"}),
        )
        for brief, expected in cases:
            for budget in ("lean", "balanced"):
                with self.subTest(brief=brief, budget=budget):
                    p = catalog.select_profile(catalog.SKILLS, self.project, brief, budget, 4)
                    self.assertEqual(set(p["selected"]), expected)
        self.assertEqual(list(self.project.iterdir()), [])

    def test_explicit_packs_and_deep_budgets_keep_support(self):
        brief = "Migrate a TypeScript module to strict mode and fix nullable types"
        primary = "typescript-strictness-migration"
        other = "frontend-ui-engineering"
        for budget in ("deep", "turbo"):
            with self.subTest(budget=budget):
                p = catalog.select_profile(catalog.SKILLS, self.project, brief, budget, 4)
                self.assertIn(primary, p["selected"])
                # Focused aliases are not a filter on neighboring deep/turbo workflows.
                self.assertGreater(len(p["selected"]), 1)
        p = catalog.select_profile(catalog.SKILLS, self.project, brief, "lean", 4, packs=(other,))
        self.assertEqual(p["selected"][0], other)
        self.assertIn(primary, p["selected"])
        self.assertEqual(list(self.project.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
