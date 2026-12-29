<h1 align="center">InterviewPilot</h1>

<p align="center"><strong>简体中文</strong> · <a href="README.en.md">English</a></p>

<p align="center">
  <strong>把每一场真实面试，变成一份有证据、可执行、会更新的备战计划。</strong><br>
  面向中国大陆技术研发岗实习与校招的面试备战 Skill
</p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/Platform-Windows-2563eb">
  <img alt="Python 3.11 or later" src="https://img.shields.io/badge/Python-3.11%2B-3776AB">
  <img alt="Local encrypted storage" src="https://img.shields.io/badge/Storage-DPAPI-5B8C5A">
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-green.svg"></a>
</p>

<p align="center">
  <a href="#核心功能">核心功能</a> · <a href="#在-codex-中使用">安装与使用</a> · <a href="#专项联动和验证">专项联动</a> · <a href="#数据边界">数据与安全</a>
</p>

---

Windows 上的中文面试备战 Skill。告诉它“我周五有后端一面，今天能练 45 分钟”，它会按 JD、简历和已有训练证据分配时间。多个轮次可以共用一次知识训练，项目追问按场次保留。用户发起才运行，没有后台任务。

## 核心功能

| 阶段 | InterviewPilot 做什么 |
| --- | --- |
| 面试建档 | 管理多家公司、岗位、JD、轮次、面试时间及可用的备战时间 |
| 情报与差距 | 区分原帖可核验的面经、合理推断、通用考点和未知信息 |
| 动态备战 | 合并公共考点、保留岗位专项，依据截止时间和训练结果重排 |
| 综合模拟 | 按自我介绍、项目深挖、专业考察、场景设计与反问逐步推进，结束后统一复盘 |
| 面后复盘 | 对照实际问答与预测，保留历史证据，更新能力画像及下一轮准备方向 |

**使用流程：** 建档 → 分析 → 动态排期 → 专项训练 / 综合模拟 → 复盘 → 画像更新。

### 三个 Skill 的分工

| Skill | 职责 | 当前状态 |
| --- | --- | --- |
| InterviewPilot | 面试分析、项目追问、备战统筹和综合模拟 | 可独立使用 |
| [bagu-drill](https://github.com/xie480/bagu-drill) | 专业八股出题、考察和复测 | 已验证原 CLI 联动 |
| AlgoDrill | Java ACM 算法训练与真实判题 | 配置可信目录后可派发和回读真实提交 |

InterviewPilot 不复制专业题库，不替另一个 Skill 判题。没有安装专项 Skill 时，仍可独立建档、分析、模拟和复盘，并明确标记未接入的环节。

## 在 Codex 中使用

需要 Windows、Python 3.11+ 和支持 Skills 的 Codex。运行时仅依赖 Python 标准库和系统 DPAPI。在仓库内可直接让 Codex 阅读 [SKILL.md](SKILL.md) 并按它执行。要安装到个人 Skills 目录，在仓库根目录用 PowerShell 执行以下命令。目录已存在时先核对，避免覆盖。

```powershell
$target = Join-Path $HOME '.agents\skills\interview-pilot'
if (Test-Path -LiteralPath $target) { throw '目标已存在' }
New-Item -ItemType Directory -Path $target -Force | Out-Null
Copy-Item -Path SKILL.md,README.md,README.en.md,LICENSE,agents,references,scripts,tests -Destination $target -Recurse
```

在能发现该 Skill 的新会话里输入以下任一请求。

- “用 $interview-pilot 给我建两场面试档案，按 JD 找出需要源码佐证的经历。”
- “开始备战。我今天还有 40 分钟，先练两家公司都要问的内容。”
- “按第二轮做完整模拟。一次只问一题，结束后统一复盘。”
- “这是我的面试回忆，允许保存这些问答。哪些问题没预测到？”

公司面经搜索、阅读授权源码、分析和主持由 Agent 执行。CLI 负责约束证据、保存原答、排期和校验回执。只有原帖正文可核对才作为原帖记录。断网也可以基于 JD 做带标记的推断。

## 不安装也能验证

<details>
<summary>查看完整 CLI 建档、分析及排期示例</summary>


在仓库根目录用 PowerShell 7 运行。下面只操作随机生成的 D 盘合成库，结束后恢复当前终端原来的配置。

```powershell
$oldHome = $env:INTERVIEWPILOT_HOME
$oldEncoding = $OutputEncoding
try {
    $OutputEncoding = [Text.UTF8Encoding]::new($false)
    $env:INTERVIEWPILOT_HOME = "D:\Codex\InterviewPilot\demo-$(New-Guid)"
    '{"v":1,"request":"new","rev":0,"action":"init","data":{}}' | python -X utf8 -B scripts/pilot.py
    '{"v":1,"request":"a","rev":1,"action":"archive","data":{"id":"demo","company":"示例公司","department":null,"role":"后端","round":"一面","time":"2035-03-01T10:00:00+08:00","jd":"订单处理","resume":null,"daily":60}}' | python -X utf8 -B scripts/pilot.py
    '{"v":1,"request":"b","rev":2,"action":"analyze","data":{"id":"demo","points":[{"topic":"异步通知","jd":"订单处理","resume":null,"project":"待核实","gap":"未知","scope":"公共","owner":"InterviewPilot","difficulty":"中等","focus":"失败恢复","minutes":20,"sources":[{"kind":"推断","basis":"订单处理"}]}]}}' | python -X utf8 -B scripts/pilot.py
    '{"v":1,"request":"c","rev":3,"action":"plan","data":{"minutes":15}}' | python -X utf8 -B scripts/pilot.py
    '{"v":1,"action":"show","data":{"section":"training_tasks","id":"t1"}}' | python -X utf8 -B scripts/pilot.py
} finally {
    $env:INTERVIEWPILOT_HOME = $oldHome
    $OutputEncoding = $oldEncoding
}
```

预期修订号从 1 到 4，末次独立进程读到 t1 分配 15 分钟，原目标 20 分钟。继续使用时按 [完整协议](references/protocol.md) 传入对应 action 和 data。真实私有资料不要写进 shell 历史。

</details>

## 数据边界

默认库为 `%LOCALAPPDATA%\InterviewPilot\private.sqlite3`。可在启动 Codex 前设置 INTERVIEWPILOT_HOME 指向当前账户专用、非仓库、非云同步的绝对目录。变更路径不会迁移旧库。首次使用显式 init。每次写入串行更新整个加密快照，适用于个人文本资料。历史、回执和画像保留在同一库中。

使用 [Windows DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) 当前用户范围。相同账户下的进程可能解密，不能防止同账户恶意程序、历史快照回滚或屏幕泄露。复制数据库到另一台机器不保证能恢复。不自动备份或同步。授权录音只接收已转写文字。聊天、工具输出和其他 Skill 的数据不在该库保护范围内。

## 专项联动和验证

把 BAGU_DRILL_ROOT 设为可信 bagu-drill 根目录。原 Skill 沿用自己的数据路径和授权流程。InterviewPilot 通过 panel 检查场次，Agent 按交接包调用原 CLI，结束后经授权用 recap 回收匹配的答案与判分。没有可用安装时仍能独立建档、分析、模拟和复盘。

配置 `ALGODRILL_ROOT` 后，算法任务由 [AlgoDrill](https://github.com/xie480/AlgoDrill) 选题。用 dispatch 返回的 ticket 作为 AlgoDrill 的 sid 调用 open，打开本机 Java 工作台。只运行本人确认可信的代码。Job Object 限制资源，不能隔离文件或网络。获得同意后用 collect 回收提交，原代码和判定会进入当前面试库。未配置时保留[离线协议样例](tests/algo.json)。

```powershell
$env:BAGU_DRILL_ROOT = 'E:\YilenaCode\bagu-drill'
$env:ALGODRILL_ROOT = 'E:\YilenaCode\AlgoDrill'
python -X utf8 -B -m unittest discover -s tests -v
```

测试在 D:\Codex\InterviewPilot\acceptance 下创建独立合成库，覆盖子进程重开、竞争写入、密文损坏、多场排期、模拟、复盘、跨域拒绝和专项协议。未设置相应 ROOT 时跳过该专项联调。算法联调需要本机 JDK 与 pywin32。测试不依赖个人库，不代表容量验收。新会话发现、真实录音转写、真实用户训练未验收。

## 机制参考

[Cracked](https://github.com/nishant-Tiwari24/cracked) 与 [Interview Skill](https://github.com/shengxuan-create/interview-skill) 仓库标示 MIT。[Prepare Interview Pack](https://github.com/qinkio/prepare-interview-pack) 与 [Interview Prep Skill](https://github.com/YadongWang-a/interview-prep-skill) 未确认明确授权。仅参考机制，未复制其代码、提示词或资料。

## 开源许可

本项目采用 [MIT License](LICENSE)。机制参考的第三方仓库未被复制，保留上述来源说明。
