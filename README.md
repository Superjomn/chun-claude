# chun-claude

Chunwei's personal Claude skill collection, packaged as a Claude Code plugin
*marketplace*. Three skills today, growing over time.

## Skills

- **[chun-markdown](skills/chun-markdown/SKILL.md)** — a portable, org-mode-like Markdown
  enrichment flavor and the remark/rehype recipes to implement it: renderable code fences
  (mermaid / graphviz `dot` / matplotlib figures), babel-style fence attributes, `:::note`
  / `:::warning` callout directives, TODO/DONE heading badges, and doc-level YAML
  properties. Reusable across any project with a remark/rehype Markdown pipeline.
- **[update-design-index](skills/update-design-index/SKILL.md)** — a portable pre-upload doc-sync skill:
  keeps a `design/` reference index and design docs current before a push or PR, and
  self-bootstraps the `design/` scaffolding + a `CLAUDE.md` pointer on a fresh project.
- **[graphviz-diagrams](skills/graphviz-diagrams/SKILL.md)** — a Graphviz DOT style system
  for arbitrary figures (pipelines, layered systems, flowcharts, trees, model
  architectures): pastel role-keyed blocks, grouping clusters, junction nodes, bypass
  edges, and layout guidance biased toward tall/narrow compositions that fit a document's
  content width. Renders through the chun-markdown ` ```dot {render} ` fence.

## Install as a Claude plugin marketplace

This repo is a self-contained marketplace (`.claude-plugin/marketplace.json`) whose single
plugin's source is the repo root (`./`). Skills under `skills/<name>/SKILL.md` are
auto-discovered.

Add the local marketplace and install the plugin:

```
/plugin marketplace add /Users/chunweiy/project/chun-claude
/plugin install chun-claude@chun-claude
```

(Or add it by its git remote once pushed.) After install, all three skills appear in the
skill list and trigger on their descriptions.

## Layout

```
.claude-plugin/
  plugin.json          # plugin manifest
  marketplace.json     # marketplace entry (source "./")
skills/
  chun-markdown/
    SKILL.md
    references/        # detail docs loaded on demand
  update-design-index/
    SKILL.md
    references/
  graphviz-diagrams/
    SKILL.md
    references/
```
