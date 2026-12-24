"""Synthetic sdist-to-wheel proof using an already available backend, no installs."""
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile


# Probe the very same isolated interpreter used by the build subprocess.
HAS_TOOLS = subprocess.run([sys.executable, "-I", "-B", "-c",
    "import importlib.util,sys; sys.exit(0 if all(importlib.util.find_spec(t) is not None "
    "for t in ('setuptools','wheel')) else 1)"], timeout=10).returncode == 0


@unittest.skipUnless(sys.version_info >= (3, 12) and HAS_TOOLS, "Python 3.12+ and existing setuptools/wheel required")
class SdistWheelTests(unittest.TestCase):
    def setUp(self):
        try:
            temporary = tempfile.TemporaryDirectory()
        except OSError as exc:
            self.skipTest(f"writable temporary directory unavailable: {exc}")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        fixture_home = self.root / "home"
        fixture_home.mkdir()
        self.env = dict(os.environ, HOME=str(fixture_home), USERPROFILE=str(fixture_home),
                        XDG_CONFIG_HOME=str(fixture_home / ".config"), PYTHONDONTWRITEBYTECODE="1",
                        PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1")

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def build(self, cwd, kind, output):
        output.mkdir()
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-c",
             "from setuptools import build_meta; import sys; getattr(build_meta, sys.argv[1])(sys.argv[2])",
             f"build_{kind}", str(output)], cwd=cwd, env=self.env,
            capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        extension = "*.tar.gz" if kind == "sdist" else "*.whl"
        artifacts = list(output.glob(extension))
        self.assertEqual(len(artifacts), 1)
        return artifacts[0]

    def create_package(self, include_data):
        source = self.root / "checkout"
        self.write(source / "pyproject.toml", '[build-system]\nrequires = ["setuptools", "wheel"]\nbuild-backend = "setuptools.build_meta"\n')
        self.write(source / "setup.cfg", "[metadata]\nname = fixture-pkg\nversion = 1.0\n[options]\npackages = find:\n[options.package_data]\nfixture_pkg = resource.txt\n[options.entry_points]\nconsole_scripts =\n    fixture-command = fixture_pkg:main\n")
        self.write(source / "README.md", "Synthetic packaging fixture.\n")
        self.write(source / "fixture_pkg/__init__.py", "from importlib.resources import files\n\ndef main():\n    print(files(__package__).joinpath('resource.txt').read_text(encoding='utf-8').strip())\n")
        self.write(source / "fixture_pkg/resource.txt", "fixture resource\n")
        rule = "include" if include_data else "exclude"
        self.write(source / "MANIFEST.in", f"{rule} fixture_pkg/resource.txt\n")
        sdist = self.build(source, "sdist", self.root / "sdist")
        extracted = self.root / "extracted"
        extracted.mkdir()
        with tarfile.open(sdist) as archive:
            archive.extractall(extracted, filter="data")
        roots = list(extracted.iterdir())
        self.assertEqual(len(roots), 1)
        wheel = self.build(roots[0], "wheel", self.root / "wheel")
        unpacked = self.root / "unpacked"
        unpacked.mkdir()
        with zipfile.ZipFile(wheel) as archive:
            data_present = "fixture_pkg/resource.txt" in archive.namelist()
            self.assertEqual(data_present, include_data)
            entries = [name for name in archive.namelist() if name.endswith(".dist-info/entry_points.txt")]
            self.assertEqual(len(entries), 1)
            self.assertIn(b"fixture-command = fixture_pkg:main", archive.read(entries[0]))
            archive.extractall(unpacked)
        outside = self.root / "outside"
        outside.mkdir()
        return subprocess.run(
            [sys.executable, "-I", "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); from fixture_pkg import main; main()", str(unpacked)],
            cwd=outside, env=self.env, capture_output=True, text=True, timeout=30,
        )

    def test_sdist_contains_required_resource(self):
        result = self.create_package(include_data=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.strip(), "fixture resource")

    def test_omitted_sdist_resource_is_detectable(self):
        result = self.create_package(include_data=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("FileNotFoundError", result.stderr)
        self.assertIn("resource.txt", result.stderr)


if __name__ == "__main__":
    unittest.main()
