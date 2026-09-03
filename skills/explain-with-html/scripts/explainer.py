#!/usr/bin/env python3
"""Scaffold, synchronize, validate, and bundle explain-with-html pages."""

from __future__ import annotations

import argparse
import hashlib
import html
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from typing import Iterable


VERSION = "1.1.0"
SKILL_ROOT = Path(__file__).resolve().parents[1]
KIT_SOURCE = SKILL_ROOT / "assets" / "explainer-kit"
SHELL_SOURCE = SKILL_ROOT / "assets" / "explainer-shell.html"
ASSET_NAMES = ("explainer.css", "explainer.js")
MANAGED_MARKER = "managed by explain-with-html"
ASSET_DIRECTORY = "_explainer"


class ExplainerError(RuntimeError):
    pass


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        handle.write(content)
        temp_name = handle.name
    os.replace(temp_name, path)


def sync_assets(directory: Path) -> list[str]:
    directory = directory.resolve()
    target = directory / ASSET_DIRECTORY
    target.mkdir(parents=True, exist_ok=True)
    messages: list[str] = []
    for name in ASSET_NAMES:
        source = KIT_SOURCE / name
        destination = target / name
        if not source.is_file():
            raise ExplainerError(f"canonical asset is missing: {source}")
        if destination.exists():
            if not destination.is_file():
                raise ExplainerError(f"asset target is not a regular file: {destination}")
            if sha256(source) == sha256(destination):
                messages.append(f"current: {destination}")
                continue
            prefix = destination.read_text(encoding="utf-8", errors="replace")[:240]
            if MANAGED_MARKER not in prefix:
                raise ExplainerError(
                    f"refusing to replace unmanaged file: {destination}"
                )
        shutil.copyfile(source, destination)
        messages.append(f"synced: {destination}")
    return messages


def scaffold_page(
    page: Path, title: str, description: str | None, brand: str | None
) -> list[str]:
    page = page.resolve()
    if page.exists():
        raise ExplainerError(f"refusing to overwrite existing page: {page}")
    if page.suffix.lower() != ".html":
        raise ExplainerError("page path must end in .html")
    description = description or f"An intuitive visual explanation of {title}."
    brand = brand or "Knowledge explainer"
    content = SHELL_SOURCE.read_text(encoding="utf-8")
    replacements = {
        "{{TITLE}}": html.escape(title),
        "{{DESCRIPTION}}": html.escape(description, quote=True),
        "{{BRAND}}": html.escape(brand, quote=True),
    }
    for token, value in replacements.items():
        content = content.replace(token, value)
    if "{{" in content or "}}" in content:
        raise ExplainerError("unresolved scaffold token in explainer-shell.html")
    messages = sync_assets(page.parent)
    atomic_write(page, content)
    messages.append(f"created: {page}")
    return messages


class PageScanner(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.references: list[tuple[str, str]] = []
        self.label_targets: list[str] = []
        self.stylesheets: list[str] = []
        self.scripts: list[str] = []
        self.components: list[dict[str, object]] = []
        self.component_stack: list[dict[str, object]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = {key: value or "" for key, value in attrs}
        if data.get("id"):
            self.ids.append(data["id"])
        for attribute in ("aria-labelledby", "aria-describedby", "aria-controls"):
            for reference in data.get(attribute, "").split():
                self.references.append((attribute, reference))
        if tag == "label" and data.get("for"):
            self.label_targets.append(data["for"])
        if tag == "link" and "stylesheet" in data.get("rel", "").split():
            self.stylesheets.append(data.get("href", ""))
        if tag == "script" and data.get("src"):
            self.scripts.append(data["src"])

        if tag in ("explain-stepper", "explain-tabs", "explain-explorer"):
            component = {
                "tag": tag,
                "controller": data.get("data-controller", ""),
                "steps": 0,
                "tabs": 0,
                "bad_tabs": 0,
            }
            self.components.append(component)
            self.component_stack.append(component)
        elif self.component_stack:
            current = self.component_stack[-1]
            if "data-step" in data:
                current["steps"] = int(current["steps"]) + 1
            if "data-tab" in data:
                current["tabs"] = int(current["tabs"]) + 1
                if not data.get("data-label"):
                    current["bad_tabs"] = int(current["bad_tabs"]) + 1

    def handle_endtag(self, tag: str) -> None:
        if self.component_stack and self.component_stack[-1]["tag"] == tag:
            self.component_stack.pop()


def _asset_reference_matches(reference: str, name: str) -> bool:
    normalized = reference.split("?", 1)[0].replace("\\", "/")
    return normalized.endswith(f"/{ASSET_DIRECTORY}/{name}") or normalized == f"{ASSET_DIRECTORY}/{name}"


def check_page(page: Path) -> list[str]:
    page = page.resolve()
    errors: list[str] = []
    if not page.is_file():
        return [f"page does not exist: {page}"]
    source = page.read_text(encoding="utf-8", errors="replace")
    scanner = PageScanner()
    try:
        scanner.feed(source)
        scanner.close()
    except Exception as exc:  # HTMLParser failures are unusual but actionable.
        errors.append(f"HTML parse failed: {exc}")
        return errors

    duplicate_ids = sorted({item for item in scanner.ids if scanner.ids.count(item) > 1})
    if duplicate_ids:
        errors.append(f"duplicate id(s): {', '.join(duplicate_ids)}")
    known_ids = set(scanner.ids)
    for attribute, reference in scanner.references:
        if reference not in known_ids:
            errors.append(f"{attribute} references missing id: {reference}")
    for target in scanner.label_targets:
        if target not in known_ids:
            errors.append(f"label references missing id: {target}")

    if not any(_asset_reference_matches(ref, "explainer.css") for ref in scanner.stylesheets):
        errors.append("missing shared stylesheet reference: ./_explainer/explainer.css")
    if not any(_asset_reference_matches(ref, "explainer.js") for ref in scanner.scripts):
        errors.append("missing shared runtime reference: ./_explainer/explainer.js")

    target_assets = page.parent / ASSET_DIRECTORY
    for name in ASSET_NAMES:
        target = target_assets / name
        canonical = KIT_SOURCE / name
        if not target.is_file():
            errors.append(f"missing managed asset: {target}")
        elif sha256(target) != sha256(canonical):
            errors.append(f"managed asset is out of date: {target}")

    for component in scanner.components:
        tag = str(component["tag"])
        controller = str(component["controller"])
        if tag == "explain-stepper" and not controller and int(component["steps"]) == 0:
            errors.append("explain-stepper requires data-controller or at least one child with data-step")
        if tag == "explain-tabs":
            if int(component["tabs"]) < 2:
                errors.append("explain-tabs requires at least two children with data-tab")
            if int(component["bad_tabs"]):
                errors.append("each explain-tabs child with data-tab requires data-label")
        if tag == "explain-explorer" and not controller:
            errors.append("explain-explorer requires data-controller")

    if re.search(r"\{\{[A-Z_]+\}\}", source):
        errors.append("page contains unresolved scaffold tokens")
    return errors


def _replace_exactly_once(source: str, pattern: str, replacement: str, label: str) -> str:
    updated, count = re.subn(pattern, lambda _: replacement, source, count=1, flags=re.IGNORECASE)
    if count != 1:
        raise ExplainerError(f"expected exactly one managed {label} reference, found {count}")
    return updated


def bundle_page(page: Path, output: Path, force: bool = False) -> str:
    page = page.resolve()
    output = output.resolve()
    if page == output:
        raise ExplainerError("bundle output must differ from the source page")
    if output.exists() and not force:
        raise ExplainerError(f"refusing to overwrite bundle output: {output}")
    errors = check_page(page)
    if errors:
        raise ExplainerError("page check failed:\n- " + "\n- ".join(errors))

    source = page.read_text(encoding="utf-8")
    css = (KIT_SOURCE / "explainer.css").read_text(encoding="utf-8")
    javascript = (KIT_SOURCE / "explainer.js").read_text(encoding="utf-8")
    link_pattern = (
        r"<link\b(?=[^>]*\brel=[\"'][^\"']*stylesheet[^\"']*[\"'])"
        r"(?=[^>]*\bhref=[\"'](?:\./)?_explainer/explainer\.css[\"'])[^>]*>"
    )
    script_pattern = (
        r"<script\b(?=[^>]*\bsrc=[\"'](?:\./)?_explainer/explainer\.js[\"'])"
        r"[^>]*>\s*</script>"
    )
    source = _replace_exactly_once(
        source,
        link_pattern,
        f'<style data-explainer-bundled="{VERSION}">\n{css}\n</style>',
        "stylesheet",
    )
    source = _replace_exactly_once(
        source,
        script_pattern,
        f'<script data-explainer-bundled="{VERSION}">\n{javascript}\n</script>',
        "runtime",
    )
    atomic_write(output, source)
    return f"bundled: {output}"


def print_messages(messages: Iterable[str]) -> None:
    for message in messages:
        print(message)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="create a page and synchronize its shared assets")
    init_parser.add_argument("page", type=Path)
    init_parser.add_argument("--title", required=True)
    init_parser.add_argument("--description")
    init_parser.add_argument("--brand")

    sync_parser = subparsers.add_parser("sync", help="synchronize managed assets into a directory")
    sync_parser.add_argument("directory", type=Path)

    check_parser = subparsers.add_parser("check", help="validate a page and its managed assets")
    check_parser.add_argument("page", type=Path)

    bundle_parser = subparsers.add_parser("bundle", help="inline managed assets into a portable HTML file")
    bundle_parser.add_argument("page", type=Path)
    bundle_parser.add_argument("--output", required=True, type=Path)
    bundle_parser.add_argument("--force", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "init":
            print_messages(scaffold_page(args.page, args.title, args.description, args.brand))
        elif args.command == "sync":
            print_messages(sync_assets(args.directory))
        elif args.command == "check":
            errors = check_page(args.page)
            if errors:
                print("check failed:", file=sys.stderr)
                print_messages(f"- {error}" for error in errors)
                return 1
            print(f"valid: {args.page.resolve()}")
        elif args.command == "bundle":
            print(bundle_page(args.page, args.output, args.force))
        return 0
    except (ExplainerError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
