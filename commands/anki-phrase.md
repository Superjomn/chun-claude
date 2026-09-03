---
description: Create a copy-ready Org-mode Anki card for one English phrase
argument-hint: <phrase>
---

Create one English phrase card for the single phrase in `$ARGUMENTS`.

Follow these shared and English-specific instructions:

@${CLAUDE_PLUGIN_ROOT}/skills/anki-card/SKILL.md
@${CLAUDE_PLUGIN_ROOT}/skills/anki-card/references/english-learning.md

Use the Phrase mode. Treat the complete argument text as one phrase unless it clearly asks
for multiple cards. On success, return only the copyable `org` code block required by the
skill. If the argument is empty or requests multiple cards, ask for exactly one phrase.
