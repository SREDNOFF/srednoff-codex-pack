"""Static checks for the public optional hook example; no handlers are run."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PublicHookExampleTests(unittest.TestCase):
    def test_example_requires_reviewed_paths_and_respects_host_policy(self):
        example = json.loads((ROOT / 'hooks.example.json').read_text(encoding='utf-8'))
        self.assertEqual(set(example['hooks']), {'SessionStart', 'UserPromptSubmit', 'PreToolUse', 'Stop'})
        for event, groups in example['hooks'].items():
            for group in groups:
                for handler in group['hooks']:
                    with self.subTest(event=event):
                        command = handler['command']
                        self.assertIn('ABSOLUTE_PATH_TO/', command)
                        self.assertNotIn('-executionpolicy', command.lower())

    def test_recommended_commands_do_not_override_execution_policy(self):
        for name in ('docs/profiles.md', 'docs/validation.md'):
            with self.subTest(name=name):
                self.assertNotIn('-executionpolicy', (ROOT / name).read_text(encoding='utf-8').lower())


if __name__ == '__main__':
    unittest.main()
