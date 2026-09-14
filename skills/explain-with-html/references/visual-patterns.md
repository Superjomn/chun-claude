# Visual patterns for concept explainers

Read this guide when deciding how to make a relationship visible or when implementing the
visual. Start with the reader's question, then choose the lightest representation that
answers it.

## Route by relationship

| Reader needs to understand | Useful pattern | What the visual must emphasize |
| --- | --- | --- |
| What happens in what order? | numbered trace, flow diagram, timeline | direction, entry/exit, and the current step |
| What can change state? | state diagram or state table | allowed transitions, trigger, and resulting state |
| What contains or owns what? | nested blocks or tree | containment and level, not arbitrary proximity |
| Which parts communicate? | architecture or dependency diagram | boundaries, interfaces, and direction of exchange |
| Why does one change cause another? | causal chain or feedback loop | sign/direction of influence and delayed effects |
| How is an input transformed? | aligned before/stages/after view | correspondence between the same elements at each stage |
| How do quantities compare? | aligned bars, dot plot, number line | common baseline, scale, units, and meaningful difference |
| How does a quantity vary? | line, distribution, or coordinate plot | axes, reference points, trend, and uncertainty |
| How does an algorithm proceed? | annotated data structure plus stepper | active item, invariant, and mutation at each step |
| How do alternatives differ? | comparison table or small multiples | consistent dimensions and like-for-like examples |
| Where does a formula come from? | geometric decomposition or annotated equation | correspondence between visual parts and terms |
| What changes under a parameter? | slider/toggle plus synchronized visual | controlled variable, dependent result, and invariant |
| What does a real object or scene look like? | annotated photo, cutaway, or illustration | the relevant feature, scale, orientation, and evidence/source |

Do not use a node-link diagram for every subject. A table is often clearer for exact values;
an annotated example is often clearer for syntax; a plot is usually clearer for continuous
quantity.

## Build one visual argument

Write a one-sentence claim before drawing, such as “The cache removes the repeated database
trip, but the first request still pays for it.” The figure succeeds only if a reader can
recover that claim from the labels and structure.

Use these layers in order:

1. **Frame:** a short title or question tells readers what to look for.
2. **Structure:** position, connection, enclosure, or scale carries the main relationship.
3. **Encoding:** color and shape distinguish a small, stable set of roles.
4. **Annotation:** direct labels call out the exact transition, value, or surprise.
5. **Takeaway:** one nearby sentence states what changed and why it matters.

Remove any layer that does not help the claim. Avoid unlabeled arrows, ambiguous spatial
grouping, and decorative symbols that resemble data encodings.

## Place and size the figure

Place a relationship figure before the detailed explanation that relies on it so the reader
has a map while reading. Repeat a figure only when a later state or annotation adds a new
claim. “Eager” means early instructional placement; keep normal browser loading behavior
unless the asset is needed immediately above the fold.

Size the complete figure card from the relationship's density and aspect ratio, not from the
maximum width available. These are starting bands, not rigid breakpoints:

| Figure shape | Typical desktop cap |
| --- | --- |
| Compact causal chain, small state diagram, or simple vertical flow | 28–36rem |
| Layered architecture, ownership map, or medium dependency graph | 38–46rem |
| Dense workflow, evidence fan-in, or wide comparison | 46–56rem |

Use the narrowest cap at which labels, arrows, and grouping remain easy to scan. Reserve the
full content width for figures whose information genuinely uses it. Center capped cards on
desktop. Give the visual itself a readable minimum width; on a narrow screen, keep the card
within the viewport and scroll only its labeled inner region. Inspect the whole composition:
title, hint, plot or diagram, caption, and total vertical footprint.

## Inline SVG pattern

For diagrams, use a responsive `viewBox` rather than fixed pixel dimensions. Give the SVG a
text alternative, and prefer ordinary SVG elements over foreign-object HTML.

```html
<figure class="figure-panel">
  <svg viewBox="0 0 720 300" role="img" aria-labelledby="flow-title flow-desc">
    <title id="flow-title">A request served through a cache</title>
    <desc id="flow-desc">The request checks the cache first. A hit returns immediately;
      a miss queries the database and stores the result.</desc>
    <!-- Labeled shapes and paths belong here. -->
  </svg>
  <figcaption><strong>Key idea:</strong> only a miss reaches the database.</figcaption>
</figure>
```

Implementation notes:

- Put arrow markers in `<defs>` and reuse them.
- Give important routes different dash patterns or direct labels, not color alone.
- Use SVG text for short labels; place paragraphs and detailed explanations in HTML.
- Keep a minimum readable label size. On a narrow screen, recompose a wide diagram or put
  it in a labeled scroll container instead of shrinking it to illegibility.
- Use `vector-effect="non-scaling-stroke"` when line weight must remain stable while scaling.
- If JavaScript changes the SVG, update from one state object and reflect the selected state
  in adjacent prose or values.

## Worked traces and steppers

A stepper is effective for algorithms, protocols, and transformations when it preserves the
same objects from step to step.

- Show the full context, then highlight the active part.
- Display “Step 2 of 5” and name the action, not just its number.
- Keep Back, Next, and Reset behavior predictable.
- Explain both the mutation (“move pointer to B”) and the invariant (“items before the
  pointer are already sorted”).
- Do not autoplay. If transitions are animated, make the final state immediately reachable
  and honor reduced motion.

For a short sequence, static small multiples may teach better than controls because readers
can compare all states at once.

## Parameter explorers

Use an explorer only when changing an input reveals a stable relationship.

- Start from a representative value rather than an extreme.
- Print the current value and units beside the control.
- Mark thresholds, discontinuities, or invalid regions directly on the visual.
- Add two or three suggested observations rather than asking the reader to explore aimlessly.
- If values are computed, keep rounding rules consistent and do not imply more precision than
  the model supports.

## Equations and notation

Introduce an equation as a compressed version of a relationship the reader has already seen.
Visually bind each term to its meaning through matching labels or restrained color accents.
Then substitute one concrete case and show units through the calculation.

Use plain HTML for short expressions. In Cortex lessons, preserve structured notation as
KaTeX source using `$…$` inline or display `$$` delimiters on separate lines. Bind terms to
the worked example in nearby prose, and let a wide display equation scroll inside its column.
Never ship raw TeX to an unverified renderer or replace it with visually similar Unicode just
to silence a compiler error.

## Tables and comparison

Use a real `<table>` with a caption and header cells when readers need exact lookup. Put the
comparison dimensions in rows when there are only a few alternatives; this makes scanning
on narrow screens easier. Highlight the decisive difference with text or a symbol whose
meaning is stated, not with a colored cell alone.

## Common failure modes

- **Poster instead of explanation:** attractive sections exist, but no worked reasoning
  connects them. Reuse one example throughout the page.
- **Diagram duplicates prose:** boxes contain whole paragraphs. Move prose outside and let
  structure carry the relationship.
- **Interaction without a question:** controls animate values but reveal no invariant. Add a
  prompt and synchronized takeaway, or make the figure static.
- **Premature notation:** symbols appear before the reader knows what they represent. Show
  the concrete objects first, then bind names and symbols to them.
- **False precision:** smooth animation or detailed charts imply a quantitative model that
  the explanation does not support. Use qualitative states and explicit assumptions.
- **Mobile miniaturization:** a desktop diagram is merely scaled down. Reflow, stack, or
  provide a controlled detail view instead.
- **Poster-sized simplicity:** a small relationship expands to the full content column and
  dominates the page. Cap and center the complete figure card based on its density.
