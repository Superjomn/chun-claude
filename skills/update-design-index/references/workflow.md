# update-design-index Workflow

Generic, portable documentation sync. Keeps a project's `design/` index and docs current
so an AI agent can load context fast, and bootstraps that scaffolding when it is missing.

Your auto-memory (loaded automatically at conversation start) may contain iteration notes
from previous runs. Apply any learned rules before proceeding.

## Step 0 — Bootstrap scaffolding (idempotent, runs every invocation)

This step is safe to run every time; it only creates what is missing.

### 0a. Ensure the `design/` index and starter docs exist

Fill in whichever index and starter docs are missing — this works whether `design/` is
absent entirely or exists but is incomplete (e.g. ad-hoc notes or a half-finished prior
run). Guard per file: create what is missing, leave what exists untouched.

If any target file below is missing, scan the project first — the scan output is what
populates the new docs (adapt to the project):

```bash
git ls-files | head -200        # tracked files
ls -a                           # root layout
```

Also read root manifest/config files (`package.json`, `pyproject.toml`, `Cargo.toml`,
`go.mod`, `pom.xml`, etc.) and identify entry points to infer the tech stack and main
subsystems. Skip the scan entirely if all three docs already exist.

Then, for each file, if it is missing create it from the scan; if it already exists, leave
it untouched:

- `design/README.md` — the index table, the fast-loading entry point.
- `design/project-structure.md` — the file tree + naming/layout conventions.
- `design/architecture.md` — tech stack + main components/subsystems inferred from the scan.

For each starter doc you just created, add an index row for it if the index does not
already list it (don't duplicate existing rows).

**`design/README.md` template:**

```markdown
# Design Docs

Index of this project's design documentation. Read only what's relevant to your task.
Run the `update-design-index` skill before pushing to keep this current.

| File | Contents |
| --- | --- |
| [`project-structure.md`](project-structure.md) | File tree and layout conventions |
| [`architecture.md`](architecture.md) | Tech stack and main components/subsystems |
```

Keep starter docs short and accurate — a wrong doc is worse than a thin one. Note anything
uncertain rather than guessing.

### 0b. Ensure `CLAUDE.md` points to the index

The pointer section:

```markdown
## Architecture & Design Docs

See [`design/README.md`](design/README.md) for the design doc index. Read only what's
relevant to your task. Run the `update-design-index` skill before pushing to keep it current.
```

- If `CLAUDE.md` exists and already references `design/README.md`, do nothing (idempotent).
- If `CLAUDE.md` exists but has no such reference, append the section.
- If `CLAUDE.md` does not exist, create it containing that section.

## Step 1 — Identify what changed

Run `git diff origin/main...HEAD --stat` for a file-level summary, then
`git diff origin/main...HEAD` for the full diff. Focus on **structural** changes:

- New/renamed/deleted files or directories
- New modules, services, or components
- API / schema / config / environment-variable changes
- New dependencies or conventions

Skip non-structural changes (internal bug fixes, small logic tweaks, styling, test-only
changes). If the diff contains only non-structural changes, report `docs already up to
date` and skip to Step 5.

Important:

- If changes are not committed yet, `git diff origin/main...HEAD` shows nothing. Use
  `git diff origin/main` instead to diff the working tree against main.

## Step 2 — Read current documentation

- `CLAUDE.md`
- `design/README.md` (index — scan to decide which design docs are relevant to the diff)
- Only the design files affected by the diff
- `design/project-structure.md`
- `README.md`

No hardcoded filenames beyond the always-present index + `project-structure.md`.

## Step 3 — Update affected sections + keep the index current (the keypoint)

- Update only the design docs affected by the structural diff. Do not rewrite unchanged
  content.
- For a genuinely new subsystem with no home doc, create `design/<name>.md` and add it to
  the index.
- Update `design/README.md` so it reflects the latest design — add/remove/rename rows.
  Keep it concise so it stays a fast context-loading entry point.
- Update `design/project-structure.md`: fix the tree for added/removed/renamed files and
  update conventions if they changed.
- Update `README.md` sections that structural changes affect (tech stack, project
  structure, API overview, configuration).

## Step 4 — Writing style rules

- Match existing style: concise, technical, bullet-heavy.
- Never change section headings or overall document structure.
- When adding content, follow the pattern of adjacent sections.
- Keep code blocks and schemas accurate.
- Use backticks for file paths, function names, config values, and commands.

## Step 5 — Commit (amend)

Stage the doc files and amend the previous commit:

```bash
git add CLAUDE.md design/ README.md
git commit --amend --no-edit
```

**Safety guard — do not rewrite pushed history.** Before amending, check whether `HEAD` is
already on a remote branch:

```bash
git branch -r --contains HEAD
```

If that output is non-empty, `HEAD` has been pushed. Do **not** amend. Warn the user and
make a **new** commit instead:

```bash
git add CLAUDE.md design/ README.md
git commit -m "docs: sync design docs"
```

## Step 6 — Update auto-memory

Record only noteworthy lessons from the run:

- mistakes made or nearly made
- non-obvious dependencies between files or sections
- environment or tooling quirks
- edge cases that required special handling
- decisions and rationale

Do not record routine success, facts already captured in docs, temporary session context,
or speculation.
