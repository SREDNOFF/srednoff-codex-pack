"""Optional Playwright smoke exercise against an isolated, inline local HTML fixture."""
import argparse
from pathlib import Path
import shutil
import unittest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", type=Path, help="Existing local Chromium executable")
    args = parser.parse_args()
    try:
        from playwright.sync_api import Error, expect, sync_playwright
    except ImportError:
        print("BLOCKED: Python Playwright is not available; no browser test executed.")
        return 2

    markup = Path(__file__).with_name("local_form_fixture.html").read_text(encoding="utf-8")
    with sync_playwright() as playwright:
        executable = args.chromium or Path(playwright.chromium.executable_path)
        if not executable.is_file() and args.chromium is None:
            found = shutil.which("chromium") or shutil.which("chromium-browser")
            executable = Path(found) if found else executable
        if not executable.is_file():
            print("BLOCKED: no existing Chromium executable; no browser test executed.")
            return 2
        try:
            browser = playwright.chromium.launch(headless=True, executable_path=str(executable))
        except Error as exc:
            print(f"BLOCKED: Chromium could not launch ({type(exc).__name__}); no browser test executed.")
            return 2
        try:
            class FormBrowserContract(unittest.TestCase):
                def setUp(self):
                    context = browser.new_context(viewport={"width": 800, "height": 600}, service_workers="block")
                    self.addCleanup(context.close)
                    # The complete test page is inline; no request is required.
                    context.route("**/*", lambda route: route.abort())
                    self.page = context.new_page()
                    self.page.set_content(markup, wait_until="domcontentloaded")

                def test_invalid_input_preserves_saved_label(self):
                    self.page.get_by_role("textbox", name="Label").fill(" ")
                    self.page.get_by_role("button", name="Save").click()
                    expect(self.page.get_by_role("alert")).to_have_text("Label is required")
                    expect(self.page.get_by_role("status")).to_have_text("Original")

                def test_keyboard_correction_clears_error_and_saves(self):
                    field = self.page.get_by_role("textbox", name="Label")
                    button = self.page.get_by_role("button", name="Save")
                    self.page.get_by_role("button", name="Save").click()
                    expect(self.page.get_by_role("alert")).to_be_visible()
                    field.fill(" Revised ")
                    field.press("Tab")
                    expect(button).to_be_focused()
                    button.press("Enter")
                    expect(self.page.get_by_role("alert")).to_be_hidden()
                    expect(self.page.get_by_role("status")).to_have_text("Revised")

            result = unittest.TextTestRunner(verbosity=2).run(
                unittest.defaultTestLoader.loadTestsFromTestCase(FormBrowserContract))
            if not result.wasSuccessful():
                return 1
            if result.testsRun != 2 or result.skipped:
                print("BLOCKED: required browser checks were not all executed.")
                return 2
            return 0
        finally:
            browser.close()


if __name__ == "__main__":
    raise SystemExit(main())
