# MangaLetter

为漫画插画与系列图文添加用户提供的台词，支持保护区域、自动排版、竖排气泡、手机预览和局部修改；保留原图，不自动上传。

- 版本：0.1.0（[固定公开提交](https://github.com/xie480/MangaLetter/commit/0b217b0502054dced3d898319498fbe2fab1b894)，尚无独立 Release 标签）。
- 依赖：Python 3.10+、Pillow、fontTools 及有授权的 CJK 字体。依赖按上游说明在虚拟环境中准备，字体不随插件分发。
- 安装：`codex plugin add mangaletter@my-codex-marketplace`。参照 [Skill 入口](skills/mangaletter/SKILL.md) 和 [中文 README](skills/mangaletter/README.md) / [English](skills/mangaletter/README.en.md)。
- 权限边界：仅处理用户授权的图片和台词，不修改源图；不自动调用生图模型、上传作品、发布或接入 HueLoom。

固定来源及校验摘要见 [PROVENANCE.md](PROVENANCE.md)。
