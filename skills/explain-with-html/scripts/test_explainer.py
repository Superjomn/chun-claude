#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest


MODULE_PATH = Path(__file__).with_name("explainer.py")
SPEC = importlib.util.spec_from_file_location("explainer", MODULE_PATH)
assert SPEC and SPEC.loader
explainer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(explainer)


class ExplainerUtilityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.page = self.root / "topic.html"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def init_page(self) -> None:
        explainer.scaffold_page(
            self.page,
            "Why caches help",
            "A visual guide to locality.",
            "Cache field guide",
        )

    def test_init_sync_check_and_bundle(self) -> None:
        self.init_page()
        self.assertTrue(self.page.is_file())
        self.assertEqual([], explainer.check_page(self.page))
        page_source = self.page.read_text(encoding="utf-8")
        self.assertIn('<meta name="color-scheme" content="light">', page_source)
        self.assertIn("color-scheme: light", (self.root / "_explainer" / "explainer.css").read_text(encoding="utf-8"))
        self.assertIn('const VERSION = "1.1.0"', (self.root / "_explainer" / "explainer.js").read_text(encoding="utf-8"))
        before = self.page.read_bytes()

        messages = explainer.sync_assets(self.root)
        self.assertTrue(all(message.startswith("current:") for message in messages))

        output = self.root / "topic.standalone.html"
        explainer.bundle_page(self.page, output)
        bundled = output.read_text(encoding="utf-8")
        self.assertIn('data-explainer-bundled="1.1.0"', bundled)
        self.assertNotIn('href="./_explainer/explainer.css"', bundled)
        self.assertNotIn('src="./_explainer/explainer.js"', bundled)
        self.assertEqual(before, self.page.read_bytes())

    def test_init_refuses_to_overwrite(self) -> None:
        self.init_page()
        with self.assertRaises(explainer.ExplainerError):
            explainer.scaffold_page(self.page, "Replacement", None, None)

    def test_sync_refuses_unmanaged_collision(self) -> None:
        target = self.root / explainer.ASSET_DIRECTORY
        target.mkdir()
        (target / "explainer.css").write_text("body {}\n", encoding="utf-8")
        with self.assertRaises(explainer.ExplainerError):
            explainer.sync_assets(self.root)

    def test_check_detects_missing_and_outdated_assets(self) -> None:
        self.init_page()
        runtime = self.root / explainer.ASSET_DIRECTORY / "explainer.js"
        runtime.write_text(runtime.read_text(encoding="utf-8") + "\n// changed\n", encoding="utf-8")
        errors = explainer.check_page(self.page)
        self.assertTrue(any("out of date" in error for error in errors))
        runtime.unlink()
        errors = explainer.check_page(self.page)
        self.assertTrue(any("missing managed asset" in error for error in errors))

    def test_check_validates_components_and_references(self) -> None:
        self.init_page()
        source = self.page.read_text(encoding="utf-8")
        source = source.replace(
            '<footer class="explain-footer">',
            '''<explain-stepper aria-label="Trace">
  <div data-step data-title="One"><p>Visible without JavaScript.</p></div>
</explain-stepper>
<explain-tabs aria-label="Views">
  <section data-tab data-label="One">First</section>
  <section data-tab data-label="Two">Second</section>
</explain-tabs>
<explain-explorer data-controller="demo"><label for="amount">Amount</label><input id="amount" name="amount" type="range"></explain-explorer>
<footer class="explain-footer">''',
        )
        self.page.write_text(source, encoding="utf-8")
        self.assertEqual([], explainer.check_page(self.page))

        self.page.write_text(source.replace('id="amount"', 'id="diagram-title"'), encoding="utf-8")
        errors = explainer.check_page(self.page)
        self.assertTrue(any("duplicate id" in error for error in errors))
        self.assertTrue(any("label references missing id" in error for error in errors))

    def test_bundle_refuses_source_or_existing_output(self) -> None:
        self.init_page()
        with self.assertRaises(explainer.ExplainerError):
            explainer.bundle_page(self.page, self.page)
        output = self.root / "export.html"
        output.write_text("keep", encoding="utf-8")
        with self.assertRaises(explainer.ExplainerError):
            explainer.bundle_page(self.page, output)


if __name__ == "__main__":
    unittest.main()
