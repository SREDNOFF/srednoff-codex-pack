import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash")
PWSH = shutil.which("pwsh") or shutil.which("powershell")
PYTHON = shutil.which("python")


@unittest.skipUnless(BASH and os.name != "nt", "requires Unix Bash")
class BashSyntaxGateTest(unittest.TestCase):
    def test_checks_every_script_not_just_the_first(self):
        probe = subprocess.run([BASH, "-c", "type mapfile"], capture_output=True)
        if probe.returncode:
            self.skipTest("the CI Bash syntax step requires mapfile")
        workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
        steps = workflow["jobs"]["ubuntu"]["steps"]
        gate = next(step["run"] for step in steps if step.get("name") == "Bash syntax")
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "01-valid.sh"
            second = Path(tmp) / "02-second.sh"
            first.write_text("echo first\n", encoding="utf-8")
            env = dict(os.environ, QA_FIRST=str(first), QA_SECOND=str(second))
            env.pop("BASH_ENV", None)
            prefix = "find() { printf '%s\\n' \"$QA_FIRST\" \"$QA_SECOND\"; }\n"
            for source, expected_ok in (("echo second\n", True), ("if true; then\n", False)):
                with self.subTest(expected_ok=expected_ok):
                    second.write_text(source, encoding="utf-8")
                    result = subprocess.run([BASH, "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", prefix + gate],
                                            cwd=tmp, env=env, capture_output=True, text=True, timeout=30)
                    self.assertEqual(result.returncode == 0, expected_ok, result.stdout + result.stderr)


@unittest.skipUnless(PWSH and PYTHON, "requires PowerShell and python on PATH")
class KernelValidationGateTest(unittest.TestCase):
    def run_gate(self, *, build=0, validate=0, quick=0, rebuild=False):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts = root / "package" / "scripts"
            scripts.mkdir(parents=True)
            wrapper = scripts / "validate-quality-cost-kernel.ps1"
            shutil.copyfile(ROOT / "scripts" / wrapper.name, wrapper)
            kernel = root / "package" / ".codex" / "skills" / "quality-cost-skill-kernel" / "scripts"
            kernel.mkdir(parents=True)
            home = root / "home"
            home.mkdir()
            def fixture(path, marker, code):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(f"print({marker!r})\nraise SystemExit({code})\n", encoding="utf-8")
            fixture(kernel / "build_core_catalog.py", "BUILD_FIXTURE", build)
            fixture(kernel / "validate_core_catalog.py", "VALIDATE_FIXTURE", validate)
            if quick is not None:
                fixture(home / "skills" / ".system" / "skill-creator" / "scripts" / "quick_validate.py", "QUICK_FIXTURE", quick)
            command = [PWSH, "-NoProfile", "-File", str(wrapper)]
            if rebuild:
                command.append("-Rebuild")
            env = dict(os.environ, CODEX_HOME=str(home), HOME=str(home), USERPROFILE=str(home))
            return subprocess.run(command, cwd=root, env=env, capture_output=True, text=True, timeout=30)

    def test_build_failure_stops_before_validation(self):
        result = self.run_gate(build=7, rebuild=True)
        self.assertEqual(result.returncode, 7, result.stdout + result.stderr)
        self.assertIn("BUILD_FIXTURE", result.stdout)
        self.assertNotIn("VALIDATE_FIXTURE", result.stdout)
        self.assertNotIn("QUICK_FIXTURE", result.stdout)

    def test_validate_failure_stops_before_optional_validator(self):
        result = self.run_gate(validate=9)
        self.assertEqual(result.returncode, 9, result.stdout + result.stderr)
        self.assertIn("VALIDATE_FIXTURE", result.stdout)
        self.assertNotIn("QUICK_FIXTURE", result.stdout)

    def test_optional_validator_failure_is_not_ignored(self):
        result = self.run_gate(quick=3)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("QUICK_FIXTURE", result.stdout)

    def test_absent_optional_validator_is_reported_as_skip(self):
        result = self.run_gate(quick=None)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("skip skill quick_validate", result.stdout)


if __name__ == "__main__":
    unittest.main()
