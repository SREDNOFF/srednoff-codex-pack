"""Fresh global install tests; all writes stay in synthetic homes/packages."""
import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
PS = shutil.which("pwsh") or shutil.which("powershell")
BASH = shutil.which("bash") if os.name != "nt" else None


class GlobalInstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.package = self.root / "package"
        shutil.copytree(REPO, self.package, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
        self.home = self.root / "synthetic home"
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root),
                        CODEX_HOME=str(self.home), XDG_CONFIG_HOME=str(self.root / "config"), PYTHONDONTWRITEBYTECODE="1")
        self.env.pop("BASH_ENV", None)
        self.env.pop("SREDNOFF_LEGACY_DISCOVERY", None)

    def tearDown(self):
        self.temp.cleanup()

    def install(self, kind, legacy=False):
        env = self.env.copy()
        if kind == "bash":
            args = [BASH, str(self.package / "scripts/install-codex-md-os.sh")]
            if legacy:
                env["SREDNOFF_LEGACY_DISCOVERY"] = "1"
        else:
            args = [PS, "-NoProfile", "-NonInteractive", "-File", str(self.package / "scripts/install-codex-md-os.ps1")]
            if legacy:
                args.append("-LegacyDiscovery")
        return subprocess.run(args, cwd=self.package, env=env, text=True, capture_output=True, timeout=180)

    @unittest.skipUnless(BASH, "Bash unavailable")
    def test_bash_printed_init_commands_preserve_home_path(self):
        self.home = self.root / "synthetic home's folder"
        self.home.mkdir()
        self.env["CODEX_HOME"] = str(self.home)
        result = self.install("bash")
        self.assertEqual(result.returncode, 0, result.stdout[-3000:] + result.stderr[-3000:])
        lines = result.stdout.splitlines()
        script = str(self.home / "templates/codex-md-os/scripts/init-codex-project.sh")
        direct = shlex.split(lines[lines.index("Add it to a project:") + 1].strip())
        self.assertEqual(direct, ["bash", script, "/path/to/project"])
        definition = shlex.split(lines[lines.index("Optional alias:") + 1].strip())
        self.assertEqual(definition[0], "alias")
        self.assertEqual(len(definition), 2)
        self.assertTrue(definition[1].startswith("codex-init="))
        alias = shlex.split(definition[1].removeprefix("codex-init="))
        self.assertEqual(alias, ["bash", script])
        # Exercise only the validated argv, never evaluate printed shell text.
        for name, args in (("direct", direct[:-1]), ("alias", alias)):
            with self.subTest(name=name):
                project = self.root / (name + " project")
                initialized = subprocess.run([*args, str(project), "Blender product model"],
                    cwd=self.package, env=self.env, text=True, capture_output=True, timeout=180)
                self.assertEqual(initialized.returncode, 0, initialized.stdout[-3000:] + initialized.stderr[-3000:])
                index = json.loads((project / ".codex/skill-index.json").read_text(encoding="utf-8-sig"))
                self.assertEqual(len(index), 416)

    def check_conflicts(self, kind):
        private = self.home / "skills/technical-writer-agent/SKILL.md"
        private.parent.mkdir(parents=True)
        private.write_text("---\nname: technical-writer-agent\ndescription: Private.\n---\n# Private writing workflow\n")
        instructions = self.home / "AGENTS.md"
        instructions.write_text("Private instructions\n")
        def snapshot():
            return {p.relative_to(self.home).as_posix(): p.read_bytes() if p.is_file() else None for p in self.home.rglob("*")}
        before = snapshot()
        result = self.install(kind)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("technical-writer-agent/SKILL.md", result.stderr)
        self.assertEqual(snapshot(), before)

    def check_orphaned_passive_state(self, kind):
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                self.home = self.root / ("legacy orphan home" if legacy else "compact orphan home")
                self.home.mkdir()
                self.env["CODEX_HOME"] = str(self.home)
                private = self.home / "srednoff-os/library/technical-writer-agent/SKILL.md"
                private.parent.mkdir(parents=True)
                private.write_text("---\nname: technical-writer-agent\ndescription: Private.\n---\n# Orphaned private passive workflow\n")
                def snapshot():
                    return {p.relative_to(self.home).as_posix(): p.read_bytes() if p.is_file() else None for p in self.home.rglob("*")}
                before = snapshot()
                result = self.install(kind, legacy=legacy)
                self.assertTrue(snapshot() == before, "fresh installer must not modify an orphaned passive library")
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("srednoff-os/library", result.stderr)

    def check_legacy(self, kind):
        private = self.home / "skills/private-custom-skill/SKILL.md"
        private.parent.mkdir(parents=True)
        private.write_text("---\nname: private-custom-skill\ndescription: Private local workflow.\n---\n# Private\n")
        before = private.read_bytes()
        (self.home / "srednoff-os/library").mkdir(parents=True)  # Empty state does not block a fresh install.
        template_docs = self.home / "templates/codex-md-os/docs"
        template_docs.mkdir(parents=True)
        shutil.copyfile(REPO / "docs/README.md", template_docs / "README.md")
        result = self.install(kind, legacy=True)
        self.assertEqual(result.returncode, 0, result.stdout[-3000:] + result.stderr[-3000:])
        self.assertEqual(private.read_bytes(), before)
        self.assertFalse((template_docs / "docs").exists())
        self.assertTrue((template_docs / "validation.md").is_file())
        names = {entry["name"] for entry in json.loads((self.home / "skill-index.json").read_text(encoding="utf-8-sig"))}
        self.assertEqual(len(names), 417)
        self.assertIn("private-custom-skill", names)

    @unittest.skipUnless(BASH, "Bash unavailable")
    def test_bash_conflict_before_writes(self):
        self.check_conflicts("bash")

    @unittest.skipUnless(BASH, "Bash unavailable")
    def test_bash_orphaned_passive_state_before_writes(self):
        self.check_orphaned_passive_state("bash")

    @unittest.skipUnless(BASH, "Bash unavailable")
    def test_bash_legacy_builds_index_and_preserves_unrelated_skill(self):
        self.check_legacy("bash")

    @unittest.skipUnless(PS, "PowerShell unavailable")
    def test_powershell_conflict_before_writes(self):
        self.check_conflicts("powershell")

    @unittest.skipUnless(PS, "PowerShell unavailable")
    def test_powershell_orphaned_passive_state_before_writes(self):
        self.check_orphaned_passive_state("powershell")

    @unittest.skipUnless(PS, "PowerShell unavailable")
    def test_powershell_legacy_builds_index_and_preserves_unrelated_skill(self):
        self.check_legacy("powershell")


if __name__ == "__main__":
    unittest.main()
