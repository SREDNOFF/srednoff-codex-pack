import contextlib
import importlib.util
import io
import sys
import subprocess
from collections import Counter
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "skill_catalog.py"
spec = importlib.util.spec_from_file_location("selector_cli_contract", SCRIPT)
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)


class SelectorCLIContractTests(unittest.TestCase):
    @staticmethod
    def read_next(output):
        section = output.split("## Read Next\n", 1)[1].split("\n## ", 1)[0]
        return [Path(line[3:-1]).parent.name for line in section.splitlines() if line.startswith("- `")], section

    def test_compact_cli_lists_all_explicit_read_paths(self):
        selector = catalog.SKILLS / "quality-cost-skill-kernel/scripts/select_core_capabilities.py"
        result = subprocess.run([sys.executable, str(selector), "--project-scan", "off", "--brief",
            "Python TaskGroup cancellation in a queue; repair public TypeScript declarations and mapped types",
            "--budget", "lean", "--max", "1", "--format", "compact"], capture_output=True,
            encoding="utf-8", check=True, timeout=30)
        paths, _ = self.read_next(result.stdout)
        self.assertEqual(paths, ["python-async-await-patterns", "typescript-strictness-migration"])

    def test_compact_read_path_cap_prioritizes_direct_and_deduplicates(self):
        selector = catalog.selector_module(catalog.SKILLS)
        def skill(name, direct=False):
            return {"name": name, "path": str(Path("examples") / name),
                    "reason": "direct-brief-alias" if direct else "kernel-mapping"}
        def row(name, skills, direct=()):
            return {"score": 1, "estimated_roi": 1, "estimated_context_cost": 1, "group": 1,
                    "group_label": "token-saving", "kind": "skill", "id": name,
                    "mapped_skills": skills, "direct_skill_matches": list(direct)}
        direct = [skill(f"direct-{i}", True) for i in range(12)]
        selected = [row("primary", [skill("fallback-1")]),
                    row("aliases", direct + [direct[0]], [s["name"] for s in direct]),
                    row("other", [skill("fallback-2")])]
        paths, section = self.read_next(selector.render_markdown(selected, Path("."), "lean", "test",
                                                                Counter(), set()))
        self.assertEqual(paths, [s["name"] for s in direct])
        self.assertIn("2 additional mapped path(s) omitted", section)
        generic = [row("plain", [skill("fallback-1")]), row("plain2", [skill("fallback-1")]),
                   row("plain3", [skill("fallback-2")])]
        paths, _ = self.read_next(selector.render_markdown(generic, Path("."), "lean", "test", Counter(), set()))
        self.assertEqual(paths, ["fallback-1", "fallback-2"])

    def test_check_and_install_are_rejected_before_profile_or_writes(self):
        for flags in (("--check", "--install"), ("--install", "--check")):
            with self.subTest(flags=flags), \
                    patch.object(sys, "argv", [str(SCRIPT), "profile", "--brief", "Fix a typo in README", *flags]), \
                    patch.object(catalog, "select_profile") as select, \
                    patch.object(catalog, "install_profile") as install, \
                    patch.object(catalog, "save_json") as save, \
                    contextlib.redirect_stderr(io.StringIO()) as stderr:
                with self.assertRaises(SystemExit) as result:
                    catalog.main()
                self.assertEqual(result.exception.code, 2)
                self.assertIn("--check and --install cannot be combined", stderr.getvalue())
                select.assert_not_called()
                install.assert_not_called()
                save.assert_not_called()


if __name__ == "__main__":
    unittest.main()
