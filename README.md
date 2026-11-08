# chun-claude

Chunwei's personal Claude skill collection, packaged as a Claude Code plugin
*marketplace*. Thirteen skills today, growing over time.

## Skills

- **[sync-obsidian-notes](skills/sync-obsidian-notes/SKILL.md)** — publishes selected Markdown
  notes into a configured local Obsidian vault, with dry-run previews, conflict protection,
  and read-back verification. Personal vault paths stay in private local configuration.

- **[codex-remote-control](skills/codex-remote-control/SKILL.md)** — sets up and diagnoses
  mobile access to remote Codex hosts while preserving custom model APIs. Covers account
  authentication, enrollment, proxy inheritance, safe service restarts, and phone verification;
  persistent proxy configuration remains a separate task.

- **[create-slidev](skills/create-slidev/SKILL.md)** — creates and refines Slidev decks
  from topics, outlines, and sources. Asks about reading versus presenting, defaults new
  decks to a light theme, and includes a starter and Playwright layout audit helper.
- **[chun-markdown](skills/chun-markdown/SKILL.md)** — a portable, org-mode-like Markdown
  enrichment flavor and the remark/rehype recipes to implement it: renderable code fences
  (mermaid / graphviz `dot` / matplotlib figures), babel-style fence attributes, `:::note`
  / `:::warning` callout directives, TODO/DONE heading badges, and doc-level YAML
  properties. Reusable across any project with a remark/rehype Markdown pipeline.
- **[update-design-index](skills/update-design-index/SKILL.md)** — keeps design docs current with code changes
  and improves indexes for selective context loading. Reuses project conventions and
  initializes missing docs when needed. It leaves edits uncommitted.
- **[graphviz-diagrams](skills/graphviz-diagrams/SKILL.md)** — a Graphviz DOT style system
  for arbitrary figures (pipelines, layered systems, flowcharts, trees, model
  architectures): pastel role-keyed blocks, grouping clusters, junction nodes, bypass
  edges, and layout guidance biased toward tall/narrow compositions that fit a document's
  content width. Renders through the chun-markdown ` ```dot {render} ` fence.
- **[review-changes](skills/review-changes/SKILL.md)** — a generic Git change-review skill
  for branches, commits, ranges, staged/unstaged work, and untracked files. It uses a
  fresh-context reviewer when available, validates evidence-backed findings, and remains
  review-only unless fixes are explicitly requested.
- **[complete-report](skills/complete-report/SKILL.md)** — completes Markdown and org-mode
  reports by identifying actionable `<<placeholder>>` markers and filling source-backed
  content in the surrounding style. It preserves Org targets and literal examples; review
  gates apply when requested.
- **[explain-with-html](skills/explain-with-html/SKILL.md)** — authors source-grounded
  Cortex Markdown/MDX lessons: one continuous page per post, worked examples, focused
  practice, and verified wiki links to indexed source notes. Cortex owns shared React
  components, figure sizing/expansion, syntax highlighting, validation, and static export;
  content repositories retain lesson-specific interactions, assets, and evidence.
- **[explain-slides](skills/explain-slides/SKILL.md)** — turns existing slide decks into
  teaching reports with an original screenshot and subsection for every slide, just-in-time
  foundations, worked explanations, source-claim distinctions, and verified rendering.
  Defaults to Cortex through explain-with-html and respects other requested formats.
- **[anki-card](skills/anki-card/SKILL.md)** — creates concise, copy-ready Anki cards as
  valid Emacs Org-mode headings for English vocabulary, phrases, and specific knowledge.
  Dedicated references cover English templates and chun-anki flip/cloze notes, with guidance
  on recall granularity, formulas, and existing figures.
- **[skill-test-runner](skills/skill-test-runner/SKILL.md)** — runs a target Codex skill
  against a specific prompt in an isolated workspace, preserves the response and artifact
  evidence, and hands semantic evaluation and optional fixes back to the parent agent.

- **[slack-org-agenda](skills/slack-org-agenda/SKILL.md)** — records, finds, and updates local Mac Org agenda tasks/projects from Chinese or English voice/text, using runtime discovery, existing org-capture hooks, private source deduplication and verified targeted writes.

## Anki commands

The Claude plugin exposes two direct English-learning commands. Each successful response
contains one `org` code block whose contents can be pasted directly into an Org file:

```
/chun-claude:anki-vocabulary directive
/chun-claude:anki-phrase low-hanging fruit
```

## Install as a Claude plugin marketplace

This repo is a self-contained marketplace (`.claude-plugin/marketplace.json`) whose single
plugin's source is the repo root (`./`). Skills under `skills/<name>/SKILL.md` are
auto-discovered.

Add the local marketplace and install the plugin:

```
/plugin marketplace add /Users/chunweiy/project/chun-claude
/plugin install chun-claude@chun-claude
```

(Or add it by its git remote once pushed.) After install, all thirteen skills appear in the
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

- **Codex** — symlinks each `skills/<name>/` into `~/.codex/skills/<name>` (the installer
  uses this default location). Per-skill rather than the whole directory, so Codex's bundled
  `~/.codex/skills/.system/` stays visible; a pre-existing real directory or symlink to another source is skipped
  with a warning. Only directories containing `SKILL.md` are installed.
- **pi** — rewrites `~/.pi/agent/settings.json` so its `skills` array points at this
  repo's `skills/` instead of recognized historical checkout or plugin-cache registrations (a fresh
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
scripts/               # validated pi registration helper
tests/                 # installer and Markdown recipe regressions
commands/
  anki-vocabulary.md   # Claude wrapper for one English word
  anki-phrase.md       # Claude wrapper for one English phrase
skills/
  create-slidev/
    SKILL.md
    references/        # content, layout, and verification
    assets/starter/    # light-theme Slidev starter
    scripts/           # Playwright layout audit
    agents/
  chun-markdown/
    SKILL.md
    references/        # detail docs loaded on demand
    assets/            # reusable fence parser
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
  complete-report/
    SKILL.md
    references/
    agents/
  explain-with-html/
    SKILL.md
    references/
    agents/
  explain-slides/
    SKILL.md
    agents/
  anki-card/
    SKILL.md
    references/
    agents/
  skill-test-runner/
    SKILL.md
    scripts/
    references/
    agents/
```

## Validation

Run the Python suites and dependency-free Markdown checks:

```bash
python3 skills/sync-obsidian-notes/scripts/test_sync_note.py
python3 -m unittest discover -s tests -p 'test_*.py'
python3 -m unittest discover -s skills/skill-test-runner/scripts -p 'test_*.py'
node --test tests/test_markdown_recipes.mjs
python3 -m unittest discover -s skills/slack-org-agenda/tests -p test_voice_org.py
```

Installer tests redirect a copied script to temporary configuration directories. They never
run against installed skills or live pi settings. Invalid pi settings are rejected before
registration changes. Cortex collection validation and export commands are described in the explainer references.

The optional renderer integration tests extract and execute the documented recipes. Supply a
Node dependency directory containing `react`, `react-dom`, `dompurify`, `jsdom`, `esbuild`,
`unified`, `remark-parse`, and `unist-util-visit`:

```bash
SKILL_RECIPE_NODE_MODULES=/absolute/path/to/node_modules node --test tests/test_markdown_rendering.mjs
```

Without that variable, these optional tests report a skip. They exercise heading position,
server rendering, SVG sanitization, and error fallback; they do not test Graphviz's own layout
engine or a complete host integration.
