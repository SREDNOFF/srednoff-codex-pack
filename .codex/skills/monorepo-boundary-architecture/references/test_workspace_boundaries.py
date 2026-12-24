"""Synthetic workspace contract, not a package-manager integration test."""

import unittest


DEPENDENCIES = {"app": {"ui"}, "ui": {"shared"}, "shared": set(), "docs": set()}
EXPORTS = {"ui": {"ui", "ui/button"}, "shared": {"shared"}}


def affected(changed, dependencies):
    result = set(changed)
    while True:
        expanded = result | {package for package, deps in dependencies.items() if deps & result}
        if expanded == result:
            return result
        result = expanded


def public_import(importer, specifier):
    package = specifier.split("/", 1)[0]
    return package in DEPENDENCIES[importer] and specifier in EXPORTS.get(package, set())


class WorkspaceBoundaryTests(unittest.TestCase):
    def test_reverse_dependencies_and_independent_package(self):
        self.assertEqual(affected({"shared"}, DEPENDENCIES), {"shared", "ui", "app"})
        self.assertEqual(affected({"docs"}, DEPENDENCIES), {"docs"})

    def test_public_export_and_hidden_dependency(self):
        self.assertTrue(public_import("app", "ui/button"))
        self.assertFalse(public_import("app", "ui/src/private"))
        self.assertFalse(public_import("app", "shared"))  # Not a declared dependency.


if __name__ == "__main__":
    unittest.main()
