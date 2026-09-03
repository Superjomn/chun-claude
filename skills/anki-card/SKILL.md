---
name: anki-card
description: Create copy-ready Anki cards as valid Emacs Org-mode text. Use when turning English vocabulary, phrases, or other study material into Org headings for an Anki workflow; not for editing an Anki database or exporting decks.
---

# Anki Card

Create one concise, accurate card for one study item. Treat the requested card family and
subtype as routing information, then read only the matching reference:

- For English vocabulary or phrases, read
  [references/english-learning.md](references/english-learning.md).
- Add future card families as separate reference files and link them here. Do not invent a
  format for a family that has no reference yet.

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
- Do not browse merely to generate a card. If a requested item is too uncertain to handle
  accurately, ask for context instead of fabricating details.
