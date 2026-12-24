import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from init_project_files import init_files


class ProjectInitMarkerTests(unittest.TestCase):
    def test_invalid_distribution_and_discovery_markers_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / "package"
            project = root / "project"
            package.mkdir()
            project.mkdir()
            manifest = package / ".srednoff-package.json"
            for invalid in ([], {"schema_version": 1, "kind": "other"}):
                manifest.write_text(json.dumps(invalid), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "invalid public distribution manifest"):
                    init_files(package, project, True)
                self.assertEqual(list(project.iterdir()), [])
            manifest.write_text('{"schema_version":1,"kind":"srednoff-os-distribution"}', encoding="utf-8")
            marker = project / ".codex/srednoff-os/discovery-profile.json"
            marker.parent.mkdir(parents=True)
            marker.write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unrecognized discovery marker"):
                init_files(package, project, True)
            self.assertEqual(marker.read_text(), "[]")
            self.assertEqual([p for p in project.rglob("*") if p.is_file()], [marker])


if __name__ == "__main__":
    unittest.main()
