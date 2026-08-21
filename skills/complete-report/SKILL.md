---
name: complete-report
description: Complete Markdown or org-mode reports by scanning placeholder markers, proposing reviewed replacements, and filling approved content. Use when asked to complete a report, fill report placeholders, or invoke `$complete-report` or `/complete-report`.
---

# Complete Report — Fill `<<...>>` Placeholders

## Invocation and arguments

Use this skill when the user invokes `$complete-report` or `/complete-report`, or asks to
complete or fill placeholders in a report. The user may provide a file path as an argument. If
not provided, ask which file to process.

## Workflow

### Step 1 — Scan for placeholders

1. Read the target file.
2. Extract every `<<...>>` placeholder, which may span multiple lines. Record:
   - **Start line** and **end line** (range, e.g. `42–48`; for single-line placeholders, both are the same)
   - The full placeholder text including any embedded newlines
   - A short context snippet — the **first non-empty line** of the placeholder, truncated with `…` if longer than ~40 chars
3. Present a summary table to the user:

```
Found N placeholders in <file>:
| # | Lines  | Placeholder (first line)       | Context snippet          |
|---|--------|--------------------------------|--------------------------|
| 1 | 42–48  | <<Figure: data pipeline …>>    | "...as shown in <<Fig…"  |
| 2 |  87    | <<performance-numbers>>        | "The results: <<perf…"   |
```

4. If zero placeholders found, inform the user and stop.

### Step 2 — Propose replacements for review

Present a replacement plan before editing. For each placeholder, propose:

- **What to replace it with** — describe the content you will generate (a figure reference, a data table, prose, etc.)
- **What context you need** — which files/sections you will read to produce the replacement
- **Needs figure?** — yes/no, with a one-line rationale (e.g., "yes — data pipeline with 4 stages is clearer as a flowchart")
- **Needs math?** — yes/no, with a one-line rationale (e.g., "yes — loss function definition benefits from formal notation")
- **Confidence** — high (mechanical substitution), medium (needs inference), low (needs user input)

Group placeholders by section or type when it makes sense.

Mark any placeholder where you lack sufficient context as **needs-user-input** and ask a specific question.

Present the plan and wait for user feedback without modifying the file. The user may:

- Approve all
- Reject or skip specific items
- Modify the proposed replacement strategy
- Provide additional context for low-confidence items

Proceed with edits only after the user approves the relevant replacements.

### Step 3 — Execute replacements

For each approved placeholder (in document order, top to bottom):

1. Read a narrow window around the placeholder: **from `start_line - 20` to `end_line + 20`**, where `start_line`/`end_line` are the placeholder span boundaries from Step 1. This guarantees the full multi-line placeholder is in the read window. Do NOT re-read the full file.
2. Generate the replacement content based on the approved strategy.
3. Use the available precise editing capability to replace the placeholder text with the generated content. The text selected for replacement MUST be the full multi-line placeholder exactly as it appears in the file, including the `<<`, the `>>`, and every newline and leading-whitespace character in between. A partial or single-line match will fail to replace a multi-line placeholder correctly.
4. Record the item as done in the task checklist or equivalent progress tracker.

Important:

- Work top-to-bottom to avoid line-number drift affecting later edits.
- If a placeholder requires reading another file for context, read only the relevant section.
- Keep replacements stylistically consistent with the surrounding text.
- **Format-aware output**: If the target file is `.org`, generate replacement content using org-mode syntax (see Org-Mode Syntax Reference below). Otherwise use markdown.
- **Structure-aware output**: Follow the Content Structure Rules below when generating replacement content.
- **Figure-aware output**: Follow the "Figures and Diagrams" rules when generating visual content. Only include a diagram if the plan for this placeholder marked "Needs figure: yes" and the user approved it.
- **Math-aware output**: Follow the "Math Formulas" rules when generating quantitative content. Only include formal math if the plan for this placeholder marked "Needs math: yes" and the user approved it.
- **Code-aware output**: Follow the "Code Snippets" rules when the placeholder asks how something works in a codebase.

### Step 4 — Re-scan and report

After all approved replacements are done:

1. Re-read the file (full read is acceptable here since this is a checkpoint).
2. Check for any remaining `<<...>>` placeholders.
3. Report results:
   - If none remain: "All placeholders filled. Report is complete."
   - If some remain (skipped or new): list them and offer another round.

## Token Efficiency Rules

- **Initial scan**: read full file once, but only surface placeholder lines in output.
- **During execution**: read only +/- 20 lines around each placeholder. Never re-read the full file mid-execution.
- **Re-scan**: one full read at the end is acceptable.
- **Between invocations**: always re-scan from scratch (the user may have edited the file).

## Edge Cases

- **Multi-line placeholders**: a placeholder may span any number of lines. The opening `<<` and the *closest* subsequent `>>` define the span; everything between them (newlines included) is the placeholder content.
- **Whitespace preservation**: if `>>` appears on its own line after the description, the entire span — including that trailing newline-only line — is the placeholder.
- **No nested delimiters**: `<<` or `>>` cannot appear inside placeholder content; the non-greedy regex `[^<>]+?` enforces this.
- **Identical placeholders**: if the same placeholder text appears multiple times, list each occurrence separately with its own line range.
- **User rejects all**: exit gracefully, no edits made.

## Regex for Placeholder Detection

Use this pattern to find placeholders: `<<[^<>]+?>>`

This matches `<<` followed by one or more characters that are not `<` or `>` (non-greedy), followed by `>>`.

The pattern must be applied with multi-line / dot-all semantics so that the `[^<>]+?` body can match across newlines:

- **Host scanning capability**: enable multi-line and dot-all matching.
- **Python**: compile with `re.DOTALL`.
- **ripgrep CLI**: `-U --multiline-dotall`.

Why non-greedy: `+?` keeps each `<<` paired with its *closest* `>>`, even when several placeholders appear in one file. Without it, a greedy match would swallow everything between the first `<<` and the last `>>`.

Forbidding nested delimiters: the `[^<>]+?` character class already prevents `<<` or `>>` from appearing inside placeholder content.

### Multi-line example

```
<<Figure: training loop
showing forward pass, loss
computation, and backward pass>>
```

This is one placeholder spanning 3 lines; its content is the full inner text including the embedded newlines.

## Output Format Detection

Before generating any replacement content, detect the target file's format:

1. If the file path ends in `.org` → target format is **org-mode**.
2. Otherwise → target format is **markdown** (default).

The placeholder regex, scanning logic, replacement-review step, and conversation-facing output (summary tables, status messages) are format-independent and do not change.

## Org-Mode Syntax Reference

When the target format is org-mode, use these syntax rules instead of markdown equivalents:

| Element | Markdown | Org-mode |
|---|---|---|
| Heading 1 | `# Title` | `* Title` |
| Heading 2 | `## Title` | `** Title` |
| Heading 3 | `### Title` | `*** Title` |
| Bold | `**text**` | `*text*` |
| Italic | `*text*` | `/text/` |
| Code (inline) | `` `code` `` | `~code~` |
| Code block | ` ```lang ... ``` ` | `#+begin_src lang ... #+end_src` |
| Unordered list | `- item` | `- item` |
| Ordered list | `1. item` | `1. item` |
| Link | `[text](url)` | `[[url][text]]` |
| Image | `![alt](path)` | `[[path]]` |
| Table separator | (auto) | `\|---+---\|` (hline row) |
| Blockquote | `> text` | `#+begin_quote ... #+end_quote` |

Additional org-mode rules:

- **Heading depth**: match the nesting depth of surrounding headings. If the placeholder sits under a `***` heading, any sub-headings in the replacement must start at `****`.
- **Blank lines**: leave a blank line before and after `#+begin_…` / `#+end_…` blocks.
- **Tables**: every org table must have a header row, a separator hline (`|---+---|`), and data rows. Columns are `|`-delimited.
- **No HTML**: never emit raw HTML in org-mode replacements.

## Content Structure Rules

When generating replacement content for placeholders, follow these rules:

1. **Prefer structured lists over prose** — use bullet lists with bold key terms (e.g., `- **Concept**: explanation` in markdown, `- *Concept*: explanation` in org-mode) rather than dense paragraphs.
2. **When to use prose** — only when the placeholder explicitly calls for narrative text (e.g., `<<abstract>>`, `<<summary paragraph>>`, `<<introduction>>`).
3. **Consistent key structure** — each bullet should lead with a bold term followed by a colon, then the explanation.
4. **Brevity** — keep individual bullets to 1–2 sentences, but let the number of bullets grow to match the complexity of the topic. A simple definition may need 2 bullets; an architecture overview may need 8+ with sub-lists.
5. **Hierarchical structure** — use sub-headings, nested lists, and tables to organize complex content rather than flat bullet lists. Match heading depth to surrounding context.
6. **Tables for comparisons** — when the placeholder involves comparing items, options, metrics, or tradeoffs, use a markdown table (or org table in `.org` files) instead of listing each item as a separate bullet.
7. **Callouts for key takeaways** — use blockquotes (`>` in markdown, `#+begin_quote … #+end_quote` in org-mode) to highlight important notes, warnings, or takeaways that the reader must not miss.

## Figures and Diagrams

Include a diagram **only** when the content involves relationships, flows, architectures, or processes that are hard to convey in text alone.

### When to add a figure

- Data pipelines, ETL flows, or multi-stage processing
- State machines or lifecycle transitions
- Component interactions or system architecture
- Sequence flows (request/response, protocol handshakes)
- Dependency graphs or hierarchies

### When NOT to add a figure

- Simple lists of items or definitions
- Numeric results or single metrics
- Straightforward explanations that read clearly as text
- **Avoid overuse** — if text alone is clear, skip the diagram. A gratuitous diagram adds clutter, not clarity.

### How to render

- **Markdown files**: use Mermaid code blocks:
  ````
  ```mermaid
  flowchart LR
    A[Input] --> B[Process] --> C[Output]
  ```
  ````
- **Org-mode files**: use ASCII-art or text diagrams inside a `#+begin_example … #+end_example` block.

### Diagram types to prefer

| Concept type | Recommended diagram |
|---|---|
| Pipelines, workflows | `flowchart LR` or `flowchart TD` |
| Request/response, protocols | `sequenceDiagram` |
| System components | `block-beta` or `flowchart` |
| State transitions | `stateDiagram-v2` |

### Labeling

Every diagram **must** have a caption/title line immediately before it. In markdown, use a bold line (e.g., `**Figure: Component interaction**`). In org-mode, use `#+CAPTION:`.

## Code Snippets

When a placeholder asks how something works in a codebase, the snippets *are* the answer.

- **A snippet must carry the mechanism, not the entry point.** If the placeholder asks *how X works*, linking the caller that merely names X is a non-answer. Ask of every excerpt: "does this contain the line that *does* the thing?" If not, keep tracing.
- **Prefer several tight excerpts over one large one.** Trace the workflow end to end and emit one excerpt per step — typically 3–6 excerpts of **6–25 lines** each. Name the step in prose above each excerpt (e.g. *"where generation is aborted"*, *"where it resumes"*, *"where the effect is measured"*).
- **Checklist for a lifecycle/workflow question** — cover: the trigger, the state change (pause/abort/lock), the work performed while paused, the restore (resume/retry), and the observable (metric/log/return value).
- **Verify every line number against live source before writing it.** Never trust line numbers from memory, a sibling note, or a prior draft. Confirm the symbol still exists at the pinned commit — the file may have been refactored away.
- **Pin commits, not branches.** Keep each excerpt under ~60 lines (split noisy ranges into several tighter cards). Put the bare URL on its own blank-line-separated line so it renders as a snippet card, with the `path/to/file.py:LINE` citation in the prose above it:

  ```
  - **Where the abort lands** — the engine drops in-flight requests. See `path/to/file.py:867-891`.

    https://github.com/<org>/<repo>/blob/<commit-sha>/path/to/file.py#L867-L891
  ```

## Math Formulas

Include formal math notation **only** when it aids understanding of quantitative content.

### When to add math

- Equations, loss functions, optimization objectives
- Statistical formulas, probability expressions
- Metrics with precise mathematical definitions (precision, recall, F1, etc.)
- Any quantitative relationship that benefits from formal notation

### When NOT to add math

- When the concept is simple enough to express in words (e.g., "doubles the value", "sum of all elements")
- When the audience context suggests non-technical readers

### Syntax

| Context | Inline math | Display math |
|---|---|---|
| Markdown | `$...$` | `$$...$$` |
| Org-mode | `\(...\)` | `\[...\]` |

### Symbol table

After any non-trivial formula, include a "where:" list defining each symbol:

```
$$L = -\sum_{i=1}^{N} y_i \log(\hat{y}_i)$$

where:
- $N$ — number of samples
- $y_i$ — ground-truth label for sample $i$
- $\hat{y}_i$ — predicted probability for sample $i$
```
