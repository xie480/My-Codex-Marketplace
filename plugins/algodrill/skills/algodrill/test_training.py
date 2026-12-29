"""使用独立数据库、真实 JDK 与全新进程验证训练协议。"""

import json
import os
import subprocess
import sys
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from pathlib import Path

from bank import BANK, BASE, check
from cases import extra


class Checks(unittest.TestCase):
    """核对题库、非唯一解、状态持久化和专项归属。"""

    def setUp(self):
        """每个测试使用唯一的本地合成数据目录。"""
        self.env = dict(
            os.environ,
            ALGODRILL_HOME=str(Path(r"D:\Codex\AlgoDrill\tests") / uuid.uuid4().hex),
        )

    def cli(self, action, fail=False, **data):
        """从标准输入发送请求并检查退出状态。"""
        proc = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(BASE / "app.py")],
            env=self.env,
            input=json.dumps(dict(action=action, **data)).encode(),
            capture_output=True,
            timeout=45,
        )
        self.assertEqual(proc.returncode, int(fail), proc.stdout[:200])
        return json.loads(proc.stdout)

    def test_bank(self):
        """每题编号唯一、用例不重复、自制标答可重现。"""
        self.assertEqual(len(BANK), 100)
        self.assertEqual(len({p["url"] for p in BANK.values()}), 100)
        for k, p in BANK.items():
            self.assertTrue((BASE / "answers" / k / "Main.java").exists())
            cases = p["cases"]
            self.assertEqual(len(cases), len(set(c["input"] for c in cases)), k)
            for c in cases:
                self.assertTrue(check(k, c, c["output"]), k)
                if "kind" in c:
                    self.assertEqual(
                        extra(k, c["kind"]),
                        dict(input=c["input"], output=c["output"]),
                        k,
                    )

    def test_multiple(self):
        """替代下标、并列频次、平衡树、分组及错误重数。"""
        for k, inp, expected, yes, no in [
            (1, "3\n900 100 500\n1000", "0 1", "1 0", "2 2"),
            (5, "babad", "bab", "aba", "bad"),
            (76, "abbca\nab", "ab", "ab", "bc"),
            (49, "3\nab ba a", "ab ba\na", "a\nba ab", "a\nab ab"),
            (78, "1\n1", "\n1\n", "1\n\n", "1"),
            (
                108,
                "4\n1 2 3 4",
                "2 1 3 null null null 4",
                "3 2 4 1",
                "1 null 2 null 3 null 4",
            ),
            (347, "4 2\n1 1 2 3", "1 2", "3 1", "2 3"),
        ]:
            c = dict(input=inp, output=expected)
            self.assertTrue(check(k, c, yes), k)
            self.assertFalse(check(k, c, no), k)

    def test_daily(self):
        """延后和跳过不产生补题。"""
        self.assertIn("question", self.cli("daily"))
        self.cli("daily", choice="later")
        self.assertIn("wake", self.cli("daily"))
        self.cli("daily", choice="skip")
        self.assertNotIn("sid", self.cli("daily", choice="start"))
        self.assertEqual(self.cli("list"), [])

    def test_http(self):
        """真实日程启动工作台，只接受本场令牌和本机来源。"""
        opened = self.cli("daily", choice="start")
        base, fragment = opened["url"].split("/#")
        sid, token = fragment.split(".")

        def post(action, origin=base, secret=token, session=sid):
            """向回环服务提交请求，返回状态码。"""
            conn = HTTPConnection(base.split("//")[1], timeout=10)
            try:
                conn.request(
                    "POST",
                    "/api",
                    json.dumps(dict(action=action, sid=session)),
                    {
                        "Content-Type": "application/json",
                        "Origin": origin,
                        "X-Session": secret,
                    },
                )
                return conn.getresponse().status
            finally:
                conn.close()

        try:
            self.assertEqual(post("view"), 200)
            self.assertEqual(post("view", secret=""), 403)
            self.assertEqual(post("view", origin="https://example.org"), 403)
            self.assertEqual(post("view", session="foreign"), 400)
            self.assertEqual(post("result"), 400)
        finally:
            self.assertEqual(post("stop"), 200)

    def test_modes(self):
        """并发创建同一每日任务，检查草稿冲突、提示、复习、笔试交卷。"""
        with ThreadPoolExecutor(2) as pool:
            futures = [pool.submit(self.cli, "new", mode="每日一题") for _ in range(2)]
            a, b = [f.result() for f in futures]
        self.assertEqual(a, b)
        sid = a["sid"]
        k = self.cli("view", sid=sid)["tasks"][0]["problem"]
        ref = dict(sid=sid, problem=k)
        self.assertEqual(self.cli("save", **ref, source="draft", rev=0), 1)
        self.cli("save", **ref, source="stale", rev=0, fail=True)
        self.assertEqual(self.cli("view", sid=sid)["tasks"][0]["draft"], "draft")
        self.cli("hint", **ref)
        wrong = "public class Main {public static void main(String[] a){System.out.println(-100);}}"
        self.cli("submit", **ref, rev=1, source=wrong, fail=True)
        r = self.cli(
            "submit", **ref, rev=1, source=wrong, trusted=True, independent=True
        )
        self.assertEqual(r["verdict"], "WA")
        self.cli("changes", after=0, fail=True)
        rows = self.cli("changes", after=0, consent=True)
        self.assertEqual(len(rows), 1)
        self.assertNotIn("source", rows[0])
        self.assertFalse(rows[0]["independent"])
        self.assertEqual(self.cli("changes", after=rows[0]["seq"], consent=True), [])
        self.cli(
            "review",
            **ref,
            submission=r["submission"],
            complexity="O(1)",
            cause="常量输出",
            transfer="重新推导",
        )
        self.assertEqual(self.cli("profile")["problems"][k]["hints"], 1)
        self.assertEqual(
            self.cli("view", **self.cli("new", mode="错题复练"))["tasks"][0]["problem"],
            k,
        )
        self.cli("new", mode="专项训练", topic="链表")
        self.cli("new", mode="公司专项", company="腾讯")
        self.cli("new", mode="公司专项", company="虚构公司", fail=True)
        exam = self.cli("new", mode="模拟笔试")
        state = self.cli("view", **exam)
        self.assertIsNone(state["profile"])
        self.assertEqual(len(state["tasks"]), 3)
        self.cli("hint", **exam, problem=state["tasks"][0]["problem"], fail=True)
        self.assertIsNotNone(self.cli("end", **exam)["profile"])

    def test_dispatch(self):
        """相同凭据重复派发复用场次，拒绝不同域或重绑。"""
        packet = dict(
            v=1,
            owner="AlgoDrill",
            id="t1",
            ticket=uuid.uuid4().hex,
            topic="滑窗",
            focus="边界",
            minutes=20,
            difficulty="中等",
        )
        sid = self.cli("dispatch", packet=packet)
        self.assertEqual(self.cli("dispatch", packet=packet), sid)
        self.cli("dispatch", packet=dict(packet, owner="bagu-drill"), fail=True)
        self.cli("dispatch", packet=dict(packet, id="t2"), fail=True)
        self.cli(
            "result",
            owner="AlgoDrill",
            task="t1",
            submission="fixture",
            ticket=sid["sid"],
            fail=True,
        )
        self.assertEqual(self.cli("profile")["coverage"], 0)


if __name__ == "__main__":
    unittest.main()
