# Pre-PR Merge Workflow

Follow every step in order. Each step is a gate: do not advance while it is failing or
unresolved.

Discover build, test, lint, and type-check commands from repository sources such as
readmes, manifests, task runners, CI configuration, and neighboring tests. Do not
prescribe a language, framework, directory layout, or command that the repository did not
establish.

## Step 0 — Resolve the base branch and change set

Never assume the remote is named `origin` or the base branch is named `main`. Use this
hierarchy:

1. An explicit user-supplied base branch or range wins over any discovery.
2. Otherwise read the branch's tracking configuration. Treat `@{upstream}` as tracking
   metadata, not automatically as the integration base.
3. Prefer the tracked remote's locally recorded default branch. With no tracked remote,
   inspect the other configured remotes without assuming one is named `origin`.
4. A differently named upstream is the base only when repository metadata or disclosed user
   intent establishes it as the integration branch.

```bash
git status --short --branch
git branch --show-current
git rev-parse --symbolic-full-name '@{upstream}'
git config --get branch.<current-branch>.remote
git config --get branch.<current-branch>.merge
git symbolic-ref --quiet --short refs/remotes/<remote>/HEAD
```

The branch's `remote` and `merge` configuration reveals whether the upstream is merely this
branch's own remote mirror — current branch `feature/x` with merge ref `refs/heads/feature/x`
means `<remote>/feature/x` is a tracking mirror, not an integration base. Reject that
selection.

Check the local symbolic remote HEAD before considering `git remote show <remote>`, because
`git remote show` may contact the network. Use it only as a bounded fallback, and disclose
that local default-branch metadata was missing.

Then compute the range:

```bash
base=$(git merge-base HEAD <base-ref>)
git diff --name-only "$base"..HEAD
```

**Halt** if no base ref resolves — report the ambiguity instead of guessing. **Halt** if
`git status --short` is non-empty: uncommitted work would not reach the pull request. Ask
the user to commit, stash, or explicitly discard it.

Record three things for later steps: `<remote>`, `<base-ref>` (the remote-tracking form,
e.g. `origin/main`, used for git ref computations), and `<base-branch>` — the same ref with
the remote prefix stripped, e.g. `main`. Keep them distinct: `gh pr create --base` names a
branch **on the remote**, so passing `origin/main` there fails to resolve. Also record the
changed-file list.

## Step 1 — Full verification suite

There is no scoped or per-file selection of checks. Run everything the repository defines.

Discover commands from, in order of authority:

1. Repository instruction files — `README`, `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING`.
   Explicit instructions outrank anything inferred.
2. Manifests — `package.json` scripts, `pyproject.toml`, `Cargo.toml`, `go.mod`.
3. Task runners — `Makefile`, `justfile`, `Taskfile`.
4. CI workflows — `.github/workflows/`, or the equivalent CI configuration. CI is the
   authority on what "all checks" means; a command that gates CI belongs in this run.

Print the discovered list with its source before running anything, so the user can
interrupt and override:

```
Build:     <cmd>   (source: Makefile)
Test:      <cmd>   (source: package.json scripts.test)
Typecheck: <cmd>   (source: .github/workflows/ci.yml)
```

Run them in the order build → test → lint → typecheck. On failure, fix the cause and re-run
that command before advancing.

If a category has no command in this repository, say so plainly — do not invent one. If a
command exists but could not be run (needs network access, credentials, or hardware),
report it as **skipped**, never as passed.

## Step 2 — Review gate

Invoke the `review-changes` skill on the range resolved in Step 0.

Gate on that skill's own severity vocabulary:

- **HIGH** — blocks. Fix it, then re-run Steps 1 and 2 from the top.
- **MEDIUM** — blocks unless the user explicitly waives a specific named finding. Record
  each waiver, with the finding it applies to, in the Step 6 report.
- **LOW** — informational; report it, do not block on it.

`review-changes` is review-only by default. To act on findings: propose the fixes, get
approval, apply them, and re-review once.

## Step 3 — Documentation sync

Invoke the `update-design-index` skill. That skill's diff commands hardcode `origin/main`,
so on a repository whose remote or integration branch is named differently they fail with
`fatal: ambiguous argument 'origin/main...HEAD': unknown revision` — loudly, not silently.
Worse, where `origin/main` exists but is not this branch's base (a branch cut from a release
or maintenance line), it silently diffs against the wrong base and syncs the wrong scope.
It exposes no base-ref parameter, so instruct it explicitly to substitute the `<base-ref>`
resolved in Step 0 wherever its own workflow writes `origin/main`. Do not edit the sibling
skill to fix this; correct it at the call site.

Before it amends anything, re-check the push-safety guard:

```bash
git branch -r --contains HEAD   # non-empty ⇒ HEAD already pushed ⇒ do NOT amend, make a new commit
```

Doc sync runs *before* the push in Step 4 precisely so that amending is safe: on a first
run the branch has no remote counterpart yet, so the amend is local-only and the push that
follows never needs a force.

## Step 4 — Push

Push with the remote resolved in Step 0, not a literal `origin`:

```bash
git push -u <remote> HEAD
```

Step 3's guard exists so this push never needs a force: if HEAD was already pushed, doc sync
adds a commit instead of amending, and the plain push above suffices.

Force-pushing is therefore a **recovery path only** — reach for it if history was rewritten
against that guard's advice, and be aware it invalidates work a reviewer or CI may already
have consumed:

```bash
git push --force-with-lease <remote> HEAD
```

Never use plain `--force`.

## Step 5 — Create the pull request

Check for an existing pull request first and reuse it rather than opening a duplicate:

```bash
gh pr view --json url --jq .url || true
```

If this prints a URL, a pull request already exists: that PR is the result — skip to Step 6
and report it rather than opening a duplicate.

Exiting non-zero with `no pull requests found for branch` is the normal case and not a gate
failure — it means there is no pull request yet, so continue. Read the message rather than
the exit code alone: a different error (not authenticated, no remote repository configured)
is a real failure that `|| true` would otherwise hide.

```bash
gh pr create --fill --base <base-branch>
```

Note `<base-branch>`, the bare branch name from Step 0 — not the `<remote>/<branch>` form.

If `gh` fails with `Resource not accessible by personal access token`, the active `GH_TOKEN`
lacks `repo` scope. Retry once with it cleared so `gh` falls back to the stored credential:

```bash
GH_TOKEN="" gh pr create --fill --base <base-branch>
```

Only retry for that specific error. A failure naming an unresolvable base branch is a
Step 0 mistake, not an auth problem — re-derive `<base-branch>` instead of retrying.

If that also fails, run `gh auth status`, report which token is active and what scopes it
holds, and stop. Never fabricate or guess a pull request URL.

## Step 6 — Stop and report

Report, in this order:

1. The pull request URL.
2. The verification commands actually run, each with its outcome — passed, failed-then-fixed,
   or skipped with the reason. Name any category the repository has no command for.
3. Review findings grouped by severity, including every waived MEDIUM and who waived it.
4. Whether doc sync amended the last commit or added a new one, and what it changed. Step 3
   runs after the review gate, so its edits reach the pull request unreviewed — disclosing
   them here is what covers that gap.

Then stop. The merge is the user's call.

### Do not run — follow-up for the user to approve

```bash
gh pr merge --squash --delete-branch
```

This command is printed for the user to run or explicitly approve. Printing it is not
license to run it; do not execute it in this session unless the user asks for the merge as
a separate, new instruction.

## If a sibling skill is unavailable

`review-changes` and `update-design-index` ship in the same plugin, so this is the
exceptional path: if either is missing, do the equivalent work inline — review against the
same HIGH/MEDIUM/LOW rubric, or sync docs under the same push-safety guard — and disclose
the degradation in the Step 6 report. Never skip a gate silently.
