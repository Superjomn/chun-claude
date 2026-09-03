---
description: Create a copy-ready Org-mode Anki card for one English word
argument-hint: <word>
---

Create one English vocabulary card for the single word in `$ARGUMENTS`.

Follow these shared and English-specific instructions:

@${CLAUDE_PLUGIN_ROOT}/skills/anki-card/SKILL.md
@${CLAUDE_PLUGIN_ROOT}/skills/anki-card/references/english-learning.md

Use the Vocabulary mode. On success, return only the copyable `org` code block required by
the skill. If the argument is empty or requests multiple cards, ask for exactly one word.
