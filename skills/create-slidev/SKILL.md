---
name: create-slidev
description: Create and refine Slidev decks from a topic, optional outline, and supplied sources. Use for source-backed slides, collaborative deck revisions, and browser-verified layouts; new decks default to a light theme.
---

# Create Slidev

Turn the user's material into a runnable deck, then refine it through concrete discussion.
This skill works on its own; no other Slidev skill is required.

## Establish the brief

Resolve the topic, audience, outline, sources, output directory, and any length constraints
from the request and existing files. **If usage is unspecified, ask whether the deck is
for independent reading or a live presentation.** While waiting, inspect sources and the
existing project; do not assume a usage mode. Do not ask again when already answered.

Follow a supplied outline. Otherwise describe a reasonable structure and draft with stated
assumptions once usage is known. No mandatory outline-approval gate: wait only when requested
or when consequential information is missing. A revision request normally authorizes the
requested edits without another planning round.

## Draft and revise

Read [content and collaboration](references/content.md) before drafting or revising claims.
Read [layout](references/layout.md) when composing slides or adjusting figures.

For a new deck, adapt [the starter](assets/starter/) into the requested destination. Use
a new `slides/` directory when no location is specified and no existing deck is found;
resolve collisions before copying. Preserve an existing deck's styling unless asked to
change it. New decks default to light mode, independent of the operating-system theme.

For every new deck, include a YAML `tags` array in the opening headmatter of `slides.md`.
Retain `slidev` and add relevant topic tags, respecting user-supplied tags. On revisions,
preserve existing tags unless the user requests changes. Cortex reads only this opening
frontmatter; tags on individual slides do not populate its document tag index.
Slash-separated tags such as `project/cortex` create a tag hierarchy. `slidev` is a
classification tag and does not enable a Cortex renderer. Tags appear in Cortex only
when it indexes the Markdown file.

Produce Markdown, necessary local assets, styles, and a deck README with run/build commands
and source provenance. Use current compatible Slidev dependencies and a lockfile; the
starter intentionally does not freeze a framework version. Do not copy node_modules or
build output into the deliverable. Export support is optional and added only on request.

Read [verification](references/verification.md), build, render, and inspect the result.
Use the supplied [audit helper](scripts/audit-slides.cjs) for repeatable browser checks.
Keep browser tooling in the validation environment rather than making it a deck dependency.

Show the first draft with its file/preview location and the useful next decisions: narrative
gaps, explanation depth, diagram clarity, or slide splits. Ground suggestions in actual
slides and screenshots. Ask focused questions when user input would change the result;
do not demand a blanket approval. On follow-up, edit the existing deck, preserve source
provenance and user changes, update counts/indexes, and recheck affected layouts.

Report checks actually run and any unresolved sources or rendering limitations. Creating
a deck does not authorize publishing, Git commits, PRs, or global skill installation.
