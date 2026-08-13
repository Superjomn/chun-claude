# Examples — full DOT sources

Every figure below is **render-verified** through the chun-markdown / mdblog
` ```dot {render} ` fence (in-renderer Graphviz wasm). Copy-paste including the fence.
Adapt the closest one rather than starting from a blank `digraph` — the spacing, palette,
and edge routing are already tuned. All of them are taller than they are wide, on purpose
(see `SKILL.md` §2).

## 1. Vertical pipeline / process flow

The "hello world" of this style system: a top-to-bottom chain of stages, one side
annotation, one labelled secondary edge.

````markdown
```dot {render, caption="Event ingest pipeline"}
digraph Pipeline {
  rankdir=TB;
  bgcolor="transparent";
  compound=true;
  nodesep=0.30;
  ranksep=0.34;
  splines=spline;
  node [shape=box style="rounded,filled" fontname="Helvetica" fontsize=11 penwidth=1.3 margin="0.14,0.08" height=0.42];
  edge [arrowsize=0.7 color="#444444" penwidth=1.2];

  src    [label="Raw events" fillcolor="#F9D6DE" color="#D98BA0"];
  parse  [label="Parse &\nvalidate" fillcolor="#FBE0C0" color="#E0A860"];
  enrich [label="Enrich" fillcolor="#FBE0C0" color="#E0A860"];
  store  [label="Warehouse" fillcolor="#CFE6F2" color="#7FB6D6"];
  rep    [label="Daily report" fillcolor="#CFEBD6" color="#82C08F"];

  note [label="drops ~2%\nmalformed" shape=plaintext style="" fontsize=10];

  src -> parse -> enrich -> store -> rep;
  // secondary flow: dashed, gray, unranked so it doesn't stretch the column
  parse -> store [label="batch" fontsize=9 fontname="Helvetica" style=dashed color="#888888" constraint=false];

  { rank=same; parse; note; }
  note -> parse [style=invis];
}
```
````

## 2. Layered system diagram

Three groups stacked **vertically** — one `subgraph cluster_*` per layer — rather than laid
out as a wide row. Includes a bypass edge that skips the service layer and a dashed
cross-layer edge.

````markdown
```dot {render, caption="Layered service architecture"}
digraph Layers {
  rankdir=TB;
  bgcolor="transparent";
  compound=true;
  nodesep=0.30;
  ranksep=0.34;
  splines=spline;
  node [shape=box style="rounded,filled" fontname="Helvetica" fontsize=11 penwidth=1.3 margin="0.14,0.08" height=0.42];
  edge [arrowsize=0.7 color="#444444" penwidth=1.2];

  subgraph cluster_ui {
    label="Client"; labelloc="t"; labeljust="l"; fontsize=13; fontname="Helvetica";
    style="rounded"; color="#BBBBBB"; bgcolor="#F7F7F7"; penwidth=1.2;
    web [label="Web app" fillcolor="#F9D6DE" color="#D98BA0"];
    cli [label="CLI" fillcolor="#F9D6DE" color="#D98BA0"];
  }

  subgraph cluster_svc {
    label="Service"; labelloc="t"; labeljust="l"; fontsize=13; fontname="Helvetica";
    style="rounded"; color="#BBBBBB"; bgcolor="#F7F7F7"; penwidth=1.2;
    gw  [label="API gateway" fillcolor="#FBF3C6" color="#D9C871"];
    svc [label="Order service" fillcolor="#FBE0C0" color="#E0A860"];
    gw -> svc;
  }

  subgraph cluster_data {
    label="Storage"; labelloc="t"; labeljust="l"; fontsize=13; fontname="Helvetica";
    style="rounded"; color="#BBBBBB"; bgcolor="#F7F7F7"; penwidth=1.2;
    db    [label="Postgres" fillcolor="#CFE6F2" color="#7FB6D6"];
    cache [label="Redis" fillcolor="#CFE6F2" color="#7FB6D6"];
    db -> cache [style=dashed color="#888888" constraint=false];
  }

  web -> gw;
  cli -> gw;
  svc -> db;
  // bypass: the CLI reads the cache directly, skipping the service layer
  cli -> cache [constraint=false style=dashed color="#888888"];
}
```
````

## 3. Branch & rejoin

A junction splits into two short parallel paths that rejoin at a second junction. Two
branches, not five — the fan is what sets the width.

````markdown
```dot {render, caption="Cache fast path"}
digraph BranchRejoin {
  rankdir=TB;
  bgcolor="transparent";
  nodesep=0.30;
  ranksep=0.34;
  splines=spline;
  node [shape=box style="rounded,filled" fontname="Helvetica" fontsize=11 penwidth=1.3 margin="0.14,0.08" height=0.42];
  edge [arrowsize=0.7 color="#444444" penwidth=1.2];

  req   [label="Request" fillcolor="#F9D6DE" color="#D98BA0"];
  split [label="+" shape=circle width=0.28 fixedsize=true fillcolor="white" color="#333333" fontsize=14];
  fast  [label="Cache\nlookup" fillcolor="#CFE6F2" color="#7FB6D6"];
  slow  [label="Recompute" fillcolor="#FBE0C0" color="#E0A860"];
  join  [label="+" shape=circle width=0.28 fixedsize=true fillcolor="white" color="#333333" fontsize=14];
  resp  [label="Response" fillcolor="#CFEBD6" color="#82C08F"];

  req -> split [arrowhead=none];
  split -> fast [label="hit" fontsize=9 fontname="Helvetica"];
  split -> slow [label="miss" fontsize=9 fontname="Helvetica"];
  fast -> join [arrowhead=none];
  slow -> join [arrowhead=none];
  join -> resp;
}
```
````

## 4. The Transformer (encoder / decoder)

Reproduces the canonical "Attention Is All You Need" figure: two `Nx` clusters, ⊕
embedding+positional merges, `Add & Norm` residual bypasses, encoder→decoder
cross-attention, and the `Linear`→`Softmax`→`Output Probabilities` head.

````markdown
```dot {render, caption="The Transformer"}
digraph Transformer {
  rankdir=TB;
  bgcolor="transparent";
  compound=true;
  nodesep=0.30;
  ranksep=0.34;
  splines=spline;
  node [shape=box style="rounded,filled" fontname="Helvetica" fontsize=11 penwidth=1.3 margin="0.14,0.08" height=0.42];
  edge [arrowsize=0.7 color="#444444" penwidth=1.2];

  // ---- palette ----
  // embedding=pink, attention=orange, addnorm=yellow, ff=blue, linear=lavender, softmax=green

  // ================= ENCODER (left) =================
  in_lbl   [label="Inputs" shape=plaintext style="" fontsize=12];
  in_emb   [label="Input\nEmbedding" fillcolor="#F9D6DE" color="#D98BA0"];
  enc_merge [label="+" shape=circle width=0.28 fixedsize=true fillcolor="white" color="#333333" fontsize=14];
  enc_pos  [label="Positional\nEncoding" shape=plaintext style="" fontsize=10];

  subgraph cluster_enc {
    label="Nx"; labelloc="t"; fontsize=13; fontname="Helvetica";
    style="rounded"; color="#BBBBBB"; bgcolor="#F7F7F7"; penwidth=1.2;
    enc_mha [label="Multi-Head\nAttention" fillcolor="#FBE0C0" color="#E0A860"];
    enc_an1 [label="Add & Norm" fillcolor="#FBF3C6" color="#D9C871"];
    enc_ff  [label="Feed\nForward" fillcolor="#CFE6F2" color="#7FB6D6"];
    enc_an2 [label="Add & Norm" fillcolor="#FBF3C6" color="#D9C871"];
    enc_mha -> enc_an1 -> enc_ff -> enc_an2;
    // residual bypass edges (route around each sublayer)
    enc_an1 -> enc_an2 [constraint=false];
  }

  in_lbl -> in_emb -> enc_merge [arrowhead=none];
  enc_merge -> enc_mha;
  enc_pos -> enc_merge;
  // input residual into first Add & Norm (bypasses MHA)
  enc_merge -> enc_an1 [constraint=false];

  // ================= DECODER (right) =================
  out_lbl  [label="Outputs\n(shifted right)" shape=plaintext style="" fontsize=12];
  out_emb  [label="Output\nEmbedding" fillcolor="#F9D6DE" color="#D98BA0"];
  dec_merge [label="+" shape=circle width=0.28 fixedsize=true fillcolor="white" color="#333333" fontsize=14];
  dec_pos  [label="Positional\nEncoding" shape=plaintext style="" fontsize=10];

  subgraph cluster_dec {
    label="Nx"; labelloc="t"; fontsize=13; fontname="Helvetica";
    style="rounded"; color="#BBBBBB"; bgcolor="#F7F7F7"; penwidth=1.2;
    dec_mmha [label="Masked\nMulti-Head\nAttention" fillcolor="#FBE0C0" color="#E0A860"];
    dec_an1  [label="Add & Norm" fillcolor="#FBF3C6" color="#D9C871"];
    dec_mha  [label="Multi-Head\nAttention" fillcolor="#FBE0C0" color="#E0A860"];
    dec_an2  [label="Add & Norm" fillcolor="#FBF3C6" color="#D9C871"];
    dec_ff   [label="Feed\nForward" fillcolor="#CFE6F2" color="#7FB6D6"];
    dec_an3  [label="Add & Norm" fillcolor="#FBF3C6" color="#D9C871"];
    dec_mmha -> dec_an1 -> dec_mha -> dec_an2 -> dec_ff -> dec_an3;
    // residual bypass edges
    dec_an1 -> dec_an2 [constraint=false];
    dec_an2 -> dec_an3 [constraint=false];
  }

  dec_lin  [label="Linear" fillcolor="#E7D8F0" color="#B48ED0"];
  dec_soft [label="Softmax" fillcolor="#CFEBD6" color="#82C08F"];
  dec_out  [label="Output\nProbabilities" shape=plaintext style="" fontsize=12];

  out_lbl -> out_emb -> dec_merge [arrowhead=none];
  dec_merge -> dec_mmha;
  dec_pos -> dec_merge;
  // input residual into first Add & Norm (bypasses masked MHA)
  dec_merge -> dec_an1 [constraint=false];
  dec_an3 -> dec_lin -> dec_soft -> dec_out;

  // cross-attention: encoder output feeds decoder Multi-Head Attention
  enc_an2 -> dec_mha [constraint=false color="#888888"];
}
```
````

## 5. Decoder-only (GPT-style)

A single masked-attention block stack. Same palette and patterns, one column — proving the
system generalizes beyond the full encoder/decoder.

````markdown
```dot {render, caption="Decoder-only stack"}
digraph GPT {
  rankdir=TB;
  bgcolor="transparent";
  nodesep=0.30;
  ranksep=0.34;
  node [shape=box style="rounded,filled" fontname="Helvetica" fontsize=11 penwidth=1.3 margin="0.14,0.08" height=0.42];
  edge [arrowsize=0.7 color="#444444" penwidth=1.2];

  tok [label="Tokens" shape=plaintext style="" fontsize=12];
  emb [label="Token\nEmbedding" fillcolor="#F9D6DE" color="#D98BA0"];
  merge [label="+" shape=circle width=0.28 fixedsize=true fillcolor="white" color="#333333" fontsize=14];
  pos [label="Positional\nEncoding" shape=plaintext style="" fontsize=10];

  subgraph cluster_block {
    label="Nx"; labelloc="t"; fontsize=13;
    style="rounded"; color="#BBBBBB"; bgcolor="#F7F7F7"; penwidth=1.2;
    mmha [label="Masked\nMulti-Head\nAttention" fillcolor="#FBE0C0" color="#E0A860"];
    an1 [label="Add & Norm" fillcolor="#FBF3C6" color="#D9C871"];
    ff [label="Feed\nForward" fillcolor="#CFE6F2" color="#7FB6D6"];
    an2 [label="Add & Norm" fillcolor="#FBF3C6" color="#D9C871"];
    mmha -> an1 -> ff -> an2;
    an1 -> an2 [constraint=false];
  }

  lin [label="Linear" fillcolor="#E7D8F0" color="#B48ED0"];
  soft [label="Softmax" fillcolor="#CFEBD6" color="#82C08F"];
  out [label="Output\nProbabilities" shape=plaintext style="" fontsize=12];

  tok -> emb -> merge [arrowhead=none];
  merge -> mmha;
  pos -> merge;
  merge -> an1 [constraint=false];
  an2 -> lin -> soft -> out;
}
```
````

## Adapting these

- **Recolor by role:** reassign fills from the palette table in `SKILL.md` §4 by what each
  node *does* (input / compute / control / data / projection / output). Layout is
  unaffected — only the hexes change.
- **Add a stage:** extend the chain. Adding a rank costs height, which is free; adding a
  peer costs width, which is not.
- **Encoder-only (BERT):** take the encoder column of example 4, drop the decoder, and
  end at the last `Add & Norm` (or a task head). Keep the ⊕ merge and residuals.
- **Deeper/shallower stacks:** the `Nx` cluster already denotes repetition — don't draw
  N copies. To show 2–3 concrete layers, duplicate the block chain and stack them.
