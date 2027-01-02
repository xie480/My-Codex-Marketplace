# CreatorPulse · 创脉 v0.1.0

[English](README.en.md) · [浏览器操作手册](SKILL.md) · [完整合成输入](examples/demo.json) · MIT

在一次投稿之后，用同龄历史作品回答三个问题。曝光增长了吗？看到作品的人如何互动？下一期可以只改变哪个因素？授权 Agent 观察页面并整理证据，Python 3.11+ 标准库 CLI 保存和计算，用户决定投稿。无需后台服务。没有内置浏览器登录、网络访问、监控调度、消息推送或发布操作。

## 用合成数据试跑

在包目录执行。示例使用专属 test 库和演示阈值。新库只建一次，重复导入返回 new=0。示例第二阶段 100 次播放、10 次互动、2 个吸粉，计算结果为 0.1 与 0.02。历史样本不足，建议只作探索。

```powershell
$db = Join-Path 'D:\Codex' ("pulse-" + [guid]::NewGuid() + ".sqlite")
$a = @('--db',$db,'--mode','test','--owner','demo')
python -B creatorpulse.py --version
python -B creatorpulse.py schema
python -B creatorpulse.py init @a --confirm
python -B creatorpulse.py validate @a --file examples/demo.json
python -B creatorpulse.py import @a --file examples/demo.json --confirm
python -B creatorpulse.py history @a --id demo1
python -B creatorpulse.py plan @a
python -B creatorpulse.py analyze @a --id demo1
python -B creatorpulse.py recommend @a
python -B creatorpulse.py report @a --period day --at 2026-12-20T18:00:00+08:00 --through 12
python -B creatorpulse.py report @a --period week
python -B creatorpulse.py report @a --period month
python -B creatorpulse.py alerts @a --growth 4 --interaction 0.09 --low 20 --confirm
python -B creatorpulse.py feedback @a --id pref --confirm
python -B -m unittest -v
```

## 输入与权限

- 每个库绑定一个抖音稳定账号 ID 和 test 或 live。先核对用户指定身份与存储授权。仅限包外绝对路径，已有文件不覆盖。SQLite、输入和标准输出均为**明文**，使用当前用户受限目录，禁止放进仓库、公开日志或同步盘。确认参数只表示操作者授权，不提供身份认证。凭据关键词过滤不能代替人工脱敏。未授权不得保存、备份、传输或导出。
- UTF-8 JSON 数组，每行事件包含 kind、id、rev、at、data。也可使用严格 CSV 表头 `kind,id,rev,at,data`，最后一列为正确转义的 JSON 对象。schema 列出字段及枚举，示例覆盖所有事件。ID 用字母数字、下划线、点或短横线，最多 100 字符。时间带时区，统一换算北京时间。先导入依赖对象。validate 在事务中演练并回滚，import 整批提交。相同版本内容冲突、跨后台账号、错误媒体和重复观测均拒绝。
- 每类 ID 从 rev=1 连续递增，修订提交完整 data。新观测用新 ID，快照更正保持原 at、来源、对象和周期。history 返回全部版本，--id 按 ID 跨类型过滤。读取可用 --at 指定截止时间，配合结果的 revision 作 --through 重放历史前缀，需相同代码版本。单独 --at 会纳入后来对旧时点的更正。alerts 和 feedback 读取当前账本，不接受 --through。
- work.id 等于平台作品 ID（data.work），状态变化修订原记录。pages、url、tags、inferred 可省，链接仅限 www.douyin.com 的 https video 或 note 路径加作品 ID。tags 为确认文本，inferred 为推断，不重复。键为 ip character genre theme emotion series episode aspect cover title topics bgm material holiday event interval fans narrative visual。未观察到则省略。fans、interval 等按同一分档录入，便于可比筛选。
- snapshot 用 account、source、scope、period、metrics；作品另加 work。public 只记实际可见的 plays likes comments shares saves followers，后者限账号。center 来自正常后台，export 来自核准导出。阶段用 stage 和 lifetime；overview、daily、fans 用相同起止日，例如 2026-12-19/2026-12-19，window 用闭区间日期。总览次日 12 点，作品和粉丝次日 10 点前仅接受 delayed。后台口径不同要拆行。修订或重复读取不要另造时间。
- 作品通用指标为 plays likes comments shares saves gained ctr interaction。图文另有 images（平均浏览张数）、expand、swipe，视频另有 completion completion5 bounce2 duration（秒）。账号支持通用、视频汇总及 followers net lost returning posts active（可核实的活跃小时 0–23）peer_index（同类比较数值，保持相同定义）。计数用整数，仅 net 可负，比例用 0–1。缺失可写 unknown login threshold private delayed offline denied dash，未采集字段省略，横杠不填零。不根据公开点赞反推播放或后台指标。
- peer.id 是对标账号，tier 控制候选、同量级、成长、成熟与移除。trend 写证据日期 at、到期时间 expires、条件、可行性和 canon/IF。comment 只存批次聚合计数，quality=valid 才计入。experiment.samples 与本人作品数组长度一致。block 同一故障从 open 改 resolved。draft.id 等于 draft，link.id 等于 work，配对需本人作品、相同 published 和已存在稿件。signal 按维度和值记录偏好或证据，works 仅本人 ID，start/end 为证据时间，confidence 用 low/medium/high。具体字段见 schema。

## 官方导出与 HueLoom

原生 UTF-8 CSV 可在 validate 和 import 后用 `--file 私有.csv --mapping 映射.json`。以下为假设表头，实际导出格式待核对。表头顺序必须完全一致。先登记作品，每批一个来源周期和实际时间，每个作品一行。账号文件 work_column 设 null，每批一行。batch 取稳定批号，百分号换算为小数，空白和横杠分别记 unknown 与 dash。Excel 工作簿需由用户核准转换为 UTF-8 CSV，保留长 ID 文本精度。

```json
{"headers":["作品ID","播放数","划走率"],"account":"demo","scope":"stage","period":"lifetime","at":"2026-12-20T18:00:00+08:00","batch":"example","work_column":"作品ID","metrics":{"plays":"播放数","swipe":"划走率"}}
```

HueLoom 最小只读输入为示例中的 draft 事件数组。link 为独立确认记录。feedback 仅输出指定 enabled 的 platform 或 experiment 信号，需要区间内匹配标签和播放快照。只附确认配对、样本、播放和可用转化，不附完整后台或评论。少于五篇或混合来源、阶段、媒体时降为 low 并标 pending。接收方按 id、rev 去重，同版本内容变化须复核。输出到终端不代表已经同步。

## 如何读结果

plan 给出 1、6、24、72、168 小时节点，前后 20% 内按最近观测选样，错过后只补看当前数据。analyze 的 paths 保留各来源实际轨迹，--id 聚焦作品及路径，其他背景仍为账号全局。互动分子为赞、评、转、藏之和，吸粉分子为 gained，均除以同一行正播放数，缺项不算。平台原值独立保留。速度按实际小时差计算。

同龄基准匹配来源、媒体、体裁和已填粉丝档、节日、活动、间隔、话题。五篇起标注四分位外观察，非显著性检验。groups 分组键依次为来源、阶段、媒体、体裁、维度、值。recommend 用可比 24 小时时段中位数、活跃小时或探索时段；稿件 reasons 依次表示明确采用、催更、有效热点、历史样本覆盖。具体选题由 Agent 再核对人设、素材和账号近况。

report 输出 JSON。日和周滚动 24 小时和 7 天，月按日历回退，日结取截止日前完整统计日。change、year_change 为同来源同口径完整等长区间的绝对差值，缺日只列已见合计与天数。阶段记录按实际观测时间归期。alerts 消费新增事件并在本地记账，重复拉取静默。growth 为每小时播放增量，interaction 为每播放互动量，low 为连续三天日播放低于阈值。未给数值只检查状态变化及未解决阻塞。阈值与执行时钟由用户另行确认。

本版仅用合成数据验证。未验证真实浏览器采集、原生文件布局、真实报告或 HueLoom 消费。没有启用任何定时任务。

## 保存运营账号与读取即时值

沿用上面的合成库变量。真实使用时先在正常页面核验 owner 和主页属于同一账号。public-id 填规范主页 https://www.douyin.com/user/ 后的稳定路径段，不能填昵称、短链、查询参数或凭据。

```powershell
python -B creatorpulse.py config-set @a --public-id synthetic_A --nickname Demo --confirm
$env:CREATORPULSE_PROFILE = $db
python -B creatorpulse.py config-show
python -B creatorpulse.py config-verify
python -B creatorpulse.py report --period day
```

配置写入原私库的 profile 表。只有 config-set 才创建表，旧库无需迁移。重复设置需原 owner、mode、public-id 和确认，仅昵称可变。config-show 展示目标与来源分工，config-verify 复查本地路径及绑定，均不联网。私库不可随意复制或搬迁后继续用，另一个账号请新建独立库。环境变量仅在当前 PowerShell 会话生效，也可逐次传 --profile 绝对路径。显式 --db 使用旧的三参数模式并优先于环境变量。不要将凭据写入命令或配置。

```json
[{"kind":"snapshot","id":"liveA","rev":1,"at":"2026-12-20T14:20:00+08:00","data":{"account":"demo","source":"public","scope":"realtime","period":"lifetime","metrics":{"followers":31,"likes":84,"posts":3}}}]
```

账号即时累计使用 realtime 和 lifetime，不带 work。followers、likes、posts 分别为粉丝总数、总获赞和可见作品数，仅填实际可见项。每次新观测使用独立 ID。日周月报各区间的 realtime 保留同日多点，delta 只比较相同账号同一来源的相邻可用字段，from_ref 指向前次观测，可能在区间外。缺值不算差，同值差为零。latest_account 按来源和指标列出区间内最近可用值与时刻，不进入日结合计、同比或环比。

observations 列出区间内本人公开作品的全部实际阶段观测，含未命中标准时点的 stage=null。latest_works 按作品、来源、指标列出最近可用值。缺失播放时仍可展示点赞。groups 和同龄基准只用标准阶段代表点。不要累加累计快照或把较早的可用值称作刚刚观测值。

对受测试或人工互动影响的 stage、realtime，在 data 标记 intervention 为 test 或 manual。已入库的观测用原 ID 递增版本更正。平台值原样保留，受影响点不生成相邻增量，不作同龄样本、阈值增长依据或反馈样本。标注逐点生效，后续累计值仍受影响时继续标注，日结指标需另行说明干预，不能自行扣减。
