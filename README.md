# chun-claude

Chunwei's personal Claude skill collection, packaged as a Claude Code plugin
*marketplace*. Five skills today, growing over time.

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
- **[review-changes](skills/review-changes/SKILL.md)** — a generic Git change-review skill
  for branches, commits, ranges, staged/unstaged work, and untracked files. It uses a
  fresh-context reviewer when available, validates evidence-backed findings, and remains
  review-only unless fixes are explicitly requested.
- **[pre-pr-merge](skills/pre-pr-merge/SKILL.md)** — an end-to-end ship workflow for a
  branch: resolve the base ref, run the repository's own build/test/lint/typecheck commands
  (discovered, never prescribed), gate on `review-changes`, sync docs via
  `update-design-index`, push, and open a GitHub pull request. It stops at PR creation and
  reports the URL — merging stays a separate step the user approves.

## Install as a Claude plugin marketplace

This repo is a self-contained marketplace (`.claude-plugin/marketplace.json`) whose single
plugin's source is the repo root (`./`). Skills under `skills/<name>/SKILL.md` are
auto-discovered.

Add the local marketplace and install the plugin:

```
/plugin marketplace add /Users/chunweiy/project/chun-claude
/plugin install chun-claude@chun-claude
```

(Or add it by its git remote once pushed.) After install, all five skills appear in the
skill list and trigger on their descriptions.

## Other backends (Codex, pi)

Codex and pi read the same `<dir>/<name>/SKILL.md` format, so they can share this repo
as the single source of truth. Run:

```
./install.sh
```

Run it from the main checkout — it refuses to install from a linked worktree, since
`.worktrees/` paths are transient and would end up baked into machine-global config.

It is convergent and re-runnable — run it again after adding, removing, or renaming a
skill, and the entries from the previous run are pruned. It:

- **Codex** — symlinks each `skills/<name>/` into `~/.codex/skills/<name>` (that path is
  not configurable). Per-skill rather than the whole directory, so Codex's bundled
  `~/.codex/skills/.system/` stays visible; a pre-existing real directory is skipped
  with a warning.
- **pi** — rewrites `~/.pi/agent/settings.json` so its `skills` array points at this
  repo's `skills/` instead of any other chun-claude path (a fresh
  `settings.json.before-chun-claude.bak` is written whenever the file changes).
- **Claude** — nothing to link; the plugin loads via `marketplace.json`. The script just
  reminds you to run `/plugin marketplace update chun-claude` if the cache is stale.

Each skill also carries an `agents/openai.yaml` sidecar with Codex-only display metadata
(display name, short description, implicit-invocation policy). Claude and pi ignore the
`agents/` directory entirely.

## Layout

```
.claude-plugin/
  plugin.json          # plugin manifest
  marketplace.json     # marketplace entry (source "./")
install.sh             # mirror skills/ to Codex and pi
skills/
  chun-markdown/
    SKILL.md
    references/        # detail docs loaded on demand
    agents/
      openai.yaml      # Codex-only metadata; ignored by Claude and pi
  update-design-index/
    SKILL.md
    references/
    agents/
  graphviz-diagrams/
    SKILL.md
    references/
    agents/
  review-changes/
    SKILL.md
    references/
    agents/
  pre-pr-merge/
    SKILL.md
    references/
    agents/
```
