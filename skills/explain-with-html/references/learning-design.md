# Learning design

## Start from the learning problem

Before authoring, determine from the request and available context:

- the target reader and what they likely know already;
- the precise question, confusion, or misconception to resolve;
- the smallest concrete example that exposes the concept;
- the relationship a visual must make visible: sequence, structure, quantity, causality,
  state, hierarchy, comparison, or transformation;
- the observable outcome: what the reader should be able to explain, predict, run, or change;
- their available time and environment, when known;
- the section order within one continuous post.

Infer low-risk details instead of blocking on a questionnaire. State consequential assumptions
briefly. Offer a short first-success path before optional depth; time estimates are estimates,
not promises. Reuse an existing learning collection instead of scaffolding a site per question.

| Learning request | Approach | Read when needed |
| --- | --- | --- |
| Understand a concept, paper, or unfamiliar idea | One concrete example, mechanism, boundary, and transfer check | This reference; visual patterns for a figure |
| Learn a GitHub project or tool | Follow one real use case from entry point to observable result | [Repository walkthrough](repository-walkthrough.md) |
| Practice, implement, or investigate in depth | Predict, attempt, observe, explain, then vary one condition | [Hands-on mode](hands-on-mode.md) |
| Use complex figures or richer authoring | Compose the existing companion skills with the host renderer | [Skill integrations](cortex-authoring.md) |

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
Prefer one continuous page per post. Use clear section headings and in-page links to keep
long explanations navigable without losing depth. Put optional detail in collapsible sections.
Split only on explicit request or when the result is independently useful posts; do not create
a landing page plus required child chapters merely because the explanation is long.

Introduce a high-value relationship figure near its first mention, before the detailed prose
that depends on it. Prioritize sequence, architecture, ownership, causality, hierarchy, and
state when spatial structure makes the relationship easier to grasp. This is figure-first
teaching, not a figure quota: use a table, source excerpt, or concise prose when it carries the
claim more precisely. “Eager” refers to instructional placement, not image loading priority.

## Choose visuals and interaction deliberately

Read [references/visual-patterns.md](visual-patterns.md) when choosing or
implementing a diagram, chart, trace, or explorer.

- Use responsive inline SVG for small diagrams and plots; use `graphviz-diagrams` for
  clustered architectures, dependency graphs, branching flows, and layouts requiring ports
  or bypass edges. Follow the integration reference for DOT rendering in Cortex.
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

