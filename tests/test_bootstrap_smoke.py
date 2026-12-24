import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
PS = shutil.which("powershell" if os.name == "nt" else "pwsh")


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.env = dict(os.environ, CODEX_HOME=str(self.home))

    def tearDown(self):
        self.temp.cleanup()

    def ps(self, script, *args, success=True):
        result = subprocess.run([PS, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script), *map(str, args)],
                                env=self.env, cwd=REPO, text=True, capture_output=True, timeout=180)
        if success:
            self.assertEqual(result.returncode, 0, result.stdout[-3000:] + result.stderr[-3000:])
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def assert_compact(self, active, index):
        self.assertEqual(len(list(active.rglob("SKILL.md"))), 4)
        self.assertEqual(len(json.loads(index.read_text(encoding="utf-8-sig"))), 416)

    @unittest.skipUnless(PS, "PowerShell is unavailable")
    def test_fresh_project_and_no_accidental_project_as_template(self):
        project = self.root / "project"
        self.ps(REPO / "scripts/init-codex-project.ps1", "-ProjectPath", project,
                "-Brief", "Blender product model", "-MaxSkills", 3)
        self.assert_compact(project / ".codex/skills", project / ".codex/skill-index.json")
        for script in ("test-srednoff-os-bundles.ps1", "test-srednoff-os-agents.ps1"):
            self.ps(project / "scripts" / script, "-ProjectPath", project)
        metadata = self.ps(project / "scripts/quick-validate-all-skills.ps1",
                           "-SkillsRoot", project / ".codex/skills")
        self.assertIn("416", metadata.stdout)
        memory = subprocess.run([sys.executable, str(project / "scripts/engineering_memory.py"),
                                 "--package", str(project)], check=False, capture_output=True)
        self.assertEqual(memory.returncode, 0, memory.stdout + memory.stderr)
        self.assertEqual(json.loads(memory.stdout)["promoted"], [])
        result = self.ps(project / "scripts/init-codex-project.ps1", "-ProjectPath", self.root / "other", success=False)
        self.assertIn("distribution template", result.stderr)

    @unittest.skipUnless(PS, "PowerShell is unavailable")
    def test_fresh_install_preserves_personal_and_reinstall_stops(self):
        instructions = self.home / "AGENTS.md"
        instructions.write_text("Personal instructions stay.")
        self.ps(REPO / "scripts/install-codex-md-os.ps1")
        self.assertTrue(instructions.read_text(encoding="utf-8-sig").startswith("Personal instructions stay."))
        self.assert_compact(self.home / "skills", self.home / "skill-index.json")
        status_script = self.home / "scripts/srednoff-os-status.ps1"
        def status():
            return json.loads(self.ps(status_script, "-ProjectPath", REPO, "-Json").stdout)
        result = status()
        self.assertEqual((result["package_status"], result["status"], result["hook_configuration"]),
                         ("OK", "WARN", "NOT_CONFIGURED"))
        hooks = self.home / "hooks.json"
        hooks.write_text('{"hooks":{}}', encoding="utf-8")
        self.assertEqual(status()["hook_configuration"], "INCOMPLETE_CONFIG")
        hooks.write_text((REPO / "hooks.example.json").read_text(encoding="utf-8"), encoding="utf-8")
        result = status()
        self.assertEqual(result["hook_configuration"], "CONFIGURED")
        self.assertEqual(result["hook_trust"], "NOT_VERIFIED")
        before = hashlib.sha256(instructions.read_bytes()).hexdigest()
        self.ps(REPO / "scripts/install-codex-md-os.ps1", success=False)
        self.assertEqual(before, hashlib.sha256(instructions.read_bytes()).hexdigest())

    @unittest.skipIf(os.name == "nt" or not shutil.which("bash"), "Portable Bash smoke runs on Unix")
    def test_fresh_bash_project_has_full_docs_and_compact_index(self):
        project = self.root / "bash-project"
        result = subprocess.run(["bash", str(REPO / "scripts/init-codex-project.sh"), str(project), "Blender product model"],
                                env=self.env, cwd=REPO, text=True, capture_output=True, timeout=180)
        self.assertEqual(result.returncode, 0, result.stdout[-3000:] + result.stderr[-3000:])
        self.assert_compact(project / ".codex/skills", project / ".codex/skill-index.json")
        self.assertTrue((project / "docs/README.md").is_file())
        self.assertTrue((project / ".agent/SREDNOFF_OS_OPERATING_RULES.md").is_file())


    @unittest.skipIf(os.name == "nt" or not shutil.which("bash"), "Portable Bash smoke runs on Unix")
    def test_bash_global_install_then_init_preserves_docs_and_compact_index(self):
        package = self.root / "package"
        # Installer normalizes its own scripts' modes; isolate the source checkout too.
        shutil.copytree(REPO, package, symlinks=True, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
        env = dict(self.env, HOME=str(self.home), USERPROFILE=str(self.home),
                   XDG_CONFIG_HOME=str(self.home / ".config"), PYTHONDONTWRITEBYTECODE="1")
        env.pop("BASH_ENV", None)
        env.pop("SREDNOFF_LEGACY_DISCOVERY", None)
        instructions = self.home / "AGENTS.md"
        instructions.write_text("Personal instructions stay.")
        template = self.home / "templates/codex-md-os"
        project = self.root / "project with spaces"
        for script, args in ((package / "scripts/install-codex-md-os.sh", []),
                             (template / "scripts/init-codex-project.sh", [str(project), "Blender product model"])):
            result = subprocess.run(["bash", str(script), *args], env=env, cwd=package,
                                    text=True, capture_output=True, timeout=180)
            self.assertEqual(result.returncode, 0, result.stdout[-3000:] + result.stderr[-3000:])
        for root in (self.home, template, project):
            for doc in ("README.md", "validation.md"):
                self.assertEqual((root / "docs" / doc).read_bytes(), (REPO / "docs" / doc).read_bytes())
        self.assertTrue(instructions.read_text().startswith("Personal instructions stay."))
        self.assert_compact(self.home / "skills", self.home / "skill-index.json")
        self.assert_compact(project / ".codex/skills", project / ".codex/skill-index.json")
        before = hashlib.sha256(instructions.read_bytes()).hexdigest()
        failed = subprocess.run(["bash", str(package / "scripts/install-codex-md-os.sh")], env=env, cwd=package,
                                text=True, capture_output=True, timeout=30)
        self.assertNotEqual(failed.returncode, 0)
        self.assertEqual(before, hashlib.sha256(instructions.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
