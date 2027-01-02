"""CreatorPulse 命令入口与事务边界。"""

import argparse
import os
import re
import sqlite3
import json
import csv
from pathlib import Path
from datetime import datetime
from contract import (
    ZONE,
    native,
    identifier,
    instant,
    read,
    require,
    validate,
    FIELDS,
    ENUM,
)

VERSION = "0.1.0"


def snapshot_key(row):
    """返回与录入编号无关的自然观测键。"""
    d = row["data"]
    return (
        row["at"],
        d["account"],
        d.get("work"),
        d["source"],
        d["scope"],
        d["period"],
    )


def select_profile(args):
    """解析显式私库或环境配置，禁止混用两个不同路径。"""
    if args.action == "schema":
        return
    if args.profile:
        require(Path(args.profile).is_absolute(), "配置需要绝对路径")
        require(
            not args.db or Path(args.db).resolve() == Path(args.profile).resolve(),
            "配置与库路径不一致",
        )
        require(args.action != "init", "不能从配置初始化")
        args.db = args.profile
    require(args.db, "缺少私库路径")
    if not args.profile or args.action == "config-set":
        require(args.owner and args.mode, "需要 --owner --mode")
    if args.owner is not None:
        identifier(args.owner)
        require(args.mode != "live" or args.owner != "demo", "合成账号仅限 test")


def account_config(db, args, path):
    """校验私库绑定与主页目标，按明确授权写入或返回只读配置。"""
    binding = db.execute("SELECT owner,mode FROM binding").fetchall()
    require(len(binding) == 1, "私库绑定异常")
    owner, mode = binding[0]
    require(
        args.owner in (None, owner) and args.mode in (None, mode), "账号或环境不匹配"
    )
    args.owner, args.mode = owner, mode
    if args.action == "config-set":
        db.execute(
            "CREATE TABLE IF NOT EXISTS profile(singleton INTEGER PRIMARY KEY CHECK(singleton=1), owner, mode, db_path, public_id, nickname)"
        )

    configured = db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='profile'"
    ).fetchone()
    if not configured:
        require(
            not args.profile and not args.action.startswith("config-"), "该库尚未配置"
        )
        return None
    old = db.execute(
        "SELECT owner,mode,db_path,public_id,nickname FROM profile WHERE singleton=1"
    ).fetchone()
    if old:
        require(old[:3] == (owner, mode, str(path)), "配置与私库绑定不一致")
    if args.action == "config-set":
        public_id, nickname = args.public_id, args.nickname
        require(public_id and nickname, "请提供核验后的 --public-id 和 --nickname")
        require(not old or old[3] == public_id, "不能改绑公开主页")
    else:
        require(old, "该库尚未配置")
        public_id, nickname = old[3:]
    require(
        re.fullmatch(r"[A-Za-z0-9_-]{1,128}", public_id),
        "公开 ID 应为规范主页路径的最后一段",
    )
    require(
        nickname.strip() == nickname
        and 0 < len(nickname) <= 64
        and nickname.isprintable(),
        "昵称格式无效",
    )
    require(
        not re.search(
            r"cookie|token|password|authorization|bearer|sessionid|密码|凭据|[=;:/?&]",
            public_id + " " + nickname,
            re.I,
        ),
        "请勿填写凭据或链接",
    )
    if args.action == "config-set":
        db.execute(
            "INSERT INTO profile VALUES(1,?,?,?,?,?) ON CONFLICT(singleton) DO UPDATE SET nickname=excluded.nickname",
            (owner, mode, str(path), public_id, nickname),
        )
    if args.action.startswith("config-"):
        return dict(
            platform="douyin",
            owner=owner,
            mode=mode,
            db=str(path),
            public_id=public_id,
            nickname=nickname,
            homepage="https://www.douyin.com/user/" + public_id,
            sources={"public": "dot", "center": "local", "export": "file"},
            binding_matches=True,
        )
    return None


def execute(args):
    """执行一次 CLI 请求，返回 JSON 结果，失败由事务回滚。"""
    if args.action == "schema":
        return dict(fields=FIELDS, choices=ENUM)
    path = Path(args.db).resolve()
    require(
        Path(args.db).is_absolute()
        and not path.is_relative_to(Path(__file__).resolve().parent),
        "需包外绝对路径",
    )

    if args.action in {"init", "config-set"}:
        require(
            not any((parent / ".git").exists() for parent in path.parents),
            "私库和配置须位于 Git 仓库外",
        )
    if args.action == "init":
        path.touch(exist_ok=False)
    require(path.is_file(), "请先 init")
    with sqlite3.connect(path) as db:
        db.execute(
            "BEGIN IMMEDIATE"
            if args.action in {"init", "import", "alerts", "config-set"}
            else "BEGIN"
        )
        if args.action == "init":
            db.execute("CREATE TABLE binding(owner,mode)")
            db.execute("INSERT INTO binding VALUES (?,?)", (args.owner, args.mode))
            db.execute(
                "CREATE TABLE events(kind,id,rev,at,body,PRIMARY KEY(kind,id,rev))"
            )
            db.execute("CREATE TABLE notices(key PRIMARY KEY)")
            return dict(owner=args.owner, mode=args.mode)
        config = account_config(db, args, path)
        if config:
            return config
        cutoff = instant(args.at) if args.at else datetime.now(ZONE)
        require(cutoff <= datetime.now(ZONE), "截止时间超前")
        history = [
            json.loads(x[0])
            for x in db.execute(
                "SELECT body FROM events WHERE julianday(at)<=julianday(?) ORDER BY rowid",
                (cutoff.isoformat(),),
            )
        ]
        history = [r for r in history if instant(r["at"]) <= cutoff]
        if args.through is not None:
            require(
                args.action not in {"import", "validate", "alerts", "feedback"}
                and 0
                <= args.through
                <= db.execute("SELECT count(*) FROM events").fetchone()[0],
                "历史版本不可用",
            )
            history = [
                json.loads(x[0])
                for x in db.execute(
                    "SELECT body FROM events WHERE rowid<=? ORDER BY rowid",
                    (args.through,),
                )
                if instant(json.loads(x[0])["at"]) <= cutoff
            ]
        if args.action == "history":
            return [x for x in history if not args.id or x["id"] == args.id]
        current = {k: {} for k in FIELDS}
        for row in history:
            current[row["kind"]][row["id"]] = row
        if args.action in {"validate", "import"}:
            require(not args.at, "导入不接受截止时间")
            works = {i: x["data"] for i, x in current["work"].items()}
            drafts = set(current["draft"])
            seen = {snapshot_key(item) for item in current["snapshot"].values()}
            added = 0
            for row in (
                native(args.file, args.mapping) if args.mapping else read(args.file)
            ):
                validate(row, args.owner, works, drafts)
                k, i, r, d = row["kind"], row["id"], row["rev"], row["data"]
                body = json.dumps(row, sort_keys=True, allow_nan=False)
                old = db.execute(
                    "SELECT body FROM events WHERE kind=? AND id=? AND rev=?", (k, i, r)
                ).fetchone()
                if old:
                    require(old[0] == body, "同版本冲突")
                    continue
                previous = current[k].get(i)
                require(r == (previous["rev"] + 1 if previous else 1), "版本不连续")
                if previous:
                    require(row["at"] >= previous["at"], "倒序修订")
                    if k == "snapshot":
                        require(
                            all(
                                d.get(n) == previous["data"].get(n)
                                for n in (
                                    "account",
                                    "source",
                                    "scope",
                                    "period",
                                    "work",
                                )
                            ),
                            "快照口径改变",
                        )
                if k == "snapshot":
                    if previous:
                        require(previous["at"] == row["at"], "新观测请使用新 ID")
                    else:
                        key = snapshot_key(row)
                        require(key not in seen, "重复观测，请沿用原 ID")
                        seen.add(key)
                if k == "work":
                    works[i] = d
                if k == "draft":
                    drafts.add(i)
                db.execute(
                    "INSERT INTO events VALUES(?,?,?,?,?)", (k, i, r, row["at"], body)
                )
                current[k][i] = row
                added += 1
            if args.action == "validate":
                db.rollback()
            return dict(new=added, dry_run=args.action == "validate")
        from analysis import analyze

        result = analyze(current, history, args, cutoff)
        if args.action == "alerts":
            return [
                x
                for x in result
                if db.execute(
                    "INSERT OR IGNORE INTO notices VALUES (?)",
                    (json.dumps(x, sort_keys=True),),
                ).rowcount
            ]
        if isinstance(result, dict) and args.action != "feedback":
            result["revision"] = (
                args.through
                if args.through is not None
                else db.execute("SELECT count(*) FROM events").fetchone()[0]
            )
            result["cutoff"] = cutoff.isoformat()
        return result


def main():
    """解析命令行参数并输出结果，输入错误返回非零。"""
    p = argparse.ArgumentParser()
    p.add_argument("--version", action="version", version=VERSION)
    p.add_argument(
        "action",
        choices="config-set config-show config-verify init schema validate import history plan analyze recommend report alerts feedback".split(),
    )
    p.add_argument("--profile")
    p.add_argument("--public-id")
    p.add_argument("--nickname")
    p.add_argument("--db")
    p.add_argument("--owner")
    p.add_argument("--mode", choices=["test", "live"])
    p.add_argument("--confirm", action="store_true")
    p.add_argument("--mapping")
    p.add_argument("--file")
    p.add_argument("--through", type=int)
    p.add_argument("--at")
    p.add_argument("--id")
    p.add_argument("--period", choices=["day", "week", "month"], default="day")
    for key in ("growth", "low", "interaction"):
        p.add_argument("--" + key, type=float)
    a = p.parse_args()
    if not a.profile and not a.db:
        a.profile = os.environ.get("CREATORPULSE_PROFILE")
    if a.action in ("validate", "import") and not a.file:
        p.error("缺少 --file")
    if (
        a.action in ("init", "import", "alerts", "feedback", "config-set")
        and not a.confirm
    ):
        p.error("需要 --confirm")
    try:
        select_profile(a)
        print(json.dumps(execute(a), ensure_ascii=False, allow_nan=False, indent=2))
    except (
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        OverflowError,
        sqlite3.Error,
        OSError,
        csv.Error,
    ) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
