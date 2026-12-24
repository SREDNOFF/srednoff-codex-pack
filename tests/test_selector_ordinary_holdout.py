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
