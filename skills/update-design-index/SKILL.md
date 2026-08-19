---
name: update-design-index
description: Keep a project's design docs and design index in sync before pushing or opening a PR. Use for requests like pre-upload / doc sync before push or PR, "keep the design index up to date", "initialize design docs for a project", or "update CLAUDE/README/design docs after structural changes". Self-bootstraps a design/ index and starter docs when missing.
---

# update-design-index

A portable documentation-sync skill. Its keypoint: maintain a `design/` reference index
that always reflects the project's latest design, so an AI agent can load project context
quickly. Beyond syncing, it self-bootstraps — it creates the `design/` scaffolding and a
`CLAUDE.md` pointer when they are missing, so it works on a brand-new project too.

## Workflow

1. Read `references/workflow.md` (relative to this skill directory; the plugin runtime
   resolves the link).
2. Follow that workflow exactly.

Unlike a repo-specific sync skill, do **not** bail out if the project has no design docs
yet — the workflow's Step 0 bootstraps them.
