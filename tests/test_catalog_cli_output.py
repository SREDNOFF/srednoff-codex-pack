"""Subprocess contracts for machine-readable catalog and maintenance reports."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CatalogCLIOutputTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.skills = self.root / "skills"
        self.source_set = self.root / "sources.json"
        self.current = self.root / "current.json"
        self.manifest(self.skills, description="Cyrillic description: проверка", body="Static instructions.")
        self.source_set.write_text(json.dumps({"sources": [{"id": "источник", "url": "https://example.invalid/a"}],
            "families": [{"pattern": "example-skill", "sources": ["источник"]}]}, ensure_ascii=False), encoding="utf-8")
        self.current.write_text(json.dumps({"sources": [{"id": "источник", "url": "https://example.invalid/b"}]},
            ensure_ascii=False), encoding="utf-8")

    def manifest(self, root, *, description="Example workflow", body="Instructions."):
        folder = root / "example-skill"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "SKILL.md").write_text(f"---\nname: example-skill\ndescription: {description}\n---\n\n{body}\n", encoding="utf-8")

    def run_cli(self, script, *args, encoding="utf-8", code=0):
        result = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *map(str, args)],
            cwd=ROOT, env=dict(os.environ, PYTHONIOENCODING=encoding), capture_output=True, timeout=30)
        self.assertEqual(result.returncode, code, result.stdout.decode(encoding, errors="replace") +
            result.stderr.decode(encoding, errors="replace"))
        return result.stdout.decode(encoding), result.stderr.decode(encoding)

    def catalog(self, action, *args, **kwargs):
        return self.run_cli("skill_catalog.py", action, "--skills-root", self.skills, *args, **kwargs)

    def maintenance(self, action, *args, **kwargs):
        return self.run_cli("skill_maintenance.py", action, "--skills-root", self.skills, "--sources",
            self.source_set, *args, **kwargs)

    def test_catalog_stdout_is_one_json_document(self):
        indexed = json.loads(self.catalog("index")[0]); self.assertEqual(len(indexed), 1)
        self.assertEqual(indexed[0]["name"], "example-skill")
        audit = json.loads(self.catalog("audit")[0]); self.assertEqual(audit["skills"], 1)
        self.assertEqual(audit["errors"], [])
        summary = json.loads(self.catalog("audit", "--summary")[0])
        self.assertEqual(set(summary), {"skills", "errors", "finding_counts"})

    def test_bad_catalog_still_emits_parseable_audit_and_fails(self):
        self.manifest(self.skills, body="[Missing](missing.md)")
        for flags in ((), ("--summary",)):
            with self.subTest(flags=flags):
                report = json.loads(self.catalog("audit", *flags, code=1)[0])
                self.assertIn("missing reference", report["errors"][0]["issue"])

    def test_empty_or_missing_catalog_cannot_claim_clean_audit(self):
        for folder in (self.root / "empty", self.root / "missing"):
            with self.subTest(folder=folder):
                if folder.name == "empty": folder.mkdir()
                for flags in ((), ("--summary",)):
                    report = json.loads(self.run_cli("skill_catalog.py", "audit", "--skills-root", folder,
                        *flags, code=1)[0])
                    self.assertEqual(report["skills"], 0)
                    self.assertIn("empty skill catalog", report["errors"][0]["issue"])

    def test_catalog_check_requires_output_for_index_or_audit(self):
        for action in ("index", "audit"):
            with self.subTest(action=action):
                _, err = self.catalog(action, "--check", code=2)
                self.assertIn("--check requires --output", err)

    def test_catalog_output_and_check_still_verify_artifact_bytes(self):
        for action in ("index", "audit"):
            with self.subTest(action=action):
                output = self.root / f"{action}.json"
                self.assertIn("OK", self.catalog(action, "--output", output)[0])
                original = output.read_bytes()
                self.assertEqual(json.loads(original), json.loads(self.catalog(action)[0]))
                self.assertIn("OK", self.catalog(action, "--output", output, "--check")[0])
                self.assertEqual(output.read_bytes(), original)
                output.write_text("{}\n", encoding="utf-8")
                self.assertIn("stale", self.catalog(action, "--output", output, "--check", code=1)[0])
                self.assertEqual(output.read_text(encoding="utf-8"), "{}\n")

    def test_maintenance_stdout_is_one_json_document(self):
        self.assertEqual(json.loads(self.maintenance("inventory")[0])["skills"], 1)
        self.assertEqual(json.loads(self.maintenance("discovery", "--root", self.skills)[0])["manifests"], 1)
        drift = json.loads(self.maintenance("drift", "--current", self.current)[0])
        self.assertEqual(drift["changed"][0]["id"], "источник")
        lock = json.loads(self.run_cli("skill_maintenance.py", "upstream-lock")[0])
        self.assertEqual(lock["status"], "PASS")
        self.assertGreater(lock["components"], 0)

    def test_discovery_reports_invalid_explicit_roots_without_discarding_valid_scans(self):
        missing = self.root / "missing skills"
        not_directory = self.root / "regular-file"
        not_directory.write_text("Not a directory", encoding="utf-8")
        empty = self.root / "empty skills"
        empty.mkdir()
        report = json.loads(self.maintenance("discovery", "--root", empty)[0])
        self.assertEqual((report["manifests"], report["errors"]), (0, []))
        for invalid in (missing, not_directory):
            with self.subTest(root=invalid.name):
                report = json.loads(self.maintenance("discovery", "--root", invalid, code=1)[0])
                self.assertEqual(report["manifests"], 0)
                self.assertEqual(report["errors"], [{"root": 0, "issue": "discovery root is not an existing directory"}])
        report = json.loads(self.maintenance("discovery", "--root", missing,
            "--root", self.skills, "--root", not_directory, code=1)[0])
        self.assertEqual((report["manifests"], report["unique_names"]), (1, 1))
        self.assertEqual([item["root"] for item in report["errors"]], [0, 2])
        self.assertNotIn(str(self.root), json.dumps(report, ensure_ascii=False))
        self.assertFalse(missing.exists())
        self.assertEqual(not_directory.read_text(encoding="utf-8"), "Not a directory")

    def test_maintenance_check_without_output_is_a_usage_error(self):
        for action in ("inventory", "discovery", "drift", "upstream-lock"):
            with self.subTest(action=action):
                _, err = self.maintenance(action, "--check", code=2)
                self.assertIn("--check requires --output", err)

    def test_maintenance_output_and_check_still_verify_artifact_bytes(self):
        output = self.root / "inventory.json"
        self.assertIn("OK", self.maintenance("inventory", "--output", output)[0])
        original = output.read_bytes()
        self.assertEqual(json.loads(original), json.loads(self.maintenance("inventory")[0]))
        self.assertIn("OK", self.maintenance("inventory", "--output", output, "--check")[0])
        self.assertEqual(output.read_bytes(), original)
        output.write_text("{}\n", encoding="utf-8")
        self.assertIn("stale", self.maintenance("inventory", "--output", output, "--check", code=1)[0])
        self.assertEqual(output.read_text(encoding="utf-8"), "{}\n")

    def test_failure_diagnostics_survive_non_unicode_console(self):
        output = self.root / "каталог"
        output.mkdir()
        for encoding in ("utf-8", "cp1252", "ascii"):
            for run, action, prefix in ((self.catalog, "index", "skill catalog index: FAIL:"),
                                        (self.maintenance, "inventory", "skill maintenance: FAIL:")):
                with self.subTest(action=action, encoding=encoding):
                    stdout, stderr = run(action, "--output", output, encoding=encoding, code=1)
                    self.assertIn(prefix, stdout)
                    visible_name = output.name.encode(encoding, errors="backslashreplace").decode(encoding)
                    self.assertIn(visible_name, stdout)
                    self.assertNotIn("Traceback", stderr)
                    self.assertTrue(output.is_dir())
                    self.assertEqual(list(output.iterdir()), [])

    def test_json_stdout_round_trips_unicode_on_non_unicode_console(self):
        indexed = json.loads(self.catalog("index", encoding="cp1252")[0])
        self.assertEqual(indexed[0]["description"], "Cyrillic description: проверка")
        artifact = self.root / "utf8-index.json"
        self.catalog("index", "--output", artifact, encoding="cp1252")
        before = artifact.read_bytes()
        self.assertIn("проверка".encode("utf-8"), before)
        self.catalog("index", "--output", artifact, "--check", encoding="cp1252")
        self.assertEqual(artifact.read_bytes(), before)
        self.manifest(self.skills, body="[Missing](пример.md)")
        for flags in ((), ("--summary",)):
            audit = json.loads(self.catalog("audit", *flags, code=1, encoding="cp1252")[0])
            self.assertEqual(audit["errors"][0]["issue"], "missing reference: пример.md")
        self.manifest(self.skills)
        inventory = json.loads(self.maintenance("inventory", encoding="cp1252")[0])
        self.assertEqual(inventory["records"][0]["topic_sources"], ["источник"])
        other = self.root / "проверка"
        self.manifest(other)
        discovery = json.loads(self.maintenance("discovery", "--root", self.skills, "--root", other,
            "--include-paths", encoding="cp1252")[0])
        self.assertTrue(any("проверка" in copy["path"] for copy in discovery["duplicates"][0]["copies"]))
        drift = json.loads(self.maintenance("drift", "--current", self.current, encoding="cp1252")[0])
        self.assertEqual(drift["changed"][0]["id"], "источник")
        inventory_artifact = self.root / "utf8-inventory.json"
        self.maintenance("inventory", "--output", inventory_artifact, encoding="cp1252")
        before = inventory_artifact.read_bytes()
        self.assertIn("источник".encode("utf-8"), before)
        self.maintenance("inventory", "--output", inventory_artifact, "--check", encoding="cp1252")
        self.assertEqual(inventory_artifact.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
