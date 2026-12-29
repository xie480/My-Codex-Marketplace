"""AlgoDrill 的 UTF-8 JSON 入口与仅回环可用的工作台。"""

import json
import os
import secrets
import subprocess
import sys
import time
import urllib.request
import uuid
from contextlib import closing
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer

from coach import BASE, MODES, connect, create, practice, profile, require
from coach import get_session as getinfo
from judge import judge

HOST = "127.0.0.1"
MAX_BODY = 1024 * 1024
ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}


def daily(db, q):
    """按本地日期记录询问和选择，过期日期不再补发。"""
    today = str(date.today())
    row = db.execute("SELECT * FROM days WHERE day=?", (today,)).fetchone()
    choice = q.get("choice")
    if row and row["sid"]:
        return dict(sid=row["sid"], wake=0, status="start")
    if row and row["choice"] == "skip":
        return dict(status="今天已跳过")
    if choice is None:
        if row and row["wake"] > time.time():
            return dict(status="稍后提醒", wake=row["wake"])
        return dict(
            question="今天的算法训练已准备好，是否现在开始？",
            options=["现在开始", "稍后提醒", "今天跳过"],
        )
    require(choice in ("start", "skip", "later"))
    sid = create(db, q) if choice == "start" else None
    wake = time.time() + 1800 if choice == "later" else 0
    db.execute(
        "INSERT OR REPLACE INTO days VALUES(?,?,?,?)", (today, choice, wake, sid)
    )
    return dict(sid=sid, wake=wake, status=choice)


def command(db, q, web=False):
    """拆分浏览器和本地 CLI 权限；外部调用者不能填写 verdict。"""
    act = q["action"]
    if act in ("view", "save", "hint", "run", "sample", "submit", "review", "end"):
        return practice(db, q)
    if act == "new":
        if web:
            current = getinfo(db, q["sid"])
            require(
                current["packet"] == "null"
                and (current["mode"] != MODES[-1] or current["ended"]),
                "请先结束模拟笔试或从独立入口打开",
            )
        if q.get("mode", MODES[0]) == MODES[0]:
            today = daily(db, dict(q, choice="start"))
            require(today.get("sid"), "今天已跳过")
            return dict(sid=today["sid"])
        return dict(sid=create(db, q))
    require(not web)
    if act == "daily":
        return daily(db, q)
    if act == "changes":
        require(
            q.get("consent") is True and type(q.get("after")) is int and q["after"] >= 0
        )
        # 只导出追加的评测事实。代码、笔记、任务包不出库。
        rows = db.execute(
            "SELECT rowid AS seq,id,problem,at,elapsed,verdict,independent,hint,version FROM attempts WHERE rowid>? ORDER BY rowid LIMIT 100",
            (q["after"],),
        )
        return [dict(r) for r in rows]
    if act == "profile":
        return profile(db)
    if act == "list":
        return [
            dict(r)
            for r in db.execute(
                "SELECT id,mode,started,ended FROM sessions ORDER BY rowid DESC LIMIT 50"
            )
        ]
    if act == "dispatch":
        t = q["packet"]
        require(
            set(t) - {"company", "role"}
            == set("v id owner topic minutes focus difficulty ticket".split())
            and type(t["v"]) is int
            and t["v"] == 1
            and t["owner"] == "AlgoDrill"
        )
        require(
            all(
                isinstance(t[k], str) and t[k].strip()
                for k in ("id", "topic", "focus", "difficulty", "ticket")
            )
        )
        require(uuid.UUID(t["ticket"]).hex == t["ticket"])
        return dict(sid=create(db, t, t))
    if act == "result":
        require(
            set(q) == {"action", "ticket", "task", "submission", "owner"}
            and q["owner"] == "AlgoDrill"
        )
        row = db.execute(
            "SELECT a.*,s.packet FROM attempts a JOIN sessions s ON s.id=a.sid WHERE a.id=? AND a.sid=?",
            (q["submission"], q["ticket"]),
        ).fetchone()
        require(row)
        packet = json.loads(row["packet"])
        require(
            packet and packet["id"] == q["task"] and packet["ticket"] == q["ticket"]
        )
        return dict(
            packet=packet,
            at=row["at"],
            result=dict(
                v=1,
                owner="AlgoDrill",
                task=q["task"],
                submission=row["id"],
                verdict=row["verdict"],
                answer=row["source"],
                independent=bool(row["independent"]),
                retest_of=row["parent"],
            ),
        )
    raise ValueError("未知操作")


def transact(q, web=False):
    """串行化写入，确保同一派发和每日任务只创建一次。"""
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        return command(db, q, web)


class Handler(BaseHTTPRequestHandler):
    """只服务固定资源，写入同时校验本机 Host、Origin 和临时会话密钥。"""

    def log_message(self, *args):
        """本地工作台不记录访问日志和私有数据。"""
        return

    def reply(self, body, mime="application/json", status=200):
        """写入不可缓存的 UTF-8 内容，隔离跨站嵌入。"""
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        """仅提供静态页面和无个人信息的健康检查。"""
        if self.headers.get("Host") != self.server.address:
            return self.send_error(403)
        if self.path == "/favicon.ico":
            return self.reply(b"", status=204)
        if self.path == "/health":
            return self.reply(b'{"ok":true}')
        if self.path not in ASSETS:
            return self.send_error(404)
        file, mime = ASSETS[self.path]
        self.reply((BASE / "web" / file).read_bytes(), mime)

    def do_POST(self):
        """仅处理持有令牌的同源 JSON，拒绝浏览器代理跨域回读。"""
        if (
            self.path != "/api"
            or self.headers.get("Host") != self.server.address
            or self.headers.get("Origin") != "http://" + self.server.address
            or self.headers.get("Content-Type") != "application/json"
            or not secrets.compare_digest(
                self.headers.get("X-Session", ""), self.server.token
            )
        ):
            return self.send_error(403)
        try:
            length = int(self.headers["Content-Length"])
            require(0 < length <= MAX_BODY)
            q = json.loads(self.rfile.read(length))
            require(q.get("sid") == self.server.sid)
            if q.get("action") == "stop":
                self.server.running = False
                return self.reply(b"{}")
            data = transact(q, True)
            if q["action"] == "new":
                self.server.sid = data["sid"]
            self.reply(json.dumps(data).encode())
        except Exception as exc:
            self.reply(json.dumps(dict(error=str(exc))).encode(), status=400)


def serve(sid):
    """确认真实 JDK 能运行后监听动态端口，输出私有直达链接。"""
    transact(dict(action="view", sid=sid))
    probe = judge(
        "public class Main { public static void main(String[] args){System.out.print(42);} }",
        [dict(input="")],
        trusted=True,
    )
    require(probe["verdict"] == "OK" and probe["stdout"] == "42", "JDK 健康检查失败")
    with HTTPServer((HOST, 0), Handler) as server:
        server.address = f"{HOST}:{server.server_port}"
        server.sid = sid
        server.token = secrets.token_urlsafe(32)
        print(
            json.dumps(
                dict(
                    url=f"http://{server.address}/#{sid}.{server.token}",
                    pid=os.getpid(),
                )
            ),
            flush=True,
        )
        server.running = True
        while server.running:
            server.handle_request()


def launch(sid):
    """以后台子进程启动工作台，回读健康检查后才交付链接。"""
    proc = subprocess.Popen(
        [sys.executable, "-B", "-X", "utf8", __file__, "serve", sid],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    try:
        data = json.loads(proc.stdout.readline())
        require("url" in data, data.get("error", "启动失败"))
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(data["url"].split("#")[0] + "health", timeout=4) as response:
            require(json.load(response)["ok"])
        return data
    except Exception:
        if proc.poll() is None:
            proc.terminate()
        raise


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["serve"]:
            serve(sys.argv[2])
        else:
            q = json.loads(sys.stdin.buffer.read())
            if q["action"] == "open":
                data = dict(sid=q["sid"])
            else:
                data = transact(q)
            if (
                q["action"] == "open"
                or q["action"] == "daily"
                and q.get("choice") == "start"
                and data.get("sid")
            ):
                data.update(launch(data["sid"]))
            print(json.dumps(data))
    except Exception as exc:
        print(json.dumps(dict(error=str(exc))))
        sys.exit(1)
