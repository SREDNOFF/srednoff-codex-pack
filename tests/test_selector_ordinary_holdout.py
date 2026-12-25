"""Deterministic actual-profile checks for bounded ordinary developer tasks."""

from pathlib import Path
import unittest

from scripts import skill_catalog as catalog


class OrdinaryHoldoutProfiles(unittest.TestCase):
    def setUp(self):
        # A nonexistent project is an empty-signal fixture with no write needs.
        self.project = Path(__file__).resolve().with_name("ordinary-holdout-empty-project")
        self.assertFalse(self.project.exists())

    def test_explicit_ordinary_workflows(self):
        cases = (
            ("Prove a Python source distribution can rebuild the wheel with package data", "python-packaging-pyproject-poetry-uv"),
            ("Проверь сборку wheel из исходного дистрибутива Python", "python-packaging-pyproject-poetry-uv"),
            ("Python fixture setup fails halfway through; ensure cleanup runs", "pytest-fixtures-and-parametrization"),
            ("Проверить освобождение ресурсов при частичном сбое pytest fixture", "pytest-fixtures-and-parametrization"),
            ("Check ambiguous local time and DST gap in localized date entry", "localization-i18n-engineering"),
            ("Проверить переход на зимнее время и неоднозначное локальное время в форме", "localization-i18n-engineering"),
            ("Test a controlled checkbox story updates checked state after click", "storybook-interaction-tests"),
            ("Проверь управляемый чекбокс Storybook после клика", "storybook-interaction-tests"),
            ("Build dependency graph in a TypeScript monorepo and test impacted packages", "monorepo-boundary-architecture"),
            ("Проверь открытые экспортные пути пакета в монорепозитории", "monorepo-boundary-architecture"),
            ("Compare JSON values for Python and TypeScript using shared test vectors", "cross-language-test-gate"),
            ("Сравни JSON значения для Python и TypeScript через одни и те же тестовые векторы", "cross-language-test-gate"),
            ("Run mutation testing for a numeric threshold boundary", "mutation-testing-strategy"),
        )
        for budget in ("lean", "balanced"):
            for brief, skill in cases:
                with self.subTest(brief=brief, budget=budget):
                    result = catalog.select_profile(catalog.SKILLS, self.project, brief, budget, 4, 8000)
                    self.assertEqual(result["selected"], [skill])
                    self.assertLessEqual(result["entrypoint_chars"], 8000)
        self.assertFalse(self.project.exists())

    def test_additional_ordinary_workflows(self):
        cases = (
            ("Write regression test for rounding bug before fix", "test-driven-development"),
            ("Добавь регрессионный тест до исправления округления", "test-driven-development"),
            ("Add regression coverage for negative decimal values", "test-driven-development"),
            ("Create a test covering the regression in pagination", "test-driven-development"),
            ("Покрой тестом регрессионный случай округления", "test-driven-development"),
            ("Transform CSV rows into JSON records", "data-import-export-pipeline"),
            ("Преобразуй строки XLSX в JSON", "data-import-export-pipeline"),
            ("Fix Three.js material leak after switching scenes", "webgl-resource-lifecycle"),
            ("Освободи материалы WebGL при размонтировании сцены", "webgl-resource-lifecycle"),
            ("Fix React combobox committing IME composition on Enter", "react-aria-advanced-interactions"),
            ("Исправь React поле ввода: событие compositionend закрывает список", "react-aria-advanced-interactions"),
        )
        documentation = (
            "Correct spelling in README about converting CSV to JSON",
            "Fix README typo about React combobox IME composition",
            "Fix README typo about Three.js material leak",
            "Correct spelling in README about writing a regression test before fix",
        )
        for budget in ("lean", "balanced"):
            for brief, skill in cases:
                with self.subTest(brief=brief, budget=budget):
                    p = catalog.select_profile(catalog.SKILLS, self.project, brief, budget, 4)
                    self.assertEqual(p["selected"], [skill])
            for brief in documentation:
                with self.subTest(brief=brief, budget=budget):
                    p = catalog.select_profile(catalog.SKILLS, self.project, brief, budget, 4)
                    self.assertEqual(p["selected"], ["docs-information-architect-agent"])

    def test_specialist_concepts_across_word_order_and_plural_forms(self):
        positive = (
            ("Ingest a spreadsheet and map its columns to normalized product records", "data-import-export-pipeline"),
            ("React form variants have too many optional props; simplify the API", "react-composition-contracts"),
            ("React autocomplete loses keyboard focus on selection", "react-aria-advanced-interactions"),
            ("Profile unnecessary re-renders in React after updating one row", "react-performance-investigation"),
            ("Next.js client components receive props that fail serialization", "react-server-client-boundary-audit"),
            ("WebGL assets remain retained after unmounting a view", "webgl-resource-lifecycle"),
            ("Design a Three.js renderer and camera layout for screen resizing", "threejs-scene-architecture"),
            ("Build an R3F scene with demand rendering and camera controls", "r3f-scene-pattern-library"),
            ("R3F component hooks drive animation state", "react-three-fiber-components"),
            ("Alembic has multiple revision heads; resolve those", "alembic-migration-workflows"),
            ("Plan a database column migration with backward compatible writes", "database-schema-migration-auditor"),
            ("PostgreSQL index migration must bound lock waits", "postgres-lock-budget-migrations"),
            ("Enable strictNullChecks in tsconfig and resolve type errors", "typescript-strictness-migration"),
            ("Simplify duplicated logic in a function", "code-simplification"),
            ("Extract calculation helpers without changing behavior", "refactoring-coach-agent"),
            ("Add unit tests for an empty cart", "test-driven-development"),
            ("Исправь фокус клавиатуры в выпадающем списке React", "react-aria-advanced-interactions"),
            ("Упрости API React: булевые пропсы конфликтуют", "react-composition-contracts"),
        )
        negative = (
            ("Обнови README, исправь опечатку в React autocomplete keyboard section", "react-aria-advanced-interactions"),
            ("Explain React profiler in docs with no code change", "react-performance-investigation"),
            ("Correct spelling in README about R3F scene demand rendering", "r3f-scene-pattern-library"),
            ("Correct spelling in README about database columns and backward compatible migrations", "database-schema-migration-auditor"),
            ("React is latest, see release notes", "react-performance-investigation"),
            ("Fix a CSS button label", "react-composition-contracts"),
        )
        for budget in ("lean", "balanced"):
            for brief, skill in positive:
                with self.subTest(brief=brief, budget=budget):
                    p = catalog.select_profile(catalog.SKILLS, self.project, brief, budget, 4)
                    self.assertEqual(p["selected"], [skill])
            for brief, skill in negative:
                with self.subTest(brief=brief, budget=budget):
                    p = catalog.select_profile(catalog.SKILLS, self.project, brief, budget, 4)
                    self.assertNotIn(skill, p["selected"])

    def test_documentation_and_test_writing_intent_controls(self):
        for budget in ("lean", "balanced"):
            cases = (
                ("Inspect JavaScript tests and create latest release notes; unit test output is already available.",
                 {"release-notes-changelog-automation"}, {"test-driven-development"}),
                ("Create a report about allegations of misuse of test coverage and failing unit tests.",
                 set(), {"test-driven-development"}),
                ("Create a report about regression test coverage and failed cases.",
                 set(), {"test-driven-development"}),
                ("Explain React rendering profiler for developers in documentation",
                 {"technical-writer-agent"}, {"react-performance-investigation"}),
                ("Document React autocomplete keyboard focus in README",
                 {"technical-writer-agent"}, {"react-aria-advanced-interactions"}),
                ("Write product documentation about how React component props use boolean variants.",
                 {"technical-writer-agent"}, {"react-composition-contracts"}),
                ("Fix React slow renders and add unit tests for the handler",
                 {"react-performance-investigation", "test-driven-development"}, set()),
            )
            for brief, required, excluded in cases:
                with self.subTest(brief=brief, budget=budget):
                    p = catalog.select_profile(catalog.SKILLS, self.project, brief, budget, 4)
                    self.assertTrue(required <= set(p["selected"]), p["selected"])
                    self.assertFalse(excluded & set(p["selected"]), p["selected"])

    def test_explicit_docs_do_not_activate_legacy_test_alias(self):
        tdd = "test-driven-development"
        writer = "technical-writer-agent"
        docs = "docs-information-architect-agent"
        release = "release-notes-changelog-automation"
        cases = (
            ("Write documentation explaining how Python regression tests run; no code changes", {writer}, {tdd}),
            ("Correct README spelling describing TypeScript unit tests, without changing code", {docs}, {tdd}),
            ("Document Go unit tests in the README without changing implementation", {writer}, {tdd}),
            ("Опиши в документации регрессионный тест Python, не меняй код", {writer}, {tdd}),
            ("Create release notes based on existing Python unit test results; do not write tests", {release}, {tdd}),
            ("Fix a README typo in Python unit test instructions and add unit tests for the parser", {docs, tdd}, set()),
            ("Create release notes for Python regression tests; write a unit test for the parser but do not write tests for deleted functions", {release, tdd}, set()),
            ("Add a regression test for rounding integer amounts in Python", {tdd}, set()),
            ("Fix TypeScript unit test that checks an empty list", {tdd}, set()),
            ("Напиши регрессионный тест Python для пустого списка", {tdd}, set()),
            ("Fix a README typo about Python code examples", {docs}, {tdd}),
            ("Write documentation for the Python regression test as well as add unit tests to the parser", {writer, tdd}, set()),
            ("Correct a README typo on the Python regression test then fix its assertion", {docs, tdd}, set()),
            ("Create release notes based on existing Python unit test results; do not write a unit test", {release}, {tdd}),
            ("Write documentation for the Python regression test plus add unit tests to the parser", {tdd}, set()),
            ("Write documentation for the Python regression test, add unit tests to the parser", {tdd}, set()),
            ("Correct a README typo on the Python regression test, fix its assertion", {tdd}, set()),
            ("Correct a README typo on the Python regression test along with fixing its assertion", {tdd}, set()),
        )
        for budget in ("lean", "balanced"):
            for brief, required, excluded in cases:
                with self.subTest(brief=brief, budget=budget):
                    profile = catalog.select_profile(catalog.SKILLS, self.project, brief, budget, 4, 8000)
                    selected = set(profile["selected"])
                    self.assertTrue(required <= selected, profile["selected"])
                    self.assertFalse(excluded & selected, profile["selected"])

    def test_concept_match_boundaries(self):
        module = catalog.selector_module(catalog.SKILLS)
        match = module.concept_groups_match
        self.assertFalse(match("latest release", (("test",),)))
        self.assertFalse(match("reactive data", (("react",),)))
        self.assertTrue(match("REACT THREE-FIBER components", (("react three fiber",), ("component*",))))
        self.assertTrue(match("Next.js renders are costly", (("next.js",), ("render*",))))
        self.assertFalse(match("JSON", (("json",), ())))

    def test_documentation_and_independent_near_negatives(self):
        exact_cases = (
            ("Fix spelling in README about Python source distributions and wheel builds", {"docs-information-architect-agent"}),
            ("Исправь опечатку в README о Storybook checkbox tests", {"docs-information-architect-agent"}),
            ("Document DST timezone examples in README without code changes", {"technical-writer-agent"}),
            ("Only edit prose describing the monorepo dependency graph", {"no-ai-slop", "technical-writer-agent"}),
            ("Fix README spelling and build a Python wheel from source distribution", {"docs-information-architect-agent", "python-packaging-pyproject-poetry-uv"}),
            ("Fix spelling in README comparing Python and TypeScript JSON values from test vectors", {"docs-information-architect-agent"}),
            ("Validate CSV import preview for a Python wheel inventory", {"data-import-export-pipeline"}),
        )
        excluded_cases = (
            ("Check timezone label formatting in a README table; no code change", "localization-i18n-engineering"),
            ("Test checkbox state in a React component without Storybook", "storybook-interaction-tests"),
        )
        for budget in ("lean", "balanced"):
            for brief, expected in exact_cases:
                with self.subTest(brief=brief, budget=budget):
                    result = catalog.select_profile(catalog.SKILLS, self.project, brief, budget, 4, 8000)
                    self.assertEqual(set(result["selected"]), expected)
            for brief, excluded in excluded_cases:
                with self.subTest(brief=brief, budget=budget):
                    result = catalog.select_profile(catalog.SKILLS, self.project, brief, budget, 4, 8000)
                    self.assertNotIn(excluded, result["selected"])
        self.assertFalse(self.project.exists())


if __name__ == "__main__":
    unittest.main()
