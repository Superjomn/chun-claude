---
name: chun-markdown
description: Portable Markdown enrichment and remark/rehype recipes for renderable diagram fences, fence attributes, callouts, TODO badges, frontmatter properties, source-linked GitHub code excerpts, and accessible sidenotes. Use when authoring or rendering these rich features, comparing Markdown with org-mode, or adding hidden render code to a Markdown pipeline.
---

# chun-markdown

A portable "org-mode-like" enrichment flavor for Markdown, plus the remark/rehype
recipes to implement it. Copy and adapt these patterns into any project that renders
Markdown through the unified/remark/rehype ecosystem (e.g. `react-markdown`,
`unified().use(...)`, MDX-adjacent pipelines).

## 1. Purpose & philosophy

Org-mode has genuinely nice authoring features: babel blocks with per-block parameters,
"hidden" render code that produces graphviz/matplotlib figures, per-heading property
drawers, and TODO keywords. When someone edits mostly in org but publishes Markdown, the
tempting move is to switch formats. **Don't.** Markdown in the remark/rehype ecosystem
reaches org's *useful* features far more cheaply than a format switch:

- The AST tooling (mdast/hast, `unist-util-visit`, `remark-directive`) is mature and stable.
- Rendering is already extensible via components (React or otherwise) keyed on node type.
- Rebuilding a wikilink/sidenote/diagram stack on immature org-AST tooling is a large,
  low-payoff cost.

So: keep Markdown, add small remark plugins. This skill captures the recurring recipes.

**Scope note.** This flavor is deliberately *generic*. App-specific link graphs —
`[[wikilinks]]`, `![[transclusion]]`, backlinks, knowledge-graph views — are **out of
scope** here; they belong to the app that needs them. What stays portable: renderable code
fences, fence attributes, callout directives, heading TODO badges, and doc-level
properties.

## 2. The flavor (syntax spec)

| Feature | Syntax | Renders as |
| --- | --- | --- |
| Renderable code fence | ` ```mermaid `, ` ```dot {render}`, ` ```python {figure} ` | a component (diagram / figure), not literal code |
| Babel-style fence attributes | ` ```dot {render, hide} ` | fence carries parameters that control rendering/visibility |
| Callout directive | `:::note[Title]` … `:::` / `:::warning` … `:::` | `<aside class="callout callout-note">` (Tufte note / admonition) |
| Heading TODO badge | `## TODO Fix parser`, `## DONE Ship it` | leading keyword → `<span class="todo-keyword" data-keyword="TODO">` badge |
| Doc-level properties | YAML frontmatter block at top of file | parsed metadata (title, tags, date, custom keys) |

Keyword set is your choice; a common org-flavored set is
`TODO / DOING / NEXT / WAITING / DONE / CANCELLED`.

### Doc-level properties vs org property drawers

YAML frontmatter is the Markdown answer to org's `#+TITLE:`/global properties. The gap:
org also has **per-heading** property drawers (`:PROPERTIES:` … `:END:` under a subtree),
which frontmatter can't express. If you need per-section metadata, the portable workaround
is a **fenced metadata block** right after the heading (e.g. a ` ```yaml {properties} `
fence a small remark plugin lifts into `node.data`), rather than reaching for org.

## 3. Implementation model

The pipeline is three stages; **plugin order matters**:

```
markdown text
  → remark-parse            (text → mdast)
  → remark plugins          (mdast transforms: directives, badges, custom nodes)
  → remark-rehype           (mdast → hast)
  → rehype plugins          (hast transforms: slugs, katex, raw HTML)
  → components / stringify  (hast → DOM/HTML)
```

Ordering rules that bite in practice:

- `remark-directive` must run **before** any plugin that reads `containerDirective` nodes
  (e.g. the callout plugin), because it's what parses `:::` fences into those nodes.
- A plugin that *consumes* a syntax must run before one that would also match a subset of
  it (e.g. a transclusion `![[...]]` plugin before a wikilink `[[...]]` plugin).
- Heading-badge plugins should run before anything that rewrites heading text, so the
  concatenated heading text (used by `rehype-slug` for anchor ids) stays stable.

See `references/remark-plugin-patterns.md` for the mdast-visitor template these all share.

## 4. Adding a renderable code fence

Rendering a fence as a component instead of literal code is a **single dispatch point**:
the component that renders `code` nodes reads the language class and branches.

```tsx
// pseudo-React; adapt the component system to your renderer
const CodeBlock = ({ className, children }) => {
  const lang = /language-(\w+)/.exec(className || '')?.[1]
  if (lang === 'mermaid')  return <MermaidBlock  code={text(children)} />
  if (lang === 'dot')      return <GraphvizBlock  code={text(children)} />
  if (lang === 'matplotlib' || lang === 'python') return <FigureBlock code={text(children)} />
  // else: syntax-highlight known languages, else plain <code>
}
```

The renderable component (diagram/figure) typically: dynamically imports a heavy renderer,
renders asynchronously into an SVG/image, tracks a `data-theme` attribute to re-render on
light/dark toggle, and cleans up on unmount. See
`references/renderable-code-fences.md` for the dispatcher + an async-render component
template.

## 5. Fence attributes / the info-string limitation

Babel-style parameters — ` ```dot {render, hide} ` — are the enabler for org's "hidden
render code". The catch:

> **`react-markdown` (v10) does NOT pass the fence's `meta` info-string to the `code`
> component.** The text after the language word is dropped before your component sees it.

Two workarounds:

1. **Small remark plugin (preferred).** Visit `code` nodes, read `node.meta`, parse the
   `{...}` parameter list, and stamp the result onto `node.data.hProperties` (e.g.
   `data-render`, `data-hide`). Your `code`/`pre` component then reads those props. This
   keeps the info-string grammar in one place and works with the standard renderer.
2. **Pre-parse.** Before handing markdown to the renderer, transform fences into a custom
   directive/node carrying the parameters explicitly.

Parameter grammar to support: a brace-delimited, comma/space-separated list after the
language — bare flags (`render`, `hide`) and `key=value` pairs (`caption="Fig 1"`). Parse
it once in the plugin; don't scatter regex across components.

See `references/remark-plugin-patterns.md` for the `node.meta` → `hProperties` stamp.

## 6. Testing

The remark plugins are **pure functions** over an AST — test them with Vitest, no DOM:

```ts
const processor = unified().use(remarkParse).use(myPlugin)
const tree = processor.runSync(processor.parse(md))
// assert on tree nodes: types, node.data.hName, hProperties, children
```

Keep the renderable *components* (which need a DOM/renderer) out of these unit tests; the
build's typecheck is their smoke test. See `references/testing.md` for the config
include-glob convention and a parse→assert example.

## 7. Source-linked excerpts and sidenotes

For GitHub snippets or optional explanations beside the main text, read
[references/source-excerpts-and-sidenotes.md](references/source-excerpts-and-sidenotes.md).
These are portable authoring contracts with native HTML/Markdown fallbacks, not new syntax
that existing renderers automatically understand. Use the host's code component and aside
layout where possible. `explain-with-html` owns the learning path when composing a teaching
site; this skill owns the rich-content conventions.

## 8. When NOT to use / out of scope

- **App-specific link graphs**: `[[wikilinks]]`, `![[transclusion]]`, backlinks, and
  knowledge-graph rendering are project features, not part of this portable flavor. Build
  them in the app that needs them.
- **Full org parity**: per-heading property drawers, agenda/scheduling semantics, and
  babel *execution* (running code to produce output at author time) are org concerns. This
  flavor covers author-time *rendering* of declared blocks, not code execution.
- If a project only needs plain GFM, don't add any of this — reach for these recipes only
  when you actually want diagrams, callouts, badges, or fence parameters.
