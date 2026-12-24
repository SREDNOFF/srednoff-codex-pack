import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
PS = shutil.which("pwsh") or shutil.which("powershell")
KERNEL = "quality-cost-skill-kernel/references/core-3000-capabilities.json"


@unittest.skipUnless(PS, "PowerShell is unavailable")
class StatusRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.home = self.root / "home"
        self.project = self.root / "project"
        self.script = self.home / "scripts/srednoff-os-status.ps1"
        self.script.parent.mkdir(parents=True)
        shutil.copy2(REPO / "scripts/srednoff-os-status.ps1", self.script)
        self.env = dict(os.environ, CODEX_HOME=str(self.home))
        self.kernel = json.dumps([0] * 4500)
        self.write(self.home / "AGENTS.md", "Srednoff OS")
        self.write(self.home / "srednoff-os/version.json", '{"version":"v2.3.0"}')
        self.write(self.home / "skill-index.json", '[{"name":"a"},{"name":"b"}]')
        self.write(self.home / "scripts/srednoff-os-doctor.ps1", "# synthetic fixture")
        self.write(self.home / "scripts/select-quality-cost-capabilities.ps1", "# synthetic fixture")
        self.write(self.home / "skills" / KERNEL, self.kernel)
        self.write(self.project / "AGENTS.md", "Srednoff OS")
        self.write(self.project / ".codex/skills" / KERNEL, self.kernel)
        self.template = self.home / "templates/codex-md-os"

    @staticmethod
    def write(path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def make_template(self, root):
        self.write(root / ".srednoff-package.json", '{"schema_version":1,"kind":"srednoff-os-distribution"}')
        self.write(root / "AGENTS.md", "Srednoff OS")
        for name in ("init-codex-project.ps1", "init-codex-project.sh", "skill_catalog.py", "init_project_files.py"):
            self.write(root / "scripts" / name, "# synthetic fixture")
        self.write(root / ".codex/skills" / KERNEL, self.kernel)

    def status(self, *args, script=None):
        result = subprocess.run([PS, "-NoProfile", "-NonInteractive", "-File", str(script or self.script),
                                 "-ProjectPath", str(self.project), *args], env=self.env,
                                cwd=self.root, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return json.loads(result.stdout) if "-Json" in args else result.stdout

    def test_existing_home_is_not_a_distribution_template(self):
        result = self.status("-Json")
        self.assertFalse(result["checks"]["Template"])
        self.assertEqual(result["package_status"], "WARN")
        self.template.mkdir(parents=True)
        self.write(self.template / ".srednoff-package.json", "invalid")
        self.assertFalse(self.status("-Json")["checks"]["Template"])
        self.make_template(self.template)
        result = self.status("-Json")
        self.assertTrue(result["checks"]["Template"])
        self.assertEqual(result["package_status"], "OK")
        (self.template / "scripts/skill_catalog.py").unlink()
        self.assertFalse(self.status("-Json")["checks"]["Template"])

    def test_project_state_agrees_with_named_entrypoint_check(self):
        self.make_template(self.template)
        self.write(self.project / "AGENTS.md", "Unrelated user instructions")
        result = self.status("-Json")
        self.assertFalse(result["checks"]["ProjectNamed"])
        self.assertEqual(result["project_status"], "SYNC_NEEDED")
        self.assertIn(" | project=SYNC_NEEDED |", self.status())
        self.write(self.project / "AGENTS.md", "Srednoff OS")
        self.assertEqual(self.status("-Json")["project_status"], "OK")
        self.assertIn(" | project=OK |", self.status())

    def test_valid_local_distribution_can_be_its_own_template(self):
        package = self.root / "distribution"
        self.make_template(package)
        local_script = package / "scripts/srednoff-os-status.ps1"
        shutil.copy2(self.script, local_script)
        self.assertTrue(self.status("-Json", script=local_script)["checks"]["Template"])


if __name__ == "__main__":
    unittest.main()
