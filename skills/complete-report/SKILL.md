---
name: complete-report
description: Fill actionable placeholders in Markdown or Org reports with source-backed content. Use when asked to complete a report or invoke `$complete-report` or `/complete-report`.
---

# Complete Report

Fill the requested report while preserving its format, surrounding style, and existing content.
Resolve the target from the request and workspace; ask only if the file is ambiguous.

Read [replacement workflow](references/workflow.md) to identify actionable markers and
replace each occurrence safely. Read [content formats](references/content-formats.md) when
adding Org syntax, figures, math, or source excerpts.

A request to fill the report authorizes supported replacements. Present proposals and wait
when the user requests review first; otherwise ask only for consequential missing information
and continue independent replacements. Never invent measurements or unsupported claims.

Report what was filled and which actionable placeholders remain, including unresolved questions.
