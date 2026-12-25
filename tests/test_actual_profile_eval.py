"""Final-profile evaluator tests using only synthetic engineering briefs."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import selector_eval as evaluator


class ActualProfileEvalTests(unittest.TestCase):
    def test_exact_profile_and_exclusion_scoring(self):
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

    def test_unknown_label_rejected_before_profile_invocation(self):
        fixtures = [{"id": "unknown", "brief": "Write a unit test", "expectedAny": ["not-a-real-skill"]}]
        with patch.object(evaluator, "select_profile") as select:
            with self.assertRaisesRegex(ValueError, "unknown labels"):
                evaluator.evaluate_actual_profiles(fixtures, evaluator.SKILLS)
            select.assert_not_called()


if __name__ == "__main__":
    unittest.main()
