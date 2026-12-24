import contextlib
import importlib.util
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "skill_catalog.py"
spec = importlib.util.spec_from_file_location("selector_cli_contract", SCRIPT)
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)


class SelectorCLIContractTests(unittest.TestCase):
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
