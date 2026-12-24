import importlib.util
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "engineering_evidence", ROOT / "scripts" / "engineering_evidence.py"
)
evidence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evidence)


@unittest.skipUnless(shutil.which("git"), "Git required")
class EngineeringEvidenceTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.git("init", "-q")
        self.file = self.root / "test.txt"
        self.file.write_text("base\n", encoding="utf-8")
        self.git("add", "test.txt")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "base")

    def git(self, *args):
        return evidence.git(self.root, *args)

    def state(self):
        return evidence.snapshot(self.root)

    def test_scope_checks_untracked_and_staged_even_if_worktree_matches_head(self):
        self.file.write_text("staged\n", encoding="utf-8")
        self.git("add", "test.txt")
        self.file.write_text("base\n", encoding="utf-8")
        (self.root / "unrelated.txt").touch()
        state = self.state()
        self.assertEqual(evidence.scope(state, ["test.txt"])["unexpected"], ["unrelated.txt"])
        self.assertEqual(evidence.scope(state, ["unrelated.txt"])["unexpected"], ["test.txt"])
        self.assertEqual(evidence.scope(state, ["test.txt", "unrelated.txt"])["status"], "PASS")

    def test_handoff_detects_changed_bytes_with_same_path(self):
        self.file.write_text("patch A\n", encoding="utf-8")
        record = {"schema_version": 1, "git": self.state()}
        self.assertEqual(evidence.verify_handoff(record, self.state())["status"], "PASS")
        self.file.write_text("patch B\n", encoding="utf-8")
        self.assertEqual(evidence.verify_handoff(record, self.state())["status"], "FAIL")

    def test_handoff_blocks_unverified_untracked_content(self):
        (self.root / "new.txt").touch()
        state = self.state()
        self.assertEqual(
            evidence.verify_handoff({"schema_version": 1, "git": state}, state)["status"], "BLOCKED"
        )

    def test_handoff_rejects_different_schema(self):
        self.assertEqual(
            evidence.verify_handoff({"schema_version": True, "git": self.state()}, self.state())["status"],
            "FAIL",
        )

    def test_scope_detects_staged_gitlink_despite_ignore_all(self):
        first = self.git("rev-parse", "HEAD").decode("ascii").strip()
        self.git("update-index", "--add", "--cacheinfo", f"160000,{first},vendor")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "gitlink")
        second = self.git("rev-parse", "HEAD").decode("ascii").strip()
        self.git("config", "diff.ignoreSubmodules", "all")
        self.git("update-index", "--cacheinfo", f"160000,{second},vendor")
        state = self.state()
        self.assertEqual(evidence.scope(state, [])["unexpected"], ["vendor"])
        nested = self.root / "empty"
        nested.mkdir()
        record = {"schema_version": 2, "git": state, "base_revision": second}
        self.assertEqual(evidence.verify_handoff(record, state, nested, self.root)["status"], "BLOCKED")

    def test_snapshot_blocks_used_external_filter(self):
        self.git("config", "filter.external.clean", "unused-test-command")
        self.assertEqual(self.state()["paths"], [])
        (self.root / "a.txt").write_text("other tracked file\n", encoding="utf-8")
        self.git("add", "a.txt")
        (self.root / ".gitattributes").write_text("a.txt filter=\ntest.txt filter=external\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "external Git filters"):
            self.state()

    def test_v2_handoff_binds_regressions_and_blocks_critical_findings(self):
        fixtures = self.root / "reports"
        fixtures.mkdir()
        self.git("config", "core.excludesFile", str(self.root / ".git" / "info" / "exclude"))
        (self.root / ".git" / "info" / "exclude").write_text("reports/\n", encoding="utf-8")
        state = self.state()
        record = {
            "schema_version": 2, "git": state, "base_revision": state["revision"],
            "objective": "Verify the known failure", "next_action": "Recheck the caller",
            "prior_fixes": [state["revision"]], "open_findings": [],
        }
        trial = {"case": ["", "case"]}
        for phase, child in (("baseline", "<failure/>"), ("patched", "")):
            name = f"{phase}.xml"
            data = f'<testsuite><testcase name="case">{child}</testcase></testsuite>'.encode()
            (fixtures / name).write_bytes(data)
            trial[phase] = {"path": name, "sha256": hashlib.sha256(data).hexdigest()}
        record["regressions"] = [trial]
        self.assertEqual(evidence.verify_handoff(record, state, self.root, fixtures)["status"], "PASS")
        record["open_findings"] = [{"severity": "P1", "summary": "Known regression"}]
        self.assertEqual(evidence.verify_handoff(record, state, self.root, fixtures)["status"], "BLOCKED")
        (fixtures / "patched.xml").write_text("replaced", encoding="utf-8")
        self.assertEqual(evidence.verify_handoff(record, state, self.root, fixtures)["status"], "FAIL")

    def test_vector_diff_distinguishes_boolean_numeric_and_missing(self):
        result = evidence.vector_diff({"a": False, "b": {"flag": None}, "c": 0},
                                      {"a": 0, "b": {}, "d": 0})
        self.assertEqual(result, {"status": "FAIL", "missing": ["c"], "extra": ["d"],
                                  "mismatched": ["a", "b"]})

    def test_snapshot_rejects_assume_unchanged_and_skip_worktree(self):
        for flag in ("assume-unchanged", "skip-worktree"):
            with self.subTest(flag=flag):
                self.git("update-index", f"--{flag}", "test.txt")
                with self.assertRaisesRegex(ValueError, "skip-worktree"):
                    self.state()
                self.git("update-index", f"--no-{flag}", "test.txt")


class JUnitEvidenceTest(unittest.TestCase):
    def test_junit_all_skipped_is_blocked_without_observed_pass(self):
        skipped = evidence.junit_data(b'<testsuite tests="1" skipped="1"><testcase name="case"><skipped/></testcase></testsuite>')
        result = evidence.compare_junit(skipped, skipped)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["after_observed_passes"], 0)
        self.assertEqual(result["recovered"], [])
        self.assertEqual(result["newly_skipped"], [])

    def test_junit_cli_observes_recovery_and_never_accepts_skip_only(self):
        cases = (
            (b'<testcase name="target"><skipped/></testcase>', b'<testcase name="target"><skipped/></testcase>', 2, "BLOCKED", 0),
            (b'<testcase name="target"><failure/></testcase>', b'<testcase name="target"/>', 0, "PASS", 1),
            (b'<testcase name="target"/>', b'<testcase name="target"><failure/></testcase>', 1, "FAIL", 0),
        )
        with TemporaryDirectory() as directory:
            root = Path(directory)
            before, after = root / "before.xml", root / "after.xml"
            unchanged_skip = b'<testcase name="unaffected"><skipped/></testcase>'
            for left, right, code, status, observed in cases:
                with self.subTest(status=status):
                    before.write_bytes(b'<testsuite tests="2">' + left + unchanged_skip + b'</testsuite>')
                    after.write_bytes(b'<testsuite tests="2">' + right + unchanged_skip + b'</testsuite>')
                    result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/engineering_evidence.py"),
                                             "compare-junit", str(before), str(after)], cwd=root,
                                            capture_output=True, text=True, timeout=30)
                    self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                    data = json.loads(result.stdout)
                    self.assertEqual(data["status"], status)
                    self.assertEqual(data["after_observed_passes"], observed)
                    self.assertEqual(data["recovered"], [["", "target"]] if status == "PASS" else [])
                    self.assertEqual(data["scope"], "report comparison only; execution provenance not verified")

    def test_junit_rejects_unaccounted_suite_failures(self):
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            evidence.junit_data(b'<testsuite tests="1" failures="1"><testcase name="case"/></testsuite>')

    def test_vectors_parse_precise_decimal_numbers(self):
        with TemporaryDirectory() as directory:
            report = Path(directory) / "vectors.json"
            report.write_text('{"same":1.0,"different":0.10000000000000001}', encoding="utf-8")
            first = evidence.read_json(report)
            report.write_text('{"same":1,"different":0.1}', encoding="utf-8")
            self.assertEqual(evidence.vector_diff(first, evidence.read_json(report))["mismatched"],
                             ["different"])
    def test_new_failure_takes_precedence_over_unverified_cases(self):
        before = {("", "stale"): "failure", ("", "removed"): "passed", ("", "green"): "passed"}
        after = {("", "stale"): "skipped", ("", "green"): "error"}
        result = evidence.compare_junit(before, after)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["new_failures"], [("", "green")])
        self.assertEqual(result["newly_skipped"], [("", "stale")])
        self.assertEqual(result["removed"], [("", "removed")])
        self.assertEqual(result["recovered"], [])
        self.assertEqual(evidence.compare_junit(before, {("", "green"): "passed"})["status"], "BLOCKED")

    def test_junit_failure_to_pass_and_duplicate_rejection(self):
        with TemporaryDirectory() as directory:
            report = Path(directory) / "results.xml"
            report.write_text(
                '<testsuite><testcase classname="suite" name="case"><failure/></testcase></testsuite>',
                encoding="utf-8",
            )
            before = evidence.junit_cases(report)
            report.write_text(
                '<testsuite><testcase classname="suite" name="case"/></testsuite>', encoding="utf-8"
            )
            result = evidence.compare_junit(before, evidence.junit_cases(report))
            self.assertEqual(result["recovered"], [("suite", "case")])
            self.assertEqual(result["status"], "PASS")
            report.write_text(
                '<testsuite><testcase name="case"/><testcase name="case"/></testsuite>', encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                evidence.junit_cases(report)


class LocalSkillExamplesTest(unittest.TestCase):
    def run_example(self, skill, filename, *args):
        script = ROOT / ".codex/skills" / skill / "references" / filename
        with TemporaryDirectory() as directory:
            return subprocess.run([sys.executable, "-B", str(script), *args], cwd=directory,
                                  capture_output=True, text=True, timeout=30)

    def test_tdd_example_fails_on_intended_behavior_then_passes(self):
        before = self.run_example("test-driven-development", "local_red_green.py", "--baseline")
        self.assertEqual(before.returncode, 1, before.stdout + before.stderr)
        self.assertIn("FAIL: test_mixed_case_label", before.stderr)
        self.assertIn("Ran 2 tests", before.stderr)
        self.assertIn("failures=1", before.stderr)
        after = self.run_example("test-driven-development", "local_red_green.py")
        self.assertEqual(after.returncode, 0, after.stdout + after.stderr)
        self.assertIn("Ran 2 tests", after.stderr)
        self.assertIn("OK", after.stderr)

    def test_architect_and_qa_examples_execute_their_local_contracts(self):
        for skill, filename, count in (("test-architect-agent", "local_layer_contract.py", 3),
                                       ("qa-automation-agent", "local_form_contract.py", 2)):
            with self.subTest(skill=skill):
                result = self.run_example(skill, filename)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn(f"Ran {count} tests", result.stderr)
                self.assertIn("OK", result.stderr)

    def test_qa_local_oracle_rejects_deliberate_invalid_state_mutation(self):
        result = self.run_example("qa-automation-agent", "local_form_contract.py", "--mutant")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("FAIL: test_invalid_submission_preserves_existing_value", result.stderr)
        self.assertIn("Ran 2 tests", result.stderr)
        self.assertIn("failures=1", result.stderr)

    def test_optional_browser_example_missing_tool_is_blocked(self):
        result = self.run_example("qa-automation-agent", "local_browser_form.py", "--chromium", "missing-chromium")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("BLOCKED", result.stdout)
