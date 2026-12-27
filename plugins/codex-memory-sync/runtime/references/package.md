# 精细增量包协议（schema 2）

新生成的 ChatGPT/Dot 增量必须使用 `schema: 2`。每个 JSON 文件只包含一个来源：`dot`、`chatgpt`、`codex`。旧 schema 1 包可重放，不会删除已保存的精细字段。对于已有记录沿用稳定 ID；新增/改变的项目或任务必须提供完整的 handoff details，而不只是一句话。新云端记录必须有最小可核验来源证据。源选择和覆盖范围如实说明，不声称能取得完整原生记忆。

```json
{
  "schema": 2,
  "source": "dot",
  "batch_id": "synthetic-20261225-002",
  "observed_at": "2026-12-25T12:00:00Z",
  "coverage": "synthetic example only; not an actual source",
  "records": [
    {
      "id": "example-project",
      "category": "project",
      "project": "example",
      "text": "Synthetic project summary.",
      "status": "active",
      "confidence": "confirmed",
      "evidence": ["synthetic fixture"],
      "details": {
        "goal": "Implement an example project.",
        "current_state": "PRD v0.2 approved; implementation pending.",
        "decisions": ["Use Python CLI."],
        "next_actions": ["Read the PRD, implement and test."],
        "blockers": ["Environment not yet connected."],
        "artifact_coverage": "verified",
        "artifacts": [
          {"name": "PRD", "kind": "document", "location": "D:\\Example\\doc\\PRD.md", "version": "v0.2", "status": "verified"}
        ]
      }
    }
  ]
}
```

示例仅用于说明，不能写入真实记忆。ID 稳定、小写 ASCII，允许字母数字及 . _ -，不使用保留设备名。category: profile/preference/project/task；project 类别必须带 project ID；其他可空。status: active/completed/superseded；confidence: confirmed/inferred。evidence 为简短来源证据或用户可打开的引用，不能伪造。时间须带时区。

## 云端精细摘要：可直接交接与恢复

项目/任务的 details 必填：goal、current_state、decisions[]、next_actions[]、blockers[]、artifact_coverage、artifacts[]。按实际证据写清楚目标、已确认约束、进行到何处、结果/版本、未决条件、下一步。不要将任务计划当成已完成。优先从实际 Page、Library 文件元数据、工作目录、Git 记录或工具实际结果核实文档路径和链接。PRD/架构/实现规划、源码仓库/分支提交、工作流 JSON、最终产物/验收报告、相关任务入口分别记录；不能只写「已完成 PRD」。资料很多时保留足以接手的关键路径，并用单独记录链接同一项目。profile/preference 可选 details，仍应明确适用范围、例外及证据。

artifact.kind: document/repository/workflow/output/reference/other。status: verified（当前已核对存在或可访问）、reported（用户/历史报告但未复核）、missing（已确认缺失）、unknown（位置未知）。location 必须为 Windows 或其他本机绝对路径、`library:/文件夹/文件名`、或可访问 HTTPS URL；unknown 时可为 null。version 为实际版本、Git SHA、日期或 null，绝不猜测。artifact_coverage: verified/partial/none/unavailable；verified 至少一项且全部 verified；有已知未核对的资料用 partial，不能判断则 unavailable，无关联资料用 none。对离线来源可保留之前已核对位置及状态但不谎称最新验证。不能包含凭据或临时签名访问 URL。

搜索覆盖摘要与详情内的 PRD/路径和决策；Markdown 源文件及项目导出均保留详情。相同基本事实的多来源详情可并存、不会仅因额外补充文件地址误判为冲突。真实内容变化才新增历史。如果后续对精细记录做修订，提供完整 details 以免无意丢失资料。对同一来源重放旧包时不会清空已保存详情。

每次采集针对真实变化生成唯一 batch_id；旧版本会话或资料未重现不等于删除。仍然遵守既有的脱敏、权限与历史恢复原则。
