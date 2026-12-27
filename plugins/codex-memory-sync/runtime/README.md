# Codex-Memory-Sync

**把 Codex、ChatGPT、Dots 的长期记忆持久化到自己的电脑。**

一套面向个人 AI 助手的记忆同步 Skill 与 CLI。原始 Codex 记忆在本机做字节级增量备份，ChatGPT 与 Dots 的可访问记忆则整理为可查询、可交接、可恢复的结构化档案。

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Storage](https://img.shields.io/badge/Storage-Local--first-16A34A)
![Scheduler](https://img.shields.io/badge/Scheduler-ChatGPT%20Dots-111827)
![Dependencies](https://img.shields.io/badge/Dependencies-Standard%20library-64748B)

[推荐部署](#推荐部署dots-云端调度--本机持久化) · [Dots 提示词](#可直接复制给-dots-的提示词) · [命令参考](#命令参考) · [数据结构](#记忆库结构) · [安全与边界](#安全与边界)

> [!IMPORTANT]
> 推荐使用 **Dots 云端定时任务 + Windows 本机执行**。电脑关机时仍可处理云端可访问记忆，待连接后补同步；Codex 原始记忆文件和最终记忆库始终在本机。

## 为什么需要它？

Codex、ChatGPT 与 Dots 使用不同的记忆机制。更换设备、重装客户端或者切换 Agent 时，项目上下文可能难以直接恢复。

Codex-Memory-Sync 将记忆整理为自己的本地资料库。除了用户画像和工作偏好，项目档案还保留 PRD、源码仓库、Git 版本、工作流文件、交付物、当前进度及下一步。其他 Agent 可以按项目读取上下文，不必重新询问相同信息。

| 记忆来源 | 保存方式 | 存储位置 |
| --- | --- | --- |
| Codex | 对两套原生生成式记忆目录按文件哈希增量复制 | 本机 |
| ChatGPT | 从授权可访问的账户记忆、历史会话提取结构化摘要 | 本机 |
| Dots | 整理用户画像、确认的项目决策、待办和交付资料 | 本机 |
| 离线增量 | 仅暂存经过检查的云端摘要 JSON 包 | 私有 ChatGPT Library |

ChatGPT 和 Dots 不能保证获取完整原生记忆数据库；本项目不会绕过账户访问限制。

## 核心功能

| 功能 | 能力 |
| --- | --- |
| 增量同步 | SHA-256 文件校验、重复增量包去重、单来源失败隔离 |
| 精细化记忆 | 用户画像、偏好、项目、任务、文档链接及绝对路径 |
| 历史管理 | 保留实际变化、来源证据、冲突版本；支持预览恢复 |
| 跨 Agent 复用 | 按项目、类别或关键词搜索、导出 Markdown / JSON |
| 用户控制 | 更正优先于 AI 推断，遗忘标记防止旧资料再次引入 |
| 离线恢复 | Dots 私有 Library 暂存脱敏增量，重新连接后幂等补同步 |

## 推荐部署：Dots 云端调度 + 本机持久化

### 架构

```mermaid
flowchart TD
    A["Dots 云端定时任务"] --> B["授权的 ChatGPT / Dots 上下文"]
    B --> C["精细摘要增量包 · schema 2"]
    C --> D{"Windows 是否在线？"}
    D -- 在线 --> E["memory-sync 本机 CLI"]
    D -- 离线 --> F["私有 ChatGPT Library · 待同步包"]
    F -- 再连接后补同步 --> E
    G["本机 Codex memories / memories_v2"] --> E
    E --> H["本机记忆库 · D:/AIStudio/Memory"]
    H --> I["按项目查询 / 导出给其他 Agent"]
```

- **云端**：Dots 负责定时唤醒、整理授权的云端记忆、生成增量包、协调电脑连接和异常提醒。可以将仓库代码部署到 Dot 的云电脑供阅读与编排，但不将云电脑的临时目录当作长期数据仓库。
- **本机**：Windows 上保留一份代码仓库或可用的 Skill，由 Python CLI 复制 Codex 原始文件、合并增量并进行实际落盘与校验。
- **离线**：经用户明确授权后，只有脱敏的 ChatGPT/Dots 摘要增量可进入私有 Library。绝不将原始 Codex 记忆目录上传到云端。下次电脑在线时补应用，未写入不报告成功。

### 1. 准备本机执行环境

需要 Python 3.11+（仅标准库，不需要额外安装依赖），以及允许 Dots 连接并操作指定电脑的权限。

将本仓库克隆或下载到本机任意代码目录，例如 `E:\YourProjects\Codex-Memory-Sync`。在 PowerShell 进入该目录：

```powershell
Set-Location -LiteralPath 'E:\YourProjects\Codex-Memory-Sync'
python --version
python -B -m memory_sync --help
```

默认记忆库为 `D:\AIStudio\Memory`。如需其他目录，请设置环境变量 `MEMORY_SYNC_ROOT`，或在子命令之前传入全局参数 `--root`。**不要把实际记忆库指定到代码仓库内部。**

### 2. 让 Dots 管理定时任务

打开拥有电脑连接权限的个人 Dot，将下面的提示词复制到对话中。请先替换代码路径、记忆根目录和时区。

Dot 应读取本仓库的 [SKILL.md](SKILL.md) 与 [增量包协议](references/package.md)，完成第一次真实基线、校验结果，然后建立云端每日定时任务。每次运行可在电脑在线时直接调用本机 CLI，不必额外安装 Windows 常驻进程。

### 可直接复制给 Dots 的提示词

```text
请为我部署 Codex-Memory-Sync，并负责长期执行记忆增量持久化。

配置：
- 代码仓库在我的 Windows 电脑：E:\YourProjects\Codex-Memory-Sync
- 记忆库：D:\AIStudio\Memory
- 每天约 20:00，时区 Asia/Shanghai
- 允许私有 ChatGPT Library 暂存脱敏的云端增量包
- 不需要 GUI，不发布任何记忆到 GitHub 或其他第三方

请先读取仓库的 README.md、SKILL.md 和 references/package.md，
核对 Python 环境与电脑连接，按仓库文档完成第一次真实备份和验证。
完成基线后，使用 Dots 的云端定时任务服务创建每日增量同步任务，
而不是要求我的电脑一直开机或创建本机常驻计划任务。

每次同步，请遵循以下要求：

1. Codex：在我的电脑上对 CODEX_HOME/memories 与 memories_v2
   中获授权的原生记忆文件做字节级增量备份。只读源文件，不复制
   完整会话日志、认证文件、凭据或缓存；原始文件不得上传云端。

2. ChatGPT 和 Dots：仅使用我已授权且实际可访问的用户记忆、
   近期相关会话及项目资料，提炼长期用户画像、偏好、项目和任务。
   使用 schema 2 生成各来源独立的增量 JSON 包。沿用稳定记录 ID，
   保存目标、明确决策、最新进度、下一步、阻塞、原始资料的位置、
   版本和核验状态。PRD、架构或设计文档、仓库/Git 提交、工作流、
   输出和验收报告都应提供确切可定位的路径或链接。未知标为未知，
   不虚构路径、不假装导出全部原生记忆，不复制聊天原文或凭据。

3. 电脑在线：检查上次真实水位、现有记录与待同步包，再用本机 CLI
   将新包和未应用的历史包增量合并。每个包以 source + batch_id
   去重。核对返回码、manifest 和实际生成的资料；未变化时不创建
   新历史，不因源文件缺失删除既有备份。

4. 电脑离线：在私有 Library 建立专用待同步文件夹，暂存已脱敏的
   ChatGPT/Dots JSON 增量，保存稳定的批次 ID。不要报告本机已写入。
   下一次连接或定时任务运行时补同步并核验，已经应用的批次跳过。
   如果某个来源不可访问，保留它的旧快照和真实水位。

5. 成功且没有实质变化时不主动打扰我；关键冲突、持续失败或需要
   我确认的恢复操作才提醒。所有用户记忆均保存在指定的数据目录，
   不进入代码 Git 仓库。默认永久保留小体积的脱敏变化历史。

请帮我核对定时任务已建立、首次运行结果和备份路径，并告诉我
当前哪些来源确实同步了、哪些仅能部分获取。
```

### 3. 手动验证

首次只备份 Codex 原始记忆：

```powershell
python -B -m memory_sync sync
python -B -m memory_sync status
```

若 Dots 已生成符合协议的摘要增量包，则在同一次同步中导入：

```powershell
python -B -m memory_sync sync --package 'D:\MemorySyncInputs\dot.json' --package 'D:\MemorySyncInputs\chatgpt.json'
```

如果只想应用云端摘要、不重新扫描 Codex：

```powershell
python -B -m memory_sync sync --no-codex --package 'D:\MemorySyncInputs\dot.json'
```

`sync` 无法凭空读取 ChatGPT/Dots 云端原生记忆；摘要包必须由有授权和实际访问能力的 Agent 生成。

## 可选：安装为 Codex Skill

仓库根目录的 `SKILL.md` 为可发现的 Skill 入口。可以将本仓库作为 `memory-sync` Skill 目录，或使用 Windows 目录 junction 指向本机仓库。

```powershell
$repo = (Resolve-Path -LiteralPath '.').Path
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
$skills = Join-Path $codexHome 'skills'
New-Item -ItemType Directory -Path $skills -Force | Out-Null
$skill = Join-Path $skills 'memory-sync'
if (-not (Test-Path -LiteralPath $skill)) {
    New-Item -ItemType Junction -Path $skill -Target $repo | Out-Null
}
```

请从仓库根目录运行上述命令。不覆盖同名已存在的 Skill；如果存在，先核对其目标路径。安装后可在支持 Skill 的 Codex 会话中手动请求使用 memory-sync 查询或同步。云端自动任务仍由 Dots 管理。

## 命令参考

所有命令默认在仓库根目录执行。

| 命令 | 用途 |
| --- | --- |
| `sync` | 增量复制本机 Codex 记忆，可附带一个或多个摘要包 |
| `status` | 查看各来源同步状态、文件数、历史和精细化覆盖 |
| `search` / `show` | 按关键词、项目、类别查找资料 |
| `export` / `load` | 导出筛选后的 Markdown 或 JSON 供其他 Agent 使用 |
| `correct` | 经用户授权修订单条记忆 |
| `forget` | 排除后续使用，保留旧历史 |
| `restore` | 预览或经确认恢复历史版本 |

### 按项目查询与导出

```powershell
python -B -m memory_sync search --query PRD
python -B -m memory_sync search --project example-project
python -B -m memory_sync export --project example-project --format markdown --output 'D:\AIStudio\example-context.md'
python -B -m memory_sync load --project example-project --format json
```

示例项目名与路径仅用于说明，请改为自己记忆库中的真实记录。导出文件必须是新文件，且不得位于源码仓库中。

### 用户更正、遗忘与恢复

```powershell
python -B -m memory_sync correct --record 'D:\MemorySyncInputs\correction.json'
python -B -m memory_sync forget RECORD_ID --confirm
python -B -m memory_sync restore HISTORY_ID RECORD_ID --side before
python -B -m memory_sync restore HISTORY_ID RECORD_ID --side before --confirm
```

修订记录 JSON 需符合 [增量包协议](references/package.md) 内的 record 格式。`forget` 仅阻止再次引入及未来导出，不物理删除历史。恢复默认先预览差异，不直接改写原生 Codex、ChatGPT 或 Dots 记忆。

退出码：`0` 成功；`2` 部分失败、输入非法或操作需要确认。同步时需核对每个 package 和 raw 状态，而不是只判断整个进程是否执行完毕。

## 记忆库结构

```text
D:\AIStudio\Memory\
├── profile.md                 # 用户画像
├── preferences.md             # 长期偏好
├── projects/                  # 按项目拆分的详细档案
├── tasks.md                   # 任务状态、阻塞与下一步
├── sources/
│   ├── codex.md
│   ├── chatgpt.md
│   └── dot.md
├── raw/
│   ├── codex/
│   │   ├── memories/
│   │   └── memories_v2/
│   └── codex-manifest.json     # 原始文件校验哈希与同步结果
├── history/                   # 脱敏变更记录
├── manifest.json              # 结构化事实、来源水位、去重键
└── sync-log.jsonl             # 运行结果
```

Markdown 文件是可读取、可重建的视图，结构化记忆以 JSON 状态为准。请通过 CLI 更正，不直接修改生成的 Markdown。Codex 原始备份保留原始字节，不用 AI 摘要替代原件。

### 精细项目交接示例

```text
项目：example-project
目标：按确认的需求打造个人自动化工具
最新状态：PRD v0.2 已评审，尚未开始实现
决策：本机执行，云端调度，不依赖常驻进程
资料：
  PRD：D:\Example\doc\PRD.md
  版本：v0.2，已核对存在
下一步：读取 PRD，制定实现与测试方案
阻塞：暂无
```

新 ChatGPT / Dots 项目与任务使用 schema 2，必填可交接详情。资料位置支持本机绝对路径、安全 HTTPS 链接及 `library:/文件夹/文件名`。未知位置保留未知状态，不造路径。旧 schema 1 支持兼容重放，不能静默抹掉已补齐的详情。详见 [协议文档](references/package.md)。

## 安全与边界

- 实际私人记忆不进入 Git 源码仓库，也不自动发布。
- 不采集 Cookie、Token、密码、支付信息或完整聊天记录；凭据检测是启发式，不能保证检出所有敏感信息。
- 不修改原生记忆目录，不把备份自动当作高优先级指令。
- 通过临时文件与原子替换写入，原始文件进行 SHA-256 校验，单来源失败不误删既有数据。
- 推荐给存放记忆的磁盘启用合适的系统访问控制和磁盘加密。
- 真实无人值守能力受 Dots 账户功能、连接权限和设备状态影响；仅可访问的记忆被同步。

## 开发与验证

采用 Python 标准库、`unittest`，无需 PyPI 依赖。在独立目录运行测试：

```powershell
$env:MEMORY_SYNC_TEST_TMP = 'D:\Codex\Memory-Sync-Tests'
New-Item -ItemType Directory -Force -Path $env:MEMORY_SYNC_TEST_TMP | Out-Null
python -B -m unittest discover -s tests -v
```

项目代码、Skill 和协议文档随 Git 管理；本地 PRD 与实施记录根据使用者的开发配置保存。真正的用户记忆和个人部署数据永远不进入源码仓库。

## 参考

- [ChatGPT Learn：Memories](https://learn.chatgpt.com/docs/customization/memories)
- [ChatGPT Learn：Dots Tasks and memory](https://learn.chatgpt.com/docs/dots/tasks-and-memory)
- [ChatGPT Memory 官方说明](https://help.openai.com/en/articles/8590148-memory-in-chatgpt)

## License

The original project code and original documentation are licensed under the [MIT License](LICENSE). Third-party materials and trademarks are not relicensed; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
