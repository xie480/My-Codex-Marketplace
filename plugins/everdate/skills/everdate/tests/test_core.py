"""合成日期、协议和并发领取回归测试。"""

import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from private_env import isolate

from everdate.core import (
    database,
    day,
    digest,
    delivery,
    instance,
    occurrences,
    private,
    receive,
    reminders,
    save,
    validate,
)

FIXTURES = Path(__file__).parent / "fixtures"
EVENT = json.loads((FIXTURES / "event.json").read_text(encoding="utf8"))
NOW = datetime.fromisoformat("2026-12-24T16:00:00+00:00")


class CoreTests(unittest.TestCase):
    """验证本地事务及业务边界。"""

    def setUp(self):
        """创建临时库及示例事件。"""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.db"
        isolate(self, self.path.parent)
        with database(self.path) as state:
            save(state, EVENT)
            self.state = state

    def scan(self, a, b):
        """返回指定闭区间内的实例。"""
        return occurrences(self.state, day(a), day(b))

    def test_days(self):
        """检查计日、周年与一次性事件。"""
        rows = self.scan("2026-01-01", "2028-12-31")
        self.assertEqual(
            [x["date"] for x in rows],
            [
                "2026-01-01",
                "2026-04-10",
                "2027-01-01",
                "2027-06-04",
                "2028-01-01",
                "2028-09-26",
            ],
        )
        self.assertIn("1周年", rows[2]["title"])
        save(self.state, EVENT | dict(date="2024-02-29", milestones=False), 1)
        self.assertEqual(self.scan("2025-01-01", "2025-12-31")[0]["date"], "2025-02-28")
        save(self.state, EVENT | dict(repeat="once", milestones=False), 2)
        self.assertEqual(len(self.scan("2026-01-01", "2028-01-01")), 1)

    def test_lunar(self):
        """验证闰月跳年、春节与不存在的日期。"""
        raw = EVENT | dict(
            date="2023-02-01", calendar="lunar", leap=True, milestones=False
        )
        save(self.state, raw, 1)
        self.assertEqual(
            [r["date"] for r in self.scan("2023-01-01", "2024-12-31")], ["2023-03-22"]
        )
        with self.assertRaises(ValueError):
            save(self.state, raw | dict(date="2024-02-01"), 2)
        save(self.state, raw | dict(date="2024-01-01", leap=False), 2)
        self.assertEqual(self.scan("2024-01-01", "2024-06-01")[0]["date"], "2024-02-10")

    def test_claim(self):
        """两个独立连接同时领取只能提交一次。"""

        def claim(_):
            """领取固定时刻的通知，返回数量。"""
            with database(self.path) as s:
                return len(reminders(s, NOW, True))

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(claim, range(2))), 1)
        self.assertEqual(claim(None), 0)

    def test_abandoned_claim(self):
        """领取进程退出后重开密文库，未送达节点应可用同一标识恢复。"""
        with database(self.path) as state:
            (first,) = reminders(state, NOW, True)
        with database(self.path) as state:
            self.assertFalse(reminders(state, NOW + timedelta(minutes=1), True))
            retry = reminders(state, NOW + timedelta(minutes=16), True)
        self.assertEqual(
            [item["delivery_id"] for item in retry], [first["delivery_id"]]
        )
        self.assertNotEqual(retry[0]["claim_id"], first["claim_id"])

    def test_pending_midnight(self):
        """跨日恢复已领节点，更新剩余天数，下一节点淘汰旧凭据。"""
        state = self.state
        (first,) = reminders(state, NOW, True)
        token = first["delivery_id"]
        tomorrow = NOW + timedelta(days=1)
        self.assertEqual(reminders(state, tomorrow, False)[0]["days_remaining"], 6)
        with self.assertRaises(ValueError):
            delivery(state, tomorrow, token, first["claim_id"], "check")
        (second,) = reminders(state, tomorrow, True)
        self.assertEqual(second["delivery_id"], token)
        self.assertEqual(second["lead"], 7)
        (newer,) = reminders(state, NOW + timedelta(days=4), True)
        self.assertEqual(newer["lead"], 3)
        self.assertEqual(list(state["deliveries"]), [newer["delivery_id"]])
        self.assertFalse(reminders(state, NOW + timedelta(days=8), True))
        self.assertEqual(state["deliveries"], {})

    def test_old_sent_and_preview(self):
        """旧版确认记录不重放，未来试查不消费真实有效租约。"""
        state = self.state
        (preview,) = reminders(state, NOW, False)
        state["sent"][preview["delivery_id"]] = NOW.isoformat()
        self.assertFalse(reminders(state, NOW, True))
        later = NOW + timedelta(days=4)
        (row,) = reminders(state, later, True)
        self.assertFalse(reminders(state, NOW + timedelta(days=10), False))
        self.assertFalse(reminders(state, later, True))
        self.assertEqual(
            reminders(state, later + timedelta(minutes=15), True)[0]["delivery_id"],
            row["delivery_id"],
        )

    def test_change(self):
        """准备、改期和取消使旧实例失效。"""
        s = self.state
        (row,) = reminders(s, NOW, False)
        self.assertEqual(row["lead"], 7)
        s["prepared"][row["key"]] = row["date"]
        self.assertFalse(reminders(s, NOW, False))
        save(s, EVENT | dict(date="2026-01-02", leads=[8]), 1)
        with self.assertRaises(ValueError):
            instance(s, row["key"], row["date"])
        self.assertEqual(reminders(s, NOW, True)[0]["lead"], 8)
        s["events"]["garden"]["cancelled"] = True
        self.assertFalse(reminders(s, NOW, True))

    def test_protocol(self):
        """对两种文档核验严格结构、幂等和版本冲突。"""
        for name in ("profile", "occasion"):
            doc = json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf8"))
            self.assertEqual(receive(self.state, doc, "fixture"), "created")
            self.assertEqual(receive(self.state, doc, "fixture"), "unchanged")
            with self.assertRaises(ValueError):
                validate(doc | dict(secret=True))
            change = json.loads(json.dumps(doc))
            if name == "profile":
                change["person"]["relationship"] = "同学"
            else:
                change["date"] = "2028-01-01"
            with self.assertRaises(ValueError):
                receive(self.state, change, "fixture")
            self.assertEqual(
                receive(self.state, change, "fixture", digest(doc)), "updated"
            )
        with self.assertRaises(ValueError):
            private(FIXTURES / "profile.json")
        with self.assertRaises(ValueError):
            private("local.db")
