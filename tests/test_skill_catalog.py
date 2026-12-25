import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "skill_catalog.py"
spec = importlib.util.spec_from_file_location("skill_catalog", SCRIPT)
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)


class CatalogTests(unittest.TestCase):
    def test_engineering_language_and_risk_routes(self):
        selector = catalog.selector_module(catalog.SKILLS)
        names = ("staff-debugger-agent", "test-driven-development", "python-async-await-patterns",
                 "typescript-strictness-migration", "database-engineer-agent",
                 "language-specialist-agent", "property-based-testing")
        skills = [{"name": name} for name in names]
        cases = (
            ("Rust Tokio cancellation in a bounded service", {"staff-debugger-agent"}),
            ("Cancellation while a Go worker pool is blocked", {"staff-debugger-agent"}),
            ("Node.js stream backpressure and promise rejection", {"staff-debugger-agent"}),
            ("TaskGroup cancellation in a Python queue", {"python-async-await-patterns"}),
            ("Repair public TypeScript declarations and mapped types", {"typescript-strictness-migration"}),
            ("Flaky test without timer dependence", {"test-driven-development"}),
            ("PostgreSQL serializable retry after write skew", {"database-engineer-agent"}),
            ("Resolve Go typed errors and compare wrapped causes", {"staff-debugger-agent"}),
            ("Rust lifetime diagnostics when an owned task must be Send/Sync", {"staff-debugger-agent"}),
            ("Inspect Kotlin coroutine cancellation and JVM thread dumps", {"language-specialist-agent"}),
            ("C++ review of ownership and UBSan diagnostics", {"language-specialist-agent"}),
            ("Property-based testing with independent model and fuzz corpus replay", {"property-based-testing"}),
            ("Change a TypeScript button label", set()),
            ("Change Kotlin app copy", set()),
            ("Open a C++ file and rewrite its copyright notice", set()),
            ("Go: утечка горутин, гонки и отмена контекста", {"staff-debugger-agent"}),
            ("Go обёртывание ошибок и цепочка ошибок", {"staff-debugger-agent"}),
            ("Rust владение, безопасность памяти и взаимоблокировка", {"staff-debugger-agent"}),
            ("Node.js потоковая обработка и асинхронный жизненный цикл задач", {"staff-debugger-agent"}),
            ("Python отмена задач и asyncio", {"python-async-await-patterns"}),
            ("TypeScript совместимость типов и декларации", {"typescript-strictness-migration"}),
            ("Проверить изоляцию транзакций PostgreSQL", {"database-engineer-agent"}),
            ("Напиши регрессионные тесты для ошибки", {"test-driven-development"}),
            ("Фаззинг корпуса и тестирование на основе свойств", {"property-based-testing"}),
            ("Kotlin корутины и отмена", {"language-specialist-agent"}),
            ("Исправить подпись кнопки TypeScript", set()),
            ("Возраст и память героя", set()),
            ("Переведи текст о гоночном автомобиле", set()),
            ("Go to the race", set()),
        )
        for brief, expected in cases:
            with self.subTest(brief=brief):
                result = [{}]
                selector.apply_direct_skill_aliases(result, skills, selector.normalize(brief))
                self.assertEqual({item["name"] for item in result[0]["mapped_skills"]}, expected)

    @unittest.skipUnless(shutil.which("pwsh") or shutil.which("powershell"), "PowerShell required")
    def test_capped_ekt_profile_retains_learning_packs_before_language_packs(self):
        subprocess.run([
            sys.executable, str(catalog.ROOT / "scripts/skill_catalog.py"), "profile",
            "--project", str(self.root), "--brief", "EKT DEEP: Go async lifecycle and regression practice",
            "--max-skills", "6", "--install",
        ], check=True, capture_output=True, timeout=60)
        profile = json.loads((self.root / ".agent/skill-profile.json").read_text(encoding="utf-8"))
        core = ["staff-debugger-agent", "test-driven-development", "principal-code-reviewer-agent"]
        self.assertEqual(profile["routing"]["ekt_mode"], "deep")
        self.assertEqual(profile["selected"][:3], core)
        self.assertLessEqual(len(profile["selected"]), 6)
        self.assertEqual(profile["omitted_routed_packs"], ["cross-language-test-gate"])
        for name in core:
            self.assertTrue((self.root / ".agents/skills" / name / "SKILL.md").is_file())

    @unittest.skipUnless(shutil.which("pwsh") or shutil.which("powershell"), "PowerShell required")
    def test_explicit_god_routes_and_installs_different_workflow(self):
        plain_project = self.root / "plain"
        god_project = self.root / "god"
        plain_project.mkdir()
        god_project.mkdir()

        def run(project, brief, *extra):
            process = subprocess.run([sys.executable, str(SCRIPT), "profile", "--project", str(project),
                                      "--brief", brief, "--install", *extra],
                                     capture_output=True, text=True, timeout=60)
            self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
            return json.loads((project / ".agent/skill-profile.json").read_text(encoding="utf-8"))

        plain = run(plain_project, "SDK compatibility")
        god = run(god_project, "GOD MODE: SDK compatibility", "--budget", "balanced")
        self.assertEqual(plain["budget"], "balanced")
        self.assertEqual(god["budget"], "deep")
        self.assertEqual(god["max_skills"], god["routing"]["max_capabilities"])
        self.assertIn("publication-approval", god["routing"]["validation_gates"])
        self.assertIn("independent-review", god["routing"]["validation_gates"])
        self.assertEqual(god["omitted_routed_packs"], [])
        self.assertNotEqual(god["selected"], plain["selected"])
        for name in ("staff-debugger-agent", "test-driven-development", "api-contract-test-generator"):
            self.assertIn(name, god["selected"])
            self.assertTrue((god_project / ".agents/skills" / name / "SKILL.md").is_file())
        turbo = catalog.route_task(god_project, "GOD MODE: TURBO")
        self.assertEqual((turbo["budget"], turbo["max_capabilities"]), ("turbo", 48))
        capped = run(god_project, "GOD MODE: Python tests", "--max-skills", "4")
        self.assertTrue(capped["omitted_routed_packs"])
        self.assertEqual(capped["selected"][:3],
                         ["staff-debugger-agent", "test-driven-development", "principal-code-reviewer-agent"])

    def test_successive_profiles_report_retention_and_preserve_user_content(self):
        first = self.skill("first")
        second = self.skill("second")
        user = self.root / ".agents/skills/user-owned/SKILL.md"
        user.parent.mkdir(parents=True)
        user.write_text("user content", encoding="utf-8")
        catalog.install_profile(self.skills, self.root, self.profile(first))
        retained = self.root / ".agents/skills/first/SKILL.md"
        retained.write_text("user revised the old managed skill", encoding="utf-8")
        next_profile = self.profile(second)
        catalog.install_profile(self.skills, self.root, next_profile)
        self.assertEqual(next_profile["installation"]["selected_skills"], 1)
        self.assertEqual(next_profile["installation"]["project_native_entrypoints"], 3)
        self.assertEqual(next_profile["installation"]["retained_managed_entrypoints"], ["first"])
        self.assertEqual(user.read_text(encoding="utf-8"), "user content")
        self.assertEqual(retained.read_text(encoding="utf-8"), "user revised the old managed skill")

    def test_bounded_native_profile_installs_selected_language_resources(self):
        brief = "Python TaskGroup cancellation, Rust Tokio async and public TypeScript declarations"
        profile = catalog.select_profile(catalog.SKILLS, self.root, brief, "deep", 6)
        catalog.install_profile(catalog.SKILLS, self.root, profile)
        expected = {
            "staff-debugger-agent": "tokio-task-ownership.md",
            "python-async-await-patterns": "test_asyncio_ownership.py",
            "typescript-strictness-migration": "type-contract-boundaries.md",
        }
        for name, filename in expected.items():
            self.assertIn(name, profile["selected"])
            installed = self.root / ".agents" / "skills" / name / "references"
            self.assertTrue((installed / filename).is_file())
            self.assertTrue((installed / "THIRD_PARTY_NOTICES.md").is_file())

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.skills = self.root / "library"
        self.skills.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def skill(self, name="sample-skill", description="Use for sample validation."):
        folder = self.skills / name
        folder.mkdir(exist_ok=True)
        (folder / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: {description}\n---\n\n# Sample\nVerify the result.\n",
            encoding="utf-8",
        )
        return folder

    def profile(self, folder):
        name = folder.name
        return {"selected": [name], "source_paths": {name: name},
                "files": {name: {p.relative_to(folder).as_posix(): catalog.digest(p)
                                for p in folder.rglob("*") if p.is_file()}}}

    def test_reserved_names_in_ancestor_keep_catalog_and_resources(self):
        workspace = self.root / "workspace.bak.2026" / ".system" / "__pycache__" / "кабинет"
        self.skills = workspace / "library"
        self.skills.mkdir(parents=True)
        folder = self.skill()
        reference = folder / "references" / "guide.md"
        reference.parent.mkdir()
        reference.write_text("Synthetic reference", encoding="utf-8")
        for name in (".system", "old.bak.copy", "__pycache__"):
            resource = folder / name / "ignored.md"
            resource.parent.mkdir()
            resource.write_text("Synthetic resource", encoding="utf-8")
        for name in (".system", "old.bak.copy"):
            ignored = self.skills / name / "SKILL.md"
            ignored.parent.mkdir()
            ignored.write_text("Intentionally invalid obsolete manifest", encoding="utf-8")
        self.assertEqual(catalog.manifests(self.skills), [folder / "SKILL.md"])
        self.assertEqual([row["name"] for row in catalog.index(self.skills, workspace)], ["sample-skill"])
        report = catalog.audit(self.skills)
        self.assertEqual((report["skills"], report["errors"]), (1, []))
        expected = {folder / "SKILL.md", reference, folder / ".system/ignored.md"}
        self.assertEqual(set(catalog.resources(folder)), expected)

    def test_index_resolves_relative_base_once(self):
        from unittest.mock import patch
        self.skill("first")
        self.skill("second")
        original = Path.resolve
        reads = []
        def record(path, *args, **kwargs):
            if path == self.root:
                reads.append(path)
            return original(path, *args, **kwargs)
        with patch.object(Path, "resolve", record):
            rows = catalog.index(self.skills, self.root)
        self.assertEqual([row["path"] for row in rows], ["library/first", "library/second"])
        self.assertEqual(reads, [self.root])

    def test_audit_word_count_threshold(self):
        for count in (1200, 1201):
            name = f"length-{count}"
            folder = self.skill(name)
            (folder / "SKILL.md").write_text(
                f"---\nname: {name}\ndescription: Fixture.\n---\n" + "word " * count,
                encoding="utf-8",
            )
        report = catalog.audit(self.skills)
        self.assertEqual(report["errors"], [])
        rows = {row["name"]: row for row in report["records"]}
        self.assertEqual(rows["length-1200"]["body_words"], 1200)
        self.assertEqual(rows["length-1201"]["body_words"], 1201)
        self.assertNotIn("large-entrypoint", rows["length-1200"]["findings"])
        self.assertIn("large-entrypoint", rows["length-1201"]["findings"])

    def test_portable_index(self):
        self.skill()
        row = catalog.index(self.skills, self.root)[0]
        self.assertEqual(row["path"], "library/sample-skill")
        self.assertEqual(len(row["content_sha256"]), 64)

    def test_index_reads_each_manifest_once(self):
        from unittest.mock import patch
        folder = self.skill()
        original = Path.read_text
        reads = []
        def record(path, *args, **kwargs):
            if path.name == "SKILL.md":
                reads.append(path)
            return original(path, *args, **kwargs)
        with patch.object(Path, "read_text", record):
            catalog.index(self.skills, self.root)
        self.assertEqual(reads, [folder / "SKILL.md"])

    def test_profile_catalog_snapshot_is_reused_and_portable(self):
        import hashlib
        from unittest.mock import patch
        project = self.root / "profile-snapshot"
        project.mkdir()
        expected = hashlib.sha256(json.dumps(
            catalog.index(catalog.SKILLS, catalog.SKILLS), sort_keys=True).encode()).hexdigest()
        with patch.object(catalog, "index", wraps=catalog.index) as index_call:
            profile = catalog.select_profile(catalog.SKILLS, project, "pytest fixtures", "balanced", 3)
        self.assertEqual(index_call.call_count, 1)
        self.assertEqual(profile["catalog_sha256"], expected)

    def test_walk_project_order_is_stable_at_sampling_boundary(self):
        from unittest.mock import patch
        selector = catalog.selector_module(catalog.SKILLS)
        for order in (["z.py", "a.py", "m.py"], ["m.py", "a.py", "z.py"]):
            with self.subTest(order=order), patch.object(selector.os, "walk", return_value=iter([(str(self.root), [], order)])):
                names, extensions, snippets = selector.walk_project(self.root, max_files=2, read_snippets=False)
                self.assertEqual(names, ["a.py", "m.py"])
                self.assertEqual(extensions[".py"], 2)
                self.assertEqual(snippets, "")

    def test_block_description(self):
        folder = self.skill(description=">\n  Use for structured\n  migration checks.")
        self.assertEqual(catalog.metadata(folder / "SKILL.md")[0]["description"],
                         "Use for structured migration checks.")

    def test_index_ignores_checkout_line_endings(self):
        folder = self.skill()
        before = catalog.index(self.skills, self.root)
        path = folder / "SKILL.md"
        path.write_bytes(path.read_text(encoding="utf-8").encode().replace(b"\n", b"\r\n"))
        self.assertEqual(before, catalog.index(self.skills, self.root))

    def test_invalid_name_rejected(self):
        folder = self.skill()
        path = folder / "SKILL.md"
        path.write_text(path.read_text().replace("name: sample-skill", "name: Bad_Name"))
        with self.assertRaises(ValueError):
            catalog.index(self.skills)

    def test_known_reference_layouts_only(self):
        for layout, name in catalog.LEGACY_LAYOUTS.items():
            folder = self.skills / layout
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text(
                f"---\nname: {name}\ndescription: Reference contract.\n---\n# Reference\n")
        self.assertEqual(catalog.audit(self.skills)["errors"], [])
        folder = self.skills / "unrecognized-alias"
        folder.mkdir()
        (folder / "SKILL.md").write_text("---\nname: different-name\ndescription: Example.\n---\n# Example\n")
        self.assertEqual(catalog.audit(self.skills)["errors"][0]["issue"], "directory/frontmatter mismatch")

    def test_duplicate_name_rejected(self):
        first = self.skill()
        second = self.skills / "other"
        second.mkdir()
        (second / "SKILL.md").write_bytes((first / "SKILL.md").read_bytes())
        with self.assertRaises(ValueError):
            catalog.index(self.skills)

    def test_reference_integrity(self):
        folder = self.skill()
        with (folder / "SKILL.md").open("a") as stream:
            stream.write("\nRead [reference](references/missing.md).\n")
        self.assertIn("missing reference", catalog.audit(self.skills)["errors"][0]["issue"])
        (folder / "references").mkdir()
        (folder / "references" / "missing.md").write_text("# Reference")
        self.assertEqual(catalog.audit(self.skills)["errors"], [])

    def test_fenced_example_not_a_missing_reference(self):
        folder = self.skill()
        with (folder / "SKILL.md").open("a") as stream:
            stream.write("\n```md\n[example](missing.md)\n```\n")
        self.assertEqual(catalog.audit(self.skills)["errors"], [])

    def test_deploy_all_resources_to_native_path(self):
        folder = self.skill()
        (folder / "references").mkdir()
        (folder / "references" / "contract.md").write_text("contract")
        catalog.install_profile(self.skills, self.root, self.profile(folder))
        target = self.root / ".agents" / "skills" / folder.name
        self.assertTrue((target / "references" / "contract.md").is_file())

    def test_owned_unchanged_file_can_update(self):
        folder = self.skill()
        catalog.install_profile(self.skills, self.root, self.profile(folder))
        with (folder / "SKILL.md").open("a") as stream:
            stream.write("\nNew guidance.\n")
        catalog.install_profile(self.skills, self.root, self.profile(folder))
        target = self.root / ".agents" / "skills" / folder.name / "SKILL.md"
        self.assertIn("New guidance", target.read_text())

    def test_user_edit_never_overwritten(self):
        folder = self.skill()
        catalog.install_profile(self.skills, self.root, self.profile(folder))
        target = self.root / ".agents" / "skills" / folder.name / "SKILL.md"
        target.write_text("user customization")
        with self.assertRaisesRegex(ValueError, "user-modified"):
            catalog.install_profile(self.skills, self.root, self.profile(folder))
        self.assertEqual(target.read_text(), "user customization")

    def test_collision_plan_is_atomic(self):
        first = self.skill("a-skill")
        second = self.skill("z-skill")
        conflict = self.root / ".agents" / "skills" / "z-skill"
        conflict.mkdir(parents=True)
        (conflict / "SKILL.md").write_text("user")
        profile = {"selected": ["a-skill", "z-skill"], "source_paths": {"a-skill": "a-skill", "z-skill": "z-skill"},
                   "files": {**self.profile(first)["files"], **self.profile(second)["files"]}}
        with self.assertRaises(ValueError):
            catalog.install_profile(self.skills, self.root, profile)
        self.assertFalse((self.root / ".agents" / "skills" / "a-skill").exists())

    def test_redeploy_does_not_prune_user_skills(self):
        folder = self.skill()
        user = self.root / ".agents" / "skills" / "user-skill"
        user.mkdir(parents=True)
        (user / "SKILL.md").write_text("user")
        catalog.install_profile(self.skills, self.root, self.profile(folder))
        self.assertEqual((user / "SKILL.md").read_text(), "user")

    def test_check_detects_stale_content(self):
        folder = self.skill()
        baseline = catalog.index(self.skills, self.root)
        with (folder / "SKILL.md").open("a") as stream:
            stream.write("\nChanged content.")
        self.assertNotEqual(baseline, catalog.index(self.skills, self.root))

    def test_source_traversal_rejected(self):
        profile = {"selected": ["bad"], "source_paths": {"bad": ".."}, "files": {"bad": {}}}
        with self.assertRaisesRegex(ValueError, "escapes library"):
            catalog.install_profile(self.skills, self.root, profile)

    def test_stale_profile_cannot_install_changed_resources(self):
        folder = self.skill()
        profile = self.profile(folder)
        (folder / "SKILL.md").write_text("changed after selection")
        with self.assertRaisesRegex(ValueError, "stale source fingerprint"):
            catalog.install_profile(self.skills, self.root, profile)
        self.assertFalse((self.root / ".agents/skills" / folder.name).exists())



    def test_actual_selector_negative_control(self):
        spec = importlib.util.spec_from_file_location("selector_eval", SCRIPT.with_name("selector_eval.py"))
        import sys
        sys.modules["skill_catalog"] = catalog
        evaluator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(evaluator)
        rows = [{"id": "docs.context", "domain_id": "docs", "capability_slug": "context",
                 "brief": "blender google ads mcp", "mapped_skills": []}]
        labels = evaluator.selected_labels(rows)
        self.assertNotIn("blender", labels)
        self.assertNotIn("google-ads-mcp-reporting", labels)
        self.assertIn("context", labels)

    def test_explicit_domains_survive_project_noise(self):
        module = catalog.selector_module(catalog.SKILLS)
        kernel = module.load_json(catalog.SKILLS / "quality-cost-skill-kernel/references/core-3000-capabilities.json")
        brief = module.normalize("MCP server interactive UI dashboard")
        rows = module.select_records(kernel, brief, "python security research audit " * 20, [], "deep", 16)
        domains = {row["domain_id"] for _, row in rows}
        self.assertTrue(module.infer_intent_domains(brief).issubset(domains))

    @unittest.skipUnless(shutil.which("pwsh") or shutil.which("powershell"), "PowerShell is unavailable")
    def test_unrelated_prose_is_not_a_mobile_domain(self):
        import subprocess
        repo = SCRIPT.parents[1]
        command = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                   str(repo / "scripts/srednoff-os-domain-router.ps1"),
                   "-ProjectPath", str(repo), "-Brief", "Srednoff OS maintenance release", "-Json"]
        command[0] = shutil.which("pwsh") or shutil.which("powershell")
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        self.assertNotIn("mobile-apps", data["domains"])
        self.assertIn("agents-research", data["domains"])

    def test_profile_cache_excludes_raw_task_brief(self):
        import hashlib
        project = self.root / "profile-privacy"
        project.mkdir()
        brief = "Python unit tests for synthetic private client description"
        outcome = subprocess.run([sys.executable, str(SCRIPT), "profile", "--project", str(project),
                                  "--brief", brief], capture_output=True, text=True, timeout=60)
        self.assertEqual(outcome.returncode, 0, outcome.stdout + outcome.stderr)
        raw = (project / ".agent/skill-profile.json").read_text(encoding="utf-8")
        profile = json.loads(raw)
        self.assertNotIn("brief", profile)
        self.assertNotIn(brief, raw)
        self.assertEqual(profile["brief_sha256"], hashlib.sha256(brief.encode("utf-8")).hexdigest())

    def test_profile_cap_and_specific_workflow(self):
        project = self.root / "fixture"
        project.mkdir()
        profile = catalog.select_profile(catalog.SKILLS, project, "Blender product model", "balanced", 3)
        self.assertLessEqual(len(profile["selected"]), 3)
        self.assertIn("blender-web-asset-authoring", profile["selected"])
        self.assertEqual(profile["model_switching"], "not-performed")

if __name__ == "__main__":
    unittest.main()
