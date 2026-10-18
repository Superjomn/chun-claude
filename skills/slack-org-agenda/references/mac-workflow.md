# Mac 操作说明

需要 Python 3.9+、Mac、一个可访问的 Emacs server。只用 Python 标准库和 Emacs
自带的 org/json。`emacsclient` 不在 PATH 时，在子命令前传
`--emacsclient "$HOME/.local/bin/emacsclient"`；非默认 server 用 `--socket NAME`。
无法检查 server 时拒绝写入，没有绕过缓冲区检查的开关。

## 每个新任务／新对话重新发现

```bash
skill_dir="$HOME/.codex/skills/slack-org-agenda"
python3 "$skill_dir/scripts/voice_org.py" inspect --runtime
```

返回当前 agenda 路径、`work_inbox`、模板键／名称／类型、TODO 词及审计目录，不打开或修改
Org 文件。新项目默认位置取运行时 `chun-work-inbox-path`；缺失时明确提供 `create_in`，
不会回退到旧会话记住的文件。已有项目始终按实际搜索结果定位。

已验证过的本机配置实例（不是通用默认值）：工作文件
`~/OneDrive/org-roam/20241027152311-work_agenda.org`，物理目录曾为
`~/Library/CloudStorage/OneDrive-Personal/org-roam`；模板 `is` 为 Work Sub-task，
类型 plain，生成 `ADDED-DATE`／`TASK_ID`；两个 finalize ID hooks 来自 chun-agenda／chun-dashboard。
应用每次重新查询实际模板/hooks，不依赖本会话历史。模板结构变化时先检查，不能静默绕过。

相对日期由处理本条请求的模型根据源时间解析为 request 中明确的 ISO 日期。
使用已确认的 `Asia/Shanghai`，先换算当地日历日；不要用系统 UTC 的“今天”替代源时间。
例如源时间为 `2026-10-18T16:30:00Z` 时，当地已是周一 10 月 19 日，
“下周三”是 10 月 28 日；没有指定时刻就只写全天 SCHEDULED。当前消息没有时间元数据时，
可用实际收到时间作为明确标注的解释锚点；如果日期含义仍不确定则先确认。

## 只读发现

```bash
skill_dir="$HOME/.codex/skills/slack-org-agenda"
python3 "$skill_dir/scripts/voice_org.py" inspect --query 'Atlas'
```

不带 `--file` 时搜索 Emacs 注册的全部 agenda。可重复 `--file /absolute/file.org`
显式指定完整范围；发现其他相关 Org 文件时应将其与既有 agenda 一起纳入。
`--query` 只过滤输出标题，不缩小文件检查范围。需要阅读原有描述时，对候选文件的
具体段落做普通只读读取；不得用创建 Org ID 的读取接口。

## Request 和 plan

由 Codex 理解口述后构造 request；脚本负责定位、捕获、提交与核验，不内置语言模型。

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

这只是 schema 说明，不可直接向真实文件应用占位符。选择实际需要的 actions：

- `add_task`：新增 TODO。现有同名任务会阻止重复新增，先核实是追加还是不同任务。
  多步骤可用 `checklist: ["核对接口现状", "记录核对结果"]`，
  生成两个未勾选项。不要将依赖步骤自动扩张成多个任务。
  只有用户明确指定日程时才可添加 `scheduled: {"date": "2026-10-19", "timezone": "Asia/Shanghai"}`；
  写为 `SCHEDULED: <2026-10-19 Mon>`，不补时间或 DEADLINE。该接口只支持明确的全天日期。
- `append`：有 `target` 就追加任务描述，无 `target` 就追加项目上下文。
- `set_state`：须明确任务和用户要求的状态，不自动生成 CLOSED 日期、排期或承诺。
- 缺 TASK_ID 的现有任务可用精确 `target.title`；重复标题会拒绝，绝不更新第一个匹配。
  完整 UUID 形式的旧 TASK_ID 同样保留并支持。
- 项目歧义经用户消除后，用 `project.select: {"file": "/absolute/file.org", "line": 42}`
  选择刚读取的具体标题。预览的全文件版本检查防止行号漂移后误写。
- `create_if_missing` 只有在本条请求包含新增项目／任务的意图时才设为 true；
  单纯更新描述且找不到项目时先定位。可用 `create_in` 指定纳入搜索范围的现有 Org 文件。

`source.id` 必须是原消息稳定身份，不可仅对转写内容取 hash；不同消息可能说相同的话。
保留原文、链接和源时间，未知时间不填今天。保存 plan 时记录的 `captured_at` 是本机
处理时间，和源时间分开。Slack 编辑消息若沿用旧 ID 且内容变化会拒绝，须明确处理编辑版本。
同源消息已应用时不再新增，即使重试时模型给出了不同的摘要。

```bash
python3 "$skill_dir/scripts/voice_org.py" preview --request /absolute/request.json --plan /absolute/plan.json
```

request 也应以 0600 权限保存。plan 含源文、范围快照、准确捕获后的输出、diff、操作列表和 `plan_id`，
文件权限为 0600，已存在时拒绝覆盖。
只把本条请求实际发生的变化呈现给用户；内部 JSON 和完整 diff 可供审阅，不必倾倒到 Slack。

已有明确写入授权且预览无歧义后：

```bash
python3 "$skill_dir/scripts/voice_org.py" apply --plan /absolute/plan.json --confirm-plan-id ACTUAL_PLAN_ID
python3 "$skill_dir/scripts/voice_org.py" verify --plan /absolute/plan.json
```

`--confirm-plan-id` 是针对确切计划的机械校验，不代替用户授权，也不强制额外确认轮次。
应用只改一个项目所在的一个文件。本版一个源消息对应一个项目；涉及多个项目时先确定
本次处理范围，不把同一源 ID 换写后缀以绕过去重，也不能将部分成功描述为整批已保存。

## 冲突、备份和回执

- 新增时只读导出当前 `is` 模板和两个 ID hooks 的真实定义，放到独立 `emacs --batch -Q`
  进程，在临时完整副本中运行 `org-capture` 和 finalize。复用 `%U`、`:@work:`、
  `ADDED-DATE` 和 `TASK_ID`；不经 MCP auto-id，不创建普通 `ID`。UI、frame 和 org-roam
  hooks 不带入临时进程；原本的全局模板和目标选择器不修改，仅为本次 staging 指定已定位的项目。
  当前只接受已核实的 `is` plain 模板及两个 ID hooks；模板结构或 hook 列表变化时拒绝，先检查配置。
  临时捕获生成的 ID/日期保存在计划中；应用时不再 capture，因此重试不会生成新 ID。

- 预览和应用均检查范围内正在访问该文件的所有缓冲区，包含间接缓冲区、路径别名、
  modified/stale 标志和 Org 锁。只检查配置的一个 Emacs server；多实例环境先把相关文件
  集中到该 server，不能在另一个未检查的 Emacs 实例中同时编辑。
- Python 核对文件 hash、inode、mtime、size；Emacs 在同一次求值中检查缓冲区和范围版本，
  建立独占适配器锁、写暂存副本、备份原文，再次检查后原子 rename。保留相邻的
  `.原文件名.voice-org-随机串.bak`，回执返回实际路径。用户日后可人工清理。
- 一个 server 的事件循环可阻止检查与 rename 之间插入 Emacs 编辑。OneDrive 和其他外部程序
  不保证遵守该锁；已有版本变化会拒绝、写后变化会导致核验失败，但没有实现 macOS
  NSFileCoordinator 或跨设备事务。避免在其他设备同时编辑；这里的“核验”仅指本机文件，
  不能声称已同步到 OneDrive 云端。
- 失败时保留当前内容，不能自动回滚备份。`uncertain_outcome` 或 `pending_audit` 时保留
  原计划，再用同一个 `apply --plan ... --confirm-plan-id ...` 恢复核对；不能重新 capture 或换源 ID。
- 成功后刷新原本干净的目标缓冲区，不保存无关缓冲区。刷新有警告时单独报告；
  只有 `saved_verified` 才能说已写入。消息已应用的回执不保证任务后来没有被别人再修改。
- 源记录存于 `~/.local/state/slack-org-agenda/`（目录 0700、文件 0600），正文不再写审计 JSON。
  可用子命令前的 `--audit-dir PATH` 选择私有目录；预览、应用和重试必须保持相同目录，
  不要删除或另换目录绕过去重。索引按完整 source.id 的 hash 命名，并保存原始源信息。
- 提交前持久保存 `.before.org` 原文备份与 `prepared` 记录，再原子替换 Org，核验后标记
  `committed`。进程在两步之间中断时，原计划若仍匹配写前版本可续交；若已匹配写后版本，
  只完成审计核验；若两者都不匹配则停止，不重复添加任务。审计索引阻止已处理消息在任务归档后重建。
- 旧版本内嵌 `voice-org-event` 仍作为去重证据。只有用户授权清理后才迁移对应块；
  `preview-cleanup` 针对一条源消息和一个 TASK_ID 生成计划，保留原注释原文到独立审计记录，
  不重捕获、不补造 ADDED-DATE、不删除无关注释。维护命令只处理用户明确指定的源消息与既有任务，不自动清理其他记录。
- 支持 UTF-8 Org 标题、属性和常见 block/drawer；未闭合 block/drawer 或重复 ID 会拒绝。
  复杂结构不通过“重新序列化整个 Org”修复。适配器不改变无关字节，不迁移全库 ID。

## 隔离测试

Python 测试用临时目录和存储替身；Emacs 测试用真实的独立 batch Emacs 和临时 Org。
端到端测试只读导出运行中的真实模板/hooks，所有捕获和写入均在临时副本，不修改真实 agenda：

```bash
python3 -m unittest discover -s "$skill_dir/tests" -p 'test_*.py' -v
emacs --batch -Q -l "$skill_dir/tests/test_emacs_bridge.el" -f ert-run-tests-batch-and-exit
VOICE_ORG_RUN_MAC_INTEGRATION=1 python3 -m unittest discover -s "$skill_dir/tests" -p test_mac_adapter.py -v
```

可运行的两任务预览（使用存放在本技能中的测试文件，只读；已有 plan 路径不可复用）：

```bash
fixture_plan="$(mktemp -d)/two-tasks.plan.json"
python3 "$skill_dir/scripts/voice_org.py" preview \
  --request "$skill_dir/tests/fixtures/two-tasks.request.json" \
  --file "$skill_dir/tests/fixtures/agenda.org" \
  --file "$skill_dir/tests/fixtures/other.org" \
  --plan "$fixture_plan"
```

预期复用 `Atlas NPU 合作`，新增 `梳理现状` 和 `梳理 Q4 任务列表`；不应用这份夹具计划。
要演练真实存储提交，请复制 fixtures 到临时目录，启动仅注册这些副本的独立 Emacs server，
通过 `--socket` 指向它，再生成和应用针对副本的新计划。

## 后续适配器边界

`Storage.inspect(files)` 提供 agenda 路径、TODO 词和缓冲区状态；
`Storage.snapshot(file)` 提供原始字节和版本 token；
`Storage.capture(text, project_id, title)` 在隔离副本上返回真实模板/hooks 的捕获结果；
`Storage.commit(expected, target, bytes)` 必须做到版本前置条件、备份和可核验结果。
理解口语、Org 变更和源消息身份与存储分离。未来云适配器须替换路径／快照与条件提交语义，
不能把 OneDrive 当无条件覆盖的上传接口。当前选择器使用本地文件视图；未来云适配器还需
将远程标识／ETag 映射为快照和条件提交，并处理相应路径选择器。本版没有 OAuth、凭据或云写入实现。
