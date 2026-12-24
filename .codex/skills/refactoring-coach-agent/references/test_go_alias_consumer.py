"""Compile an unchanged local Go consumer against a renamed public type."""
import os
from pathlib import Path
import shutil
import re
import subprocess
import tempfile
import unittest


class GoAliasConsumerTests(unittest.TestCase):
    def test_alias_preserves_consumer_and_wire_contract(self):
        go = shutil.which('go')
        if not go:
            self.skipTest('Go compiler unavailable')
        env = dict(os.environ, GOTOOLCHAIN='local', GOPROXY='off', GOSUMDB='off', GOENV='off', GOWORK='off')
        with tempfile.TemporaryDirectory() as scratch:
            probe = subprocess.run([go, 'version'], cwd=scratch, env=env,
                                   capture_output=True, text=True, timeout=10)
            match = re.match(r'go version go(\d+)\.(\d+)', probe.stdout)
            if probe.returncode or not match:
                self.skipTest('Go compiler unavailable (version probe did not identify Go)')
            if tuple(map(int, match.groups())) < (1, 18):
                self.skipTest('Go 1.18+ required for local module')
            root = Path(scratch)
            (root / 'api').mkdir()
            (root / 'consumer').mkdir()
            (root / 'go.mod').write_text('module example.test/alias\n\ngo 1.18\n', encoding='utf-8')
            source = '''package api

type Label struct { Text string `json:"text"` }
func (v Label) Value() string { return v.Text }
func Read(v Label) string { return v.Value() }
type OldLabel = Label
'''
            api = root / 'api/api.go'
            api.write_text(source, encoding='utf-8')
            (root / 'consumer/consumer_test.go').write_text('''package consumer
import (
 "encoding/json"
 "testing"
 "example.test/alias/api"
)
func TestOldConsumer(t *testing.T) {
 old := api.OldLabel{Text: "ready"}
 if old.Value() != "ready" || api.Read(old) != "ready" { t.Fatal("contract changed") }
 got, err := json.Marshal(old)
 if err != nil || string(got) != `{"text":"ready"}` { t.Fatalf("wire change: %s %v", got, err) }
}
''', encoding='utf-8')
            def run():
                return subprocess.run([go, 'test', '-count=1', './consumer'], cwd=root, env=env,
                                      capture_output=True, text=True, timeout=90)
            good = run()
            self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
            api.write_text(source.replace('OldLabel = Label', 'OldLabel Label'), encoding='utf-8')
            bad = run()
            self.assertNotEqual(bad.returncode, 0, bad.stdout + bad.stderr)
            self.assertIn('OldLabel', bad.stdout + bad.stderr)
            api.write_text(source.replace('json:"text"', 'json:"renamed"'), encoding='utf-8')
            bad_wire = run()
            self.assertNotEqual(bad_wire.returncode, 0, bad_wire.stdout + bad_wire.stderr)
            self.assertIn('wire change', bad_wire.stdout + bad_wire.stderr)


if __name__ == '__main__':
    unittest.main()
