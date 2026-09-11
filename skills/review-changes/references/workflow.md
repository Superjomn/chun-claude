# Change Review Workflow

Use the steps relevant to the requested review. Keep review read-only unless fixes are requested.

## 1. Resolve the target and comparison base

Use this base-selection hierarchy for a branch review:

1. Use an explicit user-supplied commit, range, or base branch. Explicit intent overrides
   automatic discovery; preserve an explicit range's semantics.
2. Otherwise identify the current branch and its tracking configuration. Treat
   `@{upstream}` as tracking metadata, not automatically as the integration base.
3. Prefer the tracked remote's locally recorded default branch as the automatic integration
   base. If there is no tracked remote, inspect other configured remotes without assuming
   one is named `origin`.
4. A differently named upstream may be the base only when repository metadata or disclosed
   user intent establishes it as the integration branch. Otherwise prefer the remote default
   and report the ambiguity.

Discover this information offline first and tolerate each ref being absent. These commands
are examples; use only those that fit the repository:

```bash
git status --short --branch
git branch --show-current
git rev-parse --symbolic-full-name '@{upstream}'
git config --get branch.<current-branch>.remote
git config --get branch.<current-branch>.merge
git symbolic-ref --quiet --short refs/remotes/<remote>/HEAD
```

The branch's `remote` and `merge` configuration identifies whether its upstream is merely a
remote mirror of the current branch. For example, current branch `feature/review`, remote
`origin`, and merge ref `refs/heads/feature/review` means `origin/feature/review` is the
feature's tracking mirror, not an integration base. Never select that upstream automatically.

Check the local symbolic remote HEAD before considering `git remote show <remote>`, because
`git remote show` may contact the network. Use the latter only as a bounded fallback when
network access is appropriate, and disclose that local default-branch metadata was missing.
Do not fetch or mutate remote metadata merely to choose a review base.

Before computing a branch diff, verify that an automatically selected `<base-ref>` is not
the current branch's remote mirror. Resolve the ref and confirm that the selection came from
the remote default, supported integration metadata, or explicit user intent. Then compute
the merge base and review branch commits from that point:

```bash
base=$(git merge-base HEAD <base-ref>)
git diff "$base"..HEAD
```

The report must name `<base-ref>`, explain why it was selected, and disclose ambiguity or
missing metadata. If neither a supported integration upstream nor a remote default is
usable, do not guess. Review the available staged, unstaged, untracked, or explicitly
identified changes and state that committed branch changes could not be compared to an
integration base.

For a general current-state or branch review, also include staged, unstaged, and untracked
work. For an explicitly selected commit, range, or change category, inspect other state only
as context and report findings within the selected scope:

```bash
git diff --cached
git diff
git ls-files --others --exclude-standard
```

For an explicit single commit, inspect its parent-aware patch (including root commits). If
no usable history or base exists, review the available files or change set and state that
committed-change or merge-base comparison was unavailable.

## 2. Inventory the complete change

Inventory all changes within the resolved scope. Choose relevant commands; do not repeat
identical diff reads from target discovery:

```bash
git status --short
git diff --name-status <resolved-range>
git diff --stat <resolved-range>
git diff <resolved-range>
git diff --cached --name-status
git diff --cached --stat
git diff --cached
git diff --name-status
git diff --stat
git diff
git ls-files --others --exclude-standard
```

Read relevant untracked files directly because ordinary diff commands omit them. Interpret
rename and copy status, inspect deletion context from the old side, and identify binary or
generated files that cannot be meaningfully line-reviewed. Treat submodule pointer changes
as dependency changes and inspect their recorded commit when possible. For very large
diffs, summarize and partition by coherent subsystem or risk while maintaining one complete
changed-file inventory. State any size, binary, generated-file, or access limitation.

## 3. Recover intent and repository rules

Read the user's request, issue, or specification when available. Find and read applicable
repository instructions such as root and nested `AGENTS.md`, `CLAUDE.md`, or equivalent
instruction files. Read only architecture, design, API, migration, and operational docs
relevant to changed areas.

Discover build, test, lint, and type-check commands from repository sources such as readmes,
manifests, task runners, CI configuration, and neighboring tests. Do not prescribe a
language, framework, directory layout, or command that the repository did not establish.

## 4. Build risk-based scopes

Always review functional correctness and regressions. Add focused scopes only when the
change warrants them:

- security, privacy, authorization, and trust boundaries;
- persistence, schemas, migrations, transactions, retries, and concurrency;
- public APIs, protocols, command-line behavior, configuration, and compatibility;
- lifecycle, cleanup, error handling, performance, and bounded resource use;
- UI behavior, accessibility, responsive interaction, and user-visible states;
- tests and verification for changed behavior and edge cases.

Use one reviewer for a small cohesive change. For a large or cross-cutting change, split
independent reviewers by subsystem or risk domain, not mechanically by file, and add a
cross-cutting integration pass. Keep tightly coupled code and contracts in the same scope.

## 5. Dispatch fresh-context review

When an independent agent is available, give it the resolved range and working-tree state,
the full changed-file inventory, relevant instructions and specifications, and
`rubric.md`. Let it inspect full files, callers, callees, sibling patterns, tests, and
history as needed instead of judging isolated hunks. Pass paths and ranges rather than
embedding an arbitrarily large patch.

If you received such an independent-review prompt and were not given the implementation
conversation or an expected verdict, you are already the fresh-context reviewer. Perform
the review directly; do not recursively dispatch another reviewer or report separation as
unavailable.

Do not include the implementation conversation, implementation rationale that is not an
authoritative requirement, prior suspected defects, desired findings, or an expected
verdict.

Use this prompt shape:

```text
You are an independent code reviewer. Review only; do not modify files.

Repository: <path>
Review target: <commit, range, or resolved base...HEAD>
Additional current changes: <staged/unstaged/untracked inventory or "none">
Changed files: <complete inventory>
Authoritative context: <request/spec and applicable instruction/doc paths>
Rubric: <path to references/rubric.md>

Inspect the actual repository, full changed files, relevant call paths, sibling patterns,
and tests. Report only introduced or exposed issues with concrete evidence. For each
finding provide category, HIGH/MEDIUM/LOW severity, current file:line, failure scenario,
impact, and the smallest reasonable fix. If no findings are supported, say so plainly.
List checks actually run and residual verification gaps.
```

If no independent reviewer is available, perform the same process yourself and disclose
that fresh-context separation was unavailable.

## 6. Validate candidate findings

The primary agent must reopen every cited location in the current working tree and trace
the relevant caller, callee, contract, configuration, or test. Confirm that the issue is
present in the reviewed change, update stale line numbers, remove duplicates, and reject
speculative or style-only claims without concrete impact. Distinguish a proven defect from
an explicit uncertainty or unverified risk.

Run targeted read-only checks or tests when safe and useful. Prefer the smallest command
that exercises the claimed failure. Do not alter snapshots, fixtures, generated files, or
the user's working tree as a side effect; skip a command when its mutation behavior is not
safe. Never claim that a command or manual check ran when it did not.

## 7. Report

Lead with actionable findings sorted HIGH, MEDIUM, then LOW. For each finding include:

- category and severity;
- precise `file:line` in the current tree;
- evidence and a concrete failure mode;
- user or system impact;
- the smallest reasonable remediation.

After findings, list assumptions, unreviewed areas or residual verification gaps, and tests
or checks actually run. If there are no findings, say so plainly before stating residual
gaps. Do not bury findings in a general summary.

## 8. Optional fix loop

Enter this step only when the user explicitly authorizes fixes. Fix accepted findings with
no unrelated edits, run relevant checks, then request one fresh review of the resulting
diff. Report unresolved findings instead of repeatedly editing or hiding them.
