# Pattern cookbook (detail)

Longer notes on the layout tricks behind the example figures. Load this when a diagram
needs something past the core patterns in `SKILL.md` §5, or when a figure comes out too
wide.

## Keeping figures narrow

The practical check: **count the widest rank.** That count, times the node width, is
essentially the figure width. Everything below is a way to shrink that number.

### (a) Side-by-side pair → vertical stack

Two groups with **no edge between them** have nothing to rank against, so Graphviz places
them side by side and the figure grows sideways.

Before — 174×173pt, wider than tall:
```dot
subgraph cluster_a { label="Producer"; p1 -> p2; }
subgraph cluster_b { label="Consumer"; c1 -> c2; }
```

After — 96×329pt, one column. A single edge between the groups is enough to stack them; if
there is no real relationship to draw, make it `style=invis`:
```dot
subgraph cluster_a { label="Producer"; labeljust="l"; p1 -> p2; }
subgraph cluster_b { label="Consumer"; labeljust="l"; c1 -> c2; }
p2 -> c1 [style=invis];   // ranks cluster_b below cluster_a, draws nothing
```
The cluster boxes still separate the two groups visually, but nothing sits beside anything.
If the groups *are* genuinely connected, just draw the real edge (`p2 -> c1`) — it
constrains rank on its own and you get the stack for free.

Declare each node once. Repeating an edge that already appears inside a cluster (writing
`p1 -> p2 -> c1 -> c2` on top of the in-cluster chains) draws it twice as overlapping
parallel edges.

### (b) 5-way fan-out → two ranks

Before — one rank of five, the widest thing in the document:
```dot
hub -> w1; hub -> w2; hub -> w3; hub -> w4; hub -> w5;
```

After — split into two ranks via an intermediate junction, so the widest rank is three:
```dot
j [label="" shape=circle width=0.12 fixedsize=true fillcolor="white" color="#333333"];
hub -> w1; hub -> w2; hub -> j [arrowhead=none];
j -> w3; j -> w4; j -> w5;
```
Or, better still for a homogeneous fan: draw *one* representative worker and label the edge
`×5`. A repetition count communicates more than five identical boxes and costs one column.

### (c) Label wrapping

A single unwrapped label sets the column width for the whole figure:
```dot
n [label="Retry with exponential backoff"];    // ~230pt wide
n [label="Retry with\nexponential\nbackoff"];  // ~90pt wide
```
Wrap at 2–3 words per line. `\n` centers each line; `\l` / `\r` left/right-align.

## Choosing a layout shape

Map the figure's intent to a structure before writing any DOT:

- **Linear process** (pipeline, algorithm steps) → a single `rankdir=TB` chain.
- **Layered system** (client / service / storage) → stacked `subgraph cluster_*`, one per
  layer, in flow order.
- **Branch & merge** (conditional, parallel paths) → junction nodes at the split and the
  rejoin; keep 2–3 branches.
- **Comparison of two variants** → two **stacked** clusters ("Before" / "After"), *not*
  side by side. Side-by-side is the instinct and it is the wrong one at document width.
- **Hierarchy / tree** → `rankdir=TB` with `ordering=out` to keep child order stable; watch
  the leaf rank, it is the width.

## Bypass / skip edges

A bypass edge runs from *before* a step to *after* it, drawn as a curve **around** the
block — a residual connection, a cache fast-path, a fallback route. The trick is
`constraint=false`: a normal edge would force the target one extra rank away from its input
(stretching the column); with `constraint=false` the edge is drawn but ignored for ranking,
so the block stays tight and the bypass bows out to the side.

```dot
merge -> mha;                       // main path (constrains layout)
merge -> an1 [constraint=false];    // bypass, drawn but not ranked
mha   -> an1;                       // main path
```

Tips:
- Put the bypass **after** the main-path edges in the source so Graphviz has already
  placed the ranks; it then only has to route the curve.
- `splines=spline` gives the smooth bow. `splines=ortho` gives right-angle bypasses (also
  clean, more "circuit-diagram"). Avoid `splines=line/polyline` here — bypasses cross
  blocks as ugly diagonals.
- Which side the curve bows to is Graphviz's call. To bias it, add an invisible anchor node
  in the desired margin and route through it:
  ```dot
  r1 [style=invis width=0.01 height=0.01 label=""];
  { rank=same; mha; r1; }           // hold the anchor beside the block
  merge -> r1 [constraint=false arrowhead=none];
  r1 -> an1 [constraint=false];
  ```
  Usually unnecessary — reach for it only when the auto-routed bypass overlaps a label.

## Grouping clusters & repetition labels

A related sub-stack is a `subgraph cluster_*` (the `cluster_` name prefix is what makes
Graphviz draw the box). Its label sits at the top of the box — a group name, a phase, or a
repetition count like `Nx`:

```dot
subgraph cluster_enc {
  label="Nx"; labelloc="t"; labeljust="l";   // top-left
  fontsize=13; fontname="Helvetica";
  style="rounded"; color="#BBBBBB"; bgcolor="#F7F7F7"; penwidth=1.2;
  // ...blocks...
}
```

- `labelloc="t"` (top) + `labeljust="l"` (left) is the default placement here. Use
  `labelloc="b"` to drop it to the bottom.
- `compound=true` at graph level lets you draw an edge to the **cluster boundary** rather
  than a node: `edge [lhead=cluster_dec]` clips the arrow at the box. Handy for a single
  "×N" feed arrow instead of into a specific block.
- Nested clusters work but rarely help — a repetition label already communicates "repeated
  N times"; don't draw N copies.

## Junction nodes

Flows merge and split at a small circle. Keep it genuinely small with `fixedsize=true` + a
tiny `width`, or Graphviz pads it to fit the glyph:

```dot
merge [label="+" shape=circle width=0.28 fixedsize=true fillcolor="white" color="#333333" fontsize=14];
emb -> merge [arrowhead=none];   // the line into a junction is usually plain
merge -> block;                  // arrow continues out of the junction
pos  -> merge;                   // second input enters from the side
```

For a true ⊕ glyph use `label="⊕"` (the wasm build renders Unicode fine); `+` reads
cleaner at small sizes after the dark-mode invert. Use `label=""` with a smaller `width`
for a pure routing dot that carries no operator meaning.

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
- A multi-row table is a *vertical* way to add detail — usually cheaper than adding a
  sibling node beside the block.

## Side annotations & free text

Labels that name an input, a side quantity, or a caveat are borderless text nodes, not
blocks:

```dot
lbl [label="Positional\nEncoding" shape=plaintext style="" fontsize=10];
```

- `shape=plaintext style=""` removes fill and border (the `style=""` clears the graph-level
  `rounded,filled` default).
- To pin an annotation beside a block rather than in the flow, use `{ rank=same; block; lbl; }`
  and connect with an invisible edge (`lbl -> block [style=invis]`) so ranking keeps them
  level without drawing a line. Note this *does* add width — keep annotation text short.

## Flow direction

`rankdir=TB` is the default and should stay that way: documents are narrow, and a tall
figure scrolls while a wide one gets scaled down. Use `rankdir=LR` only for short chains
(~3–4 nodes) or inherently horizontal reading orders. See `SKILL.md` §2. The palette and
bypass tricks are unchanged either way, and cluster labels read best at `labelloc="t"`
regardless of direction.
