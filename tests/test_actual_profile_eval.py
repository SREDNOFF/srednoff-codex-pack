"""Final-profile evaluator tests using only synthetic engineering briefs."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import subprocess
import tempfile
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

    def test_kernel_evaluation_uses_cli_project_scan_bounds(self):
        fixture = {"id": "late-config", "brief": "Fix the calculation in this module", "budget": "balanced",
                   "expectedAll": ["node-package-release-engineering"], "excludedSkills": ["frontend-design-system"]}
        selector = evaluator.SKILLS / "quality-cost-skill-kernel/scripts/select_core_capabilities.py"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / "project"
            project.mkdir()
            (project / "package.json").write_text('{"dependencies": {"react": "^19", "typescript": "^5", "next": "^15"}}', encoding="utf-8")
            (project / "pyproject.toml").write_text("[project]\nname = 'sample'\ndependencies = ['pydantic', 'pytest']", encoding="utf-8")
            (project / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
            fixture_path = root / "fixtures.json"
            fixture_path.write_text(json.dumps([fixture]), encoding="utf-8")
            output = root / "selector-result.json"
            for size in (100, 300):
                for i in range(size):
                    (project / f"000-sample-{i:03}.txt").touch()
                for mode in ("auto", "full", "off"):
                    with self.subTest(size=size, mode=mode):
                        subprocess.run([sys.executable, "-B", str(selector), "--project", str(project),
                            "--project-scan", mode, "--brief", fixture["brief"], "--budget", fixture["budget"],
                            "--max", "4", "--json-output", str(output)], capture_output=True, check=True, timeout=30)
                        rows = json.loads(output.read_text(encoding="utf-8"))
                        names = sorted({item["name"] for row in rows for item in row.get("mapped_skills", [])})
                        labels = evaluator.selected_labels(rows)
                        expected_pass = set(fixture["expectedAll"]) <= labels and not (set(fixture["excludedSkills"]) & set(names))
                        measured = subprocess.run([sys.executable, "-B", str(Path(evaluator.__file__)), "--fixtures", str(fixture_path),
                            "--project", str(project), "--project-scan", mode, "--max", "4"], capture_output=True, timeout=30)
                        report = json.loads(measured.stdout)
                        self.assertEqual(measured.returncode, int(not expected_pass))
                        self.assertEqual(report["results"][0]["mapped_skills"], names)
                        self.assertEqual(report["results"][0]["passed"], expected_pass)
                        if size == 100 and mode in ("auto", "off"):
                            self.assertEqual(evaluator.evaluate([fixture], evaluator.SKILLS, project, 4, mode == "auto"), report)

    def test_cli_rejects_ambiguous_fixture_json_in_both_modes(self):
        prefix = '[{"id":"s","brief":"Write a regression test that fails before fixing a rounding bug",'
        primary = '"expectedAll":["test-driven-development"]'
        malformed = (
            (prefix+'"expectedAll":["storybook-interaction-tests"],'+primary+'}]', "duplicate JSON key"),
            (prefix+primary+',"excludedSkills":["test-driven-development"],"excludedSkills":[]}]', "duplicate JSON key"),
            (prefix+primary+',"reason":{"label":"first","label":"second"}}]', "duplicate JSON key"),
            *((prefix+primary+',"reason":'+value+'}]', "invalid JSON constant")
              for value in ("NaN", "Infinity", "-Infinity")),
        )
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixtures.json"
            def run(extra):
                return subprocess.run([sys.executable, "-B", str(Path(evaluator.__file__)),
                    "--fixtures", str(fixture), "--project-scan", "off", "--max", "4", *extra],
                    capture_output=True, timeout=30)
            for raw, diagnostic in malformed:
                fixture.write_text(raw, encoding="utf-8")
                for extra in ([], ["--actual-profile"]):
                    with self.subTest(diagnostic=diagnostic, extra=extra):
                        result = run(extra)
                        self.assertEqual(result.returncode, 2, result.stderr)
                        self.assertEqual(result.stdout.strip(), b"")
                        self.assertIn(diagnostic.encode(), result.stderr)
            fixture.write_bytes(b"\xef\xbb\xbf" + (prefix+primary+',"excludedSkills":["storybook-interaction-tests"],"reason":"Контроль"}]').encode("utf-8"))
            for extra in ([], ["--actual-profile"]):
                result = run(extra)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["passed"], 1)
            fixture.write_bytes(b"\xef\xbb\xbf" + (prefix+'"expectedAll":["storybook-interaction-tests"],"excludedSkills":["test-driven-development"]}]').encode("utf-8"))
            for extra in ([], ["--actual-profile"]):
                result = run(extra)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(json.loads(result.stdout)["failed"], 1)

    def test_duplicate_fixture_key_diagnostic_is_bounded_and_ascii(self):
        key = "я" + "A" * 1000
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixtures.json"
            quoted = json.dumps(key, ensure_ascii=False)
            fixture.write_text("[{" + quoted + ":1," + quoted + ":2}]", encoding="utf-8")
            with self.assertRaises(ValueError) as caught:
                evaluator.read_fixtures(fixture)
            message = str(caught.exception)
            self.assertTrue(message.isascii())
            self.assertLess(len(message), 200)
            self.assertNotIn(key, message)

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
