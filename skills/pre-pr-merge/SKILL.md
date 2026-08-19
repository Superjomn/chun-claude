---
name: pre-pr-merge
description: Run a repository's own verification suite, review, and doc sync, then push and open a GitHub pull request. Use for "ship this", "open a PR", pre-PR checks, or pre-merge gating on a branch. Stops at PR creation and reports the URL; merging stays a separate step the user approves.
---

# pre-pr-merge

An end-to-end ship workflow for a feature branch: verify with the repository's own
commands, review the change, sync documentation, push, and open a pull request. It
prescribes no language, framework, or command of its own — everything it runs is
discovered from the repository it is invoked in.

## Workflow

1. Read [`references/workflow.md`](references/workflow.md) (relative to this skill
   directory; the plugin runtime resolves the link).
2. Follow it in order. Every step is a gate: do not advance past a failing step.

This skill does **not** merge. It stops after the pull request exists, reports the URL,
and prints the merge command as an unexecuted follow-up for the user to run or approve.
