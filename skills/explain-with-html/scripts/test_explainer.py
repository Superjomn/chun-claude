#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock


MODULE_PATH = Path(__file__).with_name("explainer.py")
SPEC = importlib.util.spec_from_file_location("explainer", MODULE_PATH)
assert SPEC and SPEC.loader
explainer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(explainer)


class ExplainerUtilityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.site = self.root / "site"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def init_site(self) -> None:
        explainer.scaffold_site(self.site, "Cache Field Guide")

    def test_init_and_check(self) -> None:
        self.init_site()
        self.assertEqual([], explainer.check_site(self.site))
        package = json.loads((self.site / "package.json").read_text(encoding="utf-8"))
        self.assertEqual("cache-field-guide", package["name"])
        self.assertEqual("Cache Field Guide", package["description"])
        config = (self.site / "astro.config.mjs").read_text(encoding="utf-8")
        self.assertIn("Cache Field Guide", config)
        self.assertNotIn("{{SITE_TITLE_JSON}}", config)

    def test_init_escapes_titles_for_json_and_javascript(self) -> None:
        titles = (
            "What's a cache?",
            'A "quoted" guide',
            "Paths \\ layers",
            "Line one\nLine two",
            "张量路由",
        )
        for index, title in enumerate(titles):
            with self.subTest(title=title):
                site = self.root / f"escaped-{index}"
                explainer.scaffold_site(site, title)
                package = json.loads((site / "package.json").read_text(encoding="utf-8"))
                self.assertEqual(title, package["description"])
                syntax = subprocess.run(
                    ["node", "--check", str(site / "astro.config.mjs")],
                    capture_output=True,
                    check=False,
                    text=True,
                )
                self.assertEqual(0, syntax.returncode, syntax.stderr)

    def test_init_accepts_empty_directory_and_refuses_nonempty_target(self) -> None:
        self.site.mkdir()
        self.init_site()
        with self.assertRaises(explainer.ExplainerError):
            explainer.scaffold_site(self.site, "Replacement")

        other = self.root / "other"
        other.mkdir()
        (other / "keep.txt").write_text("keep", encoding="utf-8")
        with self.assertRaises(explainer.ExplainerError):
            explainer.scaffold_site(other, "Replacement")

    def test_init_failure_is_atomic_and_retryable(self) -> None:
        self.site.mkdir()
        with mock.patch.object(explainer, "check_site", return_value=["forced failure"]):
            with self.assertRaises(explainer.ExplainerError):
                self.init_site()
        self.assertTrue(self.site.is_dir())
        self.assertEqual([], list(self.site.iterdir()))
        self.init_site()
        self.assertEqual([], explainer.check_site(self.site))

    def test_check_detects_malformed_site(self) -> None:
        self.init_site()
        package_path = self.site / "package.json"
        package = json.loads(package_path.read_text(encoding="utf-8"))
        package["scripts"]["build"] = ""
        package["dependencies"]["astro"] = "latest"
        package["engines"]["node"] = ">=18"
        package["private"] = False
        package_path.write_text(json.dumps(package), encoding="utf-8")
        (self.site / "src" / "content.config.ts").unlink()
        (self.site / "src" / "components" / "explain" / "Stepper.astro").unlink()

        errors = explainer.check_site(self.site)
        self.assertTrue(any("missing required file" in error for error in errors))
        self.assertTrue(any("script build" in error for error in errors))
        self.assertTrue(any("astro must be pinned" in error for error in errors))
        self.assertTrue(any("engine node" in error for error in errors))
        self.assertIn("package.json private must be true", errors)

    def test_check_detects_lockfile_and_configuration_drift(self) -> None:
        self.init_site()
        lock_path = self.site / "package-lock.json"
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["lockfileVersion"] = 2
        lock["packages"][""]["dependencies"]["astro"] = "latest"
        lock["packages"]["node_modules/astro"]["version"] = "7.0.0"
        lock_path.write_text(json.dumps(lock), encoding="utf-8")
        (self.site / "astro.config.mjs").write_text("export default {};\n", encoding="utf-8")
        (self.site / "src" / "content.config.ts").write_text("export const collections = {};\n", encoding="utf-8")
        (self.site / "tsconfig.json").write_text('{"extends":"astro/tsconfigs/base"}\n', encoding="utf-8")

        errors = explainer.check_site(self.site)
        self.assertIn("package-lock.json lockfileVersion must be 3", errors)
        self.assertTrue(any("root dependencies" in error for error in errors))
        self.assertTrue(any("must resolve astro" in error for error in errors))
        self.assertTrue(any("Starlight configuration" in error for error in errors))
        self.assertTrue(any("docs collection configuration" in error for error in errors))
        self.assertTrue(any("astro/tsconfigs/strict" in error for error in errors))

    def test_check_detects_markers_and_legacy_references(self) -> None:
        self.init_site()
        page = self.site / "src" / "content" / "docs" / "index.mdx"
        page.write_text("# {{BROKEN}}\n<link href=\"./_explainer/explainer.css\">\n", encoding="utf-8")
        errors = explainer.check_site(self.site)
        self.assertTrue(any("unresolved scaffold marker" in error for error in errors))
        self.assertTrue(any("legacy _explainer reference" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
