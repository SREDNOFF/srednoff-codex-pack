"""Local webhook reliability routing and explicit selector input contracts."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("round4_catalog", ROOT / "scripts/skill_catalog.py")
catalog = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(catalog)
SELECTOR = catalog.SKILLS / "quality-cost-skill-kernel/scripts/select_core_capabilities.py"
EVALUATOR = ROOT / "scripts/selector_eval.py"


class SelectorRound4Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.project = self.root / "existing project"
        self.project.mkdir()
        self.home = self.root / "synthetic home"
        self.home.mkdir()
        self.missing = self.root / "not created"
        self.regular = self.root / "not a directory.txt"
        self.regular.write_text("local fixture", encoding="utf-8")
        self.empty_skills = self.root / "empty skills"
        self.empty_skills.mkdir()
        self.report = self.root / "result.json"
        self.fixtures = self.root / "cases.json"
        self.fixtures.write_text(json.dumps([{"id": "ordinary", "brief": "Python regression test", "budget": "balanced",
                                             "expectedAll": ["test-driven-development"]}]), encoding="utf-8")
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), CODEX_HOME=str(self.home),
                        XDG_CONFIG_HOME=str(self.home / ".config"), PYTHONDONTWRITEBYTECODE="1")

    def tearDown(self):
        self.temp.cleanup()

    def run_script(self, script, *args):
        return subprocess.run([sys.executable, "-B", str(script), *map(str, args)], cwd=self.root, env=self.env,
                              capture_output=True, text=True, timeout=60)

    def snapshot(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes() if p.is_file() else None
                for p in self.root.rglob("*")}

    def test_local_webhook_profiles(self):
        queue = {"background-jobs-queues"}
        receiver = queue | {"api-interface-design"}
        cases = (
            ("Deduplicate webhook events after a retry", queue),
            ("Обработай повторную доставку вебхука", queue),
            ("Write tests for webhook duplicate events", queue),
            ("Webhook snapshot events arrive out of order and duplicate deliveries", queue),
            ("Повторная доставка webhook событий снимков состояния не по порядку", queue),
            ("Design a webhook receiver: validate payload schema, retry redelivery, deduplicate events", receiver),
            ("Спроектируй обработчик вебхука: схема события, повторная доставка, дедупликация", receiver),
        )
        before = self.snapshot()
        for brief, expected in cases:
            with self.subTest(brief=brief):
                profile = catalog.select_profile(catalog.SKILLS, self.project, brief, "balanced", 4, 8000)
                selected = set(profile["selected"])
                self.assertTrue(expected <= selected, profile["selected"])
                self.assertTrue(selected.isdisjoint({"mcp-security-review", "telegram-mini-app-backend-contract",
                    "telegram-bot-solution-architecture", "monorepo-boundary-architecture", "site-editorial-governance"}),
                    profile["selected"])
                self.assertLessEqual(len(selected), 4)
                self.assertLessEqual(profile["entrypoint_chars"], 8000)
        self.assertEqual(self.snapshot(), before)

    def test_cli_invalid_project_is_not_success(self):
        before = self.snapshot()
        for project in (self.missing, self.regular):
            for mode in ("auto", "full"):
                with self.subTest(project=project.name, mode=mode):
                    result = self.run_script(SELECTOR, "--project", project, "--project-scan", mode,
                                             "--brief", "Python regression test", "--json-output", self.report)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertIn("project", result.stderr.lower())
                    self.assertFalse(self.report.exists())
        self.assertEqual(self.snapshot(), before)

    def test_explicit_webhook_specialist_and_documentation_keep_scope(self):
        before = self.snapshot()
        cases = (
            ("Telegram webhook redelivery", "telegram-bot-api-reliability", "background-jobs-queues"),
            ("Fix spelling in README documenting webhook events", "docs-information-architect-agent", "background-jobs-queues"),
        )
        for brief, expected, excluded in cases:
            with self.subTest(brief=brief):
                profile = catalog.select_profile(catalog.SKILLS, self.project, brief, "balanced", 4, 8000)
                self.assertIn(expected, profile["selected"])
                self.assertNotIn(excluded, profile["selected"])
        self.assertEqual(self.snapshot(), before)

    def test_cli_invalid_explicit_skills_root_does_not_fall_back(self):
        before = self.snapshot()
        selector = catalog.selector_module(catalog.SKILLS)
        for root in (self.missing, self.regular, self.empty_skills):
            with self.subTest(root=root.name):
                with self.assertRaises(ValueError):
                    selector.load_skill_index(ROOT / ".codex/skill-index.json", root)
                result = self.run_script(SELECTOR, "--project", self.project, "--project-scan", "off",
                                         "--skills-root", root, "--brief", "Python regression test",
                                         "--json-output", self.report)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("skill", result.stderr.lower())
                self.assertFalse(self.report.exists())
        self.assertEqual(self.snapshot(), before)

    def test_evaluator_invalid_skills_root_is_not_success(self):
        before = self.snapshot()
        for root in (self.missing, self.regular, self.empty_skills):
            with self.subTest(root=root.name):
                result = self.run_script(EVALUATOR, "--fixtures", self.fixtures, "--project", self.project,
                                         "--skills-root", root)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("skill", result.stderr.lower())
        self.assertEqual(self.snapshot(), before)

    def test_cli_scan_off_allows_missing_project(self):
        result = self.run_script(SELECTOR, "--project", self.missing, "--project-scan", "off",
                                 "--brief", "Python regression test", "--json-output", self.report)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        rows = json.loads(self.report.read_text(encoding="utf-8"))
        names = {skill["name"] for row in rows for skill in row["mapped_skills"]}
        self.assertIn("test-driven-development", names)
        self.assertFalse(self.missing.exists())

    def test_evaluator_project_modes(self):
        before = self.snapshot()
        for project in (self.missing, self.regular):
            for mode in ("auto", "full"):
                with self.subTest(project=project.name, mode=mode):
                    result = self.run_script(EVALUATOR, "--fixtures", self.fixtures, "--project", project,
                                             "--project-scan", mode)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertIn("project directory not found", result.stderr)
        for mode, project in (("off", self.missing), ("auto", self.project), ("full", self.project)):
            with self.subTest(mode=mode):
                result = self.run_script(EVALUATOR, "--fixtures", self.fixtures, "--project", project,
                                         "--project-scan", mode)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(json.loads(result.stdout)["passed"], 1)
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
