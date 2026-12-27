---
name: memory-sync
description: 将经明确授权的 Codex 原始记忆在本机增量备份，合并经语义脱敏的 ChatGPT 与 Dots 摘要，查询项目交接资料和恢复预览。不得主动扫描真实记忆、普通聊天、凭据或健康信息。
---

# Codex Memory Sync

此插件自带原始 Codex-Memory-Sync v0.1.0 CLI 与数据协议，Python 3.11+ 标准库即可运行，无需克隆仓库。安装不触发后台任务，也不会访问实际记忆。

## 安装位置和安全入口

定位本 SKILL.md 所在目录 `<SKILL_ROOT>`，使用其中 `scripts/run.py` 的绝对路径。所有命令仅在用户明确授权的本机环境和范围执行，不能使用云端目录代替本机持久数据。请先核对 Python 版本，向用户确认安全的独立本地记忆目录 ROOT，禁止选择 Git 工作树、插件缓存或共享/同步目录。使用实际获授权的绝对路径，不能直接运行占位符。可选环境变量 MEMORY_SYNC_ROOT 也须由用户确认。

```text
python -B "<SKILL_ROOT>/scripts/run.py" --help
python -B "<SKILL_ROOT>/scripts/run.py" --root "<ROOT>" status
```

状态命令可能创建锁与空目录，因此首次使用也需获得目标目录授权。原始记忆备份需要实际且用户明确授权的 CODEX_HOME，不能猜测原始记忆目录：

```text
python -B "<SKILL_ROOT>/scripts/run.py" --root "<ROOT>" --codex-home "<APPROVED_CODEX_HOME>" sync
python -B "<SKILL_ROOT>/scripts/run.py" --root "<ROOT>" sync --no-codex --package "<VERIFIED_PACKAGE_JSON>"
```

第一条命令只对已授权的原始 Codex memories 与 memories_v2 做本机字节级增量备份；第二条命令只读取已验证且脱敏的结构化摘要 JSON，禁止访问原始记忆或替用户授权新的数据源。不要读取完整原始对话或凭据；不能用于 VitaTrace 健康档案。记忆、摘要、密钥、原始健康信息禁止进入插件、公有仓库或未授权服务。

## 查询、交接和恢复

```text
python -B "<SKILL_ROOT>/scripts/run.py" --root "<ROOT>" search --query "<TERM>" --project "<PROJECT>" --category project
python -B "<SKILL_ROOT>/scripts/run.py" --root "<ROOT>" export --project "<PROJECT>" --format markdown --output "<EXTERNAL_NEW_FILENAME.md>"
python -B "<SKILL_ROOT>/scripts/run.py" --root "<ROOT>" correct --record "<CONFIRMED_RECORD_JSON>"
python -B "<SKILL_ROOT>/scripts/run.py" --root "<ROOT>" forget "<RECORD_ID>" --confirm
python -B "<SKILL_ROOT>/scripts/run.py" --root "<ROOT>" restore "<HISTORY_ID>" "<RECORD_ID>" --side before
```

- 只查询任务所需的范围；不要默认灌入完整数据库。导出的文件必须是外部授权目录中的新文件，禁止覆盖。
- correct 必须依据用户明确纠正；forget 和应用 restore 需要用户明确批准。restore 首先预览，审核并确认后才加 --confirm。forget 留存历史，不代表彻底删除。
- 退出码 2 表示部分失败、失败或需确认，核实每个结果真实状态，不把未读取来源或离线状态当完成。
- Markdown 为可重建视图，使用 CLI 修订 JSON 事实，不直接改写视图；不要改写 Codex 原始存储。

## 增量包与外部部署

对应插件根目录的 `runtime/references/package.md` 是完整 schema 2 协议，另见 `runtime/SKILL.md` 和 `runtime/README.md` 上游说明。原始说明中的固定个人路径和直接 python -m 命令在此均替换为上述安全绝对路径入口。

ChatGPT 与 Dots 只能提取实际获授权、可访问的项目事实、决策和偏好，经人工语义脱敏检查后按各来源稳定 ID 和真实水位写入增量包。不能保证获取全部原生记忆。无变化不造记录，冲突保持来源记录并请用户核对。相关文档位置、版本、核验状态以实际证据为准；未知标为未知。代码常见凭据检测只是启发式，并不证明匿名。

若用户另行明确批准，Dot 可按其可访问权限调度并使用私有 Library 暂存脱敏的增量 JSON；原始 Codex 文件、健康信息、未脱敏的聊天和凭据始终不进入云端中转。Dot 调度、本地电脑连接和私有传输都由实际宿主单独配置验收，插件本身不会自动部署、创建或发起任务，也不自动复制任何数据。
