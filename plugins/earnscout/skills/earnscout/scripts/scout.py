"""EarnScout 私有库入口。按事务保存事件，支持按历史前缀增量迁移。"""
import argparse
import hashlib
import json
import os
import sqlite3
import sys
from urllib.parse import urldefrag
import uuid
from datetime import datetime, timezone
from pathlib import Path

from research import MARKET, PAID, READY, STATES, TRACKS, page, profile_patch, report, require, validate, words

START = "0"
SCHEMA = "earnscout/1"


def encode(value):
    """将数据转换为稳定 JSON，供导出和摘要计算使用。"""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def digest(previous, event):
    """返回链接上一条记录的摘要，用于检测错序和损坏。"""
    return hashlib.sha256((previous + encode(event)).encode()).hexdigest()


def initial():
    """返回单个用户的空研究库视图。"""
    return dict(profile={}, records={}, reminders=False, notified={}, runs=[])


def searches_by_track(searches):
    """检查多平台查询与访问结果，旧版单条记录按原结构回放。"""
    require(isinstance(searches, dict) and set(searches) == TRACKS, "每轮必须记录双轨")
    multi = any(isinstance(value, list) for value in searches.values())
    for value in searches.values():
        if multi:
            require(isinstance(value, list) and len(value) >= 2, "每轨需多条查询")
        platforms, queries = set(), set()
        for search in value if multi else [value]:
            queries.add(words(search["查询"]))
            page(search["url"])
            words(search["结果"])
            if multi:
                platforms.add(words(search["平台"]))
                require(search["访问"] in {"正文", "截图", "受限", "摘要"}, "检查访问级别")
        if multi:
            require(len(platforms) >= 2 and len(queries) >= 2, "每轨需不同平台与查询")


def substance(item):
    """返回不含复查日和核验日的候选内容，避免单纯重读原页触发新提醒。"""
    facts = [{k: v for k, v in e.items() if k != "核验"} for e in item["证据"]]
    return {**item, "复查日": None, "证据": sorted(facts, key=encode)}


def apply(state, event):
    """验证并应用单次操作到内存视图，返回本轮变动标识。"""
    op, data, today = event["op"], event["data"], datetime.fromisoformat(event["at"]).date()
    records = state["records"]
    if op == "profile":
        profile_patch(data)
        changes = {k for k, v in data.items() if state["profile"].get(k) != v}
        for record in records.values():
            item = record["item"]
            relevant = {"周小时", "拒绝", "偏好"}
            relevant.update(k for k in ("技能", "设备", "账号", "作品", "运营") if item.get(k))
            if item["投入"] != 0:
                relevant.add("预算")
            # v1 对所有字段失效，须保留该语义以免回放后版本号错位。
            if changes and ("policy" not in event or changes & relevant):
                record["review"] = True
        state["profile"].update(data)
    elif op == "scan":
        searches_by_track(data["搜索"])
        require(isinstance(data["候选"], list), "候选需数组")
        if "policy" in event:
            require(all("类型" in i for i in data["候选"]), "新候选需声明类型")
            require(all(isinstance(x, list) for x in data["搜索"].values()), "新候选需多平台记录")
        changed = []
        seen = set()
        for item in data["候选"]:
            key = validate(item, today)
            require(key not in seen, "同轮重复 id")
            seen.add(key)
            old = records.get(key)
            if old:
                require((old["item"].get("类型") == MARKET) == (item.get("类型") == MARKET),
                        "不能将同一 id 的订单改为市场或相反")
            # 同一买家需求不能换名字绕开忽略状态。冲突交由研究员复核。
            links = {urldefrag(e["url"]).url for e in item["证据"] if e["类"] in PAID}
            for other, existing in records.items():
                if (other != key and item.get("类型") == MARKET
                        and existing["item"].get("类型") == MARKET
                        and item["名称"].strip().casefold() == existing["item"]["名称"].strip().casefold()
                        and item["平台"] == existing["item"]["平台"]):
                    raise ValueError("同平台持续市场重复，请沿用原 id")
                if other != key:
                    require(not any(urldefrag(e["url"]).url in links
                                    for e in existing["item"]["证据"] if e["类"] in PAID),
                            "买家链接重复，请沿用原 id")
            if old and not old["review"] and old["item"] == item:
                continue
            # 更新证据不会清除用户主动设定的忽略、过期或尝试状态。
            records[key] = dict(item=item, review=False, legacy="policy" not in event,
                                version=old["version"] + 1 if old else 1,
                                state=old["state"] if old else "观察",
                                notes=old["notes"] if old else [])
            if (old and not old["legacy"] and state["notified"].get(key) == old["version"]
                    and substance(old["item"]) == substance(item)):
                state["notified"][key] = records[key]["version"]
            changed.append(key)
        state["runs"].append(dict(at=event["at"], searches=data["搜索"], changed=changed))
        return changed
    elif op == "feedback":
        record = records[data["id"]]
        require(data["状态"] in STATES, "未知反馈状态")
        record["state"] = data["状态"]
        record["notes"].append([event["at"], data["状态"], words(data["原因"])])
    elif op == "reminders":
        require(type(data) is bool, "提醒开关需布尔值")
        state["reminders"] = data
    elif op == "ack":
        key = data["id"]
        # 历史确认按当时已接受的版本回放，不用今天的筛选规则否定历史。
        require(state["reminders"] and records[key]["state"] in {"收藏", "深入"}
                and data["版本"] == records[key]["version"],
                "无对应待提醒版本")
        state["notified"][key] = data["版本"]
    else:
        raise ValueError("未知操作")


def pending(state, today):
    """返回允许提醒且未确认的收藏或深入候选版本标识。"""
    if not state["reminders"]:
        return []
    return [key for key, record in state["records"].items()
            if not record["legacy"] and record["state"] in {"收藏", "深入"}
            and state["notified"].get(key) != record["version"]
            and report(record, state["profile"], today)["分档"] == READY]


def append(db, head, event):
    """向当前事务追加事件并返回新的历史摘要。"""
    head = digest(head, event)
    db.execute("INSERT INTO events(body,hash) VALUES (?,?)", (encode(event), head))
    return head


def execute(db, args, data):
    """重建私有视图并处理命令，返回可序列化结果。"""
    state = initial()
    history = {START: 0}
    events = []
    head = START
    for body, stored in db.execute("SELECT body,hash FROM events ORDER BY seq"):
        event = json.loads(body)
        require(digest(head, event) == stored, "库校验失败")
        apply(state, event)
        events.append(event)
        head = stored
        history[head] = len(events)

    now = datetime.now(timezone.utc)
    op = args.command
    if op == "backup":
        require(args.after in history, "未知备份游标")
        bundle = dict(schema=SCHEMA, base=args.after, head=head, events=events[history[args.after]:])
        # 独占创建，禁止覆盖用户的既有备份。
        with Path(args.authorized_file).open("x", encoding="utf-8") as stream:
            stream.write(encode(bundle))
        return dict(head=head, count=len(bundle["events"]))
    if op == "restore":
        bundle = json.loads(Path(args.authorized_file).read_text(encoding="utf-8"))
        require(bundle["schema"] == SCHEMA and bundle["base"] == head, "版本或历史前缀不匹配")
        for event in bundle["events"]:
            apply(state, event)
            head = append(db, head, event)
        require(head == bundle["head"], "备份校验失败")
        return dict(head=head)
    if op == "show":
        rows = [report(r, state["profile"], now.date()) for r in state["records"].values()]
        return dict(head=head, profile=state["profile"], reminders=state["reminders"],
                    pending=pending(state, now.date()), runs=state["runs"][-5:], candidates=rows)
    if op == "ack":
        require(data["id"] in pending(state, now.date()), "无对应待提醒版本")
    event = dict(policy=2, op=op, data=data, at=now.isoformat(), nonce=uuid.uuid4().hex)
    changed = apply(state, event)
    result = dict(head=append(db, head, event))
    if op == "scan":
        result["changed"] = changed
        result["reports"] = [report(state["records"][i["id"]], state["profile"], now.date())
                             for i in data["候选"]]
    return result


def main():
    """解析命令及标准输入，成功后输出 JSON，失败时回滚事务。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("profile", "scan", "feedback", "reminders", "ack", "show", "backup", "restore"):
        sub = commands.add_parser(name)
        if name in {"backup", "restore"}:
            sub.add_argument("--authorized-file", dest="authorized_file", required=True)
        if name == "backup":
            sub.add_argument("--after", default=START)
    args = parser.parse_args()
    os.umask(0o077)
    data = None
    if args.command not in {"show", "backup", "restore"}:
        data = json.load(sys.stdin)
    require(args.db.is_absolute(), "必须指定私有库绝对路径")
    require(args.db.exists() or args.command in {"profile", "restore"}, "请先初始化画像或恢复库")
    db = sqlite3.connect(args.db)
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS events("
                       "seq INTEGER PRIMARY KEY, body TEXT NOT NULL, hash TEXT UNIQUE NOT NULL)")
            result = execute(db, args, data)
    finally:
        db.close()
    print(encode(result))


if __name__ == "__main__":
    try:
        main()
    except (AttributeError, KeyError, TypeError, ValueError, OSError, sqlite3.Error, OverflowError) as exc:
        sys.exit(f"EarnScout 操作失败 {exc}")
