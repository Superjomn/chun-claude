---
name: explain-with-html
description: Help a reader quickly learn a concept, paper, tool, workflow, or GitHub project through a visual Starlight/MDX guide, source-backed walkthrough, and focused practice. Use for requests to understand how something works, learn a repository, or build a hands-on learning guide; keep simple factual answers lightweight and respect a requested non-site format. Not for generic marketing pages or unrelated application UI.
---

# Explain with HTML

Build an explanation that happens to be a small documentation site, not a decorated article.
The reader should leave with a usable mental model: they can predict what the concept does,
connect intuition to formal terms, and independently apply it to a new case. Keep the existing
skill name for compatibility; the learning workflow applies across subjects, not just code.

## Start from the learning problem

Before authoring, determine from the request and available context:

- the target reader and what they likely know already;
- the precise question, confusion, or misconception to resolve;
- the smallest concrete example that exposes the concept;
- the relationship a visual must make visible: sequence, structure, quantity, causality,
  state, hierarchy, comparison, or transformation;
- the observable outcome: what the reader should be able to explain, predict, run, or change;
- their available time and environment, when known;
- whether the topic belongs on one route or needs linked chapters.

Infer low-risk details instead of blocking on a questionnaire. State consequential assumptions
briefly. Offer a short first-success path before optional depth; time estimates are estimates,
not promises. Reuse an existing learning collection instead of scaffolding a site per question.

| Learning request | Approach | Read when needed |
| --- | --- | --- |
| Understand a concept, paper, or unfamiliar idea | One concrete example, mechanism, boundary, and transfer check | This entrypoint; visual patterns for a figure |
| Learn a GitHub project or tool | Follow one real use case from entry point to observable result | [Repository walkthrough](references/repository-walkthrough.md) |
| Practice, implement, or investigate in depth | Predict, attempt, observe, explain, then vary one condition | [Hands-on mode](references/hands-on-mode.md) |
| Use complex figures or richer authoring | Compose the existing companion skills with the host renderer | [Skill integrations](references/skill-integrations.md) |

Combine modes when useful; do not load every reference for every lesson. For unfamiliar or
version-sensitive claims, inspect primary sources and separate evidence, inference, and
teaching simplification. Label a toy model and explain where it stops matching reality.

## Shape the explanation

Use a teaching spine appropriate to the subject:

1. orient the reader with the question and why it matters;
2. anchor the explanation in one familiar or minimal concrete example;
3. reveal the important parts and relationships in a labeled visual;
4. introduce formal terminology only after it has something concrete to attach to;
5. trace the same example through the model;
6. let the reader predict or change one meaningful condition;
7. finish with a new-case check, its explained answer, and the invariant worth keeping.

This is a reasoning order, not a fixed set of headings. Keep one coherent learning path.
When the required depth no longer fits a navigable page, split it into linked chapters and
state what each chapter assumes and carries forward. Do not duplicate the same lesson on a
landing page and its child routes.

Introduce a high-value relationship figure near its first mention, before the detailed prose
that depends on it. Prioritize sequence, architecture, ownership, causality, hierarchy, and
state when spatial structure makes the relationship easier to grasp. This is figure-first
teaching, not a figure quota: use a table, source excerpt, or concise prose when it carries the
claim more precisely. “Eager” refers to instructional placement, not image loading priority.

## Choose visuals and interaction deliberately

Read [references/visual-patterns.md](references/visual-patterns.md) when choosing or
implementing a diagram, chart, trace, or explorer.

- Use responsive inline SVG for small diagrams and plots; use `graphviz-diagrams` for
  clustered architectures, dependency graphs, branching flows, and layouts requiring ports
  or bypass edges. Follow the integration reference for DOT rendering in Starlight.
- Use semantic HTML for cards, grids, timelines, and exact comparison tables.
- Use Canvas only for dense or continuously updated graphics, with an adjacent textual model.
- Use MathML or the host renderer for structured equations.
- Keep every figure tied to a specific reader question and a nearby takeaway.
- Size the complete figure card for its information density. Center a capped card on wide
  screens, preserve a readable minimum width for the visual, and contain narrow-screen
  scrolling inside the labeled figure region. Do not stretch a simple diagram merely because
  the content column is wide.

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

For renderable fences, GitHub source excerpts, sidenotes, or other rich Markdown, read
`chun-markdown` and the integration reference. Its syntax recipes are not automatically
installed in Starlight. Prefer native equivalents or explicit static assets until a needed
extension is implemented and verified; do not build a parallel Markdown engine.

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
- the first-success path achieves the stated outcome; practice includes an observation,
  interpretation, and a new-case check, with answers available after an attempt;
- repository excerpts and commands match the stated revision, and executed checks are
  distinguished from illustrative or unexecuted examples;
- controls work at endpoints and after reset;
- no essential step depends on hover or JavaScript;
- heading order, labels, SVG alternatives, focus visibility, contrast, and live regions are
  meaningful;
- figure cards remain proportionate at wide-desktop width, while long labels and readable
  visual minimum widths do not create document-level horizontal overflow;
- direct route loads, adjacent chapter navigation, and local assets work;
- the browser console has no new errors.

When handing off, provide the site path, the relevant route, the visual or interaction that
carries the core idea, and the exact checks performed.
