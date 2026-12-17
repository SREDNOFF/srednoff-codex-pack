"""Second-pass regressions, without provider credentials or transport."""
import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import check_old_sessions as sessions, skill_catalog as catalog

SHELL = shutil.which("pwsh") or shutil.which("powershell")


class Diagnostics(unittest.TestCase):
    def test_scan_prunes_dependencies_not_real_projects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("node_modules/x", ".git", "plugins/cache", "project", "other"):
                folder = root / name
                folder.mkdir(parents=True)
                content = "Srednoff OS Startup Notification Rule" if name == "project" else "other"
                (folder / "AGENTS.md").write_text(content, encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(sessions.scan(root), 1)
            self.assertIn("agents_files=2; missing_srednoff=1; incomplete=0", output.getvalue())

    def test_timeout_identifies_incomplete_step(self):
        output = io.StringIO()
        with patch.object(sessions.subprocess, "run", side_effect=subprocess.TimeoutExpired("scan", 2)), \
                contextlib.redirect_stdout(output):
            self.assertEqual(sessions.bounded(".", 2), 1)
        self.assertIn("old-sessions timeout after 2s; incomplete", output.getvalue())

    @unittest.skipUnless(SHELL, "requires PowerShell")
    def test_inventory_respects_codex_home_and_env_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "separate home"
            home.mkdir()
            (home / "config.toml").write_text(
                '[mcp_servers.sample]\ncommand="test"\n[mcp_servers.sample.env]\n'
                'command="private-fixture"\n[unrelated]\ncommand="private-fixture"\n', encoding="utf-8")
            env = dict(os.environ, HOME=tmp, USERPROFILE=tmp, CODEX_HOME=str(home))
            proc = subprocess.run([SHELL, "-NoProfile", "-File", str(catalog.ROOT / "scripts" /
                                   "srednoff-os-mcp-inventory.ps1"), "-Json"], env=env, timeout=30,
                                  check=True, capture_output=True)
            data = (home / "srednoff-os/mcp-inventory.json").read_text(encoding="utf-8-sig")
            self.assertNotIn("private-fixture", data)
            self.assertNotIn(b"private-fixture", proc.stdout)
            item, = json.loads(data)["items"]
            self.assertTrue(item["has_env"])
            self.assertEqual(item["command"], "test")
            self.assertFalse((Path(tmp) / ".codex").exists())


class TargetedProfiles(unittest.TestCase):
    def test_focused_profiles(self):
        for brief, expected in (
            ("CI failure on GitHub Actions", ["ci-failure-triage"]),
            ("Ошибка CI при сборке PR", ["ci-failure-triage"]),
            ("Generate GitHub Actions CI configuration", ["ci-cd-automation"]),
            ("Сгенерируй конфиг CI", ["ci-cd-automation"]),
            ("Read Google Ads GAQL report", ["google-ads-mcp-reporting"]),
            ("Прочитай данные Google Ads", ["google-ads-mcp-reporting"]),
            ("Change Google Ads budget", ["ppc-budget-bid-optimizer"]),
            ("Измени настройки Google Ads", ["google-ads-account-audit"]),
            ("SEO audit canonical hreflang", ["technical-seo-audit"]),
            ("PPC audit Google Ads", ["ppc-strategist-agent", "google-ads-account-audit"]),
            ("Проверь SEO и PPC", ["technical-seo-audit", "ppc-strategist-agent"]),
            ("SEO and PPC", ["technical-seo-audit", "ppc-strategist-agent"]),
            ("PostHog duplicate events", ["analytics-engineer-agent"]),
            ("Дубли событий PostHog", ["analytics-engineer-agent"]),
            ("PostHog flush shutdown SDK", ["staff-debugger-agent"]),
            ("MCP server tool security review", ["mcp-security-review"]),
            ("MCP server tool implementation", ["mcp-integration-builder", "mcp-security-review"]),
            ("Bitrix24 crm.deal.list pagination", ["api-contract-test-generator"]),
            ("Telegram webhook redelivery", ["telegram-bot-api-reliability"]),
            ("AI SDK abort streaming", ["site-api-integration-boundaries"]),
            ("Playwright CLI trace", ["playwright-cli-task-workflow"]),
            ("pytest fixture", ["pytest-fixtures-and-parametrization"]),
            ("1С OData обмен заказами", ["api-contract-test-generator"]),
            ("Ozon Seller API orders pagination", ["api-contract-test-generator"]),
            ("AI search GEO audit", ["ai-search-geo-audit"]),
            ("Google Ads account audit GAQL", ["google-ads-account-audit", "google-ads-mcp-reporting"]),
            ("Read data", ["requirements-analyst-agent"]),
            ("Измени настройки", ["requirements-analyst-agent"]),
            ("MCP Apps resourceUri", ["mcp-apps-ui-workflow"]),
        ):
            with self.subTest(brief=brief), tempfile.TemporaryDirectory() as tmp:
                project = Path(tmp)
                profile = catalog.select_profile(catalog.SKILLS, project, brief, "balanced", 4, 8000)
                self.assertEqual(profile["selected"], expected)
                catalog.install_profile(catalog.SKILLS, project, profile)
                self.assertEqual(profile["installation"]["project_native_entrypoints"], len(expected))
                self.assertLessEqual(profile["entrypoint_chars"], 8000)

    @unittest.skipUnless(SHELL, "requires PowerShell")
    def test_domain_router_audit_keeps_gates_without_growth_packs(self):
        for brief in ("SEO audit canonical hreflang", "Прочитай данные Google Ads"):
            route = catalog.route_task(catalog.ROOT, brief)
            self.assertIn("analytics-tracking-review", route["validation_gates"])
            self.assertIn("search-policy-review", route["validation_gates"])
            self.assertNotIn("growth-experiment-backlog", route["skill_packs"])
            self.assertNotIn("ppc-landing-quality-score-gate", route["skill_packs"])
        for prefix, flag in (("GOD MODE: ", "god_mode"), ("TURBO ", "turbo")):
            route = catalog.route_task(catalog.ROOT, prefix + "SEO audit canonical hreflang")
            self.assertTrue(route[flag])
            self.assertIn("growth-experiment-backlog", route["skill_packs"])


class OfflineFixtures(unittest.TestCase):
    def test_posthog_timezone_and_identity(self):
        replay = runpy.run_path(str(catalog.SKILLS / "analytics-engineer-agent/scripts/event_replay.py"))
        row = dict(uuid="00000000-0000-4000-8000-000000000001", event="saved",
                   distinct_id="sample", timestamp="2026-03-01T23:59:00Z")
        rows = [row, row | {"timestamp": "2026-03-02T01:59:00+02:00"},
                row | {"timestamp": "2026-03-02T00:00:00Z"}, row | {"event": "opened"},
                row | {"uuid": "00000000-0000-4000-8000-000000000002"}, row | {"distinct_id": "other"}]
        self.assertEqual(replay["summarize"](rows),
                         {"attempts": 6, "candidate_groups": 5, "repeated_attempts": 1})
        for invalid in ({"timestamp": "2026-03-01T23:59:00"}, {"uuid": ""}, {"distinct_id": None}):
            with self.assertRaises(ValueError):
                replay["summarize"]([row | invalid])

    def test_mcp_app_static_resource(self):
        check = runpy.run_path(str(catalog.SKILLS / "mcp-apps-ui-workflow/scripts/check_binding.py"))["bound"]
        uri = "ui://fixture/table"
        fixture = {"tool": {"_meta": {"ui": {"resourceUri": uri}}},
                   "resources": [{"uri": uri}], "contents": [{"uri": uri}]}
        self.assertTrue(check(fixture))
        for bad in ({"tool": {}}, {"contents": []}, {"resources": [{"uri": uri + "-old"}]},
                    {"resources": [{"uri": uri}] * 2}, {"contents": [{"uri": "https://example.test"}]}):
            self.assertFalse(check(fixture | bad))
