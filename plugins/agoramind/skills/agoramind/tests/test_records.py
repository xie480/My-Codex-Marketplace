"""思辨记录契约回归。仅创建合成库，通过独立进程验证实际宿主入口。"""

import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

ROOT = Path(__file__).resolve().parents[1]
BASE = Path(os.environ.get("AGORA_TEST_ROOT", "D:/Codex/AgoraMind/v01-tests"))
DAY = "2026-12-31"
NOW = DAY + "T10:00:00+08:00"
TOPIC = dict(
    op="topic", id="t", title="WAL 写入", source="manual", first_seen=DAY, tags="数据库"
)
INVITE = dict(op="invite", topic="t", day=DAY)
START = dict(op="start", id="s", topic="t", question="两个写者？", started=NOW)
REVIEW = dict(
    op="review",
    session="s",
    ended=NOW,
    question="长读？",
    summary="串行",
    review="反例",
)
CLAIM = dict(
    op="claim",
    session="s",
    id="c",
    body="同时写",
    speaker="user",
    scope="同库",
    kind="fact",
    status="disputed",
)
EVIDENCE = dict(
    op="evidence",
    id="e",
    topic="t",
    origin="fixture",
    url="https://example.org/test",
    author="test",
    published="unknown",
    checked=NOW,
    kind="合成",
    finding="串行",
    limits="仅测试",
    reliability="无",
)
OBS = dict(
    op="observe",
    id="o",
    session="s",
    dimension="快照",
    note="概念待补",
    basis="例子",
    observed=NOW,
)
ON = dict(op="prefer", name="profile", value="on")


class RecordsTest(unittest.TestCase):
    """每个测试使用唯一空目录，禁止从用户配置获取数据库。"""

    def setUp(self):
        """创建本例私有临时目录，结束时由标准库清除。"""
        self.assertTrue(BASE.is_absolute())
        BASE.mkdir(parents=True, exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=BASE)
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "合成.sqlite"
        self.call("init", dict(op="init"))

    def invoke(self, raw, path=None):
        """传入原始字节和可选测试路径，返回 CLI 退出码与结构化结果。"""
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(ROOT / "scripts/records.py"),
                "--db",
                str(path or self.path),
            ],
            input=raw,
            capture_output=True,
            timeout=15,
        )
        self.assertFalse(result.stderr, result.stderr)
        return result.returncode, json.loads(result.stdout)

    def call(self, grants, *commands, fail=False, path=None):
        """按给定授权执行命令，核对成功或预期失败后返回结果。"""
        raw = json.dumps(dict(grants=grants.split(), commands=commands)).encode()
        code, obj = self.invoke(raw, path)
        self.assertEqual(code, int(fail), obj)
        self.assertEqual(obj["ok"], not fail)
        return obj.get("results")

    def snapshot(self):
        """读取合成全库并核查实际外键和完整性。"""
        return self.call("read export", dict(op="check"), dict(op="export"))[1]

    def test_manual_template(self):
        """在另一个新库逐块执行用户示例，验证版本历史。"""
        doc = (ROOT / "templates/topic-record.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```json\n(.*?)\n```", doc, re.S)
        self.assertEqual(len(blocks), 3)
        for block in blocks:
            code, obj = self.invoke(block.encode(), self.path.with_name("example.db"))
            self.assertEqual(code, 0, obj)
        self.assertEqual([c["version"] for c in obj["results"][1]["claim"]], [1, 2])

    def test_isolation(self):
        """验证拒绝越权、重复键、任意字段、错误库和仓库路径。"""
        self.call("", TOPIC, fail=True)
        self.call("init", dict(op="init"), fail=True)
        self.call("topic", dict(TOPIC, chat="private"), fail=True)
        self.call("topic", dict(TOPIC, first_seen="2026-02-29"), fail=True)
        self.call("read", dict(op="export"), fail=True)
        self.call("init", dict(op="init"), path=ROOT / "forbidden.db", fail=True)
        other = self.path.with_name("foreign.db")
        other.touch()
        self.call("topic", TOPIC, path=other, fail=True)
        self.assertEqual(other.stat().st_size, 0)
        for raw in (
            b'{"grants":[],"grants":["read"],"commands":[{"op":"check"}]}',
            b"\xff",
            b"{",
        ):
            self.assertEqual(self.invoke(raw)[0], 1)
        self.assertFalse(self.snapshot()["topic"])

    def test_rollback(self):
        """后续规范化标题冲突必须回滚前一项，不改变已提交状态。"""
        self.call("topic", TOPIC)
        before = self.snapshot()
        self.call(
            "topic invite",
            INVITE,
            dict(TOPIC, id="b", title="  ｗＡＬ    写入 "),
            fail=True,
        )
        self.assertEqual(before, self.snapshot())
        self.assertEqual(self.call("topic", TOPIC), [False])

    def test_race(self):
        """同步发起多个真实 CLI 请求，同一邀请只返回一次新增。"""
        self.call("topic", TOPIC)
        gate = Barrier(4)

        def attempt(index):
            """按工作编号同步起跑，返回独立进程的新增标志。"""
            gate.wait(timeout=10)
            return self.call("invite", INVITE)[0]

        with ThreadPoolExecutor(max_workers=gate.parties) as pool:
            self.assertEqual(sum(pool.map(attempt, range(gate.parties))), 1)
        self.assertEqual(len(self.snapshot()["invitation"]), 1)

    def test_choice(self):
        """验证稍后、跳过、当天阻止其他邀请与次日换题。"""
        self.call(
            "topic invite",
            TOPIC,
            dict(TOPIC, id="b", title="其他"),
            INVITE,
            dict(INVITE, op="choose", choice="later"),
        )
        self.assertEqual(self.snapshot()["invitation"][0]["state"], "later")
        self.call("invite", dict(INVITE, op="choose", choice="skipped"))
        other = dict(INVITE, topic="b")
        self.assertEqual(self.call("invite", other), [False])
        next_day = dict(other, day="2027-01-01")
        self.call("invite", next_day, dict(next_day, op="choose", choice="replace"))
        self.assertFalse(self.snapshot()["discussion"])

    def test_reconsider_after_skip(self):
        """跳过复议后需新材料才可再邀，当天仍须静默，删除候选证据后撤销待复议。"""
        self.call("topic checkpoint archive", TOPIC, START, REVIEW, EVIDENCE)
        reopen = dict(op="reopen", topic="t", evidence="e")
        self.call("invite", reopen, INVITE, dict(INVITE, op="choose", choice="skipped"))
        self.call("invite", reopen, fail=True)
        new = dict(EVIDENCE, id="new", origin="new", url="https://example.org/new")
        self.assertEqual(
            self.call("archive invite", new, dict(reopen, evidence="new"), INVITE),
            [True, True, False],
        )
        self.call("delete", dict(op="delete", table="evidence", id="new"))
        self.call("invite", dict(INVITE, day="2027-01-01"), fail=True)

    def test_history(self):
        """跨会话修订保留旧论点及原因，旧证据和同源转载不能复议。"""
        pause = dict(op="pause", session="s", summary="已讨论", question="待查")
        self.call("topic invite checkpoint", TOPIC, INVITE, START, pause)
        self.call("checkpoint", dict(START, id="other"), fail=True)
        self.call("checkpoint", dict(op="resume", session="s"))
        self.call(
            "archive",
            CLAIM,
            EVIDENCE,
            dict(op="cite", subject="c", evidence="e", relation="opposes"),
            REVIEW,
        )
        reopen = dict(op="reopen", topic="t", evidence="e")
        self.call("invite", reopen, fail=True)
        new = dict(EVIDENCE, id="new", url="https://example.org/new")
        self.call("archive", new, fail=True)
        self.call(
            "archive invite checkpoint",
            dict(new, origin="new"),
            dict(reopen, evidence="new"),
            dict(INVITE, day="2027-01-01"),
            dict(START, id="s2", started="2027-01-01T12:00:00Z"),
        )
        revision = dict(
            op="revise",
            session="s2",
            id="v",
            previous="c",
            body="串行",
            reason="新数据",
            kind="fact",
            status="supported",
            scope="同库",
        )
        self.call("archive", revision)
        self.call("archive", dict(revision, id="fork"), fail=True)
        result = self.snapshot()
        self.assertEqual([r["body"] for r in result["claim"]], ["同时写", "串行"])
        self.assertEqual(result["link"][0]["relation"], "supersedes")
        self.assertEqual(result["claim"][1]["reason"], "新数据")
        self.assertEqual(len(result["reconsider"]), 1)
        self.call("delete", dict(op="delete", table="topic", id="t"))
        self.assertFalse(any(self.snapshot().values()))

    def test_cross_topic(self):
        """验证论证地图拒绝跨题关系与伪造版本。"""
        self.call(
            "topic checkpoint archive",
            TOPIC,
            START,
            CLAIM,
            dict(TOPIC, id="b", title="其他"),
            dict(START, id="s2", topic="b"),
            dict(CLAIM, id="d", session="s2"),
            dict(EVIDENCE, topic="b"),
        )
        self.call(
            "archive",
            dict(op="link", subject="c", target="d", relation="supports"),
            fail=True,
        )
        self.call(
            "archive",
            dict(op="cite", subject="c", evidence="e", relation="supports"),
            fail=True,
        )
        self.call(
            "archive",
            dict(op="link", subject="c", target="d", relation="supersedes"),
            fail=True,
        )
        self.assertFalse(self.snapshot()["link"])

    def test_profile(self):
        """检查默认关闭、确认、更正、组合查询、禁用与删除。"""
        self.call("topic checkpoint archive", TOPIC, START, EVIDENCE, REVIEW)
        self.call("profile", OBS, fail=True)
        self.call("preferences profile", ON, OBS)
        correction = dict(
            op="correct", id="o", note="已澄清", basis="新例子", observed=NOW
        )
        self.call("profile", correction)
        for field, query in dict(
            day=DAY,
            source="example.org",
            gap="澄清",
            open="长读",
            tag="数据库",
            keyword="串行",
        ).items():
            self.assertEqual(
                self.call("read", dict(op="search", field=field, query=query))[0][0][
                    "id"
                ],
                "t",
            )
        self.call("preferences", dict(ON, value="off"))
        self.call("profile", correction, fail=True)
        self.call("delete", dict(op="delete", table="observation", id="o"))
        self.assertFalse(self.snapshot()["observation"])

    def test_storage_failure(self):
        """确认缺失父目录时失败，用 SQLite 页数上限模拟磁盘满并检查恢复。"""
        self.call(
            "init",
            dict(op="init"),
            path=self.path.parent / "missing" / "x.db",
            fail=True,
        )
        with closing(sqlite3.connect(self.path)) as db:
            pages = db.execute("PRAGMA page_count").fetchone()[0]
            db.execute(f"PRAGMA max_page_count={pages}")
            with self.assertRaises(sqlite3.OperationalError) as caught, db:
                db.execute("INSERT INTO preference VALUES ('fields',zeroblob(1000000))")
            self.assertEqual(caught.exception.sqlite_errorcode, sqlite3.SQLITE_FULL)
        self.assertFalse(any(self.snapshot().values()))
        self.call("topic", TOPIC)

    def test_read_only(self):
        """只读文件应拒绝实际 CLI 写入，恢复写权限后仍为空库。"""
        self.path.chmod(0o400)
        try:
            if os.access(self.path, os.W_OK):
                self.skipTest("current user bypasses file mode")
            self.call("topic", TOPIC, fail=True)
        finally:
            self.path.chmod(0o600)
        self.assertFalse(any(self.snapshot().values()))
