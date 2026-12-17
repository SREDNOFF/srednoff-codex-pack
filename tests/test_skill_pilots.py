"""Offline pilot regressions. No live tools, advertising accounts or network."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest

from scripts import skill_catalog as catalog


class PilotProfiles(unittest.TestCase):
    def test_isolated_profiles(self):
        cases = (
            ("GitHub repository SEO audit", "seo"),
            ("Playwright CLI trace", "playwright-cli-task-workflow"),
            ("Build MCP server tool", "mcp-integration-builder"),
            ("PostgreSQL EXPLAIN query plan", "sql-query-plan-optimizer"),
            ("technical SEO audit canonical hreflang", "technical-seo-audit"),
            ("Google Ads account audit GAQL", "google-ads-account-audit"),
            ("Telegram webhook redelivery", "telegram-bot-api-reliability"),
            ("Bitrix24 crm.deal.list pagination", "api-contract-test-generator"),
            ("1С OData обмен заказами", "api-contract-test-generator"),
            ("Ozon Seller API orders pagination", "api-contract-test-generator"),
            ("client AI streaming disconnect", "site-api-integration-boundaries"),
            ("GitHub Actions failed PR checks", "ci-failure-triage"),
            ("AI search GEO audit", "ai-search-geo-audit"),
        )
        for brief, skill in cases:
            with self.subTest(brief=brief), tempfile.TemporaryDirectory() as tmp:
                project = Path(tmp)
                profile = catalog.select_profile(catalog.SKILLS, project, brief, "balanced", 4, 8000)
                self.assertEqual(profile["selected"][0], skill)
                self.assertLessEqual(profile["entrypoint_chars"], 8000)
                catalog.install_profile(catalog.SKILLS, project, profile)
                self.assertLessEqual(profile["installation"]["project_native_entrypoints"], 4)
                manifest = project / ".agents" / "skills" / skill / "SKILL.md"
                self.assertEqual(catalog.metadata(manifest)[0]["name"], skill)
                manifest.write_text("custom override", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "user-modified resource conflict"):
                    catalog.install_profile(catalog.SKILLS, project, profile)
                self.assertEqual(manifest.read_text(encoding="utf-8"), "custom override")

    def test_neighboring_tasks(self):
        for brief, excluded in (
            ("GitHub Actions release", "seo"),
            ("Playwright MCP visual QA", "playwright-cli-task-workflow"),
            ("MCP security review", "mcp-integration-builder"),
            ("MySQL explain plan", "sql-query-plan-optimizer"),
            ("Write a product headline", "technical-seo-audit"),
            ("Google Ads offline conversion reconciliation", "google-ads-account-audit"),
            ("Telegram Mini App initData", "telegram-bot-api-reliability"),
            ("Bitrix24 logo", "api-contract-test-generator"),
            ("AI SDK prompt design", "site-api-integration-boundaries"),
            ("GitHub PR review comments", "ci-failure-triage"),
            ("PPC geo placement drift audit", "ai-search-geo-audit"),
        ):
            with self.subTest(brief=brief), tempfile.TemporaryDirectory() as tmp:
                profile = catalog.select_profile(catalog.SKILLS, Path(tmp), brief, "balanced", 4, 8000)
                self.assertNotIn(excluded, profile["selected"])


class AccountDiagnostics(unittest.TestCase):
    def setUp(self):
        script = catalog.SKILLS / "google-ads-account-audit/scripts/periods.py"
        self.plan = runpy.run_path(str(script))["plan"]
        self.fixture = dict(clients=["A", "B"], target="B", today="2024-03-05",
                            start="2024-02-27", end="2024-03-04")

    def test_client_and_closed_periods(self):
        result = self.plan(self.fixture)
        self.assertEqual(result["target"], "B")
        self.assertEqual(result["days"], 7)
        self.assertTrue(result["weekday_aligned"])
        for label, dates in (("current", "'2024-02-27' AND '2024-03-04'"),
                             ("prior", "'2024-02-20' AND '2024-02-26'")):
            queries = result[label]
            for query in queries.values():
                self.assertTrue(query.startswith("SELECT campaign.id,"))
                self.assertTrue(query.endswith(" FROM campaign WHERE segments.date BETWEEN " + dates))
            self.assertIn("metrics.cost_micros", queries["traffic"])
            self.assertNotIn("segments.conversion_action", queries["traffic"])
            self.assertIn("segments.conversion_action", queries["actions"])
            self.assertNotIn("metrics.cost_micros", queries["actions"])

    def test_fail_closed(self):
        for invalid in (dict(target=None), dict(target="manager"), dict(clients=["B", "B"]),
                        dict(end="2024-03-05"), dict(start="2024-03-06"), dict(end="not-a-date")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.plan(self.fixture | invalid)


class McpReadFixture(unittest.TestCase):
    def test_authorized_read_projection(self):
        # Synthetic in-process tools/list and tools/call, not a transport test.
        schema = {"type": "object", "properties": {"quantity": {"type": "integer"}},
                  "required": ["quantity"], "additionalProperties": False}
        tool = {"name": "inventory_read", "outputSchema": schema}

        def call(scope, cancelled=False):
            if scope != "read:A" or cancelled:
                return {"isError": True}
            row = {"quantity": 7, "internal": "private"}
            public = {key: row[key] for key in tool["outputSchema"]["properties"]}
            return {"structuredContent": public, "content": [{"type": "text", "text": json.dumps(public)}]}

        def valid(result):
            data = result["structuredContent"]
            return (set(data) == set(schema["required"]) and type(data["quantity"]) is int
                    and data == {"quantity": 7} and json.loads(result["content"][0]["text"]) == data)

        good = call("read:A")
        self.assertTrue(valid(good))
        self.assertFalse(valid(good | {"content": [{"type": "text", "text": "{}"}]}))
        wrong = {"quantity": 8}
        self.assertFalse(valid({"structuredContent": wrong, "content": [{"text": json.dumps(wrong)}]}))
        self.assertFalse(valid(good | {"structuredContent": {"quantity": 7, "internal": "private"}}))
        for denied in (call("read:B"), call("read:A", cancelled=True)):
            self.assertEqual(denied, {"isError": True})
