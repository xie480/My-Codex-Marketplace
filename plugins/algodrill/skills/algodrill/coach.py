"""训练、排期和提交证据。仅本用户的 SQLite 库可写。"""

import json
import math
import os
import sqlite3
import time
import uuid
from datetime import date, timedelta
from functools import partial
from pathlib import Path

from bank import BANK, BASE, VERSION, check
from judge import judge

HOME = Path(os.environ.get("ALGODRILL_HOME", Path.home() / "AlgoDrillData"))
MODES = ("每日一题", "专项训练", "错题复练", "公司专项", "模拟笔试")
STARTER = """import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);

    }
}
"""


def require(ok, msg="请求或任务归属无效"):
    """拒绝无效输入，避免载荷跨域写入。"""
    if not ok:
        raise ValueError(msg)


def connect():
    """创建本机私有库；禁止相对路径或项目内的训练记录。"""
    require(
        HOME.is_absolute() and not HOME.resolve().is_relative_to(BASE),
        "请使用项目外绝对路径",
    )
    HOME.mkdir(exist_ok=True, parents=True)
    db = sqlite3.connect(HOME / "training.sqlite", timeout=60)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, packet TEXT, mode TEXT, started REAL, minutes INTEGER, ended REAL, version TEXT);
    CREATE TABLE IF NOT EXISTS work(sid TEXT, problem TEXT, draft TEXT, hint INTEGER, rev INTEGER, PRIMARY KEY(sid,problem));
    CREATE TABLE IF NOT EXISTS attempts(id TEXT PRIMARY KEY, sid TEXT, problem TEXT, at REAL, elapsed INTEGER, verdict TEXT, independent INTEGER, hint INTEGER, source TEXT, parent TEXT, details TEXT, version TEXT, notes TEXT);
    CREATE INDEX IF NOT EXISTS by_problem ON attempts(problem,at);
    CREATE TABLE IF NOT EXISTS days(day TEXT PRIMARY KEY, choice TEXT, wake REAL, sid TEXT);
    """)
    return db


def profile(db):
    """从提交证据推导各题的复习时间与每个主题的独立通过率。"""
    items = {}
    topics = {}
    for row in db.execute(
        "SELECT problem,at,verdict,independent,elapsed,hint,notes FROM attempts ORDER BY rowid"
    ):
        k = row["problem"]
        rec = items.setdefault(k, dict(total=0, solo=0, errors=0, streak=0, hints=0))
        ac = row["verdict"] == "AC"
        solo = ac and row["independent"]
        if row["notes"]:
            rec["review"] = json.loads(row["notes"])
        rec["total"] += 1
        rec["solo"] += int(solo)
        rec["errors"] += int(not ac)
        rec["hints"] += int(row["hint"] > 0)
        rec["streak"] = rec["streak"] + 1 if solo else 0
        interval = (1, 3, 7, 14, 30)[min(rec["streak"], 4)]
        rec.update(
            last=row["verdict"],
            seconds=row["elapsed"],
            due=str(date.fromtimestamp(row["at"]) + timedelta(days=interval)),
        )
        for tag in BANK[k]["topic"].split("/"):
            t = topics.setdefault(tag, dict(total=0, solo=0))
            t["total"] += 1
            t["solo"] += int(solo)
    for t in topics.values():
        t["level"] = (
            "观察中"
            if t["total"] < 2
            else "独立掌握"
            if t["solo"] * 3 >= 2 * t["total"]
            else "需复练"
        )
    return dict(problems=items, topics=topics, coverage=len(items))


def choose(db, mode, opts):
    """结合主题、岗位关注点、公司频次及历史证据排序，硬约束无匹配时明确失败。"""
    history = profile(db)
    company = opts.get("company", "").strip()
    topic = opts.get("topic", "").strip()
    topic = {"滑窗": "滑动窗口", "哈希表": "哈希", "二分查找": "二分", "算法": ""}.get(
        topic, topic
    )
    require(
        mode in MODES and (mode != MODES[3] or company) and (mode != MODES[1] or topic),
        "请提供公司或题型",
    )
    ranked = []
    for k, b in BANK.items():
        r = history["problems"].get(k)
        if mode == MODES[2] and (not r or not r["errors"] or r["streak"] >= 2):
            continue
        if (
            topic
            and topic not in b["topic"] + b["title"]
            and not (topic == "滑动窗口" and k == "239")
        ):
            continue
        if opts.get("difficulty") and opts["difficulty"] != b["difficulty"]:
            continue
        freq = sum(c["value"] for c in b["freq"]["companies"] if c["name"] == company)
        if mode == MODES[3] and not freq:
            continue
        score = math.log1p(freq) * 3 + math.log1p(b["freq"]["value"]) * 0.35
        for tag in b["topic"].split("/"):
            t = history["topics"].get(tag)
            if t:
                score += (t["total"] - t["solo"]) / (t["total"] + 2)
            role = opts.get("role", "")
            if (
                ("后端" in role and tag in {"哈希", "堆", "设计", "链表"})
                or ("前端" in role and tag in {"字符串", "栈", "树"})
                or ("算法" in role and tag in {"动态规划", "图"})
            ):
                score += 0.5
            if tag in role + opts.get("focus", ""):
                score += 2
        if r:
            score += 8 if r["due"] <= str(date.today()) else -8
            score += (
                (r["errors"] + r["hints"]) / (r["total"] + 1)
                + min(1, r["seconds"] / 1800)
                - r["streak"]
            )
        else:
            score += 3
        ranked.append((score, k))
    count = 3 if mode == MODES[-1] else 1
    require(len(ranked) >= count, "符合条件的题目不足")
    return [k for _, k in sorted(ranked, reverse=True)[:count]]


def create(db, opts, packet=None):
    """以随机场次标识关联派发包，同一派发重试只创建一次。"""
    mode = opts.get("mode", MODES[0])
    sid = packet["ticket"] if packet else uuid.uuid4().hex
    encoded = json.dumps(packet, sort_keys=True)
    existing = db.execute("SELECT packet FROM sessions WHERE id=?", (sid,)).fetchone()
    if existing:
        require(existing["packet"] == encoded)
        return sid
    minutes = opts.get("minutes", 60 if mode == MODES[-1] else 30)
    require(type(minutes) is int and 1 <= minutes <= 1440)
    keys = choose(db, mode, opts)
    db.execute(
        "INSERT INTO sessions VALUES(?,?,?,?,?,NULL,?)",
        (sid, encoded, mode, time.time(), minutes, VERSION),
    )
    for k in keys:
        db.execute("INSERT INTO work VALUES(?,?,?,0,0)", (sid, k, STARTER))
    return sid


def get_session(db, sid):
    """返回存在的场次；到时自动封卷。"""
    s = db.execute("SELECT * FROM sessions WHERE id=?", (sid,)).fetchone()
    require(s, "没有此训练场次")
    s = dict(s)
    if (
        s["mode"] == MODES[-1]
        and not s["ended"]
        and time.time() >= s["started"] + 60 * s["minutes"]
    ):
        s["ended"] = s["started"] + 60 * s["minutes"]
        db.execute("UPDATE sessions SET ended=? WHERE id=?", (s["ended"], sid))
    return s


def view(db, sid):
    """构造浏览器视图，隐藏未请求的解题信息和未交卷的笔试成绩。"""
    s = get_session(db, sid)
    mock = s["mode"] == MODES[-1] and not s["ended"]
    tasks = []
    for w in db.execute("SELECT * FROM work WHERE sid=? ORDER BY rowid", (sid,)):
        k = w["problem"]
        b = BANK[k]
        task = {
            field: b[field]
            for field in ("title", "desc", "difficulty", "input", "output", "range")
        }
        task.update(dict(w), sample=b["cases"][0], history=[])
        if not mock and s["packet"] == "null":
            for r in db.execute(
                "SELECT id,sid,at,verdict,source,independent,notes,elapsed,details FROM attempts WHERE problem=? AND (?=0 OR sid=?) ORDER BY rowid DESC LIMIT 30",
                (k, int(s["mode"] == MODES[-1]), sid),
            ):
                task["history"].append(dict(r))
        tasks.append(task)
    return dict(
        sid=sid,
        interview=s["packet"] != "null",
        started=s["started"],
        minutes=s["minutes"],
        ended=s["ended"],
        mode=s["mode"],
        tasks=tasks,
        starter=STARTER,
        profile=None if mock or s["packet"] != "null" else profile(db),
    )


def practice(db, q):
    """校验场次和草稿版本，按操作保存、提示或执行真实 Java。"""
    sid = q["sid"]
    act = q["action"]
    s = get_session(db, sid)
    if act == "view":
        return view(db, sid)
    if act == "end":
        db.execute(
            "UPDATE sessions SET ended=coalesce(ended,?) WHERE id=?", (time.time(), sid)
        )
        return view(db, sid)
    k = q["problem"]
    w = db.execute("SELECT * FROM work WHERE sid=? AND problem=?", (sid, k)).fetchone()
    require(w)
    b = BANK[k]
    if act == "review":
        notes = {key: q[key] for key in ("complexity", "cause", "transfer")}
        require(all(isinstance(v, str) and v.strip() for v in notes.values()))
        require(s["mode"] != MODES[-1] or s["ended"])
        require(
            db.execute(
                "UPDATE attempts SET notes=? WHERE id=? AND sid=? AND problem=? AND notes IS NULL",
                (json.dumps(notes, ensure_ascii=False), q["submission"], sid, k),
            ).rowcount
        )
        return notes
    require(not s["ended"] and s["version"] == VERSION, "已交卷或题库版本已更新")
    mock = s["mode"] == MODES[-1]
    if act == "hint":
        require(not mock and s["packet"] == "null", "面试禁用提示")
        level = min(4, w["hint"] + 1)
        db.execute("UPDATE work SET hint=? WHERE sid=? AND problem=?", (level, sid, k))
        guide = b["guide"]
        return [
            b["topic"],
            guide.splitlines()[0],
            b["pseudo"],
            (BASE / "answers" / k / "Main.java").read_text("utf8"),
        ][level - 1]
    require(q["rev"] == w["rev"], "草稿已更新，请刷新页面")
    code = q["source"]
    require(isinstance(code, str) and len(code) <= 65536)
    if act == "save":
        db.execute(
            "UPDATE work SET draft=?,rev=rev+1 WHERE sid=? AND problem=?",
            (code, sid, k),
        )
        return w["rev"] + 1
    require(act in ("sample", "run", "submit") and code.strip())
    cases = (
        b["cases"]
        if act == "submit"
        else b["cases"][:1]
        if act == "sample"
        else [dict(input=q["stdin"])]
    )
    result = judge(
        code,
        cases,
        None if act == "run" else partial(check, k),
        trusted=q.get("trusted"),
    )
    if act != "submit":
        return result
    now = time.time()
    require(not mock or now <= s["started"] + s["minutes"] * 60, "已到交卷时间")
    parent = db.execute(
        "SELECT id FROM attempts WHERE problem=? ORDER BY rowid DESC LIMIT 1", (k,)
    ).fetchone()
    aid = uuid.uuid4().hex
    independent = not w["hint"] and q.get("independent") is True
    result.update(submission=aid)
    db.execute(
        "INSERT INTO attempts VALUES(?,?,?,?,?,?,?,?,?,?,?,?,NULL)",
        (
            aid,
            sid,
            k,
            now,
            int(now - s["started"]),
            result["verdict"],
            independent,
            w["hint"],
            code,
            parent[0] if parent else None,
            json.dumps(result),
            VERSION,
        ),
    )
    return dict(submission=aid, verdict="已收卷，结束后查看") if mock else result
