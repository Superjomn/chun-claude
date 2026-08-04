# Pattern cookbook (detail)

Longer notes on the layout tricks behind the flagship figures. Load this when a diagram
needs something past the four core patterns in `SKILL.md` §4.

## Residual bypass routing

The "Add & Norm" residual is an edge from *before* a sublayer to that sublayer's Add & Norm,
drawn as a curve **around** the block. The trick is `constraint=false`: a normal edge would
force Add & Norm one extra rank away from its input (stretching the column); with
`constraint=false` the edge is drawn but ignored for ranking, so the block stays tight and
the residual bows out to the side.

```dot
merge -> mha;                       // main path (constrains layout)
merge -> an1 [constraint=false];    // residual, drawn but not ranked
mha   -> an1;                       // main path
```

Tips:
- Put the residual **after** the main-path edges in the source so Graphviz has already
  placed the ranks; it then only has to route the curve.
- `splines=spline` gives the smooth bow. `splines=ortho` gives right-angle residuals (also
  clean, more "circuit-diagram"). Avoid `splines=line/polyline` here — residuals cross
  blocks as ugly diagonals.
- Which side the curve bows to is Graphviz's call. To bias it, add an invisible anchor node
  in the desired margin and route through it:
  ```dot
  r1 [style=invis width=0.01 height=0.01 label=""];
  { rank=same; mha; r1; }           // hold the anchor beside the block
  merge -> r1 [constraint=false arrowhead=none];
  r1 -> an1 [constraint=false];
  ```
  Usually unnecessary — reach for it only when the auto-routed residual overlaps a label.

## `Nx` cluster labeling

The repeated sub-stack is a `subgraph cluster_*` (the `cluster_` name prefix is what makes
Graphviz draw the box). The `Nx` annotation sits at the top of the box:

```dot
subgraph cluster_enc {
  label="Nx"; labelloc="t"; labeljust="l";   // top-left, like the paper
  fontsize=13; fontname="Helvetica";
  style="rounded"; color="#BBBBBB"; bgcolor="#F7F7F7"; penwidth=1.2;
  // ...blocks...
}
```

- `labelloc="t"` (top) + `labeljust="l"` (left) mimics the paper's `Nx` placement. Use
  `labelloc="b"` to drop it to the bottom.
- `compound=true` at graph level lets you draw an edge to the **cluster boundary** rather
  than a node: `edge [lhead=cluster_dec]` clips the arrow at the box. Handy for a single
  "×N" feed arrow instead of into a specific block.
- Nested repetition (a cluster inside a cluster) works but rarely helps — the flat `Nx`
  label already communicates "repeated N times"; don't draw N copies.

## ⊕ merge node

Embedding + positional encoding join at a small circle. Keep it genuinely small with
`fixedsize=true` + a tiny `width`, or Graphviz pads it to fit the `+` glyph:

```dot
merge [label="+" shape=circle width=0.28 fixedsize=true fillcolor="white" color="#333333" fontsize=14];
emb -> merge [arrowhead=none];   // the vertical line into ⊕ is plain in the paper
merge -> block;                  // arrow continues up into the stack
pos  -> merge;                   // positional encoding enters from the side
```

For a true ⊕ glyph use `label="⊕"` (the wasm build renders Unicode fine); `+` reads
cleaner at small sizes after the dark-mode invert.

## HTML-like table labels for multi-row blocks

When a block needs internal structure (e.g. showing `Q K V` heads, or a stacked
"Linear → GELU → Linear" inside one Feed-Forward box), use an HTML-like label. These
compile to plain SVG and survive DOMPurify:

```dot
ff [shape=none margin=0 label=<
  <table border="0" cellborder="1" cellspacing="0" cellpadding="6"
         bgcolor="#CFE6F2" style="rounded">
    <tr><td>Linear (d → 4d)</td></tr>
    <tr><td>GELU</td></tr>
    <tr><td>Linear (4d → d)</td></tr>
  </table>>];
```

Notes:
- Use `shape=none margin=0` so the table is the whole node (no double border).
- `cellborder`/`cellspacing` control the internal grid; `bgcolor` on `<table>` or per `<td>`
  sets fills — reuse the palette hexes.
- HTML labels ignore `style="rounded,filled"`; get rounding via `style="rounded"` **inside**
  the `<table>` tag as shown.
- Ports: `<td port="q">Q</td>` lets an edge target that cell — `head -> ff:q`.

## Side annotations & free text

Labels like `Inputs`, `Positional Encoding`, `Output Probabilities` are borderless text
nodes, not blocks:

```dot
lbl [label="Positional\nEncoding" shape=plaintext style="" fontsize=10];
```

- `shape=plaintext style=""` removes fill and border (the `style=""` clears the graph-level
  `rounded,filled` default).
- To pin an annotation beside a block rather than in the flow, use `{ rank=same; block; lbl; }`
  and connect with an invisible edge (`lbl -> block [style=invis]`) so ranking keeps them
  level without drawing a line.

## Flow direction

`rankdir=TB` puts inputs at the bottom, outputs at the top — matching the paper. For a
left-to-right pipeline figure use `rankdir=LR`; the palette and residual tricks are
unchanged, but `Nx` labels read better at `labelloc="t"` regardless of direction.
