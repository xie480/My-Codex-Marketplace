# Storage Guardian plugin

封装 Storage Guardian v0.2.0 本地 CLI 与 Skill；插件安装不执行扫描，不创建数据库、定时任务或真实清理。Windows 11 + NTFS，64 位 Python 3.13+、Git for Windows、PowerShell。

安装后使用 `$storage-guardian`，先确认本机连接、数据目录及扫描范围。默认数据目录是 `%LOCALAPPDATA%\StorageGuardian`，quick 范围为用户 Downloads 和 LocalAppData Temp。已有旧版数据库请先核对配置和备份，不自动迁移或重用；固定策略库不随 --config 的 data 覆盖而改变。CLI 封装在 Skill 的 scripts/ 路径，无需原仓库。

清理候选只是审核信息。Agent 不得替本人执行 apply、认证、删除、隔离、清空、移除 worktree、绕开白名单或注册任务；清理必须由本人在独立本机终端逐项核对具体计划并手动输入对应动作及完整摘要，不依赖 Windows Hello。支持识别范围内的 Gradle、AE 缓存目录清单式预览；计划过期或目标发生变化必须停止。管理员核查脚本仅供本人显式授权后手动使用，从不自动运行。详见 SKILL.md。

原始代码 MIT；第三方条件见 NOTICE.md，打包出处见 PROVENANCE.md。
