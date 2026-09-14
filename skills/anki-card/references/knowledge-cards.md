# Knowledge cards

Use this reference to turn a pasted snippet or explicitly referenced knowledge point into
chun-anki notes. Follow the shared output contract in `../SKILL.md`.

## Select a useful recall target

- Default to one coherent note, not one note per sentence or trait. Keep the defining
  traits, necessary context, and practical implication together so the learner can explain
  or recognize the concept. A compact bundle of related traits is preferable to an isolated
  fact that cannot identify the concept.
- Use the user's stated focus to select what matters. For a broad snippet without a focus,
  choose its central coherent target when clear; ask which point to retain when several
  unrelated targets are equally plausible. Do not turn an entire document into a deck.
- Split only when distinct recall targets cannot fit a manageable task, or when requested.
  Put all resulting notes in the same output code block. Do not equate fewer notes with
  fewer reviews: distinct cloze numbers create separate review cards.
- Structure for active recall: a specific cue, a short connected answer, and only the
  context needed to distinguish it from similar concepts. Use a cause → effect chain,
  meaningful contrast, or short worked example when it helps; avoid forced mnemonics,
  exhaustive API documentation, and incidental details.
- Preserve the input language unless asked otherwise. Read only source material needed
  for the requested point. Preserve assumptions and qualifications, and include a compact
  Org source link when an actual source location is supplied and useful. Do not invent
  citations or silently complete missing technical claims from guesswork.

## Choose flip or cloze

Honor an explicit choice. Otherwise use cloze for facts or relationships whose surrounding
sentence provides a useful cue, and flip for explanations, procedures, or connected trait
bundles that should be recalled as a whole.

For cloze, write `{{c1::answer}}` or `{{c1::answer::hint}}`. Start numbering at 1 in each
note. Reuse a number for related blanks that should be recalled together; use another
number only for a distinct useful recall task. Leave enough visible context to make each
task unambiguous, and avoid revealing the answer elsewhere in the heading, text, or figure.
Do not hide an entire explanation just to force one review.

## chun-anki structure

Use these shapes, replacing the example text with the actual content:

```org
** Concept — focused recall question? :anki:
:PROPERTIES:
:ANKI_NOTE_TYPE: Basic (optional reversed card)
:END:

Concise answer with the necessary context.

- *Key trait:* explanation
- *Implication:* why the trait matters
```

```org
** Concept — relationship to recall :anki:
:PROPERTIES:
:ANKI_NOTE_TYPE: Cloze
:END:

Visible context with {{c1::the key relationship}} to retrieve.
```

- The heading is the flip card's front; its body is the back. Make the heading a useful
  retrieval cue. For cloze, the heading remains visible with the body.
- Keep content directly under the note heading. Use `*Section label:*`, not child headings:
  chun-anki treats child headings as separate fields and can discard other body content.
  Do not emit explicit Front/Back child headings for these simple notes.
- New notes use `:anki:` without `anki_added`, note IDs, or failure properties. Do not
  invent a deck or enable reverse generation merely because the note type supports it.
- Use Org lists, emphasis, and small tables when they clarify relationships. Inline code
  uses `~code~` or `=code=`; executable examples use `#+BEGIN_SRC language` / `#+END_SRC`.

## Formulas and figures

- Use `\(...\)` for inline math and `\[...\]` for display math. Preserve mathematical
  structure, units, assumptions, and the symbol definitions needed to understand the card.
  chun-anki exports these through its MathJax backend.
- Keep LaTeX groups balanced. A LaTeX closing brace next to a cloze delimiter can form an
  ambiguous `}}` run: place the complete math fragment inside the cloze, ending with `\)`
  or `\]` before `}}`, or hide a textual interpretation instead. Do not split commands,
  subscripts, or fractions across cloze boundaries. Keep literal `}}` out of cloze answers
  by separating adjacent LaTeX closing braces with whitespace where mathematically safe.
- Preserve relevant existing figures as `[[file:/verified/absolute/path.png]]`. Resolve
  relative links against the known source document's directory and verify the file exists;
  do not resolve against an unrelated working directory. Inspect available figures when
  their content is needed to formulate the card.
- Use an existing figure only when it supports the recall target. A remote URL is not a
  verified local image: retain it as an Org source link, and ask for the local asset if the
  figure is essential. Likewise ask when a relative path has no known source directory.
  Do not invent paths, generate images, or upload media as part of this skill.
- Existing full/masked image pairs can use chun-anki's
  `{{c1::[[file:/absolute/full.png]]::[[file:/absolute/masked.png]]}}` shape only when both
  assets are supplied and verified. A Mermaid source block alone is not a rendered image.

## Examples

These examples illustrate card design, not facts to inject into unrelated snippets.

### PTQ: recall two connected traits together

```org
** PTQ (Post-Training Quantization) — timing and data :anki:
:PROPERTIES:
:ANKI_NOTE_TYPE: Cloze
:END:

Apply quantization {{c1::after training}}, usually with {{c1::a small calibration set}}.
```

The repeated index makes timing and calibration one review task. Avoid adding a separate
blank for every named method when the requested target is the PTQ concept.

### Connected traits: a concept rather than isolated trivia

Given a source establishing these CUDA local-memory traits, retain their relationship:

```org
** CUDA local memory — scope, backing, and performance consequence? :anki:
:PROPERTIES:
:ANKI_NOTE_TYPE: Basic (optional reversed card)
:END:

- *Scope:* Private to one thread; “local” describes visibility.
- *Backing:* Device memory, with caching; it is not an on-chip register allocation.
- *Typical cause:* Register spills or thread-local arrays that cannot stay in registers.
- *Consequence:* It can introduce device-memory traffic; thread-private does not mean fast.
```

### Programming: one behavior and its key pitfall

```org
** itertools.groupby — what does it group, and when should you sort? :anki:
:PROPERTIES:
:ANKI_NOTE_TYPE: Basic (optional reversed card)
:END:

Groups *consecutive* items with equal keys. Sort by the same key first when all occurrences
of a key must form one group; keep the original order when consecutive runs are the target.

#+BEGIN_SRC python
from itertools import groupby

data = [('A', 1), ('A', 2), ('B', 3), ('B', 4), ('A', 5)]
data.sort(key=lambda x: x[0])
for key, group in groupby(data, key=lambda x: x[0]):
    print(key, list(group))
# A [('A', 1), ('A', 2), ('A', 5)]
# B [('B', 3), ('B', 4)]
#+END_SRC

*Pitfall:* Group iterators share the underlying input; consume or save each before advancing.
```

### Formula: preserve the mechanism and notation

```org
** Numerically stable softmax — which shift prevents exponential overflow? :anki:
:PROPERTIES:
:ANKI_NOTE_TYPE: Cloze
:END:

For finite logits \(x_i\), choose {{c1::\(m = \max_i x_i\)}} and compute
\[
y_i = \frac{e^{x_i-m}}{\sum_j e^{x_j-m}}.
\]

*Why:* A common shift preserves softmax probabilities while keeping exponential arguments
nonpositive. Here \(y_i\) is the normalized probability for index \(i\).
```

### Existing figure: preserve a supplied local asset

If a source `/notes/network.md` links to `figures/topology.png`, resolve and verify
`/notes/figures/topology.png` before using this illustrative shape. These paths are examples,
not assets to assume exist:

```org
** Network topology — how does the supplied diagram distinguish the two paths? :anki:
:PROPERTIES:
:ANKI_NOTE_TYPE: Basic (optional reversed card)
:END:

[[file:/notes/figures/topology.png]]

*Recall:* Add the concise, source-supported distinction shown in the actual figure.
```

Replace the illustrative recall text with the actual answer; never emit a placeholder as
a finished card. In this flip format the image is on the answer side.

## Before returning

- Does the cue identify one useful recall target, with enough context and essential traits?
- Does every distinct cloze index justify another review? Does the visible text cue the
  answer without giving it away?
- Are note types, property drawers, Org markup, source blocks, and math delimiters valid?
- Are technical claims and example outputs supported, and are local image paths verified?
- Is the entire successful response one `org` code block, with no surrounding explanation?
