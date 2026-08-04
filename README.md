# chun-claude

Chunwei's personal Claude skill collection, packaged as a Claude Code plugin
*marketplace*. It starts with one skill and will grow over time.

## Skills

- **[chun-markdown](skills/chun-markdown/SKILL.md)** — a portable, org-mode-like Markdown
  enrichment flavor and the remark/rehype recipes to implement it: renderable code fences
  (mermaid / graphviz `dot` / matplotlib figures), babel-style fence attributes, `:::note`
  / `:::warning` callout directives, TODO/DONE heading badges, and doc-level YAML
  properties. Reusable across any project with a remark/rehype Markdown pipeline.
- **[design-sync](skills/design-sync/SKILL.md)** — a portable pre-upload doc-sync skill:
  keeps a `design/` reference index and design docs current before a push or PR, and
  self-bootstraps the `design/` scaffolding + a `CLAUDE.md` pointer on a fresh project.
- **[llm-arch-diagrams](skills/llm-arch-diagrams/SKILL.md)** — a reusable Graphviz DOT
  style system for beautiful neural-network / LLM architecture diagrams (the
  "Attention Is All You Need" Transformer figure and its relatives): pastel stacked blocks,
  `Add & Norm` residual bypass edges, `Nx` encoder/decoder clusters, and the ⊕
  embedding+positional merge, rendered through the chun-markdown ` ```dot {render} ` fence.

## Install as a Claude plugin marketplace

This repo is a self-contained marketplace (`.claude-plugin/marketplace.json`) whose single
plugin's source is the repo root (`./`). Skills under `skills/<name>/SKILL.md` are
auto-discovered.

Add the local marketplace and install the plugin:

```
/plugin marketplace add /Users/chunweiy/project/chun-claude
/plugin install chun-claude@chun-claude
```

(Or add it by its git remote once pushed.) After install, the `chun-markdown` skill
appears in the skill list and triggers on its description.

## Layout

```
.claude-plugin/
  plugin.json          # plugin manifest
  marketplace.json     # marketplace entry (source "./")
skills/
  chun-markdown/
    SKILL.md
    references/        # detail docs loaded on demand
```
