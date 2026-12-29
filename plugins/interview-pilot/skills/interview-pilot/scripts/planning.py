"""把逐项岗位证据转换为带时限的跨场训练计划。"""
import json
import os
from pathlib import Path
from uuid import uuid4
from datetime import date, datetime, timezone
from urllib.parse import urlsplit

from vault import fields, require, string

PILOT = "InterviewPilot"
BAGU = "bagu-drill"
ALGO = "AlgoDrill"
LEVELS = ("未测试", "薄弱", "掌握", "熟练")
URGENCY_DAYS = 1
DAY_SECONDS = 86400
MINUTE_SECONDS = 60
MAX_MINUTES = 1440


def timestamp(value):
    """解析带偏移的时间，拒绝本地时区猜测。"""
    moment = datetime.fromisoformat(string(value))
    require(moment.utcoffset() is not None)
    return moment


def minutes(value):
    """检查一天内的正整数投入分钟。"""
    require(type(value) is int and 0 < value <= MAX_MINUTES)
    return value


def evidence(item):
    """校验面经来源，区分原帖、推断、通用考点和未知。"""
    kind = item["kind"]
    require(kind in ("原帖", "推断", "通用", "未知"))
    extra = " url published accessed match" if kind == "原帖" else ""
    fields(item, "kind basis" + extra)
    for value in item.values():
        string(value)
    if kind == "原帖":
        url = urlsplit(item["url"])
        require(url.scheme == "https" and url.hostname and not url.username)
        require(date.fromisoformat(item["published"]) <= date.fromisoformat(item["accessed"])
                <= datetime.now().astimezone().date())


def validate(point, interview):
    """核对 JD 和简历原文锚点、能力判断及执行域。"""
    fields(point, "topic jd resume project gap scope owner difficulty focus minutes sources", "stack version pid")
    for key in ("topic", "focus", "difficulty", "project"):
        string(point[key])
    require(string(point["jd"]) in interview["jd"])
    require(point["resume"] is None or (interview["resume"] and string(point["resume"]) in interview["resume"]))
    require(point["gap"] in ("优势", "缺口", "未知"))
    require(point["scope"] in ("公共", "专项"))
    require(point["owner"] in (PILOT, BAGU, ALGO))
    if point["owner"] == BAGU:
        for key in ("stack", "version", "pid"):
            string(point[key])
    else:
        require(not point.keys() & {"stack", "version", "pid"})
    minutes(point["minutes"])
    require(isinstance(point["sources"], list) and point["sources"])
    for source in point["sources"]:
        evidence(source)


def identity(point, iid):
    """公共能力按执行域与模块归并，专项能力只归属当前面试。"""
    keys = ("owner", "topic", "stack", "version", "pid")
    return [point.get(k) for k in keys] + [iid if point["scope"] == "专项" else None]


def observe(state, key, outcome, ref):
    """追加证据并按累计独立成功数和失败数更新掌握程度。"""
    name = json.dumps(key, ensure_ascii=False)
    entry = state["profile"].setdefault(name, dict(level=LEVELS[0], evidence=[]))
    entry["evidence"].append(dict(outcome=outcome, ref=ref, rev=state["rev"] + 1))
    marks = [e["outcome"] for e in entry["evidence"] if e["outcome"] != "未知"]
    wins = marks.count("独立完成")
    if marks:
        strong = wins >= 2 and wins * 2 > len(marks)
        entry["level"] = LEVELS[3] if strong else LEVELS[2] if wins and wins * 2 >= len(marks) else LEVELS[1]


def rank(point, level, due, now):
    """优先处理临近面试的薄弱项，原帖数量按链接去重。"""
    days = (due - now).total_seconds() / DAY_SECONDS
    urls = {s["url"] for s in point["sources"] if s["kind"] == "原帖"}
    return (days >= URGENCY_DAYS, ("薄弱", "未测试", "掌握", "熟练").index(level),
            ("缺口", "未知", "优势").index(point["gap"]), -len(urls), days)


def plan(state, data):
    """按当前倒计时和每场每日上限分配本次可用时间，保留未排入项。"""
    fields(data, "minutes")
    remaining = minutes(data["minutes"])
    now = datetime.now(timezone.utc)
    groups = {}
    limits = {}
    deadlines = {}
    for iid, record in state["interviews"].items():
        due = timestamp(record["time"])
        if record["status"] != "准备中" or due <= now:
            continue
        limits[iid] = record["daily"]
        deadlines[iid] = int((due - now).total_seconds() // MINUTE_SECONDS)
        for point in record["points"]:
            key = identity(point, iid)
            profile = state["profile"].setdefault(json.dumps(key, ensure_ascii=False),
                                                  dict(level=LEVELS[0], evidence=[]))
            level = profile.get("level", LEVELS[0])
            # 实战卡点可提高训练优先级，但不修改专项判定。
            observed = state["profile"].get(json.dumps([PILOT, *key[1:]], ensure_ascii=False))
            weak = observed and observed["level"] == "薄弱"
            if weak and profile["evidence"]:
                weak = observed["evidence"][-1]["rev"] > profile["evidence"][-1]["rev"]
            priority = rank(point, "薄弱" if weak else level, due, now)
            group = tuple(key + [point["difficulty"], point["focus"]])
            item = groups.setdefault(group, dict(key=key, interviews=[], level=level,
                                                priority=priority, target=point["minutes"],
                                                difficulty=point["difficulty"], focus=point["focus"]))
            item["priority"] = min(priority, item["priority"])
            item["target"] = max(item["target"], point["minutes"])
            item["interviews"].append(iid)
    tasks = state["training_tasks"]
    # 正在训练的同一任务不能因重算再次派发。
    for task in tasks.values():
        if task["status"] in ("进行中", "已完成"):
            if timestamp(task["dispatched"]).astimezone().date() == now.astimezone().date():
                for iid in task["interviews"]:
                    if iid in limits:
                        limits[iid] = max(0, limits[iid] - task["minutes"])
        if task["status"] == "进行中":
            groups.pop(tuple(task["key"] + [task["difficulty"], task["focus"]]), None)
        if task["status"] in ("待调度", "未接入"):
            task["status"] = "已替换"
    result = dict(at=now.isoformat(), tasks=[], backlog=[])
    root = Path(os.environ.get("ALGODRILL_ROOT", ""))
    connected = root.is_absolute() and (root / "app.py").is_file()
    for item in sorted(groups.values(), key=lambda x: x["priority"]):
        owner = item["key"][0]
        ids = item["interviews"]
        elapsed = data["minutes"] - remaining
        window = max(0, min(deadlines[i] for i in ids) - elapsed)
        cap = min(remaining, window, item["target"], *(limits[i] for i in ids))
        # 不让不可用的专项占用可训练时长。
        offline = owner == ALGO and not connected
        if offline:
            cap = 0
        elif not cap:
            result["backlog"].append(item)
            continue
        tid = f"t{len(tasks) + 1}"
        tasks[tid] = dict(item, id=tid, v=1, owner=owner, minutes=cap,
                          status="未接入" if offline else "待调度")
        if owner == ALGO and not offline:
            tasks[tid]["ticket"] = uuid4().hex
        result["tasks"].append(tid)
        remaining -= cap
        for iid in ids:
            limits[iid] -= cap
        if 0 < cap < item["target"]:
            result["backlog"].append(dict(item, target=item["target"] - cap))
    state["plans"].append(result)
    return dict(result, tasks=[tasks[t] for t in result["tasks"]])
