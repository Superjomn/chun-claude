---
name: llm-arch-diagrams
description: A reusable Graphviz DOT style system for drawing beautiful neural-network / LLM architecture diagrams — the "Attention Is All You Need" Transformer figure and its relatives (pastel stacked blocks, "Add & Norm" residual bypass edges, "Nx" encoder/decoder clusters, ⊕ embedding+positional merge). Use when a user asks to draw / render a model-architecture diagram, a transformer figure, an encoder/decoder or decoder-only (GPT) block diagram, or "graphviz dot for a neural net / LLM architecture". Targets the chun-markdown / mdblog ` ```dot {render} ` fence (in-renderer Graphviz wasm). Not for data-flow, ER, or sequence diagrams.
---

# llm-arch-diagrams

A DOT *style system* for model-architecture figures. It captures the palette and the
handful of layout patterns (block stack, residual bypass, `Nx` cluster, ⊕ merge) that
reproduce the canonical Transformer figure, and it generalizes to encoder/decoder,
decoder-only (GPT), and encoder-only (BERT) stacks.

## 1. Purpose & how it renders

These diagrams are authored as Graphviz `dot` and rendered through the **chun-markdown /
mdblog renderable-code-fence** pipeline:

````markdown
```dot {render, caption="The Transformer"}
digraph Transformer { ... }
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

## 2. The style preamble

Start every architecture diagram from this preamble, then override per node:

```dot
digraph Arch {
  rankdir=TB;                 // top→bottom flow (inputs at bottom, outputs at top)
  bgcolor="transparent";
  compound=true;              // allow edges to/across clusters
  nodesep=0.30;               // horizontal gap
  ranksep=0.34;               // vertical gap between layers
  splines=spline;             // smooth residual curves (ortho also works; polyline is ugly here)
  node [shape=box style="rounded,filled" fontname="Helvetica"
        fontsize=11 penwidth=1.3 margin="0.14,0.08" height=0.42];
  edge [arrowsize=0.7 color="#444444" penwidth=1.2];
}
```

Notes: `rounded,filled` gives the pastel pill blocks. `penwidth` on nodes draws the pastel
border; on edges keeps arrows crisp after the dark-mode invert. Keep `arrowsize` small
(0.7) — full-size arrowheads look heavy at this block scale.

## 3. Palette (component → pastel fill)

Matches the "Attention Is All You Need" figure. Each component gets a `fillcolor` (pastel)
+ a slightly darker `color` (border). Reuse these hex tokens verbatim.

| Component                         | `fillcolor` | `color` (border) |
| --------------------------------- | ----------- | ---------------- |
| Embedding (input/output/token)    | `#F9D6DE`   | `#D98BA0`        |
| Multi-Head Attention (any kind)   | `#FBE0C0`   | `#E0A860`        |
| Add & Norm                        | `#FBF3C6`   | `#D9C871`        |
| Feed Forward                      | `#CFE6F2`   | `#7FB6D6`        |
| Linear                            | `#E7D8F0`   | `#B48ED0`        |
| Softmax                           | `#CFEBD6`   | `#82C08F`        |
| ⊕ merge node                      | `white`     | `#333333`        |
| `Nx` cluster                      | bg `#F7F7F7`| `#BBBBBB`        |

Free-standing text (`Inputs`, `Positional Encoding`, `Output Probabilities`) is a
`shape=plaintext style=""` node — no fill, no border.

## 4. Pattern cookbook (short)

The four load-bearing patterns. Full snippets + routing tricks in
[`references/patterns.md`](references/patterns.md).

**Vertical block stack** — chain the sublayers; `rankdir=TB` stacks them:
```dot
mha -> an1 -> ff -> an2;
```

**Add & Norm residual bypass** — the signature Transformer edge: from *before* a sublayer
to its Add & Norm, routed around the block with `constraint=false` (so it doesn't stretch
the layout):
```dot
merge -> an1 [constraint=false];   // residual around the attention sublayer
an1   -> an2 [constraint=false];   // residual around the feed-forward sublayer
```

**`Nx` cluster** — wrap the repeated sub-stack in a rounded `subgraph cluster_*` with a
top-left `Nx` label:
```dot
subgraph cluster_enc {
  label="Nx"; labelloc="t"; fontsize=13;
  style="rounded"; color="#BBBBBB"; bgcolor="#F7F7F7"; penwidth=1.2;
  mha -> an1 -> ff -> an2;
}
```

**⊕ merge** — embedding + positional encoding join at a small circle:
```dot
merge [label="+" shape=circle width=0.28 fixedsize=true fillcolor="white" color="#333333" fontsize=14];
emb -> merge [arrowhead=none];     // the line into ⊕ has no arrowhead in the paper
merge -> mha;
pos  -> merge;                     // positional encoding feeds the side of ⊕
```

**Cross-attention** (encoder→decoder) — a `constraint=false` edge so it routes sideways
without disturbing vertical ranks:
```dot
enc_top -> dec_mha [constraint=false color="#888888"];
```

## 5. Flagship examples

Two complete, **render-verified** figures live in
[`references/examples.md`](references/examples.md), copy-paste ready with their `{render}`
fences:

1. **The Transformer** — full encoder/decoder with dual `Nx` clusters, residual bypasses,
   ⊕ merges, cross-attention, and `Linear`→`Softmax`→`Output Probabilities`. Reproduces the
   paper figure.
2. **Decoder-only (GPT-style)** — a single masked-attention block stack, proving the same
   patterns compose into a different architecture.

Read `references/examples.md` and adapt one of these rather than starting from a blank
`digraph` — the spacing and residual routing are already tuned.

## 6. When NOT to use

- **Fence mechanics** (how `{render}` works, adding a new renderable language, fence
  attributes): that's the `chun-markdown` skill, not this one. This skill is only the DOT
  *styling* for model architectures.
- **Data-flow, ER, sequence, or flowchart diagrams:** use plain mermaid or plain `dot`
  without this palette — the pastel-block/residual system is specific to NN architectures.
- **Non-`{render}` targets:** if the project's Markdown pipeline doesn't have the renderable
  `dot` fence, the DOT still compiles anywhere Graphviz runs, but the dark-mode auto-invert
  and DOMPurify notes above are chun-markdown/mdblog specific.
