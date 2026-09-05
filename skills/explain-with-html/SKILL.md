---
name: explain-with-html
description: Create or revise standalone HTML teaching pages, from concise visual concept guides to fine-grained hands-on tutorials, using purposeful diagrams, worked examples, lightweight interaction, and accessible responsive styling. Use for visual explainers and educational HTML artifacts; not for generic marketing pages or application UI unrelated to teaching.
---

# Explain with HTML

Build an explanation that happens to be a web page, not a decorated article. The reader
should leave with a usable mental model: they can predict what the concept does, connect
the intuition to its formal terms, and check their understanding.

## Start from the learning problem

Before writing markup, determine from the request and available context:

- the target reader and what they likely know already;
- the precise question, confusion, or misconception the page should resolve;
- the smallest concrete example that exposes the concept, or in hands-on mode the smallest
  continuous example that can carry the requested depth;
- the relationship a visual must make visible (sequence, structure, quantity, causality,
  state, hierarchy, comparison, or transformation);
- the delivery constraints: standalone file, existing app, allowed dependencies, and
  expected browser/device.

Infer low-risk details when the user has not specified them. Do not turn the page into a
survey or block progress on cosmetic choices.

## Choose the depth

Use the concise concept mode by default. When the user asks for a “hands-on” explanation,
deep dive, fine-grained coverage, or equivalent depth, read
[references/hands-on-mode.md](references/hands-on-mode.md) before planning the page. In this
mode, hands-on means resolving the topic at enough detail for the reader to follow and
predict its mechanisms; it does not by itself require a runnable lab. If the user explicitly
asks to build, run, or practice something, combine the depth mode with those requested
exercises and observable results.

## Shape the explanation

Use a teaching spine appropriate to the subject. A strong default is:

1. **Orient:** state the question and why it matters in one screenful.
2. **Anchor:** begin with a familiar situation or a minimal concrete example.
3. **Reveal the model:** show the important parts and relationships in a labeled visual.
4. **Bridge to formalism:** introduce the real terminology, notation, or mechanism only
   after the reader has something concrete to attach it to.
5. **Trace one case:** walk the same example through the model step by step.
6. **Let the reader test it:** add a prediction, toggle, slider, small exercise, or concise
   self-check when it materially strengthens understanding.
7. **Compress:** finish with the invariant, rule of thumb, or compact recap worth keeping.

This is a reasoning order, not a required set of page sections. Merge or omit stages when
the concept is simple. Keep one main explanatory thread in concept mode; in hands-on mode,
keep one coherent learning path while expanding its required mechanisms and connections.
Move secondary qualifications and edge cases into notes so they do not interrupt it.

Prefer concrete language, direct labels, and examples over introductory filler. State where
an analogy stops matching the real mechanism. Define symbols next to their first use.

## Choose visuals by explanatory job

Every figure must answer a specific question that prose alone answers poorly. Read
[references/visual-patterns.md](references/visual-patterns.md) when choosing or implementing
the diagram, chart, animation, or interaction.

Default implementation choices:

- Use **inline SVG** for most diagrams and small plots: it is responsive, crisp, styleable,
  and supports meaningful labels.
- Use **HTML/CSS** for simple cards, grids, timelines, tables, and before/after layouts where
  the DOM structure already expresses the idea.
- Use **Canvas** only for dense, continuously updated, or simulation-like graphics. Provide
  an adjacent textual explanation or summary because canvas pixels have no semantics.
- Use **native HTML tables** for exact comparisons and data lookup, not faux tables made of
  positioned boxes.
- Use an **annotated image or illustration** when appearance, anatomy, or physical context is
  the lesson. Prefer a trustworthy source for factual evidence; use generated art for a
  clearly conceptual illustration, not as evidence of real-world detail.
- Use **MathML** or the host project's existing math renderer for equations. Do not add a
  remote math library merely for one short formula.
- Use Mermaid, Graphviz, charting libraries, or framework components only when the target
  project already supports them or the user accepts the dependency. A standalone page
  should normally work offline without a build step.

Do not add a diagram just to fill space. If the concept has no meaningful visual structure,
use a worked example, annotated equation, comparison table, or step trace instead.

## Make interaction teach

Interaction should expose cause and effect, not merely create motion.

- Give each control a clear question: “What changes if this value increases?”
- Change one conceptual dimension at a time and update labels, values, and narration together.
- Keep a useful initial state and include reset when exploration can become confusing.
- Put controls next to the visual they affect; show units and valid ranges.
- Make controls keyboard-operable and give changing outputs an appropriate live-region label
  when the update is important to non-visual readers.
- Keep essential knowledge visible without interaction. Animation should be pausable or
  user-triggered and respect `prefers-reduced-motion`.

Use progressive disclosure for detail, but never hide the page's core explanation behind
tabs, hover, or an animation that must finish.

## Design for comprehension

Use typography, spacing, and color as semantic tools:

- Keep the reading column comfortable while allowing figures to use more width.
- Establish a restrained hierarchy: title, short lead, section heading, body, annotation.
- Give recurring concepts stable visual encodings across the whole page.
- Direct-label lines, regions, and parts where possible instead of forcing legend lookup.
- Give informative images concise alt text and explain dense figures in adjacent prose; do
  not repeat the caption word for word in the alt text.
- Use color plus text, shape, pattern, or position; never make color the only carrier of
  meaning.
- Use callouts sparingly for misconceptions, boundaries, and rules worth remembering.
- Avoid ornamental hero layouts, glass effects, gradients, or excessive cards when they
  compete with the lesson.

The page must remain legible on narrow screens. Figures may reflow, stack, or provide a
controlled horizontal scroll area, but the document itself should not overflow sideways.

## Build in the target environment

When editing an existing project, inspect its framework, component conventions, styles,
and dependency policy first. Reuse the host design system without letting it weaken the
explanation.

For a new explainer or a directory containing several explainers, use the shared kit instead
of generating page chrome, CSS, and interaction plumbing again. Read
[references/component-api.md](references/component-api.md), then use
`scripts/explainer.py` to initialize or synchronize the target:

```bash
python3 scripts/explainer.py init /path/to/topic.html --title "Topic"
python3 scripts/explainer.py sync /path/to/pages
python3 scripts/explainer.py check /path/to/topic.html
```

Canonical pages reference `./_explainer/explainer.css` and
`./_explainer/explainer.js`. Keep only concept-specific diagrams and styles in
`<style data-page>`, and only domain data, formulas, or custom rendering in the page script.
The built-in visual system is a light technical theme with accessible semantic colors.
Do not read, reproduce, or modify the shared assets during ordinary page generation; sync
them from this skill. This is the main token-saving invariant.

When the user needs one portable file, bundle the canonical shared-source page to a separate
output instead of reauthoring it:

```bash
python3 scripts/explainer.py bundle /path/to/topic.html --output /path/to/topic.standalone.html
```

The minimal scaffold is [assets/explainer-shell.html](assets/explainer-shell.html). Prefer
the initializer because it fills metadata and installs the matching kit version.
The [cross-field examples](examples/cross-field/README.md) demonstrate a calculation-heavy
explorer and a multi-component technical guide using synchronized shared assets.

Keep the source understandable. Prefer semantic HTML and small named functions. Put the
concept model in data or state once, then derive visual labels and explanatory text from it;
do not let displayed values drift apart across duplicated markup and JavaScript.

## Verify the result

Check the artifact at the level the environment allows:

- **Understanding:** the opening establishes the question; the visual has a clear takeaway;
  intuition is connected to formal terms; examples and equations agree.
- **Depth:** when hands-on mode applies, the visible roadmap, prerequisite chain, mechanisms,
  traces, boundaries, and final integrated model satisfy its reference checklist.
- **Behavior:** controls work at endpoints and after reset; updates stay synchronized; no
  essential step depends on hover.
- **Layout:** inspect at narrow phone, ordinary laptop, and wide desktop widths; check long
  labels, diagram scaling, focus visibility, and document overflow.
- **Accessibility:** use semantic landmarks and heading order, explicit control labels,
  SVG `title`/`desc` or adjacent equivalents, sufficient contrast, and non-color cues.
- **Robustness:** avoid missing remote assets, console errors, invalid DOM IDs, and animation
  that ignores reduced-motion preferences.

Render or open the page for visual inspection when the available environment supports it.
Fix actual comprehension and layout defects, not only syntax errors. When handing off, give
the user the page path and briefly identify the visual or interaction that carries the core
idea.
