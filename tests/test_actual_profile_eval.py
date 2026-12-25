"""Final-profile evaluator tests using only synthetic engineering briefs."""
from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import selector_eval as evaluator


class ActualProfileEvalTests(unittest.TestCase):
    def test_profile_membership_and_exclusion_scoring(self):
        fixtures = [
            {"id": "one", "brief": "Write a regression test that fails before fixing a rounding bug",
             "expectedAll": ["test-driven-development"], "excludedSkills": ["storybook-interaction-tests"]},
            {"id": "two", "brief": "Write a regression test that fails before fixing a rounding bug",
             "expectedAny": ["storybook-interaction-tests"]},
            {"id": "three", "brief": "Write a regression test that fails before fixing a rounding bug",
             "expectedAll": ["storybook-interaction-tests"], "excludedSkills": ["test-driven-development"]},
        ]
        result = evaluator.evaluate_actual_profiles(fixtures, evaluator.SKILLS, 4, 8000)
        self.assertEqual((result["total"], result["passed"], result["failed"]), (3, 1, 2))
        self.assertEqual(result["results"][0]["selected"], ["test-driven-development"])
        self.assertFalse(result["results"][1]["expected_any_matched"])
        self.assertLessEqual(result["results"][0]["entrypoint_chars"], 8000)
        self.assertEqual(result["results"][2]["missing"], ["storybook-interaction-tests"])
        self.assertEqual(result["results"][2]["unwanted"], ["test-driven-development"])

    def test_allowed_extra_distinguishes_membership_from_exact_set(self):
        import ordinary_shadow_eval as shadow
        primary = "test-driven-development"
        extra = "storybook-interaction-tests"
        brief = "Add a regression test to this integer rounding helper."
        selected = [primary, extra]
        legacy_fixture = {"id": "synthetic", "brief": brief, "expectedAny": [primary]}
        with patch.object(evaluator, "select_profile", return_value={"selected": selected, "entrypoint_chars": 80}):
            report = evaluator.evaluate_actual_profiles([legacy_fixture], evaluator.SKILLS)
        self.assertEqual(report["passed"], 1)
        self.assertEqual(report["results"][0]["selected"], selected)
        exact_fixture = {"id": "synthetic", "brief": brief, "kind": "single", "language": "en", "acceptable_sets": [[primary]]}
        strict = shadow.evaluate([exact_fixture], selected, [{"id": "synthetic", "selected": selected}])
        self.assertEqual(strict["metrics"]["positive_complete_recall"], shadow.ratio(1, 1))
        self.assertEqual(strict["metrics"]["positive_exact_set"], shadow.ratio(0, 1))
        self.assertEqual(strict["metrics"]["strict"], shadow.ratio(0, 1))

    def test_unknown_label_rejected_before_profile_invocation(self):
        fixtures = [{"id": "unknown", "brief": "Write a unit test", "expectedAny": ["not-a-real-skill"]}]
        with patch.object(evaluator, "select_profile") as select:
            with self.assertRaisesRegex(ValueError, "unknown labels"):
                evaluator.evaluate_actual_profiles(fixtures, evaluator.SKILLS)
            select.assert_not_called()

    def test_cli_mode_specific_limits_and_legacy_default(self):
        fixture_path = Path(__file__).resolve().parents[1] / "evals" / "ordinary-profile-holdout.json"
        base = ["selector_eval.py", "--fixtures", str(fixture_path)]
        with patch.object(evaluator, "evaluate_actual_profiles", return_value={"failed": 0}) as actual, \
                patch.object(evaluator, "evaluate", return_value={"failed": 0}) as kernel, redirect_stdout(io.StringIO()):
            with patch.object(sys, "argv", base + ["--actual-profile", "--project-scan", "off"]):
                self.assertEqual(evaluator.main(), 0)
            self.assertEqual(actual.call_args.args[-2:], (4, 8000))
            kernel.assert_not_called()
            with patch.object(sys, "argv", base + ["--project-scan", "off"]):
                self.assertEqual(evaluator.main(), 0)
            self.assertEqual(kernel.call_args.args[-2:], (16, "off"))
            with patch.object(sys, "argv", base + ["--actual-profile", "--project-scan", "off", "--max", "3", "--max-entrypoint-chars", "9000"]):
                self.assertEqual(evaluator.main(), 0)
            self.assertEqual(actual.call_args.args[-2:], (3, 9000))

    def test_cli_rejects_ignored_mode_specific_options(self):
        base = ["selector_eval.py", "--fixtures", "unused.json"]
        for options, message in (
                (["--max-entrypoint-chars", "1000"], "requires --actual-profile"),
                (["--actual-profile", "--project-scan", "off", "--project", "."], "is not supported with --actual-profile")):
            with self.subTest(options=options), patch.object(sys, "argv", base + options), redirect_stderr(io.StringIO()) as stderr:
                with self.assertRaises(SystemExit) as caught:
                    evaluator.main()
                self.assertEqual(caught.exception.code, 2)
                self.assertIn(message, stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
