"""Synthetic two-project build using only an existing TypeScript compiler."""
import json
from pathlib import Path
import os
import re
import shutil
import subprocess
import tempfile
import unittest


class CompositeDeclarationTests(unittest.TestCase):
    def setUp(self):
        self.compiler = shutil.which("tsc")
        if not self.compiler:
            self.skipTest("TypeScript compiler unavailable")
        version = subprocess.run([self.compiler, "--version"], capture_output=True, text=True, timeout=15)
        self.assertEqual(version.returncode, 0, version.stderr)
        match = re.search(r"\bVersion\s+(\d+)\.(\d+)", version.stdout)
        self.assertIsNotNone(match, version.stdout)
        if tuple(map(int, match.groups())) < (5, 4):
            self.skipTest("TypeScript 5.4+ required")
        try:
            temporary = tempfile.TemporaryDirectory()
        except OSError as exc:
            self.skipTest(f"writable temporary directory unavailable: {exc}")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        home = self.root / "home"
        home.mkdir()
        self.env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), XDG_CONFIG_HOME=str(home / ".config"))

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def write_json(self, relative, value):
        self.write(relative, json.dumps(value, indent=2))

    def build(self):
        return subprocess.run([self.compiler, "--build", "--force", "--pretty", "false"],
                              cwd=self.root, env=self.env, capture_output=True, text=True, timeout=60)

    def test_incompatible_emitted_declaration_fails_unchanged_consumer(self):
        options = {"composite": True, "declaration": True, "strict": True, "noEmitOnError": True,
                   "target": "ES2022", "module": "CommonJS", "rootDir": "src", "outDir": "dist"}
        self.write_json("tsconfig.json", {"files": [], "references": [{"path": "./producer"}, {"path": "./consumer"}]})
        self.write_json("producer/tsconfig.json", {"compilerOptions": options, "include": ["src/**/*.ts"]})
        self.write_json("consumer/tsconfig.json", {"compilerOptions": options, "include": ["src/**/*.ts"],
                                                   "references": [{"path": "../producer"}]})
        self.write("producer/src/index.ts", 'export function currentLabel(): string { return "example"; }\n')
        consumer_source = ('import { currentLabel } from "../../producer/dist/index";\n'
                           'export const label: string = currentLabel();\n')
        self.write("consumer/src/index.ts", consumer_source)
        before = self.build()
        self.assertEqual(before.returncode, 0, before.stdout + before.stderr)
        declaration = self.root / "producer/dist/index.d.ts"
        self.assertIn("currentLabel(): string", declaration.read_text(encoding="utf-8"))
        self.assertTrue((self.root / "consumer/dist/index.d.ts").is_file())
        self.write("producer/src/index.ts", "export function currentLabel(): number { return 7; }\n")
        after = self.build()
        self.assertNotEqual(after.returncode, 0, after.stdout + after.stderr)
        output = (after.stdout + after.stderr).replace("\\", "/")
        self.assertIn("consumer/src/index.ts", output)
        self.assertIn("TS2322", output)
        self.assertNotIn("TS2307", output)
        self.assertIn("currentLabel(): number", declaration.read_text(encoding="utf-8"))
        self.assertEqual((self.root / "consumer/src/index.ts").read_text(encoding="utf-8"), consumer_source)


if __name__ == "__main__":
    unittest.main()
