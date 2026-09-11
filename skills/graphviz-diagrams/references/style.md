# Graphviz style and rendering

## 1. Purpose & how it renders

When the host implements chun-markdown/mdblog renderable fences, author diagrams as:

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

**Host-specific wasm / sanitizer behavior** (verify the host implements it):

- **Fonts:** no external font files load. Use fonts the wasm layout engine knows —
  `Helvetica`, `Arial`, `Times`, `Courier`. Don't reference custom `.ttf`s.
- **HTML-like labels & `filled` styles are safe.** Graphviz compiles `<table>` labels and
  `style="rounded,filled"` fills into plain SVG (`<text>`, `<polygon>`, `<path>`), which
  survives the SVG-profile DOMPurify pass. Ports and record shapes work too.
- **For hosts using dark-mode inversion, author dark-on-light.** The mdblog CSS convention applies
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
[`patterns.md`](patterns.md) ("Keeping figures narrow").

## 3. The style preamble

Use this preamble as a starting point; adapt it to the figure and host:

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

Each node gets a `fillcolor` (pastel) + a slightly darker `color` (border). Use these defaults consistently by semantic role, adapting to the host palette when needed.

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
- Pastel fill + darker border is the default; verify contrast in the actual embedding.
- **One role per color**, and don't exceed ~5 fills in a single figure — more reads as
  decoration, not meaning.

## 5. Examples

Five complete example figures live in
[`examples.md`](examples.md), copy-paste ready with their `{render}`
fences: a vertical pipeline, a layered system diagram, a branch & rejoin, and — as one
example family among the rest — the full Transformer and a decoder-only (GPT) stack.

Consult [examples.md](examples.md) when a similar layout would help; adapt its spacing to the actual labels.

