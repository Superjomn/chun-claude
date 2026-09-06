#!/usr/bin/env python3
"""Scaffold and structurally validate Starlight explainer sites."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Iterable


VERSION = "2.0.0"
SKILL_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_SOURCE = SKILL_ROOT / "assets" / "starlight-template"
TEXT_SUFFIXES = {".astro", ".css", ".js", ".json", ".md", ".mdx", ".mjs", ".ts", ".yaml", ".yml"}
REQUIRED_FILES = (
    "package.json",
    "package-lock.json",
    "astro.config.mjs",
    "tsconfig.json",
    "src/content.config.ts",
    "src/content/docs/index.mdx",
    "src/components/explain/ExplorerFrame.astro",
    "src/components/explain/SourceMap.astro",
    "src/components/explain/Stepper.astro",
    "src/components/explain/WideFigure.astro",
    "src/styles/explainer.css",
    "playwright.config.ts",
    "tests/smoke.spec.ts",
)
REQUIRED_PACKAGES = {
    "astro": "7.3.1",
    "@astrojs/starlight": "0.42.0",
}
REQUIRED_DEV_PACKAGES = {
    "@astrojs/check": "0.9.10",
    "typescript": "6.0.3",
    "@playwright/test": "1.63.0",
}
REQUIRED_SCRIPTS = {
    "dev": "astro dev",
    "check": "astro check",
    "test": "playwright test",
    "test:install": "playwright install chromium",
    "build": "astro build",
}
REQUIRED_ENGINES = {"node": ">=22.12.0", "npm": ">=9.6.5"}
SKIP_DIRECTORIES = {"node_modules", "dist", "test-results", "playwright-report", ".astro", ".git"}


class ExplainerError(RuntimeError):
    pass


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        handle.write(content)
        temp_name = handle.name
    os.replace(temp_name, path)


def package_name(title: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return normalized or "starlight-explainer"


def iter_text_files(root: Path) -> Iterable[Path]:
    for path in root.rglob("*"):
        if any(part in SKIP_DIRECTORIES for part in path.relative_to(root).parts):
            continue
        if path.is_file() and (path.suffix.lower() in TEXT_SUFFIXES or path.name == ".gitignore"):
            yield path


def scaffold_site(site: Path, title: str) -> list[str]:
    site = site.resolve()
    if not title.strip():
        raise ExplainerError("site title must not be empty")
    if site.exists() and (not site.is_dir() or any(site.iterdir())):
        raise ExplainerError(f"refusing to overwrite non-empty target: {site}")
    if not TEMPLATE_SOURCE.is_dir():
        raise ExplainerError(f"Starlight template is missing: {TEMPLATE_SOURCE}")

    site.parent.mkdir(parents=True, exist_ok=True)
    target_was_empty = site.is_dir()
    with tempfile.TemporaryDirectory(prefix=f".{site.name}-init-", dir=site.parent) as temp_root:
        staged = Path(temp_root) / "site"
        shutil.copytree(
            TEMPLATE_SOURCE,
            staged,
            ignore=shutil.ignore_patterns(*SKIP_DIRECTORIES),
        )

        clean_title = title.strip()
        clean_package_name = package_name(clean_title)
        manifest_path = staged / "package.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["name"] = clean_package_name
        manifest["description"] = clean_title
        atomic_write(manifest_path, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")

        lock_path = staged / "package-lock.json"
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["name"] = clean_package_name
        lock["packages"][""]["name"] = clean_package_name
        atomic_write(lock_path, json.dumps(lock, indent=2, ensure_ascii=False) + "\n")

        config_path = staged / "astro.config.mjs"
        config = config_path.read_text(encoding="utf-8")
        config = config.replace("{{SITE_TITLE_JSON}}", json.dumps(clean_title))
        atomic_write(config_path, config)

        errors = check_site(staged)
        if errors:
            raise ExplainerError("generated site failed structural check:\n- " + "\n- ".join(errors))

        removed_empty_target = False
        try:
            if target_was_empty:
                site.rmdir()
                removed_empty_target = True
            os.replace(staged, site)
        except OSError:
            if removed_empty_target and not site.exists():
                site.mkdir()
            raise
    return [f"created Starlight explainer site: {site}"]


def load_json_object(path: Path, label: str, errors: list[str]) -> dict[str, object] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        errors.append(f"invalid {label}: {exc}")
        return None
    if not isinstance(data, dict):
        errors.append(f"{label} must contain an object")
        return None
    return data


def _mapping(value: object) -> dict[str, object]:
    return value if isinstance(value, dict) else {}


def check_site(site: Path) -> list[str]:
    site = site.resolve()
    errors: list[str] = []
    if not site.is_dir():
        return [f"site directory does not exist: {site}"]

    for relative in REQUIRED_FILES:
        if not (site / relative).is_file():
            errors.append(f"missing required file: {relative}")

    manifest = load_json_object(site / "package.json", "package.json", errors)
    if manifest is not None:
        scripts = _mapping(manifest.get("scripts"))
        for name, command in REQUIRED_SCRIPTS.items():
            if scripts.get(name) != command:
                errors.append(f"package.json script {name} must be {command!r}")
        dependencies = _mapping(manifest.get("dependencies"))
        dev_dependencies = _mapping(manifest.get("devDependencies"))
        for name, version in REQUIRED_PACKAGES.items():
            if dependencies.get(name) != version:
                errors.append(f"dependency {name} must be pinned to {version}")
        for name, version in REQUIRED_DEV_PACKAGES.items():
            if dev_dependencies.get(name) != version:
                errors.append(f"devDependency {name} must be pinned to {version}")
        engines = _mapping(manifest.get("engines"))
        for name, version in REQUIRED_ENGINES.items():
            if engines.get(name) != version:
                errors.append(f"engine {name} must be {version}")
        if manifest.get("private") is not True:
            errors.append("package.json private must be true")
        if manifest.get("type") != "module":
            errors.append("package.json type must be 'module'")

    lock = load_json_object(site / "package-lock.json", "package-lock.json", errors)
    if lock is not None:
        if lock.get("lockfileVersion") != 3:
            errors.append("package-lock.json lockfileVersion must be 3")
        packages = _mapping(lock.get("packages"))
        root_package = _mapping(packages.get(""))
        if manifest is not None and lock.get("name") != manifest.get("name"):
            errors.append("package-lock.json name must match package.json")
        for field in ("dependencies", "devDependencies", "engines"):
            if manifest is not None and _mapping(root_package.get(field)) != _mapping(manifest.get(field)):
                errors.append(f"package-lock.json root {field} must match package.json")
        for name, version in {**REQUIRED_PACKAGES, **REQUIRED_DEV_PACKAGES}.items():
            installed = _mapping(packages.get(f"node_modules/{name}"))
            if installed.get("version") != version:
                errors.append(f"package-lock.json must resolve {name} to {version}")

    tsconfig = load_json_object(site / "tsconfig.json", "tsconfig.json", errors)
    if tsconfig is not None and tsconfig.get("extends") != "astro/tsconfigs/strict":
        errors.append("tsconfig.json must extend astro/tsconfigs/strict")

    config_path = site / "astro.config.mjs"
    if config_path.is_file():
        config = config_path.read_text(encoding="utf-8")
        for required in ("from '@astrojs/starlight'", "starlight({", "customCss: ['./src/styles/explainer.css']"):
            if required not in config:
                errors.append(f"astro.config.mjs missing required Starlight configuration: {required}")
        try:
            result = subprocess.run(
                ["node", "--check", str(config_path)],
                capture_output=True,
                check=False,
                text=True,
            )
        except OSError as exc:
            errors.append(f"could not syntax-check astro.config.mjs: {exc}")
        else:
            if result.returncode != 0:
                detail = next((line for line in result.stderr.splitlines() if line.strip()), "syntax error")
                errors.append(f"invalid astro.config.mjs: {detail}")

    content_config_path = site / "src" / "content.config.ts"
    if content_config_path.is_file():
        content_config = content_config_path.read_text(encoding="utf-8")
        for required in ("docsLoader()", "docsSchema()", "docs: defineCollection("):
            if required not in content_config:
                errors.append(f"src/content.config.ts missing required docs collection configuration: {required}")

    docs = site / "src" / "content" / "docs"
    if docs.is_dir() and not any(path.suffix.lower() in {".md", ".mdx"} for path in docs.rglob("*")):
        errors.append("src/content/docs must contain at least one Markdown or MDX route")

    for path in iter_text_files(site):
        try:
            source = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        relative = path.relative_to(site)
        if re.search(r"\{\{[A-Z_]+\}\}", source):
            errors.append(f"unresolved scaffold marker: {relative}")
        if "_explainer" in source:
            errors.append(f"legacy _explainer reference: {relative}")

    return errors


def print_messages(messages: Iterable[str]) -> None:
    for message in messages:
        print(message)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="create a Starlight explainer site")
    init_parser.add_argument("site", type=Path)
    init_parser.add_argument("--title", required=True)

    check_parser = subparsers.add_parser("check", help="validate a Starlight explainer site")
    check_parser.add_argument("site", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "init":
            print_messages(scaffold_site(args.site, args.title))
        elif args.command == "check":
            errors = check_site(args.site)
            if errors:
                print("check failed:", file=sys.stderr)
                print_messages(f"- {error}" for error in errors)
                return 1
            print(f"valid Starlight explainer site: {args.site.resolve()}")
        return 0
    except (ExplainerError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
