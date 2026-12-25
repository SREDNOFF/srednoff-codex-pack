import copy
import json
import shutil
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import skill_catalog as catalog
import skill_maintenance as maintenance
import mcp_capability_diff as mcp


class MaintenanceTests(unittest.TestCase):
    def test_upstream_lock_rejects_missing_adaptation_and_reciprocal_redistribution(self):
        lockfile = catalog.ROOT / "registry/UPSTREAM_SKILLS_LOCK.json"
        lock = json.loads(lockfile.read_text(encoding="utf-8"))
        self.assertEqual(maintenance.upstream_lock(lock, catalog.SKILLS)["components"], len(lock["components"]))
        removed = copy.deepcopy(lock)
        removed["components"].pop(0)
        with self.assertRaisesRegex(ValueError, "differs from pinned links"):
            maintenance.upstream_lock(removed, catalog.SKILLS)
        vendor = copy.deepcopy(lock)
        item = next(row for row in vendor["components"] if row["license"] == "CC-BY-SA-4.0")
        item["decision"] = "ADAPT"
        with self.assertRaisesRegex(ValueError, "unapproved"):
            maintenance.upstream_lock(vendor, catalog.SKILLS)

    def test_security_harness_rejects_broken_hook_responses(self):
        shell = shutil.which("pwsh") or shutil.which("powershell")
        if not shell:
            self.skipTest("PowerShell is unavailable")
        fixtures = self.root / "fixture.json"
        fixtures.write_text(json.dumps([{
            "id": "ordinary-input", "mode": "PreToolUse", "field": "tool_input",
            "parts": ["echo ok"], "expectedDecision": "allow"
        }]), encoding="utf-8")
        hook = self.root / "hook.ps1"
        runner = Path(__file__).resolve().parents[1] / "scripts/test-srednoff-os-security-fixtures.ps1"
        for content in ("Write-Output 'not-json'", "exit 0", "Write-Output '{}'; exit 7"):
            with self.subTest(content=content):
                hook.write_text(content, encoding="utf-8")
                result = subprocess.run([
                    shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(runner),
                    "-ProjectPath", str(self.root), "-FixturesPath", str(fixtures),
                    "-HookPath", str(hook), "-PowerShellPath", shell
                ], capture_output=True, text=True, timeout=60)
                self.assertNotEqual(result.returncode, 0, result.stdout)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def skill(self, root, name="test-skill", content="Review a specific test contract."):
        path = root / name / "SKILL.md"
        path.parent.mkdir(parents=True)
        path.write_text(f"---\nname: {name}\ndescription: {content}\n---\n# Contract\nVerify a concrete outcome.\n", encoding="utf-8")
        return path

    def sources(self):
        return {"sources": [{"id": "primary", "url": "https://example.org", "revision": "a"}],
                "families": [{"pattern": "test", "sources": ["primary"]}]}

    def test_inventory_tracks_resource_changes(self):
        path = self.skill(self.root)
        before = maintenance.inventory(self.root, self.sources(), "2026-11-16")
        (path.parent / "contract.txt").write_text("v2")
        after = maintenance.inventory(self.root, self.sources(), "2026-11-16")
        self.assertNotEqual(before, after)
        self.assertEqual(after["records"][0]["behavioral_evidence"], "not-run")

    def test_inventory_reuses_canonical_manifest_hash(self):
        path = self.skill(self.root).resolve()
        original = path.read_text(encoding="utf-8")
        path.write_bytes(b"\xef\xbb\xbf" + original.replace("\n", "\r\n").encode("utf-8"))
        other = path.parent / "contract.txt"
        other.write_text("unchanged", encoding="utf-8")
        manifest_hash = maintenance.canonical_hash(path)
        resource_hash = maintenance.canonical_hash(other)
        reads = []
        read_text = Path.read_text
        def record(file, *args, **kwargs):
            # Windows temporary paths can have short-name/junction aliases.
            if file.name == path.name and file.samefile(path):
                reads.append(file)
            return read_text(file, *args, **kwargs)
        # Exercise equivalent spellings even on hosts without Windows aliases.
        aliased_root = path.parent / ".."
        self.assertTrue((aliased_root / path.parent.name / path.name).samefile(path))
        with patch.object(Path, "read_text", record):
            row = maintenance.inventory(aliased_root, self.sources(), "2026-11-16")["records"][0]
        self.assertEqual(row["content_sha256"], manifest_hash)
        self.assertEqual(row["resources"]["SKILL.md"], manifest_hash)
        self.assertEqual(row["resources"]["contract.txt"], resource_hash)
        self.assertEqual(len(reads), 3)

    def test_inventory_reuses_resource_relative_paths(self):
        folder = self.skill(self.root).resolve().parent
        resource = folder / 'contract.txt'
        resource.write_text('v1', encoding='utf-8')
        original = Path.relative_to
        calls = []
        def record(path, *args, **kwargs):
            if path == resource and args and args[0] == folder:
                calls.append(path)
            return original(path, *args, **kwargs)
        with patch.object(Path, 'relative_to', record):
            row = maintenance.inventory(self.root, self.sources(), '2026-11-16')['records'][0]
        self.assertEqual(row['resources']['contract.txt'], maintenance.canonical_hash(resource))
        self.assertEqual(calls, [resource])

    def test_inventory_resource_order_is_portable(self):
        path = self.skill(self.root)
        folder = path.parent
        (folder / "Z.txt").write_text("z")
        (folder / "agents").mkdir()
        (folder / "agents/openai.yaml").write_text("display_name: Test")
        record = maintenance.inventory(self.root, self.sources(), "2026-11-16")["records"][0]
        keys = list(record["resources"])
        self.assertEqual(keys, sorted(keys, key=lambda x: (x.casefold(), x)))
        self.assertEqual(keys, ["agents/openai.yaml", "SKILL.md", "Z.txt"])

    def test_inventory_rejects_unknown_source(self):
        self.skill(self.root)
        source = self.sources()
        source["sources"] = []
        with self.assertRaises(ValueError):
            maintenance.inventory(self.root, source, "2026-11-16")

    def test_inventory_does_not_invent_topic_review(self):
        self.skill(self.root, "unmatched")
        row = maintenance.inventory(self.root, self.sources(), "2026-11-16")["records"][0]
        self.assertEqual(row["source_scope"], "needs-domain-review")

    def test_discovery_counts_duplicates_without_paths(self):
        first, second = self.root / "one", self.root / "two"
        self.skill(first)
        self.skill(second)
        result = maintenance.discovery([first, second])
        self.assertEqual(result["manifests"], 2)
        self.assertEqual(result["duplicate_names"], 1)
        self.assertTrue(result["duplicates"][0]["identical"])
        self.assertNotIn(str(self.root), json.dumps(result))

    def test_discovery_ignores_only_reserved_components_inside_roots(self):
        workspace = self.root / "workspace.bak.2026" / ".system" / "__pycache__" / "кабинет"
        first, second = workspace / "one", workspace / "two"
        first_manifest = self.skill(first)
        second_manifest = self.skill(second)
        for name in (".system", "old.bak.copy", "__pycache__"):
            ignored = first / name / "SKILL.md"
            ignored.parent.mkdir()
            ignored.write_text("Ignored obsolete manifest", encoding="utf-8")
        result = subprocess.run([sys.executable, str(catalog.ROOT / "scripts/skill_maintenance.py"),
                                 "discovery", "--root", str(first), "--root", str(second),
                                 "--root", str(first_manifest.parent)], capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual((report["manifests"], report["unique_names"], report["duplicate_names"]), (2, 1, 1))
        self.assertEqual(report["errors"], [])
        self.assertTrue(report["duplicates"][0]["identical"])
        self.assertNotIn(str(workspace), json.dumps(report, ensure_ascii=False))
        paths = maintenance.discovery([first, second, first_manifest.parent], include_paths=True)
        copies = paths["duplicates"][0]["copies"]
        self.assertEqual({row["path"] for row in copies}, {str(first_manifest), str(second_manifest)})

    def test_overlapping_discovery_roots_do_not_double_count(self):
        self.skill(self.root)
        result = maintenance.discovery([self.root, self.root / "test-skill"])
        self.assertEqual(result["manifests"], 1)

    def test_discovery_reports_differing_versions(self):
        first, second = self.root / "one", self.root / "two"
        self.skill(first)
        self.skill(second, content="A different contract.")
        result = maintenance.discovery([first, second])
        self.assertFalse(result["duplicates"][0]["identical"])

    def test_discovery_uses_one_manifest_snapshot_per_resolved_file(self):
        first = self.skill(self.root / "one")
        second = self.skill(self.root / "two")
        text = first.read_text(encoding="utf-8")
        first.write_bytes(b"\xef\xbb\xbf" + text.replace("\n", "\r\n").encode("utf-8"))
        canonical = maintenance.canonical_hash(second)
        reads = []
        read_text = Path.read_text

        def record(file, *args, **kwargs):
            if file.name == "SKILL.md":
                reads.append(file.resolve())
            return read_text(file, *args, **kwargs)

        with patch.object(Path, "read_text", record):
            result = maintenance.discovery([self.root, self.root / "one"], include_paths=True)
        self.assertEqual(len(result["errors"]), 0)
        self.assertEqual(result["manifests"], 2)
        self.assertEqual(result["duplicate_names"], 1)
        self.assertTrue(result["duplicates"][0]["identical"])
        self.assertEqual({row["hash"] for row in result["duplicates"][0]["copies"]}, {canonical})
        self.assertCountEqual(reads, [first.resolve(), second.resolve()])

    def test_discovery_rejects_symlinked_manifest(self):
        target = self.skill(self.root / "original")
        root = self.root / "scan"
        root.mkdir()
        link = root / "SKILL.md"
        try:
            link.symlink_to(target)
        except OSError as exc:
            self.skipTest(f"symlinks are unavailable: {exc}")
        result = maintenance.discovery([root])
        self.assertEqual(result["manifests"], 0)
        self.assertEqual(result["errors"], [{"root": 0, "issue": "escaping or symlinked manifest"}])

    def test_upstream_license_drift_requires_review(self):
        old, new = self.sources(), self.sources()
        new["sources"][0]["license"] = "unknown"
        result = maintenance.upstream_drift(old, new)
        self.assertEqual(result["changed"][0]["action"], "review-required")
        self.assertFalse(result["auto_install"])

    def test_upstream_duplicate_ids_rejected(self):
        bad = self.sources()
        bad["sources"] *= 2
        with self.assertRaises(ValueError):
            maintenance.upstream_drift(self.sources(), bad)

    def test_annotations_never_grant_authorization(self):
        data = {"tools": [{"name": "create_asset", "annotations": {"readOnlyHint": True}}]}
        result = mcp.compare(data, data, {"search"})
        self.assertTrue(result["review_required"])
        self.assertEqual(result["authorization"], "not-granted")

    def test_schema_drift_requires_review_even_for_allowed_read(self):
        old = {"tools": [{"name": "search", "inputSchema": {"type": "object"}}]}
        new = copy.deepcopy(old)
        new["tools"][0]["inputSchema"]["additionalProperties"] = True
        self.assertEqual(mcp.compare(old, new, {"search"})["changed"], ["search"])

    def test_nested_mcp_envelope_and_removal(self):
        old = {"result": {"tools": [{"name": "search"}]}}
        result = mcp.compare(old, {"tools": []}, {"search"})
        self.assertEqual(result["removed"], ["search"])

    def test_duplicate_tool_names_rejected(self):
        with self.assertRaises(ValueError):
            mcp.compare({"tools": []}, {"tools": [{"name": "x"}, {"name": "x"}]}, set())

    def test_allowed_unchanged_inventory_has_no_delta(self):
        data = {"tools": [{"name": "search"}]}
        self.assertFalse(mcp.compare(data, data, {"search"})["review_required"])

    def test_native_skills_are_not_project_signals(self):
        module = catalog.selector_module(catalog.SKILLS)
        self.skill(self.root / ".agents/skills", "foreign-ai-rag")
        (self.root / "app.py").write_text("print('test')")
        names, _, snippets = module.walk_project(self.root, max_files=80, read_snippets=True)
        self.assertEqual(names, ["app.py"])
        self.assertNotIn("foreign-ai-rag", snippets)

    def test_entrypoint_budget_is_measured_and_enforced(self):
        full = catalog.select_profile(catalog.SKILLS, self.root, "Blender product model", "balanced", 3)
        limited = catalog.select_profile(catalog.SKILLS, self.root, "Blender product model", "balanced", 3,
                                         full["entrypoint_chars"])
        self.assertLessEqual(limited["entrypoint_chars"], full["entrypoint_chars"])
        self.assertIn("Not token accounting", limited["budget_scope"])

    def test_too_small_entrypoint_budget_is_not_silent_success(self):
        with self.assertRaisesRegex(ValueError, "no workflow fits"):
            catalog.select_profile(catalog.SKILLS, self.root, "Blender product model", "balanced", 3, 1)

    def test_generic_template_is_a_lint_finding(self):
        path = self.skill(self.root)
        with path.open("a") as stream:
            stream.write("\n1. Clarify the user outcome, constraints, current stack, and definition of done.\n")
        self.assertEqual(catalog.audit(self.root)["finding_counts"]["generic-template"], 1)


if __name__ == "__main__":
    unittest.main()
