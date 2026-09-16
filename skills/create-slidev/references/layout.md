# Layout and Slidev mechanics

Start from `assets/starter/` for new decks. Set `colorSchema: light`, `fonts.web: false`,
and Mermaid's light/neutral theme explicitly. Use dark text on white/warm white, a restrained
blue system accent, purple judgment accent, and amber caveats. Preserve existing themes
on updates; these defaults are not a reason to restyle an established deck.

Slidev uses `---` for both slide separation and slide frontmatter. Do not count delimiters
to determine slide count. HTML comments become speaker notes; avoid using them as invisible
authoring metadata in decks intended to have no notes. Plain HTML grids work for card
layouts; built-in two-column layouts use `::right::` slots. Avoid wrapping Markdown fences
inside unclosed HTML grids unless the actual render confirms the intended structure.

Use normal body text or a readable small size for explanations. Reserve tiny text for source
metadata. Prefer fewer nodes, shorter labels, or a companion slide over shrinking a complex
diagram. Keep at least 10 rendered pixels between ordinary content and its source footer.

````markdown
```mermaid {scale: 0.8}
flowchart LR
  A[Input] --> B[Result]
```
````

The fence's `scale` changes the diagram and its allocated height together. CSS selectors
outside a Mermaid shadow root may not reach its SVG; CSS transforms alone can leave a
large layout box behind. Tune scale using measured bounds, then inspect label readability.
Use `<br/>` for short node line breaks. Adapt neutral theme colors to the deck where useful.

Diagrams should normally show a single relationship or question. A wide sequence diagram
often deserves a full-width slide. Avoid dense prose beside a complex figure. Keep images
at their natural aspect ratio with `object-fit: contain`, and retain source files where useful.

For independent reading, omit reveals on essential content. Optional walkthroughs can use
`v-click` only when their initial state already communicates the main idea. For presentations,
check the final reveal state as well as the initial one.

The starter is a small visual vocabulary, not a fixed narrative. Replace its example text,
source labels, title, and README before delivery. Verify current CLI flags against the
installed `slidev --help`; use official Slidev documentation when an unfamiliar feature is needed.
