<h1 align="center">My Codex Marketplace</h1>

<p align="center"><strong>简体中文</strong> · <a href="README.en.md">English</a></p>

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
- **[ScaleProof](https://github.com/xie480/ScaleProof)** · `scale-proof`：读取可信 ScaleAtlas 画像，审查并发正确性、负载与稳定性、前端性能；只在已明确授权的隔离环境复验。
- **[EarnScout](https://github.com/xie480/EarnScout)** · `earnscout`：面向 Dots 的双轨副业机会研究、付费证据核验、私有候选库及复查。
- **[InterviewPilot](https://github.com/xie480/InterviewPilot)** · `interview-pilot`：面向中国大陆技术研发岗，按 JD、简历与证据统筹多场面试，支持 bagu-drill、AlgoDrill 联动和授权复盘。
- **[AlgoDrill](https://github.com/xie480/AlgoDrill)** · `algodrill`：Hot 100 本地 GUI、Java真实编译判题、专项和错题复盘，并支持 InterviewPilot 联动。
- **[EverDate](https://github.com/xie480/EverDate)** · `everdate`：管理公历、农历纪念日与里程碑，支持分阶段提醒、活动策划和授权 Google Calendar 同步。
- **[GiftMuse](https://github.com/xie480/GiftMuse)** · `giftmuse`：按关系、纪念日、心愿与预算提供有核验依据的礼物建议，支持送礼避雷、反馈和 EverDate 授权交接。
- **[MeritLens](https://github.com/xie480/MeritLens)** · `meritlens`：基于公开原文调查消费品、比较替代方案、核对质量售后风险与升级价值。只在明确授权后使用长期偏好或跨 Skill 预算、礼物需求摘要；不会自动下单、付款或联系商家。
- **[AgoraMind](https://github.com/xie480/AgoraMind)** · `agoramind`：发现前沿技术议题，依据可核验证据开展开放讨论、记录论证关系和复盘。私有历史、思辨画像和每日邀请仅在明确授权后使用，不自动保存聊天、修改其他档案或创建调度。
- **[VoxBridge](https://github.com/xie480/VoxBridge)** · `voxbridge`：面向本地 Agent 和获准访问本机的 Dots，调用用户已配置的 Windows VoxCPM2，支持授权音色管理、多角色分段合成、音频合并和片段级字幕。不包含模型或真实音色，不回退到云服务。
- **[MangaLetter](https://github.com/xie480/MangaLetter)** · `mangaletter`：为漫画插画与系列图文添加用户提供的台词，支持保护区域、自动排版、竖排气泡、手机预览和局部修改；保留原图，不自动上传。
- **[CreatorPulse](https://github.com/xie480/CreatorPulse)** · `creatorpulse`：抖音创作者运营分析：授权观察公开与创作者中心指标，记录阶段快照、对标研究、复盘与投稿建议，支持日报、周报、月报和受控的 HueLoom 反馈。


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

Hooks 类插件请使用 `/hooks` 检查并确认信任。Python CLI 类插件需按各插件安装说明满足运行时和依赖。ScaleProof 还需要从可信安装目录获得 ScaleAtlas v1 的实际路径，先完成画像确认。EarnScout 的实际网页研究需要 Dots 自有云端浏览器与私有持久工作区，普通 Codex 环境无此能力时不得模拟成功。安装市场并不等于已配置 Dots、Hermes 或定时任务。

## 更新与卸载

```bash
codex plugin marketplace upgrade my-codex-marketplace
codex plugin list --marketplace my-codex-marketplace --available --json
codex plugin remove frontend-component-research@my-codex-marketplace
```

卸载插件不会替你删除用户数据。需要时按各插件说明备份设置；若不再使用整个市场，可自行运行 `codex plugin marketplace remove my-codex-marketplace`。

## 运行边界

- 插件是可选安装，不自动执行磁盘清理、上传记忆、部署定时任务或发送消息。Storage Guardian 的删除仍需用户审批；VitaTrace 默认本地加密，并且必须先获得建档与问询同意。ScaleAtlas 不自动安装依赖或压测；ScaleProof 不修改画像、没有明确隔离授权只做审查与计划，不向生产或未知目标发请求；EarnScout 仅做研究，不自动注册、发布、接单、联系他人、付费或配置后台任务。
- 发行包来自已验证的公开 Release 或固定提交的源码归档，不包含个人健康档案、记忆数据库、访问密钥、个人配置或生产日志。
- 此处是 GitHub 托管、可自行安装的 Codex Marketplace，并非 OpenAI 官方公共插件目录。
- [sources.lock.json](sources.lock.json) 记录来源仓库、版本与提交。Codex Task Review 使用固定上游提交，其余插件使用公开版本中的代码和 Skill 封装为可安装目录。

## 许可证

本市场的原创包装及清单采用 MIT；各插件保留原仓库许可证和第三方声明。外部素材、引用及依赖的权利不因在市场分发而改变。
