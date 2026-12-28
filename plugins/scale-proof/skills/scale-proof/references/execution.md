# 执行契约

Python 3.11+、Git 和受信任的 ScaleAtlas v1。只运行已核实来源的脚本。每次一个写者，禁止并发编辑上下文、链接或运行中切换 checkout。用实际 checkout 作为 ROOT，无 Git 时明确指定项目根。以下 PROOF、ATLAS 是各自安装目录的 scripts/proof.py 和 scripts/atlas.py。

1. `python -I -B PROOF status ROOT --atlas ATLAS` 原样返回 Atlas 状态。检查 owner、head、profile、changed、skipped、baseline、ignored。只在 owner 的 .project-context 内操作。无画像或未忽略交还 Atlas。核对画像的 head 与当前提交差异，复查业务路径和跳过项。
2. 经批准后在 owner 的 .project-context/test-scripts 创建独立版本脚本，包含脱敏配置、合成种子、阈值、断言和采样方法。新版本换文件名，保留旧脚本。审查脚本内容及目标隔离后用 `python -I -B PROOF begin ROOT --atlas ATLAS` 从 stdin 输入一个计划 JSON，保存返回的 run。它不会发流量。
3. 手动运行本次已审查的脚本。用 `python -I -B PROOF record ROOT --atlas ATLAS --run RUN` 从 stdin 输入一个结果 JSON。所有输入为 UTF-8。退出 0 成功，2 已归档但未全部通过，其他错误查看 stderr。不要重复提交、修改计划或用旧数据补齐。
4. 查看 reports/RUN.json 和 RUN.md，复核原始采样与报告。最新有实测的记录更新 performance-baseline.md，包括失败。跳过全部仅留报告。保留历史报告供重跑。Atlas 头匹配再核对 conditions、部署、脚本摘要、执行窗口、数据与实际负载；候选需人工确认。过期、脏工作区、无提交、跳过扫描、画像版本或条件变化不得直接比较。先前未通过也不沿用。开始前也检查已有 v1 基线格式，未知格式保留并请用户处理。重复 JSON 键拒绝导入。失败、部分未执行或不可复用的实测记录立即过期。所有窗口均未执行则不刷新基线。

## 容量验收与安全上限

未提供 capacity 的旧计划、竞争、浏览器或短回归只判专项窗口。即使 status 为通过，coverage.conclusion 仍是部分覆盖，不能宣称整体达标。自检夹具只能说明工具链行为。

只有实际获准后才为 step 和 soak 单独生成带 capacity 的计划。以下为字段示意，数值不是授权或默认目标。

```json
{
  "capacity": {
    "source": "reviewA",
    "users": 100000,
    "max_starts_s": 150,
    "max_concurrency": 40,
    "targets": {
      "orders": {
        "share_bp": 10000,
        "concurrency": 32,
        "assertions": ["stockConserved", "drained"],
        "recovery": {"connectionsAfter": 2, "queueAfter": 0}
      }
    }
  }
}
```

- source 是可追溯到已审核脚本内业务比例、环境版本和授权记录的别名。environment 应绑定部署版本，limits 记录实际配置。users 为合成用户基数，rows 为实际业务数据行数，两者分别对照 business.users、data。测试前后都要核实数据分布和热点。
- Atlas v1 字段是文本或 null。CLI 仅采纳正数和识别出的单位，例如 10万用户、30 并发、100 starts/s、2000 rows。区间和自然语言不猜值。online 单列，peak_qps 不替代 target_qps，峰值大于目标时要求复核。只有确认一次启动对应一个目标请求时才允许按 starts/s 对照 QPS。
- share_bp 是目标速率的万分比，合计 10000。接口速率下限为 target_qps × share_bp / 10000，接口并发另行分配，总和不得低于画像 concurrency。缺用户基数、数据规模、目标速率、并发、版本不符或实测不足，容量结果不能通过。画像缺失交给 ScaleAtlas，不自行填补。
- max_starts_s、max_concurrency 是隔离环境授权上限。各接口最高计划档之和超限会拒绝 begin。若授权低于画像，保持上限，缩小验证范围并报告缺口。发生器须独立控速、控并发和停机，归档器无法实时阻断流量。恢复指标按同单位绝对上限逐项检查。先约定实际平台的 CPU、GC、连接和队列等恢复条件，不能随意选无关指标。
- 容量结果顶层除 measured_at、windows 外还需 traces。键为窗口名，值例如 `{"environment":"lab_v2","offset":12,"starts":[1000,1000,1000,1000,1000,1000],"floor":32}`。offset 从本轮共同计时原点起算秒数。starts 按等长且每桶不超过 10 秒分组，合计必须等于窗口启动数，每桶都须达标。floor 为按预定采样间隔实测的最低在途数，归档前核对原始时间序列，不能用峰值代填。
- 本工具采用 step 至少 10 秒、soak 至少 60 秒的证据下限。项目根据 GC、缓存、池和业务周期提高 seconds 与 samples。相同接口、目标速率和并发必须先阶梯后持续，窗口不重叠，全部重复都通过才取最低实际启动速率，再选最高稳定下界。脚本 stable=true 不能替代断言、资源、采样或恢复证据。该下界只描述实测环境，不能外推长期无泄漏或理论容量。
- 混合接口按共同起点和时长并行采样并对齐桶。两阶段都要有同档完整组合，实际份额按每接口至多一条请求取整偏差检查。数值达标仍需人工核实业务来源、环境、授权、真实调用和其他 SLO。

## 分接口历史

运行 `python -I -B PROOF history ROOT --atlas ATLAS`，可附加 `--api orders`。interfaces 下每个接口按归档顺序从新到旧列出实测窗口、目标、延迟、吞吐、状态、条件摘要、环境、代码和画像版本。当前各接口最多一条待核对候选。新失败立即过期，历史同条件标已取代，条件变化标不可比。独立专项比较忽略无关窗口，容量组合保留完整计划。record 的 api_comparison 提供本次各接口与上次记录的比较，comparison 仍指整份计划。

performance-baseline.md 始终维持 Atlas v1 最新测量头。覆盖前按字节摘要把旧头保存为 reports/摘要.v1，结合 RUN.md 中 version.previous 反查。保留这些文件和原报告，不修改旧版本内容。旧版覆盖前未留存的更早头无法重建，gap 表示历史不完整，未校验的旧报告仍可手工核对。旧版单档下界不纳入新结论。摘要校验不提供防恶意篡改的签名保证。

## 本机工具链复验

仓库内 tests/steady.py 使用临时 Git 仓库和真实 ScaleAtlas 创建仅含一名合成用户的测试画像。SQLite 查询刻意等待 100 ms，单客户端闭环按每秒中点重建在途数。此设置只检验分桶、时序和历史保留，不能衡量数据库性能。首次运行初始化事务未提交，openTxnAfter 为 1，报告判为失败。提交初始化事务后重新执行，10.037 秒完成 100 次，60.026 秒完成 598 次。第二轮切换到库存竞争专项后，history 仍返回两个接口，库存短测没有稳态下界。复验命令见仓库 README。

## 输入

运行 `python -I -B scripts/demo.py plan` 查看完整计划示例。approved_isolated 仅在实际获准后填 true。environment、dataset、mix 必须是可查回脚本配置的非敏感别名。limits 是带单位的资源配置数值表，rows 为实际数据量，days 为有效天数（1–365）。command 只记录 python -I -B、node、k6 run、bash 或 pwsh -File 加脚本文件名及可选方案名。严禁写入身份、地址、凭据、原始报文或带参数路径。所有别名以英文字母开头，限字母数字、短横线、下划线，最长 40 字符。人工检查脱敏，过滤器无法判断所有内容。

stages 用唯一窗口名索引，每个窗口一个 api。服务端 phase 取 race、step、spike、soak。starts_s 和 concurrency 至少一项正数，另一项不要求时填 0。seconds、samples 为下限，p95_ms 和 error_rate 为上限，错误率取 0 到 1。其他 SLO 放入 assertions。容量计划按下文核对画像。

页面用 [browser 窗口](web-measurement.md)，其计划、结果与服务端指标不同。混合计划也要带匹配的 environment。

结果包含带时区的 measured_at（测试实际结束时刻，采用 YYYY-MM-DDTHH:mm:ss.sssZ 或显式偏移）与 windows（窗口名到实测对象）。缺失或 null 表示未执行。每窗口记录以下值。

- seconds 是窗口真实秒数。starts 是窗口内启动数，dropped 是本应启动而未启动数，completed 是这些启动中在窗口内完成数（含超时失败），errors 为完成中的错误数。concurrency 为同一口径实测同时在途或同步竞争者数，有启动时峰值必须为正，在脚本说明采样方式。要求持续并发时另加平台期低分位或达标时间比例断言，瞬时峰值不能代替。开放模型允许在窗口内预留排空，整个窗口计入分母。
- rt_ms 包含 min、avg、p50、p95、p99、max，覆盖全部完成样本，零完成时填 null。保留聚合方法，禁止平均各实例分位数。
- assertions 为业务不变量名到布尔值。resources 为指标名到非负数字（键含单位与阶段）。stable 根据预先约定的资源、恢复和窗口稳定条件给布尔值，缺证据填 null。bottleneck 为已证实的瓶颈别名，无法确定用 unknown。
- 断言、稳定性或 SLO 失败优先于环境不足。丢弃、未完成、负载不足、样本或观测不足不能通过。同一 api、starts_s、concurrency 的 step 与 soak 窗口须全部通过，取其中最低实际启动速率，再按接口取最高下界。不同并发模型、业务比例或环境分别开测，仍需复核目标档与实际波动。不同接口的最高值不可相加。

CLI 校验结构、快照和部分数值关系，无法证明数据来源或实际授权。汇总前保留脱敏计数和必要时序，交叉检查发生器、服务端和业务存储。

## 结构化画像互操作

优先读取 ScaleAtlas 的 profile.business_targets：六项固定单位为 users/online（用户）、concurrency（同时在途请求）、peak_qps/target_qps（请求/秒）、data（数据记录数）。数值必须是 Atlas 确认记录的 value，且 basis 与当前 business 文字一致。旧画像可以解析无歧义的单个数值用于探索，但容量结论标注 unconfirmed_structured_targets 和部分覆盖；新画像缺项或旧基准漂移时不从文字回填，明确等待 Atlas 确认。报告 target_source 说明来源。ScaleProof 始终只读画像，旧基线头、历史报告及专项验证不受影响。
