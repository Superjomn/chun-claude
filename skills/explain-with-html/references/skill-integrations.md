# Compose teaching, diagrams, and rich Markdown

Read when a lesson needs complex figures, rich source excerpts, sidenotes, or enhanced fences.
Resolve companion skills from the installed skill catalog first, then from the sibling paths
below. Read only the companion references needed for the selected feature. If unavailable,
use the stated fallback and disclose the limitation; do not silently install dependencies.

| Responsibility | Owner | Read |
| --- | --- | --- |
| Learning path, practice, evidence, site assembly | `explain-with-html` | This skill |
| DOT layout, clusters, ports, semantic colors, edge routing | `graphviz-diagrams` | [SKILL.md](../../graphviz-diagrams/SKILL.md), then its relevant patterns/examples |
| Fence semantics, Markdown enrichment, source excerpts and sidenotes | `chun-markdown` | [SKILL.md](../../chun-markdown/SKILL.md), then its relevant reference |
| Navigation, code highlighting, asides, responsive theme | Existing Starlight host | Local authoring contract and installed configuration |

These are authoring skills, not automatically registered Astro integrations. Check the host's
configuration and installed dependencies before choosing syntax. Reuse the existing renderer
when present; avoid copying another skill's whole implementation into this skill.

## Complex figures with Graphviz

Use the Graphviz skill when topology and automatic layout matter more than free-form geometry.
Keep sliders, changing quantities, and domain state in the site's typed components; a static
Graphviz overview can sit beside an interactive detail view.

If the host implements chun-markdown renderable fences, use its `dot {render}` form and
caption attributes. The bundled Starlight starter does **not** implement this renderer.
Without it, pre-render portable DOT using an available Graphviz renderer and embed the SVG
as an image. This preserves the Graphviz skill's layout without adding a runtime renderer:

```bash
# Run from the site root after authoring the diagram with graphviz-diagrams.
mkdir -p public/figures
dot -Tsvg public/figures/request.dot -o public/figures/request.svg
```

Keep editable DOT next to the SVG. In MDX, import `WideFigure` and use a base-aware asset URL:

```mdx
import WideFigure from '../../../components/explain/WideFigure.astro';

<WideFigure title="Request flow" caption="Only a miss reaches the backend."
  maxWidth="34rem">
  <img src={`${import.meta.env.BASE_URL.replace(/\/$/, '')}/figures/request.svg`}
    alt="A cache hit returns directly; a miss calls the backend and stores the result."
    style="display:block;width:100%;min-width:28rem;height:auto;box-sizing:border-box;background:#fff;color:#111;padding:1rem;border-radius:.5rem" />
</WideFigure>
```

The import shown is for `src/content/docs/topic/index.mdx`; adjust for route depth. Replace
the illustrative caption/alternative with the actual diagram's claim. chun-markdown's dark
mode inversion does not apply to an ordinary image: this example uses a light panel in both
themes. `maxWidth` caps and centers the complete card on wide screens; the image's
`min-width` preserves readable labels and causes only the card's labeled inner region to
scroll on a phone. Choose both values from the diagram's density rather than copying these
example values. Inspect labels, total footprint, and contrast at phone and desktop widths. If no DOT renderer is
available, use a smaller supported diagram/table and retain DOT only as explicitly unrendered
source. Do not ship a code fence and call it a rendered figure.

## Rich content through chun-markdown

Read [source excerpts and sidenotes](../../chun-markdown/references/source-excerpts-and-sidenotes.md)
for the portable content contract. In Starlight, prefer these native/static mappings:

| Needed feature | Starlight implementation without a new plugin |
| --- | --- |
| GitHub code snippet | Commit permalink plus a verified local excerpt in a highlighted fence; use native `Code` for MDX data |
| Sidenote | Adjacent labeled `aside`, visible inline on narrow screens; use the companion recipe |
| Hint or explained solution | Native `details` and `summary` |
| Callout | Starlight's existing aside/directive syntax; do not register a second conflicting directive parser |
| Graphviz figure | Pre-rendered SVG above, or an explicitly installed and tested fence renderer |
| TODO badges or extra properties | Add the companion remark/schema recipe only if the lesson actually needs it |

GitHub links do not automatically expand into snippets. Capture verified source during
authoring, preserve its revision/range, and render without browser-time network access or
tokens. An update of the source snapshot requires reviewing its explanation too.

For an actual fence extension, follow chun-markdown's parsing and plugin-order guidance,
adapt it to Astro's Markdown/MDX pipeline, and test the rendered route. An unmarked code block
must stay code. Preserve Starlight highlighting and callouts; sanitize generated inline SVG
if using an inline renderer. Never execute arbitrary Python/shell fences as a side effect of
rendering a lesson.

## Acceptance

Check the chosen feature on a built route: the figure renders, a code excerpt is readable
and linked to its exact source, and a note stays adjacent and accessible on mobile. Exercise
light/dark themes and direct loads under the configured site base. Report which integrations
were actually rendered/tested and which use static fallbacks.
