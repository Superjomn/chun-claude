# Examples — full DOT sources

Both figures below are **render-verified** through the chun-markdown / mdblog
` ```dot {render} ` fence (in-renderer Graphviz wasm). Copy-paste including the fence.
Adapt one of these rather than starting from a blank `digraph` — the spacing, palette, and
residual routing are already tuned.

## 1. The Transformer (encoder / decoder)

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

## 2. Decoder-only (GPT-style)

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

- **Encoder-only (BERT):** take the encoder column of example 1, drop the decoder, and
  end at the last `Add & Norm` (or a task head). Keep the ⊕ merge and residuals.
- **Deeper/shallower stacks:** the `Nx` cluster already denotes repetition — don't draw
  N copies. To show 2–3 concrete layers, duplicate the block chain and stack them.
- **Recolor:** change only the palette hexes in §3 of `SKILL.md`; layout is unaffected.
