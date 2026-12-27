# My Codex Marketplace

由 Yilena 维护的 Codex 插件与 Skills 集合。统一分发已经公开发布的开发与个人效率工具，按需安装，不会自动启用第三方服务或执行本地任务。

## 插件目录

- **[Codex Task Review](https://github.com/xie480/Codex_Review_Hook)** · `codex-task-review`：任务级 Git 变更审查，依赖受信任的 Codex 生命周期 Hooks。
- **[Frontend Component Research](https://github.com/xie480/Frontend-Component-Research)** · `frontend-component-research`：跨组件库选型、交互与动效调研，核对许可证与依赖。
- **[bagu-drill](https://github.com/xie480/bagu-drill)** · `bagu-drill`：中文技术面试陪练、错题复练与本地进度。
- **[DailyIntelligence](https://github.com/xie480/DailyIntelligence)** · `daily-intelligence`：技术情报与 AI 新闻的去重、核验、整理及日报工作流。
- **[Codex Memory Sync](https://github.com/xie480/Codex-Memory-Sync)** · `codex-memory-sync`：授权记忆增量同步与本地查询、导出、恢复预览。
- **[Storage Guardian](https://github.com/xie480/Storage-Guardian)** · `storage-guardian`：Windows 存储巡检、占用增长归因、白名单与清理审批。
- **[VitaTrace](https://github.com/xie480/VitaTrace)** · `vitatrace`：本地加密健康档案、自然对话随访与健康记录回顾。
- **[ScaleAtlas](https://github.com/xie480/ScaleAtlas)** · `scale-atlas`：项目技术栈探查、用户确认式画像、上下文驱动的高并发设计与 Git Worktree 支持。

## 安装

需要支持 `codex plugin` 的 Codex CLI。先添加市场：

```bash
codex plugin marketplace add https://github.com/xie480/My-Codex-Marketplace.git
codex plugin list --marketplace my-codex-marketplace --available --json
```

再选择所需插件。例如：

```bash
codex plugin add frontend-component-research@my-codex-marketplace
codex plugin add bagu-drill@my-codex-marketplace
```

可将插件 ID 替换为上方任一 ID。安装后重新启动 Codex 会话，在支持插件的 ChatGPT 桌面端也可按需启用。对于已有同名独立 Skill 或其他 Marketplace 安装，应先核对来源与版本，避免同一 Skill/Hook 重复运行，不会自动替换原有配置。

Hooks 类插件请使用 `/hooks` 检查并确认信任。Python CLI 类插件需按各插件安装说明满足运行时和依赖；安装市场并不等于已配置 Dots、Hermes 或定时任务。

## 更新与卸载

```bash
codex plugin marketplace upgrade my-codex-marketplace
codex plugin list --marketplace my-codex-marketplace --available --json
codex plugin remove frontend-component-research@my-codex-marketplace
```

卸载插件不会替你删除用户数据。需要时按各插件说明备份设置；若不再使用整个市场，可自行运行 `codex plugin marketplace remove my-codex-marketplace`。

## 运行边界

- 插件是可选安装，不自动执行磁盘清理、上传记忆、部署定时任务或发送消息。Storage Guardian 的删除仍需用户审批；VitaTrace 默认本地加密，并且必须先获得建档与问询同意。
- 发行包来自已验证的公开 Release，不包含个人健康档案、记忆数据库、访问密钥、个人配置或生产日志。
- 此处是 GitHub 托管、可自行安装的 Codex Marketplace，并非 OpenAI 官方公共插件目录。
- [sources.lock.json](sources.lock.json) 记录来源仓库、版本与提交。Codex Task Review 使用固定上游提交，其余插件使用公开版本中的代码和 Skill 封装为可安装目录。

## 许可证

本市场的原创包装及清单采用 MIT；各插件保留原仓库许可证和第三方声明。外部素材、引用及依赖的权利不因在市场分发而改变。
