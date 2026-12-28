"""副业研究模块。根据浏览器核验记录和当前画像生成可复查的候选报告。"""
import math
import re
from datetime import date, timedelta
from urllib.parse import urlsplit

TRACKS = {"熟悉", "陌生"}
PROFILE = {"技能", "兴趣", "设备", "作品", "预算", "周小时", "账号", "运营", "偏好", "拒绝"}
LIMITS = {"预算", "周小时"}
STATES = {"收藏", "忽略", "深入", "已尝试", "过期", "观察"}
KINDS = {"买家预算", "买家有偿", "成交", "求助", "报价", "竞争", "规则", "热度"}
PAID = {"买家预算", "买家有偿", "成交"}
MARKET = "持续市场"
ORDER = "一次订单"
READY = "可立即尝试"
REVIEW = "有潜力待核实"
REJECT = "暂不适合"
ACTIVE = "活跃需求"
PAYMENT = "市场付费"
KINDS |= {ACTIVE, PAYMENT, "历史需求", "活动激励"}
DIRECT = {"正文", "截图"}
MARKET_AGE = timedelta(days=30)
MAX_AGE = timedelta(days=7)
REPORT = "名称 做法 平台 适配 学习 竞争 风险 规则 窗口 周期".split()


def require(ok, message):
    """检查外部输入条件，失败时以给定原因抛出 ValueError。"""
    if not ok:
        raise ValueError(message)


def words(value):
    """检查输入并返回非空文本。"""
    require(isinstance(value, str) and value.strip(), "需要非空文本")
    return value.strip()


def number(value):
    """验证小时或人民币金额，返回有限非负数。"""
    require(type(value) in (int, float) and math.isfinite(value) and value >= 0, "需要非负数")
    return value


def tags(values):
    """验证标签列表，返回去重后的集合。"""
    require(isinstance(values, list), "需要标签数组")
    return {words(x) for x in values}


def page(url):
    """检查公开网页链接，返回去掉查询和锚点的保守去重键。"""
    parsed = urlsplit(words(url))
    require(parsed.scheme in {"http", "https"} and parsed.hostname and not parsed.username,
            "需要公开网页链接")
    return parsed.hostname.removeprefix("www.") + parsed.path.rstrip("/")


def profile_patch(data):
    """校验用户确认的画像增量，未知项可用 null 清除。"""
    require(isinstance(data, dict) and data and data.keys() <= PROFILE, "检查画像字段")
    for key, value in data.items():
        if value is None:
            continue
        if key in LIMITS:
            number(value)
            require(key != "周小时" or value <= 168, "每周最多 168 小时")
        else:
            tags(value)


def validate(item, today):
    """校验一条完整候选及其证据，返回稳定标识。"""
    key = words(item["id"])
    require(re.fullmatch("[a-z0-9-]{1,80}", key), "id 使用小写英文、数字和连字符")
    for field in REPORT:
        words(item[field])
    require(item["轨"] in TRACKS and item["周期"] in {"短期", "长期"}, "检查轨和周期")
    mode = item.get("类型", ORDER)
    require(mode in {ORDER, MARKET}, "检查机会类型")
    if mode == MARKET:
        require(item["周期"] == "长期", "持续市场使用长期周期")
        require(item.get("状态") in {None, "不明", "关闭"}, "市场无需开放订单")
        require("截止" not in item, "持续市场用复查日，不能用订单截止")
    else:
        require(item["状态"] in {"开放", "关闭", "不明"}, "检查需求状态")
        date.fromisoformat(item["截止"])
    if "类型" in item:
        date.fromisoformat(item["复查日"])
        words(item["下一步核验"])
    require(item["准入"] is None or type(item["准入"]) is bool, "准入需布尔值或 null")
    require(tags(item["标签"]) and tags(item["步骤"]), "缺少标签或步骤")
    for field in ("技能", "设备", "账号"):
        tags(item[field])
    for field in ("作品", "运营"):
        tags(item.get(field, []))
    for field in ("投入", "周小时", "学习小时"):
        if item[field] is not None:
            number(item[field])
    require(item["周小时"] is None or item["周小时"] > 0, "需估算交付时间")
    require(isinstance(item["证据"], list) and item["证据"], "缺少证据")
    for e in item["证据"]:
        page(e["url"])
        words(e["事实"])
        words(e["源"])
        require(e["类"] in KINDS and e["访问"] in DIRECT | {"摘要", "受限"}, "检查证据分类")
        checked = date.fromisoformat(e["核验"])
        require(checked <= today, "核验日不能在未来")
        if e["类"] in {ACTIVE, PAYMENT}:
            require(date.fromisoformat(e["发生日"]) <= checked, "市场事实不能晚于核验日")
    return key


def independent(left, right):
    """两组证据是否含来自不同主体、不同原页的配对。"""
    return any(words(a["源"]).casefold() != words(b["源"]).casefold()
               and page(a["url"]) != page(b["url"]) for a in left for b in right)


def evidence_gaps(item, today, gaps, blockers):
    """按订单或市场检查直接证据，将可补缺口与失效原因分开记录。"""
    direct = [e for e in item["证据"] if e["访问"] in DIRECT]
    valid = [e for e in direct if today - date.fromisoformat(e["核验"]) < MAX_AGE]
    kinds = {e["类"] for e in valid}
    if not any(e["类"] in PAID | {ACTIVE, PAYMENT, "求助", "活动激励"} for e in direct):
        blockers.append("仅有历史、供给、热度或未读原页，缺需求线索")
    if item.get("类型") == MARKET:
        # 重读旧报道不能重置市场事实时间，持续机会不依赖某一笔订单。
        recent = [e for e in valid if e["类"] in {ACTIVE, PAYMENT}
                  and today - date.fromisoformat(e["发生日"]) < MARKET_AGE]
        demand = [e for e in recent if e["类"] == ACTIVE]
        payments = [e for e in recent if e["类"] == PAYMENT]
        if not demand:
            gaps.append("缺近期活跃需求")
        if not payments:
            gaps.append("缺近期市场付费事实")
        if demand and payments and not independent(demand, payments):
            gaps.append("活跃需求和付费事实需独立来源")
        if item.get("状态") == "关闭":
            blockers.append("市场已关闭")
        elif item.get("状态") == "不明":
            gaps.append("市场状态待查")
    else:
        if item["状态"] == "关闭" or today > date.fromisoformat(item["截止"]):
            blockers.append("订单已关闭或超过截止日")
        elif item["状态"] != "开放":
            gaps.append("订单是否开放待查")
        buyers = [e for e in valid if e["类"] in PAID]
        others = [e for e in valid if e["类"] in PAID | {"求助", "报价", "竞争"}]
        if not buyers:
            gaps.append("缺近期买家付费证据")
        elif not independent(buyers, others):
            gaps.append("缺独立市场佐证")
    for kind in sorted({"报价", "竞争", "规则"} - kinds):
        gaps.append(kind + "待核实")
    if "复查日" in item and date.fromisoformat(item["复查日"]) <= today:
        gaps.append("已到复查日")


def fit(item, profile, gaps, blockers):
    """仅核对该机会依赖的资源，返回技能缺口供学习标注使用。"""
    missing = set()
    for key in ("设备", "账号", "作品", "运营", "技能"):
        needed = tags(item.get(key, []))
        if not needed:
            continue
        if profile.get(key) is None:
            gaps.append("请确认" + key + "：" + "、".join(sorted(needed)))
            continue
        absent = needed - tags(profile[key])
        if key == "技能":
            missing = absent
        elif absent:
            blockers.append(key + "不足：" + "、".join(sorted(absent)))
    if profile.get("拒绝") is None:
        gaps.append("请确认是否接受该类工作")
    elif tags(item["标签"]) & tags(profile["拒绝"]):
        blockers.append("触及拒绝项")
    if item["投入"] is None:
        gaps.append("核实投入上界")
    elif item["投入"] > 0:
        if profile.get("预算") is None:
            gaps.append("请确认预算")
        elif item["投入"] > profile["预算"]:
            blockers.append("超过预算")
    if profile.get("周小时") is None:
        gaps.append("请确认每周时间")
    elif (item["周小时"] or 0) + (item["学习小时"] or 0) > profile["周小时"]:
        blockers.append("首周时间不足")
    if item["周小时"] is None:
        gaps.append("需估算每周工时")
    if item["学习小时"] is None or (missing and not item["学习小时"]):
        gaps.append("学习成本待估")
    if item["准入"] is False and "类型" in item:
        blockers.append("准入或风险明确不符合")
    elif item["准入"] is not True:
        gaps.append("准入、风险或执行条件未确认")
    return sorted(missing)


def report(record, profile, today):
    """按读取日重算三档报告，保留原始证据、反馈和可执行项的学习标记。"""
    item = record["item"]
    gaps, blockers = [], []
    evidence_gaps(item, today, gaps, blockers)
    missing = fit(item, profile, gaps, blockers)
    state = record["state"]
    if record["legacy"]:
        gaps.append("旧版记录，需按新规则复查")
    if record["review"]:
        gaps.append("画像变更，需重新核验")
    if state in {"忽略", "已尝试", "过期"}:
        blockers.append(state)
    tier = REJECT if blockers else REVIEW if gaps else READY
    label = "短期可学" if missing or item["学习小时"] else "现在可做"
    result = {**item, "分档": tier, "原因或待学技能": blockers + gaps + missing,
              "缺口": gaps, "排除原因": blockers, "收益": "未知",
              "反馈状态": state, "反馈": record["notes"], "版本": record["version"]}
    if tier == READY:
        result["适配标注"] = label
    else:
        # 保留原始库中的步骤以便复核，待查报告只给核验动作。
        result.pop("步骤")
        if tier == REVIEW and "下一步核验" not in result:
            result["下一步核验"] = "复核：" + "、".join(gaps)
    return result
