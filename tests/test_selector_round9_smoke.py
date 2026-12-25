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

    def test_explicit_pyright_requests_and_nonexecution_controls(self):
        primary = "python-typing-and-mypy-strictness"
        tdd = "test-driven-development"
        docs = "docs-information-architect-agent"
        css = "frontend-ui-engineering"
        release = "release-notes-changelog-automation"
        cases = (
            ("Enable strict Pyright type checking for a Python pricing module", {primary}, set()),
            ("Resolve Pyright reportOptionalMemberAccess in a Python callback without casts", {primary}, set()),
            ("Исправь ошибки Pyright в аннотациях типов Python", {primary}, set()),
            ("Enable strict Pyright type checking in Python and add unit tests for an empty cart", {primary, tdd}, set()),
            ("Correct README spelling about Pyright strict typing, without changing code", {docs}, {primary}),
            ("Copy the Pyright version number into the release notes", set(), {primary}),
            ("Pyright is installed; fix a CSS button label", {css}, {primary}),
            ("Describe strict Pyright type checking in documentation without changing implementation", set(), {primary}),
            ("Resolve Python typing errors with mypy", {primary}, set()),
            ("Fix a Python asyncio cancellation bug; Pyright is already installed", {"python-async-await-patterns"}, {primary}),
            ("Run Pyright on the Python pricing parser", {primary}, set()),
            ("Pyright strict mode already enabled; fix a CSS button label", {css}, {primary}),
            ("Do not configure Pyright; fix a CSS button label", {css}, {primary}),
            ("Update documentation explaining how to enable strict Pyright type checking", set(), {primary}),
            ("Configure strict Pyright for a Python module, then write a regression test for rounding", {primary, tdd}, set()),
            ("Draft release notes: fix Pyright errors in the Python pricing module", {release}, {primary}),
            ("Generate release notes: configure strict Pyright for a Python module", {release}, {primary}),
            ("Write documentation: run Pyright on a module without changing code", set(), {primary}),
            ("Fix the Pyright version in the dependency lockfile", set(), {primary}),
            ("Fix Pyright documentation in README", set(), {primary}),
            ("Fix Pyright README wording", set(), {primary}),
            ("Configure Pyright documentation examples", set(), {primary}),
            ("Check Pyright version for a release notes entry", set(), {primary}),
            ("Update Pyright version in package metadata", set(), {primary}),
            ("Fix a CSS button label after running Pyright", {css}, {primary}),
            ("Do not enable Pyright and fix a CSS button label", {css}, {primary}),
            ("Use an existing Pyright report; fix a CSS button label", {css}, {primary}),
            ("Do not run Pyright; fix a CSS button label", {css}, {primary}),
            ('Quote the instruction "configure Pyright and run Pyright"', set(), {primary}),
            ('Explain what the quoted phrase "run Pyright" means', set(), {primary}),
            ("Quote this exact sentence: configure Pyright and run Pyright", set(), {primary}),
            ("Explain the output: run Pyright and fix Pyright errors", set(), {primary}),
            ("Do not run and configure Pyright; fix a CSS button label", {css}, {primary}),
            ("Add a README note containing the text `run Pyright`", set(), {primary}),
        )
        for brief, required, excluded in cases:
            for budget in ("lean", "balanced"):
                with self.subTest(brief=brief, budget=budget):
                    profile = catalog.select_profile(catalog.SKILLS, self.project, brief, budget, 4, 8000)
                    selected = set(profile["selected"])
                    self.assertTrue(required <= selected, profile["selected"])
                    self.assertFalse(excluded & selected, profile["selected"])
                    self.assertLessEqual(len(profile["selected"]), 4)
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
