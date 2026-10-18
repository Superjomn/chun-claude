---
name: slack-org-agenda
description: Record, create, find, or update Org agenda tasks and projects from Chinese or English voice transcripts or text on a Mac. Use for “记到 agenda”, “添加 task/project”, “更新任务进展/状态”, “查一下 Org 任务”, or capture/update Org agenda requests. Reuse projects and TASK_IDs, run the user's org-capture for new tasks, and verify authorized writes. Not a Slack messaging service or automatic backlog planner.
---

# Org Agenda：语音与文字

把口述或文字整理为简洁、有意义的 Org 工作内容。支持只读查询、新增项目／任务、
追加进展和明确的状态更新。当前适配器仅在 Mac 本地访问 Org／OneDrive 文件。

## 新对话从运行时发现开始

先读 [Mac 操作说明](references/mac-workflow.md)，执行 `inspect --runtime`，重新确认
当前 Emacs server 的 agenda 文件、工作 inbox 和捕获模板；再用 `inspect --query` 定位项目／任务。
不要沿用旧对话中的路径、项目归属、源消息 ID、计划或 TASK_ID。说明中的已验证配置是实例，
不替代本次查询。无法连接本机时报告待执行，不称已保存。

“查一下／列出／找任务”只读返回相关结果，不生成写入计划，不补 ID、不改变状态。
需要正文时只读具体条目；不要使用会创建 ID 的 MCP 读取助手。

## 理解与定位

- 保留技术名词、否定、条件和不确定性，去掉口头填充词。标题写动作和对象；描述只来自
  用户原意，不创造事实、负责人、承诺、优先级、排期或截止时间。“Q4 列表”只是任务对象。
- 明确的“一个 task……另一个 task……”拆为任务；同一事项的依赖步骤写在一个任务下的
  `- [ ]` 清单。描述性进展追加到明确任务；仅指向项目时放项目上下文。
- 搜索当前全部 `org-agenda-files`，有其他文件线索时补充范围。先复用项目，保留原名。
  完整标题、明确标签或仅去除“支持／合作／项目”尾词后唯一的匹配可作为证据。
  多个候选时列出相关标题／文件，问一个定位问题；不要猜第一个匹配或默认建重复项目。
- 已有任务优先按 TASK_ID 更新；先检查语义上是否已存在，避免换个标题再创建。
  “做完了”等明确指令才改状态；“快好了／应该能完成”仍是描述。指代不清先定位。
- 相对日期按**原消息时间**在用户时区解释；本用户已验证使用 `Asia/Shanghai`，用户明确
  指定其他时区时遵从它。跨 UTC 午夜先换算当地日期；“下周三”取当地下一自然周的周三。
  缺少时间锚点或有真实歧义时确认；回执写明绝对日期。未指定时刻就不补时间或 DEADLINE。

## 按意图执行

1. “记到 agenda／添加／创建任务／更新”是对本条清晰请求的写入授权；先生成准确计划，
   无歧义即可应用，不重复询问。用户说“先预览／看看格式／只是示例”时只展示内容。
   歧义请求先给可确定部分的预览并定位，未解决前不写入。
2. 原始转写和真实消息元数据保存到 request JSON。Slack 使用完整 workspace/channel/ts
   源 ID，链接和源时间照录，未知值为 `null`；普通 Codex 输入首次生成并保留 `codex:<UUID>`。
   重试沿用原请求和源 ID，不能靠更换 ID 绕过去重。
3. 新任务使用当前用户 `is`（Work Sub-task）模板和实际 ID hooks，在隔离副本中捕获，
   得到 `ADDED-DATE`、`TASK_ID` 和 `:@work:`；不额外创建普通 `ID`。应用沿用该计划
   的捕获结果，不再次捕获。当前模板支持一级项目下的二级任务。
4. 已有任务按原 TASK_ID 原位更新，不重新 capture、不更换 ID、不补造创建日期。
   正文只放标题、必要描述／清单；属性留在 drawer，源转写、Slack 标识和审计 JSON 单独存储。
5. 应用前检查文件版本、Emacs 未保存／过期缓冲区和锁，持久保存待提交记录与备份；
   写入后回读。只在 `saved_verified` 时回复“已写入并核验”，简短列项目、动作、日期和 TASK_ID。
   `already_applied` 表示本次未新增，`preview` 表示未写入；仅排队、失败或不确定不能称保存。

使用 `scripts/voice_org.py` 的计划／应用／核验接口，不用 file+title 模糊写入、全局保存
或直接覆写代替。冲突时保留当前数据和原计划，按操作说明恢复核验；不强制保存缓冲区、
不自动回滚、不盲目重试。任务叫“创建文档”时捕获的是 TODO，不擅自执行文档制作。

## 使用与范围

- `用 $slack-org-agenda 在 Atlas 支持项目下记一条任务：梳理接口现状，下周三做。`
- `查一下 Org 里 Atlas 项目的未完成任务。`
- `Update TASK_ID <existing-id>: append this progress note; do not change its schedule.`

自然语言可自动触发，也可显式使用 `$slack-org-agenda`。当前只安装在本机；Slack 必须已有
把转写交给 Mac 任务的通道。本技能不监听或自动转发 Slack，不发送消息，不创建提醒或定时任务。
本机回读不等于 OneDrive 云端同步；多设备同时编辑和跨设备安装没有得到此实现保证。

配置实例、接口、冲突恢复及隔离自测集中在 [Mac 操作说明](references/mac-workflow.md)。
