# 本地交互协议 v1

用 Python 3.11+ 执行 Skill 根目录的 `python -X utf8 -B scripts/pilot.py`。UTF-8 stdin 一次一个 JSON 对象，stdout 一行 JSON，退出 0 才算成功。禁止用命令行参数传私有内容。PowerShell 示例见 README。

读请求形如 `{"v":1,"action":"show","data":{"section":"training_tasks"}}`。写请求额外提供整数 rev 和唯一非空 request，初始 rev 为 0，其余取最新返回的 rev。相同请求原样重送返回原响应，改动任何字段须换 request。回执可能旧于当前修订，继续写前 show。失败返回 error，不重试变更后的载荷。库路径由 INTERVIEWPILOT_HOME 指定，默认当前用户 LOCALAPPDATA 下 InterviewPilot。路径必须为绝对路径。

## 操作与 data

- init 使用空对象。仅第一次显式新建。
- show 可省略 section 读取完整私有视图。优先指定 interviews、profile、training_tasks、training_results、plans、mocks。映射分区可加 id 获取单条。profile 的键是 JSON 编码的 [执行方,主题,栈,版本,考点,专项轮次]，不适用的值为 null。evidence.ref 为任务 ID 或 [轮次 ID,复盘序号]。
- archive 需要 id、company、department、role、round、time、jd、resume、daily。时间为带偏移 ISO 8601，daily 为当天投入上限分钟，部门、简历未知可传 null。id 自选唯一短标识。
- update 传 id 和要变更的 time、daily、status、result。状态限准备中、已面试、取消。结果用用户原话。未给结果不传。
- analyze 传 id 和完整 points 数组。同轮 topic 唯一，变更前内容保留在 history。只允许准备中。下面是一个合成点，jd 和 resume 必须分别是原材料的连续子串，简历无依据时填 null。

```json
{
  "topic":"异步通知","jd":"订单处理","resume":null,
  "project":"仅简历自述，未核实","gap":"未知","scope":"公共",
  "owner":"InterviewPilot","difficulty":"中等","focus":"失败恢复","minutes":20,
  "sources":[{"kind":"推断","basis":"JD 提到订单处理，通知方案未披露"}]
}
```

gap 为优势、缺口、未知。scope 为公共、专项。owner 为 InterviewPilot、bagu-drill、AlgoDrill。八股必须额外提供 stack、version、pid。每条 sources 有 kind 和 basis，kind 为推断、通用、未知、原帖。原帖还必须有 url（HTTPS）、published 和 accessed（YYYY-MM-DD）、match（岗位和轮次匹配说明）。程序检查结构与日期，正文真实性由执行检索的 Agent 核验。

- plan 传 minutes（本次剩余正整数分钟，最多 1440）。返回 tasks、backlog、at。priority 按是否在 24 小时内、薄弱程度、能力缺口、不同原帖链接数和剩余天数升序排列。公共项仅在执行方、主题、栈、版本、考点、难度和重点相同才合并，专项还区分轮次。按最近截止时间、每日限额与可用时间截断。当天已派发的进行中和已完成任务按分配分钟预留，按系统本地日期切日。重新规划替换未派发任务，进行中保留。不是实际计时器。
- dispatch 传 task（如 t1），返回 v、id、owner、topic、difficulty、focus、minutes，八股另含 stack、version、pid。进行中使用原任务继续。八股需设置可信 BAGU_DRILL_ROOT，读取 panel，拒绝占用中的场次。Agent 依包驱动原 Skill，不改对方数据库。cancel 传 task 中止本地任务。
- finish 只收 InterviewPilot 的 task、question、answer、outcome、reason，可选 retest_of 指向同能力已完成任务。outcome 仅为独立完成、需补强、未知。
- collect 在八股域收 task、sid、tid、consent=true。原场次须在 dispatch 后开始且结束，同栈、版本、pid，已答并有非待复核判分。返回原始问答、判分历史和复测父题。相同 tid 只计一次。专项原库仍是权威，收取后若原判修订，本地历史快照不会自动刷新。
- begin 传 id、mock（新模拟 ID）。agenda 只读，传 mock。turn 传 mock、stage 和 question、answer、more（布尔）；八股、算法阶段改用对应的 task 或 skip（文字原因）。每步返回 next 和 count。顺序为自我介绍、公司岗位、项目深挖、八股、场景设计、算法、反问。中断时查 mocks 的 turns 恢复上下文。
- review 传 id、source（回忆、录音转写、模拟）、consent=true、items。真实复盘可附 result，模拟须附 mock 并已结束。每项含 topic、question、answer、outcome、cause、next。answer 为 null 时 outcome 必须未知。模拟原问原答须与记录一致。返回 hit、unexpected、unreported 和 next。真实复盘结束该轮；模拟不改变真实结果。专项观察记在主持人域，只影响排期，不替代专业判题。
- contract 只读。用 tests/algo.json 中的对象作为 data。任务只交接 v、id、owner、topic、difficulty、minutes、focus；结果含 v、task、owner、submission、verdict、independent、retest_of、answer。双方 v=1，owner=AlgoDrill。task 对应 id，submission 为非空提交标识，verdict 为 AC、WA、TLE、MLE、RE、CE、UNKNOWN 之一，independent 为布尔，retest_of 为上次提交 ID 或 null，answer 为原提交文本。调用只验证格式与关联，始终返回 connected=false，无任何导入权限。真实联动走下面的专用入口，另支持 OLE。

## 算法联动

设置 ALGODRILL_ROOT 为受信任的 AlgoDrill 绝对路径，另设项目外的 ALGODRILL_HOME 和本机 JAVA_HOME。未配置时算法保留未接入状态，配置后重新 plan。dispatch 可按需额外提供 company、role，不传简历。返回 v1 包和唯一 ticket，算法端同票同包复用场次。失败时在原任务重试，已成功时用 show 查询 packet。

在 AlgoDrill 根目录以 python -B -X utf8 app.py 接收 JSON 标准输入，传 action=open、sid=ticket 的实际值。返回链接包含临时密钥，仅本人使用。仅运行已确认可信的本机 Java，Job 不限制文件和网络权限。

用户同意将代码存入本面试库后，collect 只传 task、submission 和 consent=true。CLI 向专项 result 读取判定，核对包、时间和提交归属。独立 AC 才记独立完成，UNKNOWN 记未知，其余记需补强。原请求重送沿用原回执，新请求无法重复导入。取消不删除专项训练记录。

## 信任边界

本机账户和同账户下的 Agent 受信任。所有跨域结果按操作路由，禁止外部直接写 profile 或伪装专项判分。此接口不提供多用户认证。授权布尔值只记录用户同意，不能代替先征得授权。领域记录按证据追加，未知不计分；有独立完成且成功占至少一半为掌握，至少两次成功且超过一半为熟练，其余已测为薄弱。
