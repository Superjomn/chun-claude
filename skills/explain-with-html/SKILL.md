---
name: explain-with-html
description: Author source-grounded visual lessons, repository walkthroughs, and focused practice using Cortex Markdown/MDX and its shared React components. Use for learning a complex concept or project; keep simple answers lightweight and respect non-site formats.
---

# Explain with HTML

Write an explanation that helps the reader predict behavior and apply it to a new case.
Cortex owns the renderer, reusable components, navigation, validation, and website export.
This skill owns the learning path and the quality of the evidence.

## Shape the lesson

Infer the reader's starting knowledge, concrete question, and observable learning outcome.
Start with the smallest useful example, show the mechanism, introduce formal terms when
needed, and finish with a prediction or transfer exercise with an explained answer.
Prefer one continuous Markdown/MDX page per post, including examples, workshops, and
references. Organize depth with headings and in-page links; use collapsible sections only
for supplementary details. Preserve explanatory depth. Split into pages only when explicitly
requested or when each page is an independently useful post.

Use a visual when relationships become clearer spatially. Use interaction when changing an
input teaches cause and effect. Keep essential explanations visible without JavaScript.
Derive displayed quantities from one typed model; preserve keyboard access, labels, reset,
reduced-motion preferences, and meaningful live announcements.

Ground factual claims in primary sources and revision-pinned code. Distinguish executed
checks, illustrative examples, and simplifications. Keep source references with the lesson
so Complete Report can revisit them. When a source Markdown document is indexed by Cortex,
link to it with a verified Cortex wiki link rather than its GitHub URL. Follow the source-link
rules in [Cortex authoring](references/cortex-authoring.md).

For repository teaching, read [repository walkthrough](references/repository-walkthrough.md).
For practice design, read [hands-on mode](references/hands-on-mode.md).
For choosing figures, read [visual patterns](references/visual-patterns.md).

## Author against Cortex's contract

Read [Cortex authoring](references/cortex-authoring.md) before creating or changing files.
Reuse an existing collection. Write canonical Markdown/MDX under `src/content/docs/`,
lesson-specific React components under `src/components/`, and evidence/assets under `public/`
or `src/data/`. Keep these authored inputs in the content repository. Cortex owns shared
styles, extensions, dependencies, validation, and generated output; do not add a Node project
or build/test output to the collection.
Use `@cortex/lessons/components` for common lesson UI; do not copy runtime implementations
or scaffold Astro/Starlight infrastructure.

Use `GraphvizFigure` for diagrams: its default preserves intrinsic dimensions and fits the
viewport, with an accessible expand/zoom view for detail. Do not force diagrams to full width.
Preserve source TeX for mathematical explanations. Cortex lessons render inline `$…$` and
display math whose `$$` delimiters are on separate lines; do not replace structured equations
with Unicode approximations, code blocks, or styled prose to avoid an MDX parse error.
Declare fenced-code languages and the `lang`/`language` props on code components for syntax
highlighting; use `text` for schematic formats without a supported grammar.

Use `graphviz-diagrams` for complex graph layouts and `chun-markdown` for compatible rich
Markdown syntax. Check the actual renderer contract before choosing extensions; syntax
supported by one renderer is not automatically supported by another.

## Validate and deliver

Run Cortex's `cortex-lessons check COLLECTION` and `cortex-lessons build COLLECTION`
(or `node /path/to/mdblog/packages/lessons/cli.mjs` with the same arguments). Exercise changed interactions
and inspect narrow, laptop, and wide layouts in Cortex or the exported site. When testing
Cortex, keep Electron hidden and inspect screenshots.
For lessons containing math, verify rendered `.katex` and `.katex-display` elements, zero
`.katex-error` elements, readable equation tags, and internal scrolling rather than page
overflow at the narrow viewport. Compilation alone does not prove that TeX rendered.

For Complete Report, edit only the candidate workspace, include relevant component changes,
and preserve source grounding. Cortex performs preview/diff/apply and checks for stale source.

Deliver the collection path, lesson route, meaningful interaction, and exact verification
performed. Do not claim rendering or behavior was verified from compilation alone.
