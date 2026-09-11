# Placeholder replacement

## Identify the intended markers

Read the report and enough surrounding context to determine its placeholder convention.
`<<...>>` is a candidate syntax, not proof that text should be replaced. In Org, `<<name>>`
can be an ordinary link target and `<<<name>>>` a radio target; preserve these unless the
request or surrounding text identifies them as tasks. Preserve literal examples in fenced
code, inline code, Org source/example blocks, and quoted syntax demonstrations unless the
user explicitly asks to edit them. If meaning remains ambiguous, leave that occurrence and
ask a focused question.

For simple non-nested markers, `(?<!<)<<([^<>]+)>>(?!>)` finds single- and multi-line
candidates, excluding triple-angle targets. The negated character class already matches
newlines; Python does not need DOTALL. With ripgrep use `-U` to allow multi-line matches.
Greediness does not bridge separate markers because the body excludes angle brackets.
This is only a candidate scanner: use document structure and intent to filter results.
Empty, nested, or malformed markers need inspection, not automatic substitution.

Record each actionable occurrence's exact text, current span, and surrounding context.
Treat identical text at different locations as separate items. Briefly surface unresolved
items; a detailed per-marker table is useful only when the user needs to review selections.
If none are actionable, say so and leave the file unchanged.

## Produce and apply content

Gather sources before proposing or writing a replacement. Match the report's prose, heading
levels, and technical depth. If review was requested, present concrete proposed content and
wait for approval of those items. Reuse existing approvals; ask again only if a material
change exceeds them. Continue supported independent items when another lacks information.

Apply non-overlapping replacements from the end of the original document toward the start,
verifying each exact span against the source. Alternatively re-scan and uniquely locate each
occurrence after every edit. Never use stale line numbers or a global replacement for
identical markers. If the document changed externally, refresh the scan before writing.
Read as much context as correctness requires; a fixed line window is not a correctness rule.

Re-scan the result using the same format-aware classification. Check surrounding syntax,
links, and generated content. Report remaining actionable markers separately from preserved
Org targets and literal examples. Do not call a report complete while required data is missing.
