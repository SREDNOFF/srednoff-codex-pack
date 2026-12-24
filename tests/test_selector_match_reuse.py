"""Selection-local string-match reuse preserves ordinary routing exactly."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import skill_catalog as catalog


class SelectorMatchReuseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selector = catalog.selector_module(catalog.SKILLS)
        cls.kernel = cls.selector.load_json(catalog.SKILLS / 'quality-cost-skill-kernel/references/core-3000-capabilities.json')

    def test_match_counts_and_fresh_input(self):
        selector = self.selector
        terms = {term for row in self.kernel for term in row['selection_terms']}
        signals = {signal.lower() for row in self.kernel for signal in row['file_signals']}
        self.assertGreater(sum(len(row['selection_terms']) for row in self.kernel), len(terms))
        self.assertGreater(sum(len(row['file_signals']) for row in self.kernel), len(signals))
        for project, files in (
                ('typescript package local example', ['src/index.ts', 'package.json']),
                ('python local example', ['tests/test_example.py', 'pyproject.toml']),
                ('typescript package local example', ['src/index.ts', 'package.json'])):
            with self.subTest(project=project), \
                    patch.object(selector, 'term_score', wraps=selector.term_score) as term, \
                    patch.object(selector, 'matches_file_signal', wraps=selector.matches_file_signal) as signal:
                brief = 'local regression test'
                selector.select_records(self.kernel, brief, project, files, 'balanced', 4)
                self.assertEqual(term.call_count, 2 * len(terms))
                self.assertEqual({call.args for call in term.call_args_list},
                                 {(value, text) for value in terms for text in (brief, project)})
                self.assertEqual(signal.call_count, len(signals))
                self.assertEqual({call.args for call in signal.call_args_list},
                                 {(value, '\n'.join(files).lower(), project) for value in signals})

    def test_exact_scores_and_order_against_record_by_record_matching(self):
        selector = self.selector
        original = selector.score_record
        for brief, project, files in (
                ('Fix a Python rounding regression', 'python fixtures\npyproject.toml', ['pyproject.toml']),
                ('Migrate TypeScript to strict mode', 'typescript\npackage.json\nnode build', ['package.json']),
                ('Preview duplicate rows before CSV import', 'data import\nreadme example', ['README.md'])):
            for budget in ('lean', 'balanced', 'deep', 'turbo'):
                with self.subTest(brief=brief, budget=budget):
                    brief, project = selector.normalize(brief), selector.normalize(project)
                    actual_scores, reference_scores = [], []

                    def cached(*args, **kwargs):
                        score = original(*args, **kwargs)
                        actual_scores.append(score)
                        return score

                    def reference(*args, **kwargs):
                        kwargs.pop('term_matches', None)
                        kwargs.pop('file_matches', None)
                        score = original(*args, **kwargs)
                        reference_scores.append(score)
                        return score

                    with patch.object(selector, 'score_record', side_effect=cached):
                        actual = selector.select_records(self.kernel, brief, project, files, budget, 4)
                    with patch.object(selector, 'score_record', side_effect=reference):
                        expected = selector.select_records(self.kernel, brief, project, files, budget, 4)
                    self.assertEqual(len(actual_scores), len(self.kernel))
                    self.assertEqual(actual_scores, reference_scores)
                    self.assertEqual(actual, expected)


if __name__ == '__main__':
    unittest.main()
