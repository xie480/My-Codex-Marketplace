"""EverDate CLI，输出单个 JSON 结果，不在错误中回显私有输入。"""

import argparse
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from urllib.error import HTTPError
from zoneinfo import ZoneInfoNotFoundError

from . import core as c, google as g
from .plan import plan
from .oauth import authorize
from .vault import create_key


def parser():
    """构建子命令，敏感写入要求逐次确认。"""
    p = argparse.ArgumentParser(prog="everdate", allow_abbrev=False)
    p.add_argument("--db", required=True)
    commands = p.add_subparsers(dest="cmd", required=True)

    def command(name, args="", confirm=False):
        """注册位置参数，按操作添加强制授权开关。"""
        sub = commands.add_parser(name, allow_abbrev=False)
        for arg in args.split():
            sub.add_argument(arg)
        if confirm:
            sub.add_argument("--confirm", required=True, action="store_true")
        return sub

    command("save", "file").add_argument("--revision", type=int)
    command("events")
    command("key-create", "output", True)
    command("authorize", "purpose client output", True)
    command("cancel", "id revision", True)
    command("list", "start end")
    command("due").add_argument("--at")
    command("claim", confirm=True)
    command("check", "delivery_id claim_id")
    command("ack", "delivery_id claim_id", True)
    command("release", "delivery_id claim_id", True)
    command("prepare", "key date status", True)
    command("plan", "key date file", True)
    command("import", "file source", True).add_argument("--replace")
    command("show", "table id", True)
    command("export", "table id file", True)
    command("share", "key date person title file", True)
    command("calendar-create", "auth zone", True)
    command("publish", "id start end", True)
    command("withdraw", "id", True)
    command("sync", "auth", True)
    command("calendar")
    command("disable", confirm=True)
    command("enable", confirm=True)
    command("resolve", "key digest choice", True)
    command("freebusy", "auth start end", True)
    return p


def export(doc, path):
    """校验后独占创建导出文件，不覆盖已有资料。"""
    c.validate(doc)
    with c.private(path).open("x", encoding="utf8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    return "exported"


def run(s, a):
    """将一次用户操作路由到同一事务，返回可序列化结果。"""
    cmd = a.cmd
    cal = s["google"]
    if cmd == "events":
        return list(s["events"].values())
    if cmd == "save":
        event = c.save(s, c.read(a.file), a.revision)
        # 新标题及日期规则不可继承旧分享许可。
        if event["id"] in cal.get("ranges", {}):
            cal.setdefault("review", {})[event["id"]] = True
        return event
    if cmd == "cancel":
        e = s["events"][a.id]
        c.require(e["revision"] == int(a.revision), "版本过期")
        c.drop_claims(s, a.id)
        e["cancelled"] = True
        e["revision"] += 1
        cal.get("review", {}).pop(a.id, None)
        return e
    if cmd == "list":
        return c.occurrences(s, c.day(a.start), c.day(a.end))
    if cmd in ("check", "ack", "release"):
        return c.delivery(s, datetime.now(timezone.utc), a.delivery_id, a.claim_id, cmd)
    if cmd in ("due", "claim"):
        now = (
            datetime.fromisoformat(a.at)
            if cmd == "due" and a.at
            else datetime.now(timezone.utc)
        )
        return c.reminders(s, now, cmd == "claim")
    if cmd in ("share", "prepare", "plan"):
        row = c.instance(s, a.key, a.date)
        if cmd == "prepare":
            c.require(a.status in ("ready", "pending"))
            if a.status == "ready":
                c.drop_claims(s, row["id"], a.key)
                s["prepared"][a.key] = a.date
            else:
                s["prepared"].pop(a.key, None)
            return a.status
        if cmd == "plan":
            return plan(row, c.read(a.file))
        c.require(a.person in s["profiles"] and s["profiles"][a.person]["confirmed"])
        return export(
            dict(
                schema=c.OCCASION,
                person_id=a.person,
                occasion_id=row["key"],
                title=a.title,
                date=a.date,
                timezone=row["timezone"],
                occasion_type=row["type"],
                preparation_status="ready" if row["prepared"] else "pending",
            ),
            a.file,
        )
    if cmd == "import":
        return c.receive(s, c.read(a.file), a.source, a.replace)
    if cmd in ("show", "export"):
        c.require(a.table in ("profiles", "occasions"))
        record = s[a.table][a.id]
        if cmd == "show":
            return record | dict(digest=c.digest(record["doc"]))
        c.require(record["confirmed"])
        return export(record["doc"], a.file)
    if cmd == "freebusy":
        return g.busy(g.Google(a.auth, g.BUSY), a.start, a.end)
    if cmd == "calendar-create":
        c.require(not cal, "已有绑定")
        return g.create(cal, g.Google(a.auth, g.SYNC), a.zone)
    if cmd == "calendar":
        return dict(
            enabled=cal.get("enabled", False),
            bound=bool(cal),
            ranges=cal.get("ranges", {}),
            review=list(cal.get("review", {})),
            mapped=len(cal.get("mapping", {})),
            conflicts={
                k: v | dict(digest=c.digest(v))
                for k, v in cal.get("conflicts", {}).items()
            },
        )
    c.require(cal, "尚未创建专用日历")
    if cmd in ("enable", "disable"):
        cal["enabled"] = cmd == "enable"
        return cal["enabled"]
    if cmd == "publish":
        rows = g.publish(s, a.id, a.start, a.end)
        cal.get("review", {}).pop(a.id, None)
        return rows
    if cmd == "withdraw":
        cal.get("review", {}).pop(a.id, None)
        return cal["ranges"].pop(a.id)
    if cmd == "sync":
        c.require(
            cal["enabled"] and not cal.get("review"),
            "请启用同步并重新确认变更的分享范围或撤回",
        )
        return g.sync(s, g.Google(a.auth, g.SYNC))
    if cmd == "resolve":
        return g.resolve(s, a.key, a.digest, a.choice)
    raise ValueError("未知命令")


def main():
    """设置文件权限与 UTF-8 输出，错误返回非零退出码。"""
    os.umask(0o077)
    sys.stdout.reconfigure(encoding="utf8")
    args = parser().parse_args()
    try:
        if args.cmd == "key-create":
            c.require(
                c.private(args.db).parent != c.private(args.output).parent,
                "密钥必须存放在独立目录",
            )
            create_key(args.output)
            result = "created"
        elif args.cmd == "authorize":
            scope = {"sync": g.SYNC, "busy": g.BUSY}[args.purpose]
            result = authorize(args.client, args.output, scope)
        else:
            with c.database(args.db) as state:
                result = run(state, args)
    except HTTPError as err:
        message = f"HTTP {err.code}"
    except (
        OSError,
        sqlite3.Error,
        ValueError,
        KeyError,
        TypeError,
        OverflowError,
        ZoneInfoNotFoundError,
    ) as err:
        message = type(err).__name__
        if type(err) is ValueError and str(err).startswith("EverDate "):
            message = str(err)
    else:
        print(json.dumps(result, ensure_ascii=False))
        return 0
    print(json.dumps(dict(error=message), ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
