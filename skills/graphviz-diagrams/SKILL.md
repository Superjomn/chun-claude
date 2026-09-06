---
name: graphviz-diagrams
description: A Graphviz DOT style system for drawing clean, well-laid-out figures — pastel blocks, grouping clusters, junction nodes, bypass edges — biased toward tall/narrow compositions that fit a document's content width. Use when a user asks to "draw a diagram", "make a figure with graphviz / dot", or wants an architecture diagram, pipeline or process flow, system / layered overview, flowchart, state machine, tree, or model-architecture (Transformer / GPT) figure. Targets the chun-markdown / mdblog ` ```dot {render} ` fence (in-renderer Graphviz wasm), but the DOT is portable. Prefer mermaid if the project has no DOT renderer.
---

# graphviz-diagrams

A DOT *style system* for figures: a rendering-constrained preamble, a pastel-block visual
language keyed to semantic roles, and a handful of layout patterns (vertical chain, bypass
edge, grouping cluster, junction node, branch & rejoin). It covers arbitrary figures —
pipelines, layered systems, flowcharts, trees, model architectures.

## 1. Purpose & how it renders

These diagrams are authored as Graphviz `dot` and rendered through the **chun-markdown /
mdblog renderable-code-fence** pipeline:

````markdown
```dot {render, caption="Ingest pipeline"}
digraph Fig { ... }
```
````

- `{render}` (or `{figure}`) opts the fence into figure rendering; without it the block
  falls through to syntax highlighting. `caption="…"` becomes a `<figcaption>`.
- The fence is compiled **DOT → SVG in-renderer** via a `@hpcc-js/wasm` Graphviz singleton,
  then **DOMPurify-sanitized** (SVG profile) before insertion. See the `chun-markdown` skill
  for the fence mechanics themselves — this skill only covers the *styling*.

**wasm / sanitizer constraints** (design within these):

- **Fonts:** no external font files load. Use fonts the wasm layout engine knows —
  `Helvetica`, `Arial`, `Times`, `Courier`. Don't reference custom `.ttf`s.
- **HTML-like labels & `filled` styles are safe.** Graphviz compiles `<table>` labels and
  `style="rounded,filled"` fills into plain SVG (`<text>`, `<polygon>`, `<path>`), which
  survives the SVG-profile DOMPurify pass. Ports and record shapes work too.
- **Dark mode is automatic — author dark-on-light.** The host CSS applies
  `filter: invert(0.85) hue-rotate(180deg)` to graphviz SVGs in dark mode, so standard
  black text / dark edges on pastel fills become readable on dark. **Do not** hand-set light
  fonts for dark mode; you'd break light mode and double-invert. Pastel fills survive the
  invert as soft pastels.
- Use `bgcolor="transparent"` so the figure sits on the page background in both modes.

The DOT itself is **portable** — it compiles anywhere Graphviz runs. Only the dark-mode
auto-invert and the DOMPurify notes above are chun-markdown/mdblog specific.

## 2. Layout: width is the scarce axis

These figures land in documents and blog posts with a **limited content width**. A figure
that grows sideways gets scaled down to fit and becomes unreadable; a tall figure just
scrolls. So *prefer vertical compositions* — this is a soft but strong default.

- **Default `rankdir=TB`.** Reach for `rankdir=LR` only for genuinely short chains
  (~3–4 nodes) or when the reading order is inherently horizontal (a timeline, a left-to-right
  before/after).
- **Stack independent groups vertically**, one `subgraph cluster_*` per row of the stack,
  rather than placing them side by side. Two clusters side by side doubles the width; two
  stacked clusters cost nothing but scroll.
- **Keep labels narrow.** Hard-wrap with `\n` instead of letting one long label set the
  column width — a node's label is usually the widest thing in the figure.
- **Break a wide fan-out into ranks** rather than one wide row. Use `{ rank=same; … }`
  deliberately and sparingly: every extra peer node on a rank adds width directly.
- **`nodesep` trims horizontal air; `ranksep` trims vertical air.** When a figure is too
  wide, tune them in opposite directions (lower `nodesep`, and you can afford more
  `ranksep`).
- `ratio="compress"` + `size="…"` is a last resort — it distorts spacing. Restructure first.

Detailed before/after restructurings are in
[`references/patterns.md`](references/patterns.md) ("Keeping figures narrow").

## 3. The style preamble

Start every figure from this preamble, then override per node:

```dot
digraph Fig {
  rankdir=TB;                 // top→bottom flow
  bgcolor="transparent";
  compound=true;              // allow edges to/across clusters
  nodesep=0.30;               // horizontal gap
  ranksep=0.34;               // vertical gap between ranks
  splines=spline;             // smooth bypass curves (ortho also works; polyline is ugly here)
  node [shape=box style="rounded,filled" fontname="Helvetica"
        fontsize=11 penwidth=1.3 margin="0.14,0.08" height=0.42];
  edge [arrowsize=0.7 color="#444444" penwidth=1.2];
}
```

Notes: `rounded,filled` gives the pastel pill blocks. `penwidth` on nodes draws the pastel
border; on edges keeps arrows crisp after the dark-mode invert. Keep `arrowsize` small
(0.7) — full-size arrowheads look heavy at this block scale.

## 4. Palette (semantic role → pastel fill)

Each node gets a `fillcolor` (pastel) + a slightly darker `color` (border). Reuse these hex
tokens verbatim; assign them by the node's *role* in the figure.

| Role                     | `fillcolor` | `color` (border) |
| ------------------------ | ----------- | ---------------- |
| input / source           | `#F9D6DE`   | `#D98BA0`        |
| compute / transform      | `#FBE0C0`   | `#E0A860`        |
| control / normalize      | `#FBF3C6`   | `#D9C871`        |
| data / storage           | `#CFE6F2`   | `#7FB6D6`        |
| projection / adapter     | `#E7D8F0`   | `#B48ED0`        |
| output / result          | `#CFEBD6`   | `#82C08F`        |
| junction node            | `white`     | `#333333`        |
| group / cluster          | bg `#F7F7F7`| `#BBBBBB`        |

Rules:

- Free-standing text (annotations, axis-style labels) is a `shape=plaintext style=""` node —
  no fill, no border.
- Colors must be **pastel fill + darker border** so they survive the dark-mode invert.
- **One role per color**, and don't exceed ~5 fills in a single figure — more reads as
  decoration, not meaning.

## 5. Pattern cookbook (short)

The load-bearing patterns. Full snippets + routing tricks in
[`references/patterns.md`](references/patterns.md).

**Vertical chain** — the backbone; `rankdir=TB` stacks it:
```dot
a -> b -> c;
```

**Bypass / skip edge** — from *before* a step to *after* it, routed around the block with
`constraint=false` so it doesn't stretch the layout:
```dot
a -> c [constraint=false];   // skips b
```

**Grouping cluster** — wrap a related sub-stack in a rounded `subgraph cluster_*` with a
top-left label (a name, a phase, or a repetition count like `Nx`):
```dot
subgraph cluster_g {
  label="Service"; labelloc="t"; labeljust="l"; fontsize=13;
  style="rounded"; color="#BBBBBB"; bgcolor="#F7F7F7"; penwidth=1.2;
  a -> b -> c;
}
```

**Junction node** — a small fixed-size circle (`+`, `×`, `⊕`) where flows merge or split:
```dot
j [label="+" shape=circle width=0.28 fixedsize=true fillcolor="white" color="#333333" fontsize=14];
a -> j [arrowhead=none];   // lines into a junction usually carry no arrowhead
b -> j;
j -> c;
```

**Branch & rejoin** — fan out at a junction, run short parallel paths, fan back in. Keep the
fan **narrow** (2–3 branches); each extra branch is figure width:
```dot
split -> path_a;  split -> path_b;
path_a -> join [arrowhead=none];  path_b -> join [arrowhead=none];
```

**Edge labels & secondary flows** — small `fontsize=9`; dashed/gray for anything that isn't
the main path:
```dot
a -> b [label="hit" fontsize=9];
a -> c [xlabel="async" fontsize=9 style=dashed color="#888888" constraint=false];
```

**Annotation** — borderless text pinned beside a block, level via `rank=same` and an
invisible edge:
```dot
note [label="drops ~2%" shape=plaintext style="" fontsize=10];
{ rank=same; parse; note; }
note -> parse [style=invis];
```

## 6. Examples

Five complete, **render-verified** figures live in
[`references/examples.md`](references/examples.md), copy-paste ready with their `{render}`
fences: a vertical pipeline, a layered system diagram, a branch & rejoin, and — as one
example family among the rest — the full Transformer and a decoder-only (GPT) stack.

Read `references/examples.md` and adapt the closest example rather than starting from a
blank `digraph` — the spacing, palette, and edge routing are already tuned.

## 7. When NOT to use

- **Fence mechanics** (how `{render}` works, adding a new renderable language, fence
  attributes): that's the `chun-markdown` skill, not this one. This skill is only the DOT
  *styling* and *layout*.
- **No renderable DOT fence:** if Graphviz is available at author/build time, pre-render DOT
  to an SVG image and keep the editable DOT beside it. This is the integration used by
  `explain-with-html` in Starlight; see its
  [integration reference](../explain-with-html/references/skill-integrations.md).
  The host-specific dark-mode filter and inline sanitizer do not automatically apply to an
  image; verify the actual embedding in both themes. If no DOT renderer is available at all,
  use Mermaid only if the host supports it, otherwise a simpler SVG or table.
- **Very large graphs** (dozens of nodes, dense connectivity): this style system is tuned
  for readable figures at document width. Use a dedicated graph-exploration tool.
