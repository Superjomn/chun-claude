# Mac workflow

Requires Python 3.9+, a Mac, and a reachable Emacs server. Uses only the Python
standard library and Emacs's built-in org/json. If `emacsclient` is not on PATH,
pass `--emacsclient "$HOME/.local/bin/emacsclient"` before the subcommand; use
`--socket NAME` for a nondefault server. Refuse writes when the server cannot be
checked. There is no switch to bypass buffer checks.

## Rediscover for every new task or conversation

```bash
skill_dir="$HOME/.codex/skills/slack-org-agenda"
python3 "$skill_dir/scripts/voice_org.py" inspect --runtime
```

Returns current agenda paths, `work_inbox`, capture template keys/names/types,
TODO keywords, and the audit directory without opening or modifying Org files.
New projects default to the runtime `chun-work-inbox-path`; if absent, provide
`create_in` explicitly. Do not fall back to a file remembered from a previous
conversation. Locate existing projects from current search results.

Previously verified local configuration examples, **not universal defaults**:
the work file was `~/OneDrive/org-roam/20241027152311-work_agenda.org`, physically
under `~/Library/CloudStorage/OneDrive-Personal/org-roam`. The `is` Work Sub-task
template was plain and generated `ADDED-DATE`/`TASK_ID`; two finalize ID hooks came
from chun-agenda/chun-dashboard. Requery the actual template/hooks for every apply;
do not depend on conversation history. Inspect template changes before proceeding.

The model handling the request resolves relative dates from the source timestamp
to explicit ISO dates in the request. Use the verified `Asia/Shanghai` timezone
and convert to the local calendar date first; do not replace the source time with
the system's UTC “today”. At source time `2026-10-18T16:30:00Z`, the local date is
Monday, October 19, so “下周三” is October 28. Without a specified time, write only
an all-day SCHEDULED date. If the current message has no timestamp metadata, the
actual receipt time may be used as an explicitly disclosed interpretation anchor.
Confirm any remaining date ambiguity.

## Read-only discovery

```bash
skill_dir="$HOME/.codex/skills/slack-org-agenda"
python3 "$skill_dir/scripts/voice_org.py" inspect --query 'Atlas'
```

Without `--file`, search every agenda file registered in Emacs. Repeat
`--file /absolute/file.org` to specify the full scope explicitly; include any other
relevant Org files along with the existing agenda. `--query` filters returned
titles without narrowing file checks. Read specific file sections for original
descriptions; do not use read interfaces that create Org IDs.

## Requests and plans

Codex interprets the transcript and builds the request. The script handles target
resolution, capture, commit, and verification; it contains no language model.

```json
{
  "source": {
    "id": "slack:T_REAL:C_REAL:1234567890.123456",
    "reference": null,
    "time": null,
    "text": "这里必须是原始转写，不能放整理后的摘要"
  },
  "project": {"query": "Atlas NPU 支持", "create_if_missing": true},
  "actions": [
    {"op": "add_task", "title": "梳理现状", "description": "仅补充原话中的范围和条件。"},
    {"op": "append", "target": {"task_id": "xxxxxxxx-xxx"}, "text": "原话中的进展。"},
    {"op": "set_state", "target": {"task_id": "xxxxxxxx-xxx"}, "state": "DONE"}
  ]
}
```

This illustrates the schema. Do not apply placeholders to real files. Select only
the actions actually requested:

- `add_task`: add a TODO. An existing same-title task prevents duplication; first
  determine whether to append or create a distinct task. For multiple steps, use
  `checklist: ["核对接口现状", "记录核对结果"]` to generate two unchecked items.
  Do not expand dependent steps into separate tasks. Only an explicit schedule
  request permits `scheduled: {"date": "2026-10-19", "timezone": "Asia/Shanghai"}`,
  written as `SCHEDULED: <2026-10-19 Mon>`. Do not add a time or DEADLINE.
  This interface supports explicit all-day dates only.
- `append`: with `target`, append to the task description; without it, append to
  project context.
- `set_state`: requires an identified task and the user's requested state.
  Do not automatically add CLOSED dates, schedules, or commitments.
- For an existing task without TASK_ID, use exact `target.title`. Duplicate titles
  are refused; never update the first match. Preserve and support legacy TASK_IDs
  in full UUID form as well.
- After the user resolves project ambiguity, use
  `project.select: {"file": "/absolute/file.org", "line": 42}` for the heading just
  read. Full-file version checks prevent writing to a shifted line.
- Set `create_if_missing` only when this request intends to add a project/task.
  For a description-only update whose project is missing, locate it first.
  Use `create_in` to select an existing Org file included in the search scope.

`source.id` must identify the original message stably; do not derive it solely
from transcript text because different messages can say the same thing. Preserve
the original text, link, and source time; do not fill an unknown source time with
today. A plan's `captured_at` is the local processing time, separate from source
time. Edited Slack content under the same ID is refused and requires explicit
handling of the edited version. An already-applied source is not added again,
even if a retry produces a different summary.

```bash
python3 "$skill_dir/scripts/voice_org.py" preview --request /absolute/request.json --plan /absolute/plan.json
```

Save requests with mode 0600 as well. A plan contains the source text, scope
snapshots, exact capture output, diff, effects, and `plan_id`. Plans are created
with mode 0600 and cannot overwrite an existing file. Show the user only changes
from this request. Internal JSON and the full diff remain available for review;
do not dump them into Slack.

With explicit write authorization and an unambiguous preview:

```bash
python3 "$skill_dir/scripts/voice_org.py" apply --plan /absolute/plan.json --confirm-plan-id ACTUAL_PLAN_ID
python3 "$skill_dir/scripts/voice_org.py" verify --plan /absolute/plan.json
```

`--confirm-plan-id` mechanically checks the exact plan. It neither substitutes
for user authorization nor requires another confirmation round. Apply changes
only the file containing the selected project. This version supports one project
per source message. For multiple projects, first establish the processing scope;
do not add suffixes to one source ID to bypass deduplication or describe partial
success as the whole batch being saved.

## Conflicts, backups, and receipts

- For new tasks, export the current `is` template and actual definitions of the
  two ID hooks read-only. In a separate `emacs --batch -Q` process, run
  `org-capture` and finalize on a complete temporary copy. Reuse `%U`, `:@work:`,
  `ADDED-DATE`, and `TASK_ID`; do not use MCP auto-id or create an ordinary `ID`.
  Exclude UI, frame, and org-roam hooks from the temporary process. Leave global
  templates and target selectors unchanged; override the target only for this
  staging operation's identified project. Currently only the verified `is` plain
  template and two ID hooks are accepted. Refuse changed template structures or
  hook lists and inspect the configuration first. Store the staged IDs/dates in
  the plan; apply does not capture again, so retries do not allocate new IDs.
- Preview and apply check every buffer visiting an in-scope file, including
  indirect buffers, path aliases, modified/stale flags, and Org locks. Check only
  the configured Emacs server. In multi-instance environments, consolidate the
  relevant files in that server before proceeding; do not edit them concurrently
  in an unchecked instance.
- Python checks file hash, inode, mtime, and size. In one evaluation, Emacs checks
  buffers and scope versions, acquires an exclusive adapter lock, writes a staged
  copy, backs up the original, rechecks, and atomically renames. Keep the adjacent
  `.原文件名.voice-org-随机串.bak`; the receipt returns the actual path.
  Users can remove backups manually later.
- A server's event loop prevents Emacs edits between the check and rename.
  OneDrive and other external programs may not honor this lock. Earlier version
  changes cause refusal and post-write changes fail verification, but macOS
  NSFileCoordinator and cross-device transactions are not implemented. Avoid
  concurrent edits on other devices. Verification covers the local file only;
  do not claim OneDrive cloud sync.
- On failure, preserve current contents; do not restore a backup automatically.
  For `uncertain_outcome` or `pending_audit`, retain the original plan and resume
  checking with the same `apply --plan ... --confirm-plan-id ...`. Do not
  recapture or change the source ID.
- After success, refresh previously clean target buffers without saving unrelated
  buffers. Report refresh warnings separately. Only `saved_verified` permits a
  saved claim. An already-applied receipt does not guarantee that another editor
  has not changed the task since.
- Store source records under `~/.local/state/slack-org-agenda/` (directories 0700,
  files 0600), without audit JSON in the body. Set `--audit-dir PATH` before the
  subcommand to choose a private directory. Preview, apply, and retries must use
  the same directory; do not delete or switch it to bypass deduplication.
  Index records by a hash of the full source.id and retain the original metadata.
- Persist a `.before.org` original-content backup and a `prepared` record before
  atomically replacing Org; mark `committed` after readback verification. After
  interruption, the original plan can resume if the before-version still matches,
  or finish audit verification if the after-version already matches. Stop if
  neither matches; do not add tasks again. The audit index prevents recreating a
  processed message after its task has been archived.
- Legacy inline `voice-org-event` records remain deduplication evidence. Migrate
  only the corresponding block after the user authorizes cleanup.
  `preview-cleanup` plans migration for one source message and one TASK_ID,
  preserving the original comment in the separate audit record. Do not
  recapture, invent ADDED-DATE, or remove unrelated comments. This maintenance
  command handles only the explicitly specified message and existing task; it
  does not clean other records automatically.
- Support UTF-8 Org headings, properties, and common blocks/drawers. Refuse
  unclosed blocks/drawers or duplicate IDs. Do not repair complex structures by
  reserializing all of Org. Preserve unrelated bytes and do not migrate IDs
  across the whole collection.

## Isolated tests

Python tests use temporary directories and storage doubles. Emacs tests use
real, separate batch Emacs processes and temporary Org files. The end-to-end
test exports the running user's actual template/hooks read-only; all capture
and writes occur on temporary copies, leaving the live agenda untouched:

```bash
python3 -m unittest discover -s "$skill_dir/tests" -p 'test_*.py' -v
emacs --batch -Q -l "$skill_dir/tests/test_emacs_bridge.el" -f ert-run-tests-batch-and-exit
VOICE_ORG_RUN_MAC_INTEGRATION=1 python3 -m unittest discover -s "$skill_dir/tests" -p test_mac_adapter.py -v
```

Runnable two-task preview using the skill's fixture files read-only; use a new
plan path each time:

```bash
fixture_plan="$(mktemp -d)/two-tasks.plan.json"
python3 "$skill_dir/scripts/voice_org.py" preview \
  --request "$skill_dir/tests/fixtures/two-tasks.request.json" \
  --file "$skill_dir/tests/fixtures/agenda.org" \
  --file "$skill_dir/tests/fixtures/other.org" \
  --plan "$fixture_plan"
```

Expect reuse of `Atlas NPU 合作` and new tasks `梳理现状` and
`梳理 Q4 任务列表`. Do not apply this fixture plan. To rehearse a real storage
commit, copy fixtures to a temporary directory and start a separate Emacs server
registered only with those copies. Select it with `--socket`, then generate
and apply a new plan against the copies.

## Future adapter boundary

`Storage.inspect(files)` supplies agenda paths, TODO keywords, and buffer state.
`Storage.snapshot(file)` supplies raw bytes and version tokens.
`Storage.capture(text, project_id, title)` returns capture output from the actual
template/hooks on an isolated copy.
`Storage.commit(expected, target, bytes)` must enforce version preconditions,
backups, and verifiable outcomes.

Interpretation, Org changes, and source message identity are separate from
storage. A future cloud adapter must replace path/snapshot access and conditional
commit semantics; do not treat OneDrive as an unconditional upload/overwrite
interface. Current selectors use a local file view. A cloud adapter must also map
remote identifiers/ETags to snapshots, conditional commits, and corresponding
path selectors. This version implements no OAuth, credentials, or cloud writes.
