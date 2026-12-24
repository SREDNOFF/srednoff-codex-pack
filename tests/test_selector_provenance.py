import hashlib
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import skill_catalog as catalog


class SelectorProvenanceTest(unittest.TestCase):
    def test_profile_fingerprints_consumed_selector_and_kernel_text(self):
        kernel_root = catalog.SKILLS / "quality-cost-skill-kernel"
        selector = kernel_root / "scripts/select_core_capabilities.py"
        kernel = kernel_root / "references/core-3000-capabilities.json"

        def sha(text):
            return hashlib.sha256(text.encode("utf-8")).hexdigest()

        def profile():
            return catalog.select_profile(catalog.SKILLS, kernel_root,
                                          "pytest fixtures", "balanced", 3)

        source_text = selector.read_text(encoding="utf-8-sig")
        kernel_text = kernel.read_text(encoding="utf-8-sig")
        baseline = profile()
        self.assertEqual(baseline["selector_sha256"], sha(source_text))
        self.assertEqual(baseline["kernel_sha256"], sha(kernel_text))

        original_read = Path.read_text
        changed_source = source_text + "\n# provenance fixture\n"
        changed_kernel = kernel_text + "\n "

        def read_text(path, *args, **kwargs):
            if path == selector:
                return changed_source
            if path == kernel:
                return changed_kernel
            return original_read(path, *args, **kwargs)

        # Change only the text snapshots returned to the loader; no writes to
        # the distributed package or its generated metadata.
        with patch.object(Path, "read_text", read_text):
            changed = profile()
        self.assertEqual(changed["selector_sha256"], sha(changed_source))
        self.assertEqual(changed["kernel_sha256"], sha(changed_kernel))
        self.assertNotEqual(baseline["selector_sha256"], changed["selector_sha256"])
        self.assertNotEqual(baseline["kernel_sha256"], changed["kernel_sha256"])
        self.assertEqual(baseline["catalog_sha256"], changed["catalog_sha256"])
        self.assertEqual(baseline["selected"], changed["selected"])


if __name__ == "__main__":
    unittest.main()
