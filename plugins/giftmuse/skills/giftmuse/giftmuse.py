"""GiftMuse 本地顾问。只读取指定的 JSON，不访问网络。"""
import argparse
import json
import re
import sqlite3
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from vault import VaultError, vault

PROFILE = "relationship_profile_v1"
OCCASION = "relationship_occasion_v1"
WISH = "gift_wish_v1"
RECEIPT = "gift_receipt_v1"
KINDS = (PROFILE, OCCASION, WISH, RECEIPT)
ROOT = Path(__file__).resolve().parent


class InputError(ValueError):
    """仅包含可显示诊断的本地输入错误。"""


def require(condition, message):
    """条件不成立时抛出指定的输入错误，不回显私人内容。"""
    if not condition:
        raise InputError(message)


def fields(obj, names):
    """验证对象键集，拒绝夹带未授权字段。"""
    require(isinstance(obj, dict) and set(obj) == set(names.split()), "字段不匹配，参见 README")


def string(value):
    """检查非空且无首尾空白的文本，返回原值。"""
    require(isinstance(value, str) and value.strip() == value and value, "需要非空文本")
    require(value.isprintable(), "文本不能包含控制字符")
    value.encode("utf-8")
    return value


def strings(values):
    """验证文本数组，允许显式空数组。"""
    require(isinstance(values, list), "需要数组")
    for value in values:
        string(value)


def day(value):
    """严格解析公历日期，返回 date。"""
    result = date.fromisoformat(string(value))
    require(result.isoformat() == value, "日期需要 YYYY-MM-DD")
    return result


def timestamp(value):
    """解析带偏移量的事实时间，拒绝未来时间。"""
    result = datetime.fromisoformat(string(value))
    require(result.tzinfo and result <= datetime.now(timezone.utc), "时间须含时区且不能在未来")
    return result


def unique(pairs):
    """将 JSON 键值对转为字典，重名键会导致歧义。"""
    result = dict(pairs)
    require(len(result) == len(pairs), "重复 JSON 键")
    return result


def external(raw):
    """返回包外本地绝对路径，拒绝网络共享与包内写入。"""
    path = Path(raw)
    require(path.is_absolute() and not raw.startswith(("//", "\\\\")), "需要本地绝对路径")
    path = path.resolve()
    require(not path.is_relative_to(ROOT), "资料请存放在包外")
    return path


def read_json(raw):
    """从标准输入或指定文件读取单份 UTF-8 JSON 对象。"""
    data = sys.stdin.buffer.read() if raw == "-" else external(raw).read_bytes()
    obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    require(isinstance(obj, dict), "需要 JSON 对象")
    return obj


def identify(obj):
    """校验交换或私有记录，返回协议、稳定标识与档案归属。"""
    kind = obj.get("schema")
    require(kind in KINDS, "不支持的版本")
    if kind == PROFILE:
        fields(obj, "schema person")
        person = obj["person"]
        fields(person, "id display_name relationship interests preferences taboos")
        for key in ("interests", "preferences", "taboos"):
            strings(person[key])
        string(person["display_name"])
        string(person["relationship"])
        return kind, string(person["id"]), person["id"]

    if kind == OCCASION:
        fields(obj, "schema person_id occasion_id title date timezone occasion_type preparation_status")
        for value in obj.values():
            string(value)
        day(obj["date"])
        ZoneInfo(obj["timezone"])
        return kind, obj["occasion_id"], obj["person_id"]

    if kind == WISH:
        fields(obj, "schema person_id id item evidence confirmed_at")
        timestamp(obj["confirmed_at"])
    else:
        fields(obj, "schema person_id id item date feedback evidence")
        day(obj["date"])
    for value in obj.values():
        string(value)
    return kind, obj["id"], obj["person_id"]


def latest(db, kind, key):
    """按协议与标识查当前文档，缺失时返回 None。"""
    row = db.execute(
        "SELECT body FROM revisions WHERE kind=? AND key=? ORDER BY rev DESC LIMIT 1",
        (kind, key),
    ).fetchone()
    return json.loads(row[0]) if row else None


def save(db, obj, source, expected):
    """在写事务中检查归属及预期版本，返回新版本或幂等结果。"""
    kind, key, owner = identify(obj)
    if kind != PROFILE:
        require(latest(db, PROFILE, owner), "请先确认档案")
    current = db.execute(
        "SELECT rev,owner,body FROM revisions WHERE kind=? AND key=? ORDER BY rev DESC LIMIT 1",
        (kind, key),
    ).fetchone()
    if current:
        rev, old_owner, body = current
        require(old_owner == owner, "不能转移记录归属")
        if json.loads(body) == obj:
            return {"status": "unchanged", "revision": rev}
        require(expected == rev, f"冲突，请审阅 history 后确认 --replace {rev}")
    else:
        require(expected is None, "无可替换记录")
    cursor = db.execute(
        "INSERT INTO revisions(kind,key,owner,body,source,confirmed_at) VALUES(?,?,?,?,?,?)",
        (kind, key, owner, json.dumps(obj), string(source), datetime.now(timezone.utc).isoformat()),
    )
    return {"status": "confirmed", "revision": cursor.lastrowid}


CATEGORIES = ("product", "handmade", "experience", "surprise")


def amount(value):
    """验证以最小货币单位输入的非负整数，排除布尔值。"""
    require(type(value) is int and value >= 0, "金额须为非负整数")
    return value


def normalize(value):
    """统一大小写和空白，便于对照记录与禁忌。"""
    return "".join(value.casefold().split())


def evidence(candidate, hosts, today, zone):
    """按渠道、用户认可域名和核验时间返回来源问题，不访问链接。"""
    url = candidate["url"]
    if url is not None:
        string(url)
    if candidate["channel"] == "自备":
        require(url is None and candidate["category"] != "product", "自备仅限无链接的非商品")
    else:
        if not url:
            return "缺少来源"
        link = urlsplit(url)
        if (link.scheme != "https" or not link.hostname or link.hostname not in hosts
                or link.username is not None or link.port not in (None, 443)
                or "\\" in url or any(char.isspace() for char in url)):
            return "来源未获认可"
    checked = candidate["checked_at"]
    if checked is None or timestamp(checked).astimezone(zone).date() != today:
        return "需当日复核来源、费用与进度"
    return None


def evaluate(candidate, person, occasion, records, request, budget, today, zone):
    """逐项检查硬约束并根据明确的匹配信息给单个备选排序。"""
    fields(candidate, "item category tags risks size price extras currency channel url checked_at ready_by arrived_on order_by")
    item = string(candidate["item"])
    category = candidate["category"]
    require(category in CATEGORIES, "未知礼物类型")
    string(candidate["channel"])
    tags = candidate["tags"]
    strings(tags)
    risks = candidate["risks"]
    blocks = []
    if risks is None:
        blocks.append("成分或风险未确认")
        risks = []
    strings(risks)
    # 风险只用于拦截，不能把风险描述当作推荐依据。
    searchable = [normalize(v) for v in [item, *tags]]
    hazards = [normalize(v) for v in risks]
    if hazards and not person["taboos"]:
        blocks.append("禁忌未知，需核对已列风险")
    for taboo in person["taboos"]:
        term = normalize(taboo)
        if any(term in value for value in searchable + hazards):
            blocks.append("禁忌或过敏：" + taboo)
        elif any(value in term for value in hazards):
            # 例如“花生”是“花生过敏”的一部分，不能据此推定安全或确诊。
            blocks.append("风险与禁忌部分匹配，需核对：" + taboo)
    if candidate["size"] is not None:
        if string(candidate["size"]) != request["size"]:
            blocks.append("尺寸不符或未知")
    price, extras = candidate["price"], candidate["extras"]
    total = None
    if string(candidate["currency"]) != request["currency"]:
        blocks.append("币种不符")
    for cost in (price, extras):
        if cost is not None:
            amount(cost)
    if price is None or extras is None:
        blocks.append("费用不完整")
    else:
        total = price + extras
    # 仅同币种可比。即使报价不完整，已知费用也可能单独超过上限。
    if candidate["currency"] == request["currency"]:
        if price is not None and price > request["item_cap"]:
            blocks.append("单价过高")
        if total is not None and total > budget:
            blocks.append("含附加费用超预算")
        elif total is None and any(cost is not None and cost > budget for cost in (price, extras)):
            blocks.append("已知费用超预算")
    issue = evidence(candidate, request["trusted_hosts"], today, zone)
    if issue:
        blocks.append(issue)
    arrived = candidate["arrived_on"]
    deadline = day(occasion["date"])
    for key in ("ready_by", "order_by"):
        if candidate[key] is not None:
            day(candidate[key])
    if arrived is not None:
        require(day(arrived) <= today, "实际到货日不能在未来")
    else:
        estimate = candidate["ready_by"]
        if not estimate or not today <= day(estimate) <= deadline:
            blocks.append("预计到货或完成时间未知、已过或太晚")
        cutoff = candidate["order_by"]
        if candidate["channel"] != "自备" and (not cutoff or day(cutoff) < today):
            blocks.append("下单或预约截止日未知或已过")
    matches = []
    for record in records:
        if normalize(item) == normalize(record["item"]):
            if record["schema"] == RECEIPT:
                blocks.append("已有送礼记录：" + record["date"])
            else:
                matches.append("已确认心愿")
    for label, values in (
        ("关系", [person["relationship"]]),
        ("场合", [occasion["occasion_type"]]),
        ("兴趣", person["interests"]),
        ("偏好", person["preferences"]),
    ):
        for value in values:
            if normalize(value) in searchable:
                matches.append(label + "：" + value)
    return dict(candidate=candidate, total=total, reasons=list(dict.fromkeys(matches)), blocked=blocks)


def plan(db, request, limit, hosts):
    """按纪念日所在时区筛选互斥选项，可用授权的单笔聚合额度收紧预算。"""
    fields(request, "person_id occasion_id budget currency item_cap size candidates")
    person_id = string(request["person_id"])
    occasion = latest(db, OCCASION, string(request["occasion_id"]))
    require(occasion and occasion["person_id"] == person_id, "纪念日与档案不匹配")
    person = latest(db, PROFILE, person_id)["person"]
    zone = ZoneInfo(occasion["timezone"])
    today = datetime.now(zone).date()
    require(day(occasion["date"]) >= today, "纪念日已过")
    budget = amount(request["budget"])
    amount(request["item_cap"])
    require(re.fullmatch("[A-Z]{3}", string(request["currency"])), "需要三字母币种")
    request["trusted_hosts"] = hosts
    if request["size"] is not None:
        string(request["size"])
    if limit is not None:
        fields(limit, "schema currency disposable as_of")
        require(limit["schema"] == "finora_disposable_v1" and limit["currency"] == request["currency"]
                and day(limit["as_of"]) == today, "聚合额度版本、币种或日期不匹配")
        budget = min(budget, amount(limit["disposable"]))
    rows = db.execute(
        """SELECT body FROM revisions WHERE rev IN (
           SELECT max(rev) FROM revisions WHERE owner=? AND kind IN (?,?) GROUP BY kind,key)""",
        (person_id, WISH, RECEIPT),
    )
    records = [json.loads(row[0]) for row in rows]
    candidates = request["candidates"]
    require(isinstance(candidates, list) and candidates, "请提供候选")
    options, rejected = [], []
    seen = set()
    for candidate in candidates:
        result = evaluate(candidate, person, occasion, records, request, budget, today, zone)
        key = normalize(candidate["item"])
        require(key not in seen, "候选重名")
        seen.add(key)
        if not result["reasons"]:
            result["blocked"].append("缺少个性化依据")
        if result["blocked"]:
            rejected.append(result)
        else:
            options.append(result)

    def priority(option):
        """优先心愿，再按匹配数和含费用总价排序。"""
        return ("已确认心愿" not in option["reasons"], -len(option["reasons"]), option["total"])

    options.sort(key=priority)
    return dict(budget=budget, currency=request["currency"], deadline=occasion["date"],
                timezone=occasion["timezone"], choices=options, rejected=rejected,
                note="按提供的证据排序，仅选一项，第二项起为备选。未联网核实，不保证送达。"
                     if len(options) >= 2 else "暂无合格备选，请补充自备方案。未联网核实，不保证送达。")


def execute(db, args, incoming):
    """在同一快照内执行命令，返回可序列化结果。"""
    db.execute("BEGIN IMMEDIATE" if args.command == "import" else "BEGIN")
    db.execute("""CREATE TABLE IF NOT EXISTS revisions(
        rev INTEGER PRIMARY KEY, kind TEXT, key TEXT, owner TEXT,
        body TEXT, source TEXT, confirmed_at TEXT)""")
    if args.command == "import":
        return save(db, incoming, args.source, args.replace)
    if args.command == "plan":
        limit = read_json(args.finora) if args.finora else None
        return plan(db, read_json(args.file), limit, args.trust_host)
    obj = latest(db, args.kind, args.id)
    require(obj, "记录不存在")
    if args.command == "history":
        rows = db.execute(
            "SELECT rev,source,confirmed_at,body FROM revisions WHERE kind=? AND key=? ORDER BY rev",
            (args.kind, args.id),
        )
        return [dict(revision=r, source=s, confirmed_at=t, document=json.loads(b)) for r, s, t, b in rows]
    identify(obj)
    with external(args.output).open("x", encoding="utf-8") as target:
        json.dump(obj, target, ensure_ascii=False, indent=2)
    return {"status": "exported"}


def main():
    """解析 CLI 参数并处理预期错误，失败返回非零退出码。"""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--db", required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("import", "export", "history", "plan"):
        sub = commands.add_parser(name, allow_abbrev=False)
        if name in ("import", "export"):
            sub.add_argument("--confirm", action="store_true", required=True)
        if name in ("import", "plan"):
            sub.add_argument("file")
        else:
            sub.add_argument("kind", choices=KINDS if name == "history" else (PROFILE, OCCASION))
            sub.add_argument("id")
        if name == "import":
            sub.add_argument("--source", required=True)
            sub.add_argument("--replace", type=int)
        if name == "export":
            sub.add_argument("output")
        if name == "plan":
            sub.add_argument("--trust-host", action="append", default=[])
            sub.add_argument("--finora")
            sub.add_argument("--allow-finora", action="store_true")
    args = parser.parse_args()
    if args.command == "plan":
        require(bool(args.finora) == args.allow_finora, "Finora 文件与单次授权须同时指定")
    database = external(args.db)
    require(database.suffix in (".sqlite", ".db", ".sqlite3"), "请指定独立的 SQLite 数据文件")
    writing = args.command == "import"
    incoming = read_json(args.file) if writing else None
    with vault(database, writing) as db:
        result = execute(db, args, incoming)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, sqlite3.Error, ZoneInfoNotFoundError, UnicodeError, RecursionError):
        sys.exit("无法处理文件、数据库、编码或时区，请检查输入")
    except (InputError, VaultError) as error:
        sys.exit(str(error))
    except (ValueError, OverflowError):
        sys.exit("格式无效，请核对 JSON、日期、时间及链接")
