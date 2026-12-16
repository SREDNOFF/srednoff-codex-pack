"""Strict frontmatter validation is a CI/test dependency, not an installer dependency."""
from pathlib import Path
import unittest

import yaml

from scripts import skill_catalog


def parse_header(text):
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("missing frontmatter")
    return yaml.safe_load("\n".join(lines[1:lines.index("---", 1)]))


class SkillYamlTests(unittest.TestCase):
    def test_quoted_description_cannot_continue(self):
        broken = '''---
name: seo
description: "Audit or repair technical SEO, content discoverability, structured data, and web accessibility using the bundled deterministic checks and site evidence."
  Deterministic LLM-first SEO audits for websites, blog posts, and GitHub
  repositories.
---'''
        with self.assertRaises(yaml.YAMLError):
            parse_header(broken)

    def test_distributed_manifests_match_catalog(self):
        paths = sorted(Path(skill_catalog.SKILLS).rglob("SKILL.md"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(path=path):
                header = parse_header(path.read_text(encoding="utf-8-sig"))
                metadata, _ = skill_catalog.metadata(path)
                for key in ("name", "description"):
                    self.assertEqual(header[key], metadata[key])
