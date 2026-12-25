import importlib.util
import json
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

    def test_go_zero_exit_requires_exact_named_execution_evidence(self):
        lifecycle = ("TestCanceledSendPreservesCause",)
        seeds = ("FuzzCountCRLF", *(f"FuzzCountCRLF/seed#{index}" for index in range(5)))

        def event(action, test=None):
            value = {"Action": action, "Package": "command-line-arguments"}
            if test is not None:
                value["Test"] = test
            return value

        def events(names, skipped=()):
            # Parent begins before its children, then ends after all children.
            output = [event("start"), event("run", names[0])]
            for name in names[1:]:
                output += [event("run", name), event("skip" if name in skipped else "pass", name)]
            output += [event("skip" if names[0] in skipped else "pass", names[0]), event("pass")]
            return output

        def encode(output):
            return "\n".join(json.dumps(value) for value in output) + "\n"

        cases = (
            (encode(events(lifecycle)), encode(events(seeds)), "PASS", "PASS"),
            ("ok command-line-arguments 0.001s [no tests to run]\n", encode(events(seeds)), "FAIL", "PASS"),
            (encode([event("start"), event("pass")]), encode(events(seeds)), "FAIL", "PASS"),
            (encode(events(lifecycle, lifecycle)), encode(events(seeds, (seeds[-1],))), "BLOCKED", "BLOCKED"),
            (encode(events(lifecycle)), encode(events(seeds[:-1])), "PASS", "FAIL"),
            (encode(events(lifecycle)), encode(events(seeds) + [event("pass", seeds[-1])]), "PASS", "FAIL"),
            (encode(events(lifecycle)[1:]), encode(events(seeds)[:-1]), "PASS", "FAIL"),
            (encode(events(("TestOther",))), encode(events(seeds) + [event("fail", seeds[-1])]), "FAIL", "FAIL"),
            (encode(events(lifecycle)) + "not-json\n", encode(events(seeds) + [None]), "FAIL", "FAIL"),
            (encode([event("pass", lifecycle[0]), event("run", lifecycle[0]), event("pass")]),
             encode(events(seeds) + [event("pass")]), "FAIL", "FAIL"),
        )
        for life_output, fuzz_output, life_status, fuzz_status in cases:
            with self.subTest(lifecycle=life_status, fuzz=fuzz_status, life_output=life_output):
                examples = self.example_runner()
                original_run = examples.subprocess.run
                go_commands = []

                def complete(command, **kwargs):
                    if command[:2] == ["/fake/go", "test"]:
                        go_commands.append(command)
                        output = life_output if command[-1].endswith("go_lifecycle_test.go") else fuzz_output
                        return subprocess.CompletedProcess(command, 0, output, "")
                    return original_run(command, **kwargs)

                with patch.object(examples.shutil, "which", return_value=None), \
                     patch.object(examples.subprocess, "check_output", return_value="go version go1.23.1 linux/amd64\n"), \
                     patch.object(examples.subprocess, "run", side_effect=complete):
                    findings = examples.run_examples(ROOT, 30, go="/fake/go")
                for name, status, count in (("go", life_status, 1), ("go-fuzz-seeds", fuzz_status, 6)):
                    self.assertEqual(findings[name]["status"], status, findings[name])
                    self.assertEqual(findings[name].get("observed_passes"), count if status == "PASS" else None)
                self.assertEqual(len(go_commands), 2)
                self.assertTrue(all("-json" in command and "-count=1" in command for command in go_commands))

    def test_rust_zero_exit_requires_exact_named_execution_evidence(self):
        name = "borrow_or_move_depends_on_the_work_lifetime"
        good = (f"running 1 test\ntest {name} ... ok\n\n"
                "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n")
        zero = ("running 0 tests\n\n"
                "test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n")
        ignored = good.replace("... ok", "... ignored, fixture reason").replace("1 passed", "0 passed").replace("0 ignored", "1 ignored")
        cases = ((good, "PASS"), (good.replace("; finished in 0.00s", ""), "PASS"),
                 (zero, "FAIL"), (ignored, "BLOCKED"), ("", "FAIL"),
                 (good.replace(name, "wrong_test"), "FAIL"),
                 (good + good.split("\n\n")[1], "FAIL"),
                 (ignored.replace("ignored, fixture reason", "ok"), "FAIL"),
                 (good.replace("0 filtered out", "1 filtered out"), "FAIL"))
        for output, status in cases:
            with self.subTest(output=output):
                examples = self.example_runner()
                original_run = examples.subprocess.run
                runtime = []
                def complete(command, **kwargs):
                    if command[0] == "/fake/rustc":
                        return subprocess.CompletedProcess(command, 0, "", "")
                    if Path(command[0]).stem == "ownership":
                        runtime.append(command)
                        return subprocess.CompletedProcess(command, 0, output, "")
                    return original_run(command, **kwargs)
                with patch.object(examples.shutil, "which", side_effect=lambda n: "/fake/rustc" if n == "rustc" else None), \
                     patch.object(examples.subprocess, "run", side_effect=complete):
                    findings = examples.run_examples(ROOT, 30)
                self.assertEqual(findings["rust"]["status"], status, findings["rust"])
                self.assertEqual(findings["rust"].get("observed_passes"), 1 if status == "PASS" else None)
                self.assertEqual(len(runtime), 1)
                self.assertEqual(runtime[0][-2:], ["--format", "pretty"])

    def test_cpp_zero_exit_requires_completion_marker(self):
        marker = "owned projection checks passed\n"
        for output, code, status in ((marker, 0, "PASS"), ("", 0, "FAIL"),
                                     ("unrelated output\n", 0, "FAIL"), (marker + marker, 0, "FAIL"),
                                     (marker, 1, "FAIL")):
            with self.subTest(output=output, code=code):
                examples = self.example_runner()
                original_run = examples.subprocess.run
                def complete(command, **kwargs):
                    if command[0] == "/fake/clang++":
                        return subprocess.CompletedProcess(command, 0, "", "")
                    if Path(command[0]).stem == "projection":
                        return subprocess.CompletedProcess(command, code, output, "")
                    return original_run(command, **kwargs)
                with patch.object(examples.shutil, "which", side_effect=lambda n: "/fake/clang++" if n == "clang++" else None), \
                     patch.object(examples.subprocess, "run", side_effect=complete):
                    findings = examples.run_examples(ROOT, 30)
                self.assertEqual(findings["cpp"]["status"], status, findings["cpp"])
                self.assertEqual(findings["cpp"].get("fixture_completion"), "PASS" if status == "PASS" else None)

    def test_typescript_compiler_requires_version_and_honors_explicit_choice(self):
        for explicit, have_node, compiler_version, expected in (
                (False, False, "unrelated tool", "BLOCKED"),
                (False, False, "Version 5.3.2", "BLOCKED"),
                (True, False, "Version 5.4.0", "FAIL"),
                (True, True, "hello", "FAIL"),
                (True, True, "Version 5.3.2", "FAIL")):
            with self.subTest(explicit=explicit, have_node=have_node, compiler_version=compiler_version):
                examples = self.example_runner()
                original_run = examples.subprocess.run
                def which(name):
                    return "/fake/tsc" if name == "tsc" else "/fake/node" if name == "node" and have_node else None
                def version(command, **_kwargs):
                    return "v24.24.0" if command == ["/fake/node", "--version"] else compiler_version
                def complete(command, **kwargs):
                    if command[0] in ("/fake/tsc", "/fake/node"):
                        return subprocess.CompletedProcess(command, 0, "", "")
                    return original_run(command, **kwargs)
                with patch.object(examples.shutil, "which", side_effect=which), \
                     patch.object(examples.subprocess, "check_output", side_effect=version), \
                     patch.object(examples.subprocess, "run", side_effect=complete) as run:
                    cases = examples.run_examples(ROOT, 30, typescript_js="/fake/compiler.js" if explicit else None)
                self.assertEqual(cases["typescript-compiler"]["status"], expected)
                self.assertFalse(any(c.args[0][0] == "/fake/tsc" or "/fake/compiler.js" in c.args[0]
                                     for c in run.call_args_list))

    def test_typescript_compiler_requires_negative_type_control(self):
        for explicit in (False, True):
            for negative_exit, negative_output, positive_exit, expected in (
                    (0, "", 0, "FAIL"),
                    (1, "unrelated compiler failure", 0, "FAIL"),
                    (1, "typecheck-negative.ts(1,7): error TS2322: Type mismatch", 0, "PASS"),
                    (2, "typecheck-negative.ts(1,7): error TS2322: Type mismatch", 1, "FAIL")):
                with self.subTest(explicit=explicit, negative_exit=negative_exit, negative_output=negative_output,
                                  positive_exit=positive_exit):
                    examples = self.example_runner()
                    original_run = examples.subprocess.run
                    compiler = ["/fake/node", "/fake/compiler.js"] if explicit else ["/fake/tsc"]
                    def which(name):
                        return "/fake/tsc" if name == "tsc" else "/fake/node" if name == "node" else None
                    def version(command, **_kwargs):
                        return "v24.24.0" if command == ["/fake/node", "--version"] else "Version 5.4.1"
                    commands = []
                    def complete(command, **kwargs):
                        if command[:len(compiler)] == compiler:
                            commands.append(command)
                            if command[-1].endswith("typecheck-negative.ts"):
                                self.assertIn('"not a number"', Path(command[-1]).read_text(encoding="utf-8"))
                                return subprocess.CompletedProcess(command, negative_exit, negative_output, "")
                            return subprocess.CompletedProcess(command, positive_exit, "", "fixture failed" if positive_exit else "")
                        if command[0] == "/fake/node":
                            return subprocess.CompletedProcess(command, 0, "", "")
                        return original_run(command, **kwargs)
                    with patch.object(examples.shutil, "which", side_effect=which), \
                         patch.object(examples.subprocess, "check_output", side_effect=version), \
                         patch.object(examples.subprocess, "run", side_effect=complete):
                        cases = examples.run_examples(ROOT, 30, typescript_js="/fake/compiler.js" if explicit else None)
                    case = cases["typescript-compiler"]
                    self.assertEqual(case["status"], expected)
                    good_negative = negative_exit in (1, 2) and "TS2322" in negative_output
                    self.assertEqual(case["negative_control"], "PASS" if good_negative else "FAIL")
                    self.assertEqual(len(commands), 2 if good_negative else 1)
                    self.assertTrue(commands[0][-1].endswith("typecheck-negative.ts"))
                    self.assertIn("--strict", commands[0])
                    self.assertIn("--noEmit", commands[0])
                    if good_negative:
                        self.assertTrue(commands[1][-1].endswith("api_type_contract.ts"))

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
