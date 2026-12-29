# AlgoDrill

[简体中文](README.md) · [English](README.en.md)

**在 Windows 上练 Java 笔试。** 每天从 Hot 100 选一道题，在浏览器写完整的 `Main`，用本机 JDK 编译和判题。练完可以回看当时的代码、提示记录和下次复习日期。

[快速开始](#快速开始) · [练习与复盘](#练习与复盘) · [使用 Skill](#使用-skill) · [数据与安全](#数据与安全) · [验证与来源](#验证与来源)

![浏览器实测。左侧为第 3 题，中间为 Java 编辑器，右侧是 8 组通过的结果](assets/workbench.png)

> 截图使用合成训练库和仓库参考解。**仅运行自己确认可信的程序。** Java 进程拥有当前 Windows 用户的文件和网络访问权限。请勿将服务转发到公网。

## 快速开始

准备 Windows、Python 3.11+、完整 JDK 和现代浏览器。实测环境为 Python 3.13.7、pywin32 311、JDK 25 和 Chrome。无需容器或远程判题服务。

在 PowerShell 进入仓库根目录。若已有可用的 JAVA_HOME，跳过 JDK 路径示例。虚拟环境应放在仓库外，运行 InterviewPilot 时使用同一个 Python 环境。

```powershell
$env:ALGODRILL_JDK = 'F:\JDK'  # 改为本机 JDK 根目录，包含 bin\javac.exe
python -m pip install -r requirements.txt
'{"action":"daily"}' | python -B -X utf8 app.py
```

确认开始后执行以下命令。程序会编译并运行内置探针，通过本机 HTTP 健康检查后才返回链接。

```powershell
$today = '{"action":"daily","choice":"start"}' | python -B -X utf8 app.py | ConvertFrom-Json
if ($today.url) { Start-Process $today.url } else { $today }
```

链接里的临时密钥只供本人使用。点右上角 **退出** 会保存草稿并关闭该服务。只关页面不会主动停止后台进程。想恢复时用 list 找场次，再用 open 重新打开。

```powershell
'{"action":"list"}' | python -B -X utf8 app.py
@{action='open'; sid=$today.sid} | ConvertTo-Json -Compress | python -B -X utf8 app.py
```

## 练习与复盘

在编辑器里通过标准输入读题，标准输出只写答案。代码改变后需重新确认来源可信。先运行样例，再用自定义输入核对边界，最后提交评测。只有正式提交会进入画像。右侧耗时和内存为最后一组或失败组的实测值，展开“逐组资源”可看通过组。

| 模式 | 如何使用 |
| --- | --- |
| 每日一题 | 同一天复用同一场次。跳过不产生欠题 |
| 专项训练 | 输入滑窗、链表、动态规划等题型，可叠加公司和岗位关注点 |
| 错题复练 | 从有过错误且连续独立通过不足两次的题中选择 |
| 公司专项 | 输入公司名，例如腾讯。仅选有相应历史记录的题 |
| 模拟笔试 | 一场三题，按指定分钟倒计时。交卷后统一查看成绩和记录 |

**提交记录** 可回看源码并填写思路、复杂度、边界和迁移分析。**能力画像** 汇总练过的题数、错误和各题型独立通过次数。复习按 1、3、7、14、30 天递增，有辅助或没通过时回到 1 天。自报独立和系统提示记录共同决定是否记为独立，外部帮助无法自动识别。岗位偏好是选题启发式，历史考察量并不代表下次面试概率。

普通训练可逐级请求提示。限时笔试和面试任务不提供提示、标签或历史答案，编辑器无 AI 补全。题库和参考解在本机可读，不提供防作弊保证。[查看窄屏实测](assets/mobile.png)

## 使用 Skill

将整个项目作为本地 Skill 目录提供给宿主，入口为 [SKILL.md](SKILL.md)。支持直接用源码运行。没有配置提醒时间时不会创建自动任务。宿主负责按用户确认的本地时间唤起 Agent，CLI 负责当天选择与恢复。稍后提醒返回 30 分钟后的 Unix 时间，跨天不补发。

可以对 Agent 说“今天练一道腾讯高频题，先别提示我”，或“用 60 分钟做一套模拟笔试”。也可以从 CLI 创建专项，然后将返回的 sid 传给 open。中文 JSON 在 PowerShell 管道中应使用 UTF-8。

```powershell
$OutputEncoding = [Text.UTF8Encoding]::new($false)
'{"action":"new","mode":"专项训练","topic":"滑动窗口"}' | python -B -X utf8 app.py
'{"action":"profile"}' | python -B -X utf8 app.py
```

### 和 InterviewPilot 协作

使用支持算法桥接的 [InterviewPilot](https://github.com/xie480/InterviewPilot)，将其环境中的 `ALGODRILL_ROOT` 指向此仓库绝对路径。两边使用相同的 ALGODRILL_HOME 和 JDK。bagu-drill 继续使用独立的 BAGU_DRILL_ROOT。

1. InterviewPilot 规划并派发任务，AlgoDrill 按题型、难度等选题。同一 ticket 和相同参数重试会返回原场次。
2. 将 ticket 当作 sid 调用 open。用户在浏览器提交后得到 submission。
3. 经本人同意，InterviewPilot 的 collect 只收 task、submission 和 consent=true。它通过本机 result 核对任务包、提交时间与归属，并将原代码和结论存入面试库。取消或失败不会删除专项历史。

## 数据与安全

| 项目 | 行为 |
| --- | --- |
| 监听 | 仅 127.0.0.1 随机端口。API 校验 Host、Origin、场次及随机密钥 |
| 编译 | javac 禁用注解处理，15 秒，进程提交内存上限 640 MiB |
| 运行 | 每组独立 JVM，3 秒，堆 128 MiB，进程提交内存上限 384 MiB |
| Windows Job Object | 挂起创建并加入 Job 后才恢复，限制为一个进程，设置 CPU 和墙钟上限。附加失败则拒绝执行 |
| 输出 | stdout 和 stderr 各 256 KiB，超限终止。支持 AC、WA、CE、RE、TLE、MLE、OLE |
| 训练记录 | 默认 `%USERPROFILE%\AlgoDrillData\training.sqlite`，可用 ALGODRILL_HOME 指定项目外绝对目录。SQLite 明文保存，请使用本人专用目录 |
| 临时文件 | 默认 `D:\Codex\AlgoDrill\runs`，可用 ALGODRILL_TEMP 指向可写的独立目录。每次判题结束清理本次目录 |

单机单人使用。Job 不能限制任意文件读写、网络或同账户行为，内存分类结合 JVM 报错和峰值判断。不要运行不可信代码。库目录切换不会自动迁移旧数据。不会上传代码或个人资料。授权后可用 `{"action":"changes","after":0,"consent":true}` 按 seq 增量读取最多 100 条判题事实，不含源码、复盘和任务包。没有后台云同步。

## 验证与来源

```powershell
python -B -X utf8 -m unittest -v
python -B -X utf8 verify_limits.py
python -B -X utf8 verify.py 1 108 347
python -B -X utf8 verify.py
```

- 百题验收逐题编译 [Java 参考解](answers) 和只会输出首个样例的错误程序。100 个参考解全部 AC，100 个错误程序全部 WA。错误程序验证样例外覆盖，不能证明所有错误算法都会被识别。
- [本地题库](bank.json) 含 778 组 ACM 输入输出。478 组取自下述 MIT 项目的 ACM 部分并校正部分长度和空输入，另有 [300 组自制用例](cases.py)，每题分别有固定种子的随机输入、边界输入和规模构造。随机项按题型变化，包括数值、长度、树高或操作次数。不同题采用不同构造，不保证覆盖每道原题的极限规模。多解按题意校验，包括树平衡、并列频次和无序分组。
- [力扣 Hot 100](https://leetcode.cn/studyplan/top-100-liked/) 的编号、链接保留在各题元数据中。另与[公开学习清单](https://diguage.github.io/leetcode/top-100-liked.html)核对 100 个编号。题意重写，输入输出按本地 ACM 定义。链表题通过序列化结果判题，无法验证指针身份、是否原地修改或指定复杂度。
- 题目元数据、ACM 格式与测试、部分提示及 [CodeTop](https://codetop.cc) 频次快照来自 [Hubert-hwk/hot100-judge 的固定版本](https://github.com/Hubert-hwk/hot100-judge/tree/038c0b5dd5c8198017ad2c1f1450f94317542d13)，保留 [MIT 许可声明](THIRD-PARTY.txt)。缺少公司的记录表示未知。未使用力扣官方隐藏测试，也不依赖上游运行时。
- 维护题库时保持题号稳定，同时更新 bank.json、对应 Java 文件和 bank.py 中的 VERSION。先跑全量验证。历史按版本保留，旧版场次只供回看。

## 许可协议

本项目采用 [MIT License](LICENSE)。上游素材与题库保留 [第三方许可声明](THIRD-PARTY.txt)。
