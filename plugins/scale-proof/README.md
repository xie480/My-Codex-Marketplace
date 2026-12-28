# ScaleProof

依赖真实项目上下文的高并发正确性、性能与稳定性验证 Skill。

- 上游版本：[v0.2.0](https://github.com/xie480/ScaleProof/releases/tag/v0.2.0)。
- 运行环境：Python 3.11+、Git；需单独安装可信 ScaleAtlas v1（建议本市场的 1.1.0），确保已确认项目画像。核心 CLI 使用 Python 标准库；浸泡附加采样需 psutil，浏览器复验另需 Node.js、Playwright 与 Chrome，均不自动安装。
- 安装：`codex plugin add scale-atlas@my-codex-marketplace`，再 `codex plugin add scale-proof@my-codex-marketplace`。
- 使用：`$scale-proof 审查当前服务的并发缺陷，先静态审查并给出测试计划`。通过当前会话实际加载的 ScaleAtlas 安装目录定位其 scripts/atlas.py，核对来源与版本；不猜测路径，不运行来历不明的脚本。
- 数据与授权：只读 profile.md。没有已确认画像先交由 Atlas 建档。执行测试前必须得到针对明确隔离环境、合成数据、速率与资源预算、时长和停止条件的授权；没有授权时只做审查、设计，标记未执行。禁止访问生产、共享或未知目标。内置 demo 仅自检，不代表真实业务容量。
- 入手阅读 [SKILL.md](skills/scale-proof/SKILL.md)、[执行规程](skills/scale-proof/references/execution.md)。

原始完整 Skill 与 MIT、第三方说明保留。见 [PROVENANCE.md](PROVENANCE.md)。
