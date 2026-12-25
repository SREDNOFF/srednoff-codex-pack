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


    def test_existing_project_instructions_and_native_skills_are_preserved(self):
        for kind in self.available_init_commands():
            with self.subTest(kind=kind):
                project = self.root / (kind + " existing")
                project.mkdir()
                instructions = project / "AGENTS.md"
                instructions.write_bytes(b"private project instructions\r\n")
                review = project / "code_review.md"
                review.write_bytes(b"private review process\n")
                native = project / ".agents/skills/blender-web-asset-authoring/SKILL.md"
                native.parent.mkdir(parents=True)
                native.write_bytes(b"---\nname: blender-web-asset-authoring\ndescription: Private.\n---\n# Private\n")
                before = native.read_bytes()
                self.run_init_kind(kind, project)
                self.assertEqual(instructions.read_bytes(), b"private project instructions\r\n")
                self.assertEqual(review.read_bytes(), b"private review process\n")
                self.assertEqual(native.read_bytes(), before)
                self.assertFalse((project / ".agent/skill-deployment.json").exists())
                self.assertTrue((project / "docs/validation.md").is_file())
                self.assert_compact(project / ".codex/skills", project / ".codex/skill-index.json")

    def test_existing_package_file_conflict_is_preflighted(self):
        for kind in self.available_init_commands():
            with self.subTest(kind=kind):
                project = self.root / (kind + " collision")
                project.mkdir()
                conflict = project / "docs/README.md"
                conflict.parent.mkdir()
                conflict.write_bytes(b"Private docs")
                before = self.project_snapshot(project)
                result = self.run_init_kind(kind, project, success=False)
                self.assertIn("existing files differ", result.stdout + result.stderr)
                self.assertEqual(self.project_snapshot(project), before)

    def test_existing_legacy_catalog_is_preflighted_before_copy(self):
        for kind in self.available_init_commands():
            for label, content, expected in (
                ("malformed", "# Private draft without metadata\n", "catalog preflight failed"),
                ("duplicate", "---\nname: technical-writer-agent\ndescription: Private.\n---\n# Private\n",
                 "duplicate skill name: technical-writer-agent"),
            ):
                with self.subTest(kind=kind, label=label):
                    project = self.root / (kind + " " + label)
                    manifest = project / ".codex/skills/private-custom/SKILL.md"
                    manifest.parent.mkdir(parents=True)
                    manifest.write_text(content, encoding="utf-8")
                    before = self.project_snapshot(project)
                    before_dirs = {p.relative_to(project) for p in project.rglob("*") if p.is_dir()}
                    result = self.run_init_kind(kind, project, success=False)
                    self.assertTrue(self.project_snapshot(project) == before, "project files changed before preflight rejection")
                    self.assertEqual({p.relative_to(project) for p in project.rglob("*") if p.is_dir()}, before_dirs)
                    self.assertIn(expected, result.stdout + result.stderr)

    def test_named_ancestors_do_not_filter_project_catalog(self):
        for kind in self.available_init_commands():
            with self.subTest(kind=kind):
                project = self.root / "workspace.bak.2026" / ".system" / (kind + " проект")
                self.run_init_kind(kind, project)
                self.assert_compact(project / ".codex/skills", project / ".codex/skill-index.json")
                library = project / ".codex/srednoff-os/library"
                reference = Path("python-async-await-patterns/references/THIRD_PARTY_NOTICES.md")
                self.assertEqual((library / reference).read_bytes(), (REPO / ".codex/skills" / reference).read_bytes())
                self.assertTrue((project / ".agent/skill-profile.json").is_file())
                self.run_init_kind(kind, project)

    def test_existing_unrelated_legacy_skill_is_preserved(self):
        for kind in self.available_init_commands():
            with self.subTest(kind=kind):
                project = self.root / (kind + " unrelated legacy")
                manifest = project / ".codex/skills/private-custom/SKILL.md"
                manifest.parent.mkdir(parents=True)
                content = b"---\nname: private-custom\ndescription: Private.\n---\n# Private\n"
                manifest.write_bytes(content)
                self.run_init_kind(kind, project)
                self.assertEqual(manifest.read_bytes(), content)
                names = {row["name"] for row in json.loads(
                    (project / ".codex/skill-index.json").read_text(encoding="utf-8-sig"))}
                self.assertIn("private-custom", names)
                self.assertEqual(len(names), 417)

    def test_existing_generated_filename_conflict_is_preflighted(self):
        for kind in self.available_init_commands():
            with self.subTest(kind=kind):
                project = self.root / (kind + " generated collision")
                project.mkdir()
                index = project / ".codex/skill-index.json"
                index.parent.mkdir()
                index.write_bytes(b"private index")
                before = self.project_snapshot(project)
                result = self.run_init_kind(kind, project, success=False)
                self.assertIn("existing generated project state", result.stdout + result.stderr)
                self.assertEqual(self.project_snapshot(project), before)

    def test_repeat_compact_init_is_noop(self):
        for kind in self.available_init_commands():
            with self.subTest(kind=kind):
                project = self.root / (kind + " repeat")
                self.run_init_kind(kind, project)
                self.assert_compact(project / ".codex/skills", project / ".codex/skill-index.json")
                before = self.project_snapshot(project)
                result = self.run_init_kind(kind, project)
                self.assertIn("Existing project index verified; no files changed", result.stdout + result.stderr)
                self.assertEqual(self.project_snapshot(project), before)

    def test_partial_init_is_not_reported_as_success(self):
        for kind in self.available_init_commands():
            with self.subTest(kind=kind):
                project = self.root / (kind + " partial")
                self.run_init_kind(kind, project)
                index = project / ".codex/skill-index.json"
                index.unlink()
                before = self.project_snapshot(project)
                result = self.run_init_kind(kind, project, success=False)
                self.assertIn("state is incomplete", result.stdout + result.stderr)
                self.assertEqual(self.project_snapshot(project), before)

    @staticmethod
    def available_init_commands():
        kinds = []
        if PS:
            kinds.append("powershell")
        if os.name != "nt" and shutil.which("bash"):
            kinds.append("bash")
        if not kinds:
            raise unittest.SkipTest("No supported shell available")
        return kinds

    def run_init_kind(self, kind, project, success=True):
        args = [PS, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                str(REPO / "scripts/init-codex-project.ps1"), "-ProjectPath", str(project),
                "-Brief", "Blender product model"] if kind == "powershell" else [
                "bash", str(REPO / "scripts/init-codex-project.sh"), str(project), "Blender product model"]
        env = dict(self.env, HOME=str(self.home), USERPROFILE=str(self.home),
                   XDG_CONFIG_HOME=str(self.home / ".config"), PYTHONDONTWRITEBYTECODE="1")
        env.pop("BASH_ENV", None)
        env.pop("SREDNOFF_LEGACY_DISCOVERY", None)
        env.pop("SREDNOFF_SKIP_NATIVE_SKILLS", None)
        result = subprocess.run(args, env=env, cwd=REPO, text=True, capture_output=True, timeout=180)
        if success:
            self.assertEqual(result.returncode, 0, result.stdout[-3000:] + result.stderr[-3000:])
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    @staticmethod
    def project_snapshot(project):
        return {p.relative_to(project): (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_mode)
                for p in project.rglob("*") if p.is_file()}


if __name__ == "__main__":
    unittest.main()
