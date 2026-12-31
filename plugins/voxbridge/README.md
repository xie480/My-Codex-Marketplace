# VoxBridge

面向本地 Agent 和获准访问本机的 Dots，调用用户已配置的 Windows VoxCPM2，支持授权音色管理、多角色分段合成、音频合并和片段级字幕。不包含模型或真实音色，不回退到云服务。

- 上游：[v0.1.0](https://github.com/xie480/VoxBridge/releases/tag/v0.1.0)。
- 环境：Windows、Python 3.13；用户需单独准备兼容的 VoxCPM2 CUDA 运行时、GGUF 模型、授权参考音频；部分格式需 FFmpeg。
- 安装：\`codex plugin add voxbridge@my-codex-marketplace\`。从 [Skill 入口](skills/voxbridge/SKILL.md) 运行；完整操作与测试见 [中文 README](skills/voxbridge/README.md) / [English](skills/voxbridge/README.en.md)。
- 授权边界：仅对明确授权的正文和音色执行本机合成，不自动安装、注册、上传、播放、分享或调用在线音色；不会自动停用其他软件。

发行来源、完整内容摘要与许可证见 [PROVENANCE.md](PROVENANCE.md)。
