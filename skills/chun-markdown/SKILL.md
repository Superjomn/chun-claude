---
name: chun-markdown
description: Author or implement enriched Markdown using remark/rehype recipes for opt-in diagram fences, attributes, callouts, heading badges, source excerpts, and sidenotes.
---

# Chun Markdown

Add only the rich features the document needs, using the host's renderer and conventions.
Respect the requested source format; this skill does not require migrating Org to Markdown.
These recipes are not automatically installed renderer extensions.

- [Syntax and pipeline](references/syntax.md): supported conventions and plugin ordering.
- [Remark patterns](references/remark-plugin-patterns.md): AST transforms and fence metadata.
- [Renderable fences](references/renderable-code-fences.md): opt-in dispatch and safe SVG.
- [Source excerpts and sidenotes](references/source-excerpts-and-sidenotes.md): portable content.
- [Testing](references/testing.md): meaningful parser and rendered-output checks.

Keep unmarked DOT/Python fences literal. A figure marker requests rendering, not permission
to execute code; use a prebuilt image for Python unless code execution is separately requested
and supported. App-specific link graphs and full Org execution semantics are outside this skill.
