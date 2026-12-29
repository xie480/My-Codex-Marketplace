---
name: algodrill
description: 中文 Java ACM 算法陪练。用户要求每日一题、Hot 100、公司或题型专项、错题复练、限时模拟笔试、算法复盘，或 InterviewPilot 已派发算法任务时使用。仅 Windows 本机可信代码。
---

# AlgoDrill

在本 Skill 目录运行 `python -B -X utf8 app.py`。每次经 UTF-8 stdin 输入一个 JSON 对象，退出 0 后再读取 stdout JSON。不要把代码、任务、个人数据写入命令行、仓库或远端。仅用户本人及获信任的本机 Agent 使用。

## 询问与启动

- 先用 `{"action":"daily"}`。有 question 才展示问题和三个选项。返回 sid 表示今日已建场，可询问是否恢复。用户主动要求开始就直接开始。
- 用户选现在开始时传 `{"action":"daily","choice":"start"}`，可带 company、role、topic。只在返回 url 后给出本人可用的私有链接。无响应、机器离线或启动失败时如实说明并等待恢复。用 list 和 open 恢复原场，避免重复建场。
- 选稍后传 choice=later，按返回 wake 在同日提醒一次。选跳过传 skip。用户未选时间时不得启用持久提醒。明确选定时间、时区和频率后才由宿主创建提醒，触发时重新读 daily，不提前开服务。离线跨日只问当天。
- 专项用 new，mode 取专项训练、公司专项、错题复练或模拟笔试。专项给 topic，公司给 company，笔试给 minutes。然后传 `{"action":"open","sid":"实际场次ID"}`。未命中说明条件，不能暗自放宽。
- 只有来源可信且用户确认的代码才可在本机运行。Job Object 不能隔离文件或网络。默认由本人在 GUI 勾选，禁止替用户勾选、自动执行粘贴内容或关闭限制。

## 陪练和复盘

不要主动展示题型、解法或频次。用户求助后一次只给一级，调用 hint 并传 sid、problem，依次给方向、突破点、伪代码、完整 Java。模拟笔试及面试任务禁用提示，不从文件取答案。不能用样例结果代替正式判题。

用 view 加 sid 回读，核对本场提交 id 和 verdict。未提交就说明没有评测证据。模拟等交卷后再统一复盘。历史只在本人同意时引用。让用户先解释思路，结合代码核对时间空间复杂度，分析错误根因和遗漏边界，提出一个同类迁移问题。区分独立作答与看过提示。确认后用 review 传 sid、problem、submission、complexity、cause、transfer，已保存的复盘不覆盖。用 profile 读取复习日期，不把单次 AC 或失败当作长期结论。

## InterviewPilot

InterviewPilot dispatch 已经创建真实场次。使用 ticket 作为 sid 调用 open，禁止另建同名任务。提交后仅在用户授权保存代码和结果时，向 InterviewPilot collect 传 task、submission、consent=true。由对方调用本地 result 验证原始提交。禁止手填判定、修改其他 Skill 的库或拿普通场次替代。八股交给 bagu-drill。

更多入口、目录、安装和资源限制见 [README](README.md)。
