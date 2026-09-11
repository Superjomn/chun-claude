---
name: anki-card
description: Create copy-ready Anki cards as valid Emacs Org-mode text. Use when turning one English word or phrase into Org headings for an Anki workflow; not for editing an Anki database or exporting decks.
---

# Anki Card

Create one concise card for one English word or phrase. Read
[English-learning formats](references/english-learning.md) and select the matching template.

## Shared output contract

- Accept exactly one item. If the input is empty or clearly requests multiple cards, ask
  the user for one item and do not emit a partial card.
- On success, return exactly one code block labelled `org`, with no prose before or after
  it. The code block is only a copy container; its payload must be ready to paste directly
  into an `.org` file.
- Use valid Org headings, tags, emphasis, and list indentation. Do not put Markdown
  headings, Markdown emphasis, Markdown links, backticks, or fence markers in the payload.
- Prefer the primary learner-relevant meaning when an item is ambiguous. Keep the card
  compact and do not add fields outside the selected reference template.
- Use reliable sources or ask for context when a term is uncertain; do not fabricate details.
