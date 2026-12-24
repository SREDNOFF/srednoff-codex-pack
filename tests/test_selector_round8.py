"""Prevent misspelled fixture references from creating false green evaluations."""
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
SPEC = importlib.util.spec_from_file_location("round8_catalog", ROOT / "scripts/skill_catalog.py")
catalog = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(catalog)
EVAL_SPEC = importlib.util.spec_from_file_location("round8_evaluator", ROOT / "scripts/selector_eval.py")
evaluator = importlib.util.module_from_spec(EVAL_SPEC)
with patch.dict(sys.modules, {"skill_catalog": catalog}):
    EVAL_SPEC.loader.exec_module(evaluator)


class SelectorRound8Tests(unittest.TestCase):
    def test_unknown_references_fail_before_selection(self):
        cases = (
            ("excludedSkills", ["nonexistent-typo-skill"]),
            ("expectedAny", ["test-driven-development", "nonexistent-typo-label"]),
            ("expectedAll", ["nonexistent-typo-label"]),
        )
        for field, values in cases:
            with self.subTest(field=field):
                fixtures = [{"id": "ordinary-typo", "brief": "Python regression test", "budget": "lean", field: values}]
                selector = catalog.selector_module(catalog.SKILLS)
                with patch.object(evaluator, "selector_module", return_value=selector), \
                     patch.object(selector, "select_records") as select:
                    with self.assertRaisesRegex(ValueError, f"ordinary-typo {field} contains unknown labels"):
                        evaluator.evaluate(fixtures, catalog.SKILLS, ROOT, project_scan="off")
                    select.assert_not_called()

    def test_valid_negative_control_and_exact_kernel_labels(self):
        fixtures = [{"id": "docs-only", "brief": "Correct a documentation typo in a command example.",
                     "budget": "lean", "excludedSkills": ["webgl-resource-lifecycle"]}]
        result = evaluator.evaluate(fixtures, catalog.SKILLS, ROOT, project_scan="off")
        self.assertEqual((result["total"], result["passed"], result["failed"]), (1, 1, 0))
        library = [{"name": "fixture-skill"}, {"name": "other-fixture-skill"}]
        kernel = [{"id": "fixture-domain.fixture-capability", "domain_id": "fixture-domain",
                   "capability_slug": "fixture-capability"}]
        evaluator.validate_fixture_references([
            {"id": "exact-labels", "expectedAny": ["fixture-domain", "fixture-capability"],
             "expectedAll": ["fixture-domain.fixture-capability", "fixture-skill"], "excludedSkills": ["other-fixture-skill"]}
        ], library, kernel)
        with self.assertRaisesRegex(ValueError, "excludedSkills contains unknown labels"):
            evaluator.validate_fixture_references([{"id": "domain-is-not-skill", "excludedSkills": ["fixture-domain"]}], library, kernel)

    def test_cli_rejects_misspelled_negative_reference_without_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture = root / "invalid.json"
            fixture.write_text(json.dumps([{"id": "ordinary-typo", "brief": "Correct a README typographical error.",
                                            "budget": "lean", "excludedSkills": ["nonexistent-typo-skill"]}]), encoding="utf-8")
            home = root / "synthetic home"
            home.mkdir()
            env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), CODEX_HOME=str(home),
                       XDG_CONFIG_HOME=str(home / ".config"), PYTHONDONTWRITEBYTECODE="1")
            result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/selector_eval.py"),
                                     "--fixtures", str(fixture), "--project-scan", "off"], cwd=root, env=env,
                                    capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("ordinary-typo excludedSkills contains unknown labels", result.stderr)
            self.assertEqual(result.stdout.strip(), "")
            self.assertEqual(list(home.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
