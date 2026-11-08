---
name: sync-obsidian-notes
description: Save or sync user-selected notes, conversation summaries, and Markdown files into a user-selected local Obsidian vault. Use for requests to add, export, or update notes in Obsidian; not for configuring Obsidian Sync, iCloud, or automatic background monitoring.
---

# Sync Obsidian Notes

Write selected notes into an existing vault on the computer that owns it. Keep personal
vault paths in private local configuration, never in the skill or repository.

## Select the vault

Use the user's explicit destination first. Otherwise resolve `OBSIDIAN_VAULT`, then
`${XDG_CONFIG_HOME:-$HOME/.config}/sync-obsidian-notes/config.json`. The private JSON
file contains one setting: `{"vault": "/absolute/path/to/your/vault"}`. `--config`
selects a different private JSON file; it does not override `--vault` or the environment.
Paths must be absolute; `~/` is supported. If none is configured, ask for the vault path.
Do not discover a destination by scanning unrelated folders or reading Obsidian settings.

When the user asks to remember the destination, save that JSON outside any repository
with owner-only access (directory mode 0700, file mode 0600). Preserve an existing
configuration unless the user asked to change it. Installation must not replace this file.

Treat “sync” as one-way publishing of the selected content into the vault, not a mirror or deletion pass. Any configured sync service, such as iCloud, handles propagation after local changes; a successful file write does not establish that another device has received it.

## Choose the note

- Use the content, source, title, and destination the user identified. If “sync my notes” leaves the source unclear, ask which notes rather than collecting unrelated material.
- Work on the computer that owns the vault. Do not create a lookalike vault in a cloud workspace or silently choose another destination.
- Confirm the vault is readable and inspect only the destination folder, relevant instructions, and any specific note being updated. If access is denied or an iCloud file is unavailable, stop the affected operation and report the actual error. Do not change privacy settings, download unrelated files, or recreate a missing vault.
- Prefer the user's requested folder or an observed convention. When none is specified, use a clear Markdown filename at the vault root. Do not invent an Inbox or impose a taxonomy. Ask only when plausible destinations would materially change the result.
- Preserve the language, meaning, YAML properties, tags, wikilinks, and embeds of existing notes. Summarize only when requested. Do not invent citations, metadata, or source URLs.
- Include only selected content. Resolve attachments and local links when they are part of the request; do not promise working embeds after copying Markdown alone. Never modify `.obsidian`, `.trash`, or unrelated notes.

## Create or repeat a sync

Use `scripts/sync_note.py` to preview and publish a UTF-8 Markdown file. It creates new notes, reports identical notes as unchanged, and refuses to overwrite a different existing file. It has no network dependencies and supports macOS/Linux with Python 3.

Resolve the helper relative to the loaded skill directory. For a standard Codex install:

```bash
SKILL_DIR="${CODEX_HOME:-$HOME/.codex}/skills/sync-obsidian-notes"
python3 "$SKILL_DIR/scripts/sync_note.py" --source "/path/to/note.md" --note "Note title.md"
```

The default is a dry run. It creates neither files nor directories. Read the JSON result before applying:

```bash
python3 "$SKILL_DIR/scripts/sync_note.py" --source "/path/to/note.md" --note "Note title.md" --apply
```

- Pass `--source -` to read the prepared Markdown from standard input, or prepare a temporary Markdown file when composing a note from chat.
- Pass a vault-relative path such as `Projects/Project note.md` only when that folder is appropriate. On apply, missing parent folders are created for the selected note.
- Use `--vault "/absolute/path/to/vault"` for an explicit destination or isolated test. Omit it to use the configured destination. Never substitute another vault after an access failure.
- Expect `would_create`, `created`, or `unchanged` on success. A `conflict` result exits with code 2; any blocked operation exits with code 1. Output contains paths and hashes, not the note body.
- Do not work around a conflict by overwriting the file or creating a duplicate with a suffix. Read the existing note to determine whether the user requested an update, a separate note, or an exact copy; ask if this remains ambiguous.

## Update an existing note

When the user requests an update, read the specific note immediately before editing. Preserve unrelated content and properties, make the smallest targeted edit, and reread the result. If the file has changed since inspection, reconcile the new version before applying anything. Do not use whole-file replacement merely to make the creation helper succeed. For a broad rewrite or an unclear conflict, show the proposed change and ask before replacing user-authored content.

For exact-copy imports, leave a different existing destination unchanged unless the user has explicitly approved replacing it. The bundled helper deliberately provides no force/overwrite option.

## Verify and report

The helper rereads every new file and verifies its SHA-256 against the source. For direct edits, check the relevant text and preserve all unrelated content. Report the relative note path and whether it was created, updated, unchanged, or blocked. Distinguish local completion from unverified iCloud propagation.

To check the helper without touching real notes, run:

```bash
python3 "$SKILL_DIR/scripts/test_sync_note.py"
```
