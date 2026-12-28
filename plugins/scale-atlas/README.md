# ScaleAtlas

面向 Codex 的项目画像与高并发设计 Skill。

- 上游版本：[v1.1.0](https://github.com/xie480/ScaleAtlas/releases/tag/v1.1.0)。
- 运行环境：Python 3.12+，Git 项目需 Git 2.31+；只使用 Python 标准库。
- 安装：`codex plugin add scale-atlas@my-codex-marketplace`。
- 使用：在目标项目中运行 `$scale-atlas 初始化当前项目画像`，先扫描实际技术栈，再分两轮确认画像与结构化负载目标。未知值保留未知，禁止自动猜测容量。
- 数据契约：[contract.md](skills/scale-atlas/references/contract.md)。在 .project-context/ 中只维护 profile.md；性能基线和测试材料由 ScaleProof 维护。不会自动压测或安装技术组件。

保留上游 Skill 原始文件与 MIT 许可。发行版本与许可证来源见 [PROVENANCE.md](PROVENANCE.md)。
