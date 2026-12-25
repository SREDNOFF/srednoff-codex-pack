import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PS = shutil.which("pwsh") or shutil.which("powershell")


class ExampleCoverageTest(unittest.TestCase):
    @staticmethod
    def example_runner():
        spec = importlib.util.spec_from_file_location("examples", ROOT / "scripts/validate_engineering_examples.py")
        examples = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(examples)
        return examples

    def test_missing_compiler_checks_are_explicit(self):
        examples = self.example_runner()
        with patch.object(examples.shutil, "which", return_value=None):
            cases = examples.run_examples(ROOT, 30)
        self.assertEqual(set(cases), {"python", "python-queue-shutdown", "node", "typescript-runtime", "typescript-compiler",
                                     "go", "go-fuzz-seeds", "rust-compile", "rust", "cpp-compile", "cpp", "kotlin"})
        self.assertEqual(cases["python"]["status"], "PASS")
        self.assertEqual(cases["python"]["observed_passes"], 1)
        if sys.version_info >= (3, 13):
            self.assertEqual(cases["python-queue-shutdown"]["status"], "PASS")
            self.assertEqual(cases["python-queue-shutdown"]["observed_passes"], 2)
        else:
            self.assertEqual(cases["python-queue-shutdown"]["status"], "BLOCKED")
            self.assertIn("3.13+", cases["python-queue-shutdown"]["reason"])
        for name in set(cases) - {"python", "python-queue-shutdown"}:
            self.assertEqual(cases[name]["status"], "BLOCKED", name)

    def test_discovered_non_go_executable_is_blocked_not_run_as_compiler(self):
        examples = self.example_runner()
        with patch.object(examples.shutil, "which", side_effect=lambda name: "/fake/go" if name == "go" else None), \
             patch.object(examples.subprocess, "check_output", side_effect=subprocess.CalledProcessError(1, ["go", "version"])):
            cases = examples.run_examples(ROOT, 30)
        self.assertEqual(cases["go"]["status"], "BLOCKED")
        self.assertEqual(cases["go-fuzz-seeds"]["status"], "BLOCKED")
        self.assertIn("not verified", cases["go"]["reason"])

    def test_explicit_incompatible_go_fails_and_verified_go_test_failure_stays_failure(self):
        examples = self.example_runner()
        with patch.object(examples.shutil, "which", return_value=None), \
             patch.object(examples.subprocess, "check_output", return_value="Go: Unknown option: version"):
            cases = examples.run_examples(ROOT, 30, go="/fake/go")
        self.assertEqual(cases["go"]["status"], "FAIL")
        self.assertEqual(cases["go-fuzz-seeds"]["status"], "FAIL")

        original_run = examples.subprocess.run
        def run(command, **kwargs):
            if command[:2] == ["/fake/go", "test"]:
                return subprocess.CompletedProcess(command, 1, "", "test failed")
            return original_run(command, **kwargs)
        for version in ("go version go1.23.1 linux/amd64\n", "go version go1.23.1 X:boringcrypto linux/amd64\n"):
            with self.subTest(version=version), \
                 patch.object(examples.shutil, "which", return_value=None), \
                 patch.object(examples.subprocess, "check_output", return_value=version), \
                 patch.object(examples.subprocess, "run", side_effect=run):
                cases = examples.run_examples(ROOT, 30, go="/fake/go")
                self.assertEqual(cases["go"]["status"], "FAIL")
                self.assertEqual(cases["go-fuzz-seeds"]["status"], "FAIL")
                self.assertEqual(cases["go"]["diagnostic"], "test failed")

    def test_python_runtime_paths_mocked_without_other_compilers(self):
        for minor in (12, 13):
            with self.subTest(minor=minor):
                examples = self.example_runner()
                def complete(command, **_kwargs):
                    count = 1 if command[-1] == "TaskGroupOwnershipTest" else 2
                    return subprocess.CompletedProcess(command, 0, "", f"Ran {count} test{'s' if count > 1 else ''} in 0.001s\n\nOK\n")
                with patch.object(examples.sys, "version_info", (3, minor, 0)), \
                     patch.object(examples.shutil, "which", return_value=None), \
                     patch.object(examples.subprocess, "run", side_effect=complete) as run:
                    cases = examples.run_examples(ROOT, 30)
                self.assertEqual(cases["python"]["observed_passes"], 1)
                self.assertEqual(run.call_args_list[0].args[0][-1], "TaskGroupOwnershipTest")
                if minor == 13:
                    self.assertEqual(run.call_args_list[1].args[0][-1], "QueueShutdownTests")
                    self.assertEqual(run.call_count, 2)
                    self.assertEqual(cases["python-queue-shutdown"]["observed_passes"], 2)
                else:
                    self.assertEqual(run.call_count, 1)
                    self.assertEqual(cases["python-queue-shutdown"]["status"], "BLOCKED")

    def test_node_zero_exit_requires_exact_tap_evidence(self):
        def tap(tests, passed, failed=0, cancelled=0, skipped=0, todo=0):
            return (f"# tests {tests}\n# pass {passed}\n# fail {failed}\n"
                    f"# cancelled {cancelled}\n# skipped {skipped}\n# todo {todo}\n")
        for output, status in ((tap(2, 2), "PASS"), (tap(0, 0), "FAIL"),
                               (tap(2, 1, skipped=1), "BLOCKED"),
                               (tap(2, 1, todo=1), "BLOCKED"),
                               (tap(2, 1, failed=1), "FAIL"),
                               (tap(2, 1, cancelled=1), "FAIL"),
                               (tap(2, 2) + "# pass 2\n", "FAIL"),
                               ("unrelated successful output", "FAIL")):
            with self.subTest(output=output):
                examples = self.example_runner()
                original_run = examples.subprocess.run
                def complete(command, **kwargs):
                    if command[:2] == ["/fake/node", "--test"]:
                        return subprocess.CompletedProcess(command, 0, output, "")
                    if command[0] == "/fake/node":
                        return subprocess.CompletedProcess(command, 0, "", "")
                    return original_run(command, **kwargs)
                with patch.object(examples.shutil, "which", side_effect=lambda n: "/fake/node" if n == "node" else None), \
                     patch.object(examples.subprocess, "check_output", return_value="v24.24.0\n"), \
                     patch.object(examples.subprocess, "run", side_effect=complete):
                    case = examples.run_examples(ROOT, 30)["node"]
                self.assertEqual(case["status"], status)
                self.assertEqual(case.get("observed_passes"), 2 if status == "PASS" else None)

    def test_python_zero_exit_is_not_enough_for_exact_unittest_evidence(self):
        for summary, status in (("Ran 2 tests in 0.001s\n\nOK (skipped=2)\n", "BLOCKED"),
                                ("Ran 20 tests in 0.001s\n\nOK\n", "FAIL"),
                                ("OK\n", "FAIL"),
                                ("Ran 2 tests in 0.001s\n\nOK (expected failures=1)\n", "BLOCKED")):
            with self.subTest(summary=summary):
                examples = self.example_runner()
                def complete(command, **_kwargs):
                    output = "Ran 1 test in 0.001s\n\nOK\n" if command[-1] == "TaskGroupOwnershipTest" else summary
                    return subprocess.CompletedProcess(command, 0, "", output)
                with patch.object(examples.sys, "version_info", (3, 13, 0)), \
                     patch.object(examples.shutil, "which", return_value=None), \
                     patch.object(examples.subprocess, "run", side_effect=complete):
                    cases = examples.run_examples(ROOT, 30)
                self.assertEqual(cases["python-queue-shutdown"]["status"], status)
                self.assertNotIn("observed_passes", cases["python-queue-shutdown"])


@unittest.skipUnless(PS, "PowerShell unavailable")
class FastSkillValidatorTest(unittest.TestCase):
    def test_fast_validator_rejects_empty_and_unterminated_manifests(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skills"
            root.mkdir()
            env = dict(os.environ, CODEX_HOME=str(root.parent))
            cmd = [PS, "-NoProfile", "-NonInteractive", "-File", str(ROOT / "scripts/quick-validate-all-skills.ps1"),
                   "-SkillsRoot", str(root), "-Mode", "fast"]
            def run(*extra):
                return subprocess.run([*cmd, *extra], cwd=tmp, env=env, capture_output=True, text=True, timeout=30)
            self.assertNotEqual(run().returncode, 0)
            manifest = root / "fixture-skill" / "SKILL.md"
            manifest.parent.mkdir()
            raw = "---\nname: fixture-skill\ndescription: Validate a simple public fixture.\n"
            manifest.write_text(raw, encoding="utf-8")
            self.assertNotEqual(run().returncode, 0)
            manifest.write_text(raw + "---\n# Skill\n", encoding="utf-8")
            result = run()
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("validated ok: 1", result.stdout)
            self.assertNotEqual(run("-MaxFailures", "0").returncode, 0)


if __name__ == "__main__":
    unittest.main()
