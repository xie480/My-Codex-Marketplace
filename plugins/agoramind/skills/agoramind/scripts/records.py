"""思辨私有记录 CLI。一次请求使用单个 SQLite 事务，授权由可信宿主传入。"""

import json
import os
import sqlite3
import sys
import unicodedata
from contextlib import closing
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
APP_ID = 0x41474F52
VERSION = 1
TABLES = (
    "topic",
    "invitation",
    "discussion",
    "evidence",
    "reconsider",
    "claim",
    "citation",
    "link",
    "observation",
    "preference",
)
# 每项指定宿主须取得的权限和可接收字段，拒绝未知字段，尤其是原始聊天。
ACTIONS = {
    "init": ("init", ""),
    "check": ("read", ""),
    "export": ("export", ""),
    "search": ("read", "field query"),
    "topic": ("topic", "id title tags source first_seen"),
    "discover": ("topic", "topic day"),
    "invite": ("invite", "topic day"),
    "choose": ("invite", "topic day choice"),
    "start": ("checkpoint", "id topic started question"),
    "pause": ("checkpoint", "session summary question"),
    "resume": ("checkpoint", "session"),
    "review": ("archive", "session ended summary question review"),
    "evidence": (
        "archive",
        "id topic origin url author published checked kind finding limits reliability",
    ),
    "reopen": ("invite", "topic evidence"),
    "claim": ("archive", "id session speaker body scope kind status"),
    "revise": ("archive", "id session previous body scope kind status reason"),
    "cite": ("archive", "subject evidence relation"),
    "link": ("archive", "subject target relation"),
    "observe": ("profile", "id session dimension note basis observed"),
    "correct": ("profile", "id note basis observed"),
    "prefer": ("preferences", "name value"),
    "delete": ("delete", "table id"),
}
FIELDS = {
    "all": "SELECT id FROM topic",
    "keyword": """SELECT id FROM topic WHERE instr(lower(title),lower(?1))
        UNION SELECT d.topic FROM discussion d LEFT JOIN claim c ON c.session=d.id
        WHERE instr(lower(d.question||' '||coalesce(d.summary,'')||' '||coalesce(d.review,'')||' '||coalesce(c.body,'')),lower(?1))""",
    "source": """SELECT id FROM topic WHERE instr(source,?1)
        UNION SELECT topic FROM evidence WHERE instr(url,?1) OR instr(author,?1)""",
    "day": """SELECT id FROM topic WHERE first_seen=?1 OR last_seen=?1
        UNION SELECT topic FROM invitation WHERE day=?1
        UNION SELECT topic FROM discussion WHERE substr(started,1,10)=?1 OR substr(ended,1,10)=?1""",
    "tag": "SELECT id FROM topic WHERE instr(tags,?)",
    "open": "SELECT topic FROM discussion WHERE instr(question,?) AND question!='-'",
    "gap": """SELECT d.topic FROM observation o JOIN discussion d ON o.session=d.id
        WHERE instr(o.dimension,?1) OR instr(o.note,?1)""",
    "id": "SELECT id FROM topic WHERE id=?",
}
PREFERENCES = {
    "profile",
    "fields",
    "difficulty",
    "frequency",
    "filters",
    "retention",
    "sharing",
}


class RequestError(ValueError):
    """记录模块中可公开返回的固定错误信息。"""


def require(condition, message="invalid request"):
    """检查输入或业务前提，不满足时抛出 ValueError 以回滚整个请求。"""
    if not condition:
        raise RequestError(message)


def unique(pairs):
    """将 JSON 键值对转为字典，拒绝重复授权或数据字段。"""
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate key")
    return obj


def validate(item, grants):
    """验证单条命令、授权及日期，返回动作名和字段副本。"""
    require(isinstance(item, dict))
    data = item.copy()
    action = data.pop("op", None)
    require(isinstance(action, str) and action in ACTIONS)
    permission, fields = ACTIONS[action]
    require(permission in grants, "permission required: " + permission)
    require(set(data) == set(fields.split()), "unexpected or missing fields")
    for key, value in data.items():
        require(isinstance(value, str) and value.strip() and "\x00" not in value)
        value.encode("utf-8")
        if key in {"day", "first_seen"} or (key == "published" and value != "unknown"):
            require(date.fromisoformat(value).isoformat() == value)
        if key in {"started", "ended", "checked", "observed"}:
            require(datetime.fromisoformat(value).tzinfo is not None)
        if key in {"source", "url"} and not (key == "source" and value == "manual"):
            url = urlsplit(value)
            require(
                url.scheme in {"http", "https"}
                and url.hostname
                and url.username is None
            )
    return action, data


def one(db, sql, args):
    """根据参数查询单条必需记录，缺失时终止当前事务。"""
    row = db.execute(sql, args).fetchone()
    require(row is not None, "record missing")
    return dict(row)


def insert(db, table, data):
    """按已验证的列插入记录，完全相同的重复导入返回 False，其他冲突抛错。"""
    columns = ",".join(data)
    values = tuple(data.values())
    match = " AND ".join(key + " IS ?" for key in data)
    if db.execute(f"SELECT 1 FROM {table} WHERE {match}", values).fetchone():
        return False
    db.execute(
        f"INSERT INTO {table} ({columns}) VALUES ({','.join('?' for _ in data)})",
        values,
    )
    return True


def search(db, field, query):
    """返回命中议题的摘要；按 ID 查看时附上该议题的完整关系。"""
    if field == "preferences":
        return dict(db.execute("SELECT name,value FROM preference"))
    require(field in FIELDS)
    args = () if field == "all" else (query,)
    topics = [
        dict(row)
        for row in db.execute(
            "SELECT * FROM topic WHERE id IN ("
            + FIELDS[field]
            + ") ORDER BY last_seen DESC,id",
            args,
        )
    ]
    if field != "id" or not topics:
        return topics
    result = {"topic": topics}
    sessions = "SELECT id FROM discussion WHERE topic=?"
    claims = f"SELECT id FROM claim WHERE session IN ({sessions})"
    for table in (
        "invitation",
        "discussion",
        "evidence",
        "reconsider",
        "claim",
        "observation",
        "citation",
        "link",
    ):
        where = "topic=?"
        if table in {"claim", "observation"}:
            where = f"session IN ({sessions})"
        elif table in {"citation", "link"}:
            where = f"subject IN ({claims})"
        result[table] = [
            dict(row)
            for row in db.execute(f"SELECT * FROM {table} WHERE {where}", args)
        ]
    return result


def invitation(db, op, data):
    """按本地日期登记或回应邀请，返回是否新增或变更；跳过当天阻止后续投递。"""
    topic, day = data["topic"], data["day"]
    state = one(db, "SELECT state FROM topic WHERE id=?", (topic,))["state"]
    if op == "invite":
        if db.execute(
            "SELECT 1 FROM invitation WHERE day=? AND (topic=? OR state='skipped')",
            (day, topic),
        ).fetchone():
            return False
        require(state in {"pending", "reopen"}, "not eligible")
        insert(db, "invitation", data)
        db.execute("UPDATE reconsider SET pending=0 WHERE topic=?", (topic,))
        new = "invited"
    else:
        new = data["choice"]
        require(
            new in {"later", "skipped", "replace"} and state in {"invited", "later"}
        )
        cursor = db.execute(
            "UPDATE invitation SET state=? WHERE topic=? AND day=? AND state IN ('invited','later')",
            (new, topic, day),
        )
        require(cursor.rowcount)
        if new == "skipped":
            db.execute(
                "UPDATE topic SET state='skipped' WHERE state='invited' AND id IN (SELECT topic FROM invitation WHERE day=? AND state='invited')",
                (day,),
            )
            db.execute(
                "UPDATE invitation SET state='skipped' WHERE day=? AND state='invited'",
                (day,),
            )
    db.execute("UPDATE topic SET state=? WHERE id=?", (new, topic))
    return True


def session_change(db, op, data):
    """检查会话状态及时间后同步更新议题，返回是否发生转换。"""
    if op == "start":
        if not insert(db, "discussion", data):
            return False
        topic = data["topic"]
        new = "active"
        db.execute("UPDATE reconsider SET pending=0 WHERE topic=?", (topic,))
        db.execute(
            "UPDATE invitation SET state='accepted' WHERE topic=? AND state IN ('invited','later')",
            (topic,),
        )
    else:
        sid = data.pop("session")
        row = one(db, "SELECT * FROM discussion WHERE id=?", (sid,))
        topic = row["topic"]
        new = {"pause": "paused", "resume": "active", "review": "reviewed"}[op]
        require(
            row["state"]
            in {
                "pause": {"active"},
                "resume": {"paused"},
                "review": {"active", "paused"},
            }[op],
            "invalid transition",
        )
        if op == "review":
            db.execute("UPDATE evidence SET known=1 WHERE topic=?", (topic,))
            require(
                datetime.fromisoformat(data["ended"])
                >= datetime.fromisoformat(row["started"])
            )
        data["state"] = new
        updates = ",".join(key + "=?" for key in data)
        db.execute(f"UPDATE discussion SET {updates} WHERE id=?", (*data.values(), sid))
    db.execute("UPDATE topic SET state=? WHERE id=?", (new, topic))
    return True


def claim_topic(db, cid):
    """返回论点所属议题，供跨会话关系校验。"""
    return one(
        db,
        "SELECT topic FROM claim JOIN discussion ON session=discussion.id WHERE claim.id=?",
        (cid,),
    )["topic"]


def argument(db, op, data):
    """写入主张、版本或关系，禁止跨议题引用和冒用他人立场。"""
    if op in {"link", "cite"}:
        topic = claim_topic(db, data["subject"])
        if op == "cite":
            require(
                one(db, "SELECT topic FROM evidence WHERE id=?", (data["evidence"],))[
                    "topic"
                ]
                == topic
            )
            return insert(db, "citation", data)
        require(
            data["relation"] != "supersedes"
            and claim_topic(db, data["target"]) == topic
        )
        return insert(db, "link", data)
    data["version"] = 1
    if op == "revise":
        old = one(db, "SELECT * FROM claim WHERE id=?", (data["previous"],))
        session = one(db, "SELECT topic FROM discussion WHERE id=?", (data["session"],))
        require(session["topic"] == claim_topic(db, old["id"]))
        data.update(version=old["version"] + 1, speaker=old["speaker"])
    created = insert(db, "claim", data)
    if op == "revise" and created:
        insert(
            db,
            "link",
            dict(subject=data["id"], target=old["id"], relation="supersedes"),
        )
    return created


def apply(db, op, data):
    """分派已授权命令，返回查询结果或本条写入是否生效。"""
    if op == "check":
        require(
            db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            and not db.execute("PRAGMA foreign_key_check").fetchall(),
            "integrity failure",
        )
        return True
    if op == "export":
        return {
            table: [dict(row) for row in db.execute(f"SELECT * FROM {table}")]
            for table in TABLES
        }
    if op == "search":
        return search(db, **data)
    if op == "topic":
        data["title"] = " ".join(
            unicodedata.normalize("NFKC", data["title"]).casefold().split()
        )
        return (
            insert(db, "topic", dict(data, last_seen=data["first_seen"]))
            if not db.execute(
                "SELECT 1 FROM topic WHERE id=?", (data["id"],)
            ).fetchone()
            else repeat_topic(db, data)
        )
    if op == "discover":
        one(db, "SELECT id FROM topic WHERE id=?", (data["topic"],))
        return bool(
            db.execute(
                "UPDATE topic SET last_seen=:day WHERE id=:topic AND last_seen<:day",
                data,
            ).rowcount
        )
    if op in {"invite", "choose"}:
        return invitation(db, op, data)
    if op in {"start", "pause", "resume", "review"}:
        return session_change(db, op, data)
    if op == "evidence":
        return insert(db, "evidence", data)
    if op == "reopen":
        require(
            one(
                db,
                "SELECT topic FROM evidence WHERE id=? AND known=0",
                (data["evidence"],),
            )["topic"]
            == data["topic"]
        )
        require(
            db.execute(
                """UPDATE topic SET state='reopen' WHERE id=:topic
                AND state IN ('reviewed','skipped','replace') AND EXISTS
                (SELECT 1 FROM discussion WHERE topic=:topic AND state='reviewed')""",
                data,
            ).rowcount
        )
        require(insert(db, "reconsider", data))
        return True
    if op in {"claim", "revise", "cite", "link"}:
        return argument(db, op, data)
    if op == "prefer":
        require(data["name"] in PREFERENCES)
        if data["name"] == "profile":
            require(data["value"] in {"on", "off"})
        return bool(
            db.execute(
                "INSERT INTO preference VALUES (:name,:value) ON CONFLICT(name) DO UPDATE SET value=excluded.value WHERE value!=excluded.value",
                data,
            ).rowcount
        )
    if op in {"observe", "correct"}:
        require(
            db.execute(
                "SELECT 1 FROM preference WHERE name='profile' AND value='on'"
            ).fetchone(),
            "profile disabled",
        )
        if op == "observe":
            require(
                one(db, "SELECT state FROM discussion WHERE id=?", (data["session"],))[
                    "state"
                ]
                == "reviewed"
            )
            return insert(db, "observation", data)
        require(
            db.execute(
                "UPDATE observation SET note=:note,basis=:basis,observed=:observed WHERE id=:id",
                data,
            ).rowcount
        )
        return True
    require(op == "delete")
    table = data["table"]
    require(
        table
        in {"topic", "preference", "observation", "discussion", "claim", "evidence"}
    )
    key = "name" if table == "preference" else "id"
    if table == "evidence":
        # 未投递的复议依赖这条证据，删除后不能继续邀请。
        db.execute(
            """UPDATE topic SET state='reviewed' WHERE state='reopen' AND id IN
            (SELECT topic FROM reconsider WHERE pending=1 AND evidence=?)""",
            (data["id"],),
        )
    if table == "discussion":
        row = one(db, "SELECT * FROM discussion WHERE id=?", (data["id"],))
        # 删除过去的会话不能改变同议题正在进行的讨论。
        db.execute("DELETE FROM discussion WHERE id=?", (data["id"],))
        db.execute(
            """UPDATE topic SET state=CASE WHEN EXISTS
            (SELECT 1 FROM discussion WHERE topic=:topic) THEN 'reviewed' ELSE 'pending' END
            WHERE id=:topic AND state=:state""",
            row,
        )
        return True
    return bool(
        db.execute(f"DELETE FROM {table} WHERE {key}=?", (data["id"],)).rowcount
    )


def repeat_topic(db, data):
    """按不可变字段确认重放，保留原有发现时间及状态。"""
    row = one(db, "SELECT * FROM topic WHERE id=?", (data["id"],))
    require(data.items() <= row.items(), "topic conflict")
    return False


def run(path, request):
    """在明确选择的独立文件上原子执行 JSON 请求，失败时由连接上下文回滚。"""
    require(isinstance(request, dict) and set(request) == {"grants", "commands"})
    grants = request["grants"]
    require(isinstance(grants, list) and all(isinstance(g, str) for g in grants))
    commands = request["commands"]
    require(isinstance(commands, list) and commands)
    actions = [validate(item, grants) for item in commands]
    require(
        path.is_absolute() and not path.is_symlink(), "absolute private path required"
    )
    path = path.resolve()
    require(
        ROOT not in path.parents and path.suffix in {".db", ".sqlite", ".sqlite3"},
        "use a private database outside the skill",
    )
    init = actions[0][0] == "init"
    if init:
        require(len(actions) == 1)
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    else:
        require(all(op != "init" for op, _ in actions))
    readonly = all(op in {"check", "search", "export"} for op, _ in actions)
    mode = "ro" if readonly else "rw"
    with closing(sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        if init:
            schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
            db.executescript(
                f"BEGIN IMMEDIATE; PRAGMA application_id={APP_ID};" + schema
            )
            return [True]
        # 在检查旧状态前取得写锁，避免两个宿主同时决定发送邀请。
        db.execute("BEGIN" if readonly else "BEGIN IMMEDIATE")
        require(
            db.execute("PRAGMA application_id").fetchone()[0] == APP_ID
            and db.execute("PRAGMA user_version").fetchone()[0] == VERSION,
            "wrong database or version",
        )
        return [apply(db, op, data) for op, data in actions]


def main():
    """从标准输入读取请求并输出 UTF-8 JSON，失败返回非零且不回显私有正文。"""
    try:
        require(
            len(sys.argv) == 3 and sys.argv[1] == "--db",
            "usage: records.py --db ABSOLUTE_PATH",
        )
        request = json.loads(
            sys.stdin.buffer.read().decode("utf-8-sig"), object_pairs_hook=unique
        )
        result = run(Path(sys.argv[2]), request)
    except (ValueError, OSError, sqlite3.Error, RecursionError) as exc:
        message = str(exc) if isinstance(exc, RequestError) else type(exc).__name__
        print(json.dumps({"ok": False, "error": message}))
        return 1
    sys.stdout.buffer.write(
        json.dumps({"ok": True, "results": result}, ensure_ascii=False).encode("utf-8")
        + b"\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
