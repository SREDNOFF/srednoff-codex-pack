import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PS = shutil.which("pwsh") or shutil.which("powershell")


class ExampleCoverageTest(unittest.TestCase):
    def test_missing_compiler_checks_are_explicit(self):
        spec = importlib.util.spec_from_file_location("examples", ROOT / "scripts/validate_engineering_examples.py")
        examples = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(examples)
        with patch.object(examples.shutil, "which", return_value=None):
            cases = examples.run_examples(ROOT, 30)
        self.assertEqual(set(cases), {"python", "node", "typescript-runtime", "typescript-compiler",
                                     "go", "go-fuzz-seeds", "rust-compile", "rust", "cpp-compile", "cpp", "kotlin"})
        self.assertEqual(cases["python"]["status"], "PASS")
        for name in set(cases) - {"python"}:
            self.assertEqual(cases[name]["status"], "BLOCKED", name)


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
