# 八股陪练 plugin

自包含 bagu-drill v0.1.0 Skill 与 Python CLI，无需预先克隆项目或安装其他 Skill。Windows Python 3.11+；通过实际 Skill 根内的 scripts/drill.py 以 JSON 标准输入操作本地练习库。安装不读写用户库、不联网补充面经、不初始化 SQLite；实际调用时依照 Skill 协议先读取已有进度，首次建档需用户明确确认。

保留原有 BAGU_DRILL_DATA_DIR 配置和默认 LOCALAPPDATA 下的既有库，遇权限或数据丢失勿改用空库，不自动 init/迁移/恢复。不向网络上传作答、个人经历、数据库或备份。资料及第三方引用授权边界详见 NOTICE.md。

原始代码 MIT，发布版本和校验见 PROVENANCE.md。
