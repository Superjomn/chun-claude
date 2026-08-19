---
name: review-changes
description: Review code, diffs, and Git changes with fresh-context, evidence-backed findings. Use for code review, change review, pre-commit or pre-PR review, regression/security/test-gap checks, or requests to inspect a branch, commit, commit range, staged changes, unstaged changes, untracked files, or the working tree.
---

# review-changes

Review Git changes without modifying them. When independent agents are available, use a
fresh reviewer so the evaluator is separate from the implementer. Give that reviewer the
task and repository context plus access to the actual change, but do not reveal the
implementation discussion, prior conclusions, or an expected verdict.

Before reviewing, read both reference files completely:

1. [`references/workflow.md`](references/workflow.md) for target discovery, context
   gathering, independent review, validation, and reporting.
2. [`references/rubric.md`](references/rubric.md) for impact-based severity, relevant
   review categories, and false-positive controls.

Report findings first, ordered by severity. Every finding must include a precise location,
concrete evidence or failure scenario, impact, and focused remediation. Do not invent
findings to fill a report. State residual test or verification gaps when they matter,
including when no findings remain.

Review only by default. Apply fixes and re-review only when the user explicitly asks for
fixes.
