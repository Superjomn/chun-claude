---
name: explain-with-html
description: Create or revise Starlight-based teaching sites and MDX explainers, from concise visual concept guides to fine-grained hands-on tutorials, using purposeful diagrams, worked examples, typed interaction, and accessible responsive design. Use for maintained collections of visual explainers; not for standalone HTML files, generic marketing pages, or unrelated application UI.
---

# Explain with HTML

Build an explanation that happens to be a small documentation site, not a decorated article.
The reader should leave with a usable mental model: they can predict what the concept does,
connect intuition to formal terms, and check their understanding.

## Start from the learning problem

Before authoring, determine from the request and available context:

- the target reader and what they likely know already;
- the precise question, confusion, or misconception to resolve;
- the smallest concrete example that exposes the concept;
- the relationship a visual must make visible: sequence, structure, quantity, causality,
  state, hierarchy, comparison, or transformation;
- whether the topic belongs on one route or needs linked chapters.

Infer low-risk details instead of blocking on cosmetic choices. Use concise concept mode by
default. For a hands-on request, deep dive, or fine-grained tutorial, read
[references/hands-on-mode.md](references/hands-on-mode.md) before mapping coverage.

## Shape the explanation

Use a teaching spine appropriate to the subject:

1. orient the reader with the question and why it matters;
2. anchor the explanation in one familiar or minimal concrete example;
3. reveal the important parts and relationships in a labeled visual;
4. introduce formal terminology only after it has something concrete to attach to;
5. trace the same example through the model;
6. let the reader predict or change one meaningful condition;
7. finish with the invariant or compact rule worth keeping.

This is a reasoning order, not a fixed set of headings. Keep one coherent learning path.
When the required depth no longer fits a navigable page, split it into linked chapters and
state what each chapter assumes and carries forward. Do not duplicate the same lesson on a
landing page and its child routes.

## Choose visuals and interaction deliberately

Read [references/visual-patterns.md](references/visual-patterns.md) when choosing or
implementing a diagram, chart, trace, or explorer.

- Use responsive inline SVG for diagrams and small plots.
- Use semantic HTML for cards, grids, timelines, and exact comparison tables.
- Use Canvas only for dense or continuously updated graphics, with an adjacent textual model.
- Use MathML or the host renderer for structured equations.
- Keep every figure tied to a specific reader question and a nearby takeaway.

Interaction must expose cause and effect. Change one conceptual dimension at a time, update
labels and narration together, provide reset where exploration can become confusing, and
keep essential knowledge visible without JavaScript. Controls must be keyboard-operable,
important changing output must use an appropriate live region, and motion must respect
`prefers-reduced-motion`.

## Author with Starlight

For a new explainer collection, read
[references/starlight-authoring.md](references/starlight-authoring.md), then initialize a
site from the bundled TypeScript starter:

```bash
python3 scripts/explainer.py init /path/to/site --title "Site title"
cd /path/to/site
npm ci
```

Canonical content belongs in `src/content/docs/` as Markdown or MDX. Use Starlight for page
chrome, navigation, table of contents, cards, asides, tables, and code presentation. Use the
starter's `Stepper`, `ExplorerFrame`, `WideFigure`, and `SourceMap` components before adding
new UI primitives. Put domain-specific calculations and state in typed Astro components;
do not use `any`, suppressed TypeScript diagnostics, or a client framework when a small
Astro component and browser script suffice.

Keep generic styles in the site's shared stylesheet and page-specific geometry beside the
component that owns it. Put a concept model in data once and derive displayed values from
it. Avoid duplicating values across prose, markup, and JavaScript.

The skill intentionally does not create or bundle standalone HTML. When the requested
delivery is a single portable file, explain that this skill's Starlight workflow requires a
site build and use another suitable workflow rather than rebuilding the removed legacy kit.

## Verify the result

Run the deterministic scaffold check and the site's validation commands:

```bash
python3 scripts/explainer.py check /path/to/site
npm run check
npm test
npm run build
```

Then inspect the rendered site in a browser at narrow phone, ordinary laptop, and wide
desktop widths. Verify:

- the opening and route sequence match the learning path;
- examples, formulas, diagrams, and source claims agree;
- controls work at endpoints and after reset;
- no essential step depends on hover or JavaScript;
- heading order, labels, SVG alternatives, focus visibility, contrast, and live regions are
  meaningful;
- long labels and figures do not create document-level horizontal overflow;
- direct route loads, adjacent chapter navigation, and local assets work;
- the browser console has no new errors.

When handing off, provide the site path, the relevant route, the visual or interaction that
carries the core idea, and the exact checks performed.
