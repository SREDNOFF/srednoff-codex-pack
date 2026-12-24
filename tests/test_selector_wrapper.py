"""Selector CLI exit code contract using an isolated synthetic package."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
PS = shutil.which("pwsh") or shutil.which("powershell")


@unittest.skipUnless(PS and shutil.which("python"), "PowerShell and python required")
class SelectorWrapperTests(unittest.TestCase):
    def test_native_exit_code_is_propagated(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            package = base / "package with spaces"
            scripts = package / "scripts"
            scripts.mkdir(parents=True)
            wrapper = scripts / "select-quality-cost-capabilities.ps1"
            shutil.copyfile(REPO / "scripts" / wrapper.name, wrapper)
            selector = package / ".codex/skills/quality-cost-skill-kernel/scripts/select_core_capabilities.py"
            selector.parent.mkdir(parents=True)
            home = base / "home"
            home.mkdir()
            environment = dict(os.environ, CODEX_HOME=str(home), PYTHONDONTWRITEBYTECODE="1")
            for code in (0, 7):
                with self.subTest(exit_code=code):
                    selector.write_text(f"print('synthetic selector')\nraise SystemExit({code})\n", encoding="utf-8")
                    result = subprocess.run([PS, "-NoProfile", "-NonInteractive", "-File", str(wrapper),
                                             "-ProjectPath", str(package), "-ProjectScan", "off"],
                                            cwd=base, env=environment, capture_output=True, text=True, timeout=30)
                    self.assertIn("synthetic selector", result.stdout, result.stderr)
                    self.assertEqual(result.returncode, code, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
