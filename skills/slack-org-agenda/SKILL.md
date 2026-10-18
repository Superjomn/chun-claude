---
name: slack-org-agenda
description: Record, create, find, or update Org agenda tasks and projects from Chinese or English voice transcripts or text on a Mac. Use for “记到 agenda”, “添加 task/project”, “更新任务进展/状态”, “查一下 Org 任务”, or capture/update Org agenda requests. Reuse projects and TASK_IDs, run the user's org-capture for new tasks, and verify authorized writes. Not a Slack messaging service or automatic backlog planner.
---

# Org Agenda: Voice and Text

Turn speech or text into concise, meaningful Org work content. Support read-only
queries, new projects/tasks, progress notes, and explicit state updates. The current
adapter accesses Org/OneDrive files locally on a Mac.

## Rediscover the runtime in each new conversation

Read the [Mac workflow](references/mac-workflow.md), run `inspect --runtime` to confirm
the current Emacs server's agenda files, work inbox, and capture templates, then use
`inspect --query` to locate the project/task. Do not carry over paths, project
assignments, source message IDs, plans, or TASK_IDs from an earlier conversation.
Verified configuration examples do not replace discovery. If the Mac is unreachable,
report the work as pending; do not claim it was saved.

For “查一下／列出／找任务”, return relevant results read-only. Do not generate a write
plan, add IDs, or change states. Read specific entries when their body is needed;
avoid MCP read helpers that create IDs.

## Interpret and locate

- Preserve technical terms, negation, conditions, and uncertainty; remove verbal
  filler. Titles should name the action and object. Descriptions must reflect the
  user's meaning without inventing facts, owners, commitments, priorities, schedules,
  or deadlines. “Q4 列表” is a task object.
- Split explicit “一个 task……另一个 task……” requests into tasks. Put dependent steps
  for one item in a single task's `- [ ]` checklist. Append descriptive progress to
  the identified task, or to project context when only the project is identified.
- Search all current `org-agenda-files`; expand the scope when other file clues exist.
  Reuse projects and preserve their names. An exact title, an explicit tag, or a
  unique match after removing only the suffixes “支持／合作／项目” can establish identity.
  For multiple candidates, show the relevant titles/files and ask one targeted
  question. Do not choose the first match or create a duplicate project by default.
- Update existing tasks by TASK_ID when available. Check for an existing semantic
  match before creating a task under a different title. Change state only for an
  explicit instruction such as “做完了”; “快好了／应该能完成” remains descriptive.
  Resolve unclear references before writing.
- Interpret relative dates from the **original message timestamp** in the user's
  timezone. This user's verified timezone is `Asia/Shanghai`; honor an explicit
  alternative. Convert across UTC midnight before choosing the local date.
  “下周三” means Wednesday of the next local calendar week. Confirm a missing time
  anchor or genuine ambiguity, and show the absolute date in the receipt. Do not
  add a time or DEADLINE when no time was specified.

## Execute according to intent

1. “记到 agenda／添加／创建任务／更新” authorizes the clear request at hand. Generate
   an exact plan and apply it without another confirmation when unambiguous.
   For “先预览／看看格式／只是示例”, show the content only. For ambiguity, preview the
   determined portion and resolve the target before writing.
2. Save the original transcript and real message metadata in request JSON. For Slack,
   use the full workspace/channel/ts source ID and preserve the link and source time;
   unknown values are `null`. For ordinary Codex input, generate and retain one
   `codex:<UUID>` on first handling. Retries must reuse the request and source ID;
   do not change IDs to bypass deduplication.
3. Capture new tasks through the user's current `is` (Work Sub-task) template and
   actual ID hooks in an isolated copy, obtaining `ADDED-DATE`, `TASK_ID`, and
   `:@work:` without adding an ordinary `ID`. Apply the capture result stored in
   that exact plan without recapturing. The current template supports level-two
   tasks under level-one projects.
4. Update existing tasks in place using their original TASK_ID. Do not recapture,
   replace IDs, or invent creation dates. Keep titles, necessary descriptions, and
   checklists in the body, properties in drawers, and source transcripts, Slack
   identifiers, and audit JSON in separate storage.
5. Before applying, check file versions, unsaved/stale Emacs buffers, and locks.
   Persist the pending record and backup, then write and read back. Only
   `saved_verified` permits “已写入并核验”; give a concise receipt with project,
   action, date, and TASK_ID. `already_applied` means no new write this time;
   `preview` means unwritten. Queued, failed, or uncertain work is not saved.

Use `scripts/voice_org.py` for plans, apply, and verification. Do not substitute
ambiguous file+title writes, global saves, or direct overwrites. On conflict, preserve
the current data and original plan and follow the recovery guidance. Do not force-save
buffers, roll back automatically, or retry blindly. A task named “创建文档” is a TODO
to capture; it does not authorize creating the document itself.

## Usage and scope

- `用 $slack-org-agenda 在 Atlas 支持项目下记一条任务：梳理接口现状，下周三做。`
- `查一下 Org 里 Atlas 项目的未完成任务。`
- `Update TASK_ID <existing-id>: append this progress note; do not change its schedule.`

Natural language can trigger the skill, or invoke `$slack-org-agenda` explicitly.
The current installation is local to this Mac. Slack needs an existing channel that
delivers transcripts to the Mac task. This skill does not listen to or forward Slack,
send messages, or create reminders or automations. Local readback does not verify
OneDrive cloud sync. This implementation does not guarantee concurrent multi-device
editing or installation on other devices.

See the [Mac workflow](references/mac-workflow.md) for configuration examples,
interfaces, conflict recovery, and isolated tests.
