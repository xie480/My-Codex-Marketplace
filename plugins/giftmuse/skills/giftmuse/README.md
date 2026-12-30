# GiftMuse · 送礼顾问

[English](README.en.md) · [快速运行](#从空库走一遍) · [填写方案](#换成自己的方案) · [隐私与交换](#谁可以看到哪些数据) · [验证](#验证范围)

[Agent 工作指引](SKILL.md) · [候选示例](fixtures/plan.json) · [回归用例](test_cli.py)

| 你想做什么 | GiftMuse 能帮你做什么 |
|---|---|
| 挑一份合适的礼物 | 按心愿、关系和场合排列商品、手作、体验及惊喜方案 |
| 避免重复或超支 | 核对历史、忌讳、尺码、含运税总价、来源和截止日期 |
| 留下反馈，控制分享 | Windows 当前用户加密保存历史，逐份授权导出档案或纪念日 |

小禾喜欢摄影，提过想要一本手工相册，也不能吃花生。如果去年已经送过相册，今年还要再送吗？

GiftMuse 会把相册列入重复清单，指出花生饼干触碰了哪条禁忌，保留「一起散步拍照」作为选择。每个判断都可以回看输入依据。**一轮只选一项，其他合格项留作备选。**

## 从空库走一遍

使用本地源码即可，也可从 [GiftMuse](https://github.com/xie480/GiftMuse) 克隆。进入含 `giftmuse.py` 的目录。准备 Windows、Python 3.11+（SQLite 须支持 serialize 和 deserialize） 和 IANA 时区数据。以下为 Windows PowerShell 示例。若首条时区检查失败，在自己的 Python 环境中运行 `python -m pip install tzdata` 再试。CLI 无需安装 Skill，也无需 EverDate 或 Finora。

先把仓库相对路径 `fixtures/` 下的合成资料复制到包外新目录。以下授权仅用于示例。

```powershell
$env:PYTHONUTF8 = '1'
python -B -c "from zoneinfo import ZoneInfo; print(ZoneInfo('Asia/Shanghai'))"
$dir = Join-Path 'D:\Codex\GiftMuse' ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $dir -Force | Out-Null
Copy-Item .\fixtures\*.json $dir
$db = "$dir\demo.sqlite"
python -B giftmuse.py --db $db import "$dir\person.json" --source demo --confirm
python -B giftmuse.py --db $db import "$dir\occasion.json" --source demo --confirm
python -B giftmuse.py --db $db import "$dir\wish.json" --source demo --confirm
python -B giftmuse.py --db $db plan "$dir\plan.json"
```

第一次会得到空的 `choices`。三个候选都缺核验时间，原因列在 `rejected[].blocked`。下面只给**合成副本**加上测试时间。实际使用时必须逐项核实，不能批量填当前时间。

```powershell
python -B -c "import json,sys,pathlib,datetime as dt; p=pathlib.Path(sys.argv[1]); d=json.loads(p.read_bytes()); now=dt.datetime.now(dt.timezone.utc).isoformat(); [v.update(checked_at=now) for v in d['candidates']]; p.write_text(json.dumps(d),encoding='utf-8')" "$dir\plan.json"
python -B giftmuse.py --db $db plan "$dir\plan.json"
python -B giftmuse.py --db $db import "$dir\receipt.json" --source demo --confirm
python -B giftmuse.py --db $db plan "$dir\plan.json"
```

先看相册排第一，散步拍照排第二。导入历史回执后，相册带有「已有送礼记录」提示。饼干始终被拦截。

## 换成自己的方案

在个人私有目录另建库和输入文件。以 [person](fixtures/person.json) 和 [occasion](fixtures/occasion.json) 为模板，先确认档案，再确认纪念日。独立使用也走同一导入命令。JSON 使用 UTF-8 无 BOM，日期用 YYYY-MM-DD，事实时间用含时区的 ISO 8601。文件须用包外本地绝对路径，`import` 和 `plan` 还接受 `-` 从标准输入读取。

| 在 [plan.json](fixtures/plan.json) 中填写 | 判定方法 |
|---|---|
| person_id、occasion_id | 两者须关联。按纪念日 IANA 时区计算今天，已过期则停止 |
| budget、item_cap、currency | 总预算、单价上限、三位大写币种。金额统一用最小单位整数，CNY 10000 表示 100 元 |
| item、category、tags | 唯一名称，类型用 product、handmade、experience 或 surprise。标签填写真实适用的关系、场合、兴趣和偏好 |
| risks、size | 风险未知填 null，核对后无已知项填 []。顶层 size 为对方尺码，候选 size 为实际规格，候选 null 仅表示无需尺码 |
| price、extras | 基价和运费、税费、材料等附加费用合计。未知填 null。已知金额必须是非负整数，即使另一项缺失也会校验。合计等于预算可选，币种不同不换算 |
| channel、url、checked_at | 外部渠道填名称、具体 HTTPS 链接及当日核验时间，在 plan 命令后逐个追加 `--trust-host shop.example`。非商品自备写「自备」和 null 链接，仍需当天核实 |
| ready_by、order_by、arrived_on | 最晚预计完成或到货日、下单或预约截止日、本人确认的实际到货日。未知填 null。尚未收到时须有有效预计日期，外部渠道还需未过截止日 |

风险字段只用于排查，不参与兴趣或偏好评分。候选列出风险而档案禁忌为空时，会标为禁忌未知。若风险词只是禁忌短语的一部分（如「花生」与「花生过敏」），候选也会暂时排除，等待本人核对。请把已知风险拆成明确的词，无法判断时填 null。未命中关键词不能证明安全。

按名称和标签匹配，已确认心愿优先，再看匹配理由数量和总价。无匹配依据、重复、禁忌或缺证据会被拦截。名称仅忽略大小写和空白，禁忌按子串查找。别名、隐含成分、尺码换算和交叉污染需要人工核对。CLI 离线运行，域名匹配无法证明商家可信、页面可达或准时送达。Agent 研究步骤见 [SKILL.md](SKILL.md)。

## 谁可以看到哪些数据

- **本人记录**　[心愿](fixtures/wish.json) 需要本人提供的提及证据与确认时间。[回执](fixtures/receipt.json) 记录最终选择、日期、反馈和依据。反馈未到可如实写「待反馈」。两者只在本地留存。更新画像需另获同意，再提交修改后的完整档案，来源可写 `receipt:r1`。
- **EverDate**　用户逐份授权后只交换下列两种文档。稳定 ID 可用 UUID 或非空字符串，名称可用化名，未知列表写 []，标题须可分享。禁止夹带来源、历史、凭据或其他字段。双方私库各自保留确认记录。
- **Finora**　默认只用手动预算。可单独授权一个当日 UTF-8 文件，例如 `{"schema":"finora_disposable_v1","currency":"CNY","disposable":8000,"as_of":"2099-05-30"}`（日期换成纪念日时区的今天），在 plan 后追加 `--finora "$dir\limit.json" --allow-finora`。取两者较小值，不保存额度，不读账本。此为本项目接收格式，未验证 Finora 端导出。

继续使用示例库验证交换。只向对方交付新生成的两个 shared 文件。

```powershell
python -B giftmuse.py --db $db history relationship_profile_v1 demo
python -B giftmuse.py --db $db export relationship_profile_v1 demo "$dir\shared-person.json" --confirm
python -B giftmuse.py --db $db export relationship_occasion_v1 day "$dir\shared-day.json" --confirm
python -B giftmuse.py --db $db import "$dir\shared-person.json" --source EverDate --confirm
```

重复导入返回 `unchanged`。同 ID 内容不同会停止。用 `history 协议名 ID` 查看各版，只有本人认可差异后才能在 import 追加 `--replace 当前版本号`。版本已变化会再次拒绝。输出文件不能已存在。

### 私库加密边界

虽然示例沿用 .sqlite 后缀，磁盘文件是 [Windows DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) 当前用户密文。SQLite 在内存中运行。每次新增修订都会加密整个快照，包括稳定 ID、索引、来源、心愿、反馈和历史旧值。同目录的 .lock 空文件用于进程互斥，文件名、大小和修改时间仍可见。

**请用新的文件名建库。** 已有明文 SQLite、空文件、损坏或无法解密的库都会被拒绝，不自动迁移、覆盖或删除。旧库仍是明文。通常需要原电脑和原 Windows 账户才能恢复。更换设备前请考虑恢复限制，协议导出不包含完整历史。

同账户运行的程序也可能解密文件。该方案不防整库回滚，不保护进程内存、系统换页、命令参数、输入 JSON、终端输出或**授权导出的明文 JSON**。限制目录权限，避免同步盘、共享终端、带令牌链接和含真实身份的命令参数。不要把整库、history 或 plan 输出发给第三方。工具不会自动读聊天、联系商家、购买或监控。

## 验证范围

接上面的 PowerShell 会话执行。

```powershell
$env:GIFTMUSE_TEST_DIR = $dir
python -B -m unittest -v
```

Windows、Python 3.13.7 下 14 组真实 CLI 合成测试通过，覆盖密文抽查、跨进程恢复、旧库与损坏文件拒写、协议往返、竞争更正、隐私、心愿与回执、不完整报价、风险词误匹配、跨时区截止日、跨档案归属及文件替换失败后的原库保护。此前已用两个实际 CLI 在全新合成库中验证 EverDate 双向档案和纪念日导入导出，原始数据完全相等，两库磁盘均为密文。未进行线上购物、真实用户资料测试或 Finora 实际联动。

设计参考了 [Monica](https://github.com/monicahq/monica) 的按人整理关系信息和 [Wishlist](https://github.com/cmintey/wishlist) 的明确心愿机制。未引入其代码或素材。

## 许可协议

本项目采用 [MIT License](LICENSE)。
