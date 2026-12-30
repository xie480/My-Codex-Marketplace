# EverDate

管理公历、农历纪念日与里程碑，支持分阶段提醒、活动策划和授权 Google Calendar 同步。

- 上游：[v0.1.0](https://github.com/xie480/EverDate/releases/tag/v0.1.0)。
- 环境：Python 3.11+，按 requirements.txt 安装依赖；SQLite 需支持 serialize/deserialize。
- 安装：`codex plugin add everdate@my-codex-marketplace`。请从 [Skill 入口](skills/everdate/SKILL.md) 运行；完整操作、依赖与测试见 [中文 README](skills/everdate/README.md) / [English](skills/everdate/README.en.md)。
- 数据与边界：本地加密保存数据；提醒投递、日历同步与忙闲访问需单独配置和授权，不自动创建任务或外部日历。

发行来源、完整内容摘要与许可证见 [PROVENANCE.md](PROVENANCE.md)。
