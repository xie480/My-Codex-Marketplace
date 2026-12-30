"""使用隔离目录、合成数据与真实进程验证 GiftMuse。"""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent


def fixture(name):
    """按示例名加载新的 JSON 对象。"""
    return json.loads((ROOT / "fixtures" / f"{name}.json").read_text(encoding="utf-8"))


class AdvisorTests(unittest.TestCase):
    """覆盖共享协议、私人历史、授权与送礼决策。"""

    def setUp(self):
        """为每个用例创建独立数据库并确认合成档案。"""
        folder = tempfile.TemporaryDirectory(dir=os.environ["GIFTMUSE_TEST_DIR"])
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.db = self.folder / "test.sqlite"
        self.save(fixture("person"))
        self.save(fixture("occasion"))
        self.request = fixture("plan")
        self.now = datetime.now(timezone.utc)
        for item in self.request["candidates"]:
            item["checked_at"] = self.now.isoformat()

    def cli(self, *args, data=None, fail=False, db=None):
        """运行 CLI 并断言退出状态，返回解码结果或错误。"""
        run = subprocess.run(
            [sys.executable, "-B", ROOT / "giftmuse.py", "--db", db or self.db, *args],
            input=json.dumps(data).encode(), capture_output=True, timeout=15,
        )
        self.assertNotIn(b"Traceback", run.stderr)
        if fail:
            self.assertNotEqual(run.returncode, 0)
            return run.stderr
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def save(self, data, *args, fail=False):
        """以私有来源确认一份文档，返回 CLI 结果。"""
        return self.cli("import", "-", "--confirm", "--source", "PRIVATE", *args, data=data, fail=fail)

    def test_exchange(self):
        """双协议幂等往返，拒绝未授权操作、夹带字段和覆盖。"""
        for name, key in (("person", "demo"), ("occasion", "day")):
            obj = fixture(name)
            self.assertEqual(self.save(obj)["status"], "unchanged")
            self.cli("import", "-", "--source", "x", data=obj, fail=True)
            output = self.folder / name
            args = ("export", obj["schema"], key, output)
            self.cli(*args, fail=True)
            self.assertFalse(output.exists())
            self.cli(*args, "--confirm")
            self.assertEqual(json.loads(output.read_bytes()), obj)
            self.cli(*args, "--confirm", fail=True)
            self.save(dict(obj, token="hidden"), fail=True)
        self.save(dict(fixture("occasion"), timezone="Moon/X"), fail=True)
        self.save(dict(fixture("occasion"), date="2026-02-29"), fail=True)
        self.save(dict(fixture("occasion"), person_id="other"), fail=True)
        person = fixture("person")
        person["person"]["interests"] = "wrong"
        self.save(person, fail=True)
        self.cli("history", person["schema"], "demo", db="relative.db", fail=True)
        self.cli("history", person["schema"], "demo", db=ROOT / "private.db", fail=True)

    def test_conflict(self):
        """同版本竞争只接纳一个修改，保留旧值和证据。"""
        person = fixture("person")
        person["person"]["preferences"] = ["纸质"]
        self.save(person, fail=True)

        def edit(value):
            """提交一份基于首版的更正并返回进程退出码。"""
            obj = fixture("person")
            obj["person"]["preferences"] = [value]
            return subprocess.run(
                [sys.executable, "-B", ROOT / "giftmuse.py", "--db", self.db, "import",
                 "-", "--source", "feedback", "--confirm", "--replace", "1"],
                input=json.dumps(obj).encode(), capture_output=True, timeout=15,
            ).returncode

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(edit, ["A", "B"])), [0, 1])
        history = self.cli("history", person["schema"], "demo")
        self.assertEqual([row["source"] for row in history], ["PRIVATE", "feedback"])
        self.assertEqual(history[0]["document"], fixture("person"))

    def test_history(self):
        """心愿提升排序，回执拦截重复，反馈不会擅改档案。"""
        wish = fixture("wish")
        wish["item"] = self.request["candidates"][1]["item"]
        self.save(wish)
        result = self.cli("plan", "-", data=self.request)
        self.assertEqual(result["choices"][0]["candidate"]["item"], wish["item"])
        self.assertEqual(len(result["choices"]), 2)
        self.assertIn("禁忌或过敏：花生", result["rejected"][0]["blocked"])
        self.save(fixture("receipt"))
        result = self.cli("plan", "-", data=self.request)
        self.assertEqual(len(result["choices"]), 1)
        self.assertIn("已有送礼记录", result["rejected"][0]["blocked"][0])
        self.assertEqual(len(self.cli("history", "relationship_profile_v1", "demo")), 1)

    def test_budget(self):
        """按分验证两个上限与一次性聚合授权。"""
        item = self.request["candidates"][0]
        item.update(price=9000, extras=1000)
        result = self.cli("plan", "-", data=self.request)
        self.assertEqual(result["choices"][0]["total"], 10000)
        item.update(price=9001)
        self.assertEqual(len(self.cli("plan", "-", data=self.request)["rejected"][0]["blocked"]), 2)
        item.update(price=9000)
        path = self.folder / "limit.json"
        limit = dict(schema="finora_disposable_v1", currency="CNY", disposable=9999,
                     as_of=self.now.astimezone(ZoneInfo("Asia/Shanghai")).date().isoformat())
        path.write_text(json.dumps(limit), encoding="utf-8")
        args = ("plan", "-", "--finora", path)
        self.cli(*args, data=self.request, fail=True)
        result = self.cli(*args, "--allow-finora", data=self.request)
        self.assertEqual(result["budget"], 9999)
        self.assertIn("含附加费用超预算", result["rejected"][0]["blocked"])
        path.write_text(json.dumps(dict(limit, transactions=[])), encoding="utf-8")
        self.cli(*args, "--allow-finora", data=self.request, fail=True)

    def test_evidence(self):
        """覆盖未知成分、尺寸、来源与到货截止，保留实际到货。"""
        item = self.request["candidates"][0]
        item.update(size="M", risks=None, category="product", channel="fixture",
                    url="https://shop.invalid/a", ready_by="2099-06-02", order_by="2020-01-01")
        result = self.cli("plan", "-", data=self.request)
        self.assertEqual(len(result["rejected"][0]["blocked"]), 5)
        item.update(risks=[], size=None, arrived_on="2025-01-01")
        args = ("plan", "-", "--trust-host", "shop.invalid")
        self.assertEqual(len(self.cli(*args, data=self.request)["choices"]), 2)
        item.update(url="https://shop.invalid.evil.invalid/a")
        self.assertEqual(len(self.cli(*args, data=self.request)["choices"]), 1)
        self.assertFalse(self.cli("plan", "-", data=fixture("plan"))["choices"])

    def test_private_errors(self):
        """日期库错误不能把输入原文泄漏到错误流。"""
        error = self.save(dict(fixture("occasion"), date="PRIVATE_CONTENT"), fail=True)
        self.assertNotIn(b"PRIVATE_CONTENT", error)
        self.save(dict(fixture("wish"), evidence=" "), fail=True)
        self.save(dict(fixture("wish"), confirmed_at="2099-01-01T00:00:00Z"), fail=True)
        self.cli("plan", "-", data=dict(self.request, trusted_hosts=["shop.invalid"]), fail=True)
        self.cli("plan", "-", data=dict(self.request, budget=True), fail=True)

    def test_sealed_history(self):
        """检查整个库和旁文件不含明文，再经新进程恢复历史与共享档案。"""
        person = fixture("person")
        owner = "private-id-782036"
        person["person"].update(id=owner, display_name="合成化名星河")
        self.save(person)
        wish = dict(fixture("wish"), person_id=owner, item="星轨手册", evidence="private-evidence")
        receipt = dict(fixture("receipt"), person_id=owner, feedback="合成反馈喜欢纸张")
        self.save(wish)
        rev = self.save(receipt)["revision"]
        changed = dict(receipt, feedback="修正反馈喜欢木材")
        self.save(changed, "--replace", str(rev))
        sealed = self.db.read_bytes()
        self.assertEqual(self.save(changed)["status"], "unchanged")
        self.assertEqual(self.db.read_bytes(), sealed)
        for path in self.folder.iterdir():
            raw = path.read_bytes()
            for text in (owner, "合成化名星河", wish["item"], wish["evidence"], receipt["feedback"],
                         changed["feedback"], "PRIVATE", "gift_receipt_v1", "SQLite format 3"):
                for value in (text.encode(), text.encode("utf-16-le"), json.dumps(text)[1:-1].encode()):
                    self.assertNotIn(value, raw)
        history = self.cli("history", receipt["schema"], receipt["id"])
        self.assertEqual([entry["document"] for entry in history], [receipt, changed])
        self.assertEqual(self.cli("history", wish["schema"], wish["id"])[0]["document"], wish)
        output = self.folder / "handoff.json"
        self.cli("export", person["schema"], owner, output, "--confirm")
        self.assertEqual(json.loads(output.read_bytes()), person)

    def test_legacy_and_corruption(self):
        """已有明文、截断及损坏文件都必须原样保留，禁止导出。"""
        legacy = self.folder / "legacy.sqlite"
        connection = sqlite3.connect(legacy)
        try:
            connection.execute("CREATE TABLE revisions (rev INTEGER PRIMARY KEY, kind, key, owner, body, source, confirmed_at)")
        finally:
            connection.close()
        raw = self.db.read_bytes()
        broken = bytearray(raw)
        broken[len(raw) // 2] ^= 1
        for content in (legacy.read_bytes(), b"", raw[:-1], raw + b"extra", bytes(broken)):
            legacy.write_bytes(content)
            self.cli("import", "-", "--source", "new", "--confirm", data=fixture("person"), db=legacy, fail=True)
            self.assertEqual(legacy.read_bytes(), content)
            output = self.folder / "blocked.json"
            self.cli("export", "relationship_profile_v1", "demo", output, "--confirm", db=legacy, fail=True)
            self.assertFalse(output.exists())

    def test_risk_is_not_interest(self):
        """风险描述不能充当个性化理由，空档案不能证明已排除风险。"""
        item = self.request["candidates"][0]
        self.request["candidates"] = [item]
        item.update(tags=[], risks=["摄影"])
        self.assertFalse(self.cli("plan", "-", data=self.request)["choices"])
        person = fixture("person")
        person["person"]["taboos"] = []
        self.save(person, "--replace", "1")
        item.update(tags=["摄影"], risks=["花生"])
        result = self.cli("plan", "-", data=self.request)
        self.assertFalse(result["choices"])
        self.assertIn("禁忌未知", result["rejected"][0]["blocked"][0])
        item.update(risks=[])
        self.assertEqual(len(self.cli("plan", "-", data=self.request)["choices"]), 1)

    def test_partial_taboo(self):
        """档案写成完整短语时，较短的风险词须触发人工核对。"""
        person = fixture("person")
        person["person"]["taboos"] = ["花生过敏"]
        self.save(person, "--replace", "1")
        item = self.request["candidates"][2]
        self.request["candidates"] = [item]
        result = self.cli("plan", "-", data=self.request)
        self.assertFalse(result["choices"])
        self.assertIn("需核对", result["rejected"][0]["blocked"][0])

    def test_incomplete_amounts(self):
        """缺一项费用也要校验另一项，不漏报已知单价超限。"""
        item = self.request["candidates"][0]
        self.request["candidates"] = [item]
        for price, extras in ((-1, None), (None, False), (1.5, None)):
            with self.subTest(price=price, extras=extras):
                item.update(price=price, extras=extras)
                self.cli("plan", "-", data=self.request, fail=True)
        item.update(price=9001, extras=None)
        blocks = self.cli("plan", "-", data=self.request)["rejected"][0]["blocked"]
        self.assertCountEqual(blocks, ["单价过高", "费用不完整"])
        item.update(price=None, extras=10001)
        blocks = self.cli("plan", "-", data=self.request)["rejected"][0]["blocked"]
        self.assertIn("已知费用超预算", blocks)
        item.update(price=11000, extras=0, currency="USD")
        blocks = self.cli("plan", "-", data=self.request)["rejected"][0]["blocked"]
        self.assertEqual(blocks, ["币种不符"])
        item.update(price=0, extras=0, currency="CNY")
        self.request.update(budget=0, item_cap=0)
        self.assertEqual(self.cli("plan", "-", data=self.request)["choices"][0]["total"], 0)

    def test_local_day_and_cutoff(self):
        """同一时刻跨日期表示仍按纪念日当地日判断，过期证据和截止日分别拦截。"""
        local = self.now.astimezone(ZoneInfo("Asia/Shanghai"))
        today = local.date()
        yesterday = (today - timedelta(days=1)).isoformat()
        # 选取跨越日界线的偏移量，确保文本中的日期与当地日期不同。
        offset = -12 if local.hour < 20 else 14
        checked = self.now.astimezone(timezone(timedelta(hours=offset)))
        self.assertNotEqual(checked.date(), today)
        occasion = dict(fixture("occasion"), occasion_id="today", date=today.isoformat())
        self.save(occasion)
        item = self.request["candidates"][0]
        self.request.update(occasion_id="today", candidates=[item])
        item.update(category="product", channel="fixture", url="https://shop.invalid/demo",
                    checked_at=checked.isoformat(), ready_by=today.isoformat(), order_by=today.isoformat())
        args = ("plan", "-", "--trust-host", "shop.invalid")
        result = self.cli(*args, data=self.request)
        self.assertEqual(len(result["choices"]), 1)
        self.assertEqual(result["deadline"], today.isoformat())
        item.update(checked_at=(checked - timedelta(days=1)).isoformat(), order_by=yesterday,
                    ready_by=(today + timedelta(days=1)).isoformat())
        blocks = self.cli(*args, data=self.request)["rejected"][0]["blocked"]
        self.assertCountEqual(blocks, ["需当日复核来源、费用与进度", "下单或预约截止日未知或已过",
                                       "预计到货或完成时间未知、已过或太晚"])
        item.update(arrived_on=today.isoformat())
        result = self.cli(*args, data=self.request)
        self.assertEqual(result["rejected"][0]["blocked"], ["需当日复核来源、费用与进度"])

    def test_owner_and_revision(self):
        """同一档案两次送礼共用历史，其他人及失效修订不能污染推荐。"""
        other = fixture("person")
        other["person"]["id"] = "another"
        self.save(other)
        self.save(dict(fixture("occasion"), person_id="another"), "--replace", "2", fail=True)
        self.cli("plan", "-", data=dict(self.request, person_id="another"), fail=True)
        self.save(dict(fixture("occasion"), occasion_id="second", date="2099-07-01"))
        self.request["occasion_id"] = "second"
        wish = fixture("wish")
        receipt = fixture("receipt")
        versions = {}
        for record in (wish, receipt):
            rev = self.save(record)["revision"]
            versions[record["schema"]] = str(rev)
            self.save(dict(record, person_id="another"), "--replace", str(rev), fail=True)
            self.save(dict(record, item="更正"), fail=True)
        result = self.cli("plan", "-", data=self.request)
        self.assertIn("已有送礼记录", result["rejected"][0]["blocked"][0])
        self.assertEqual(result["deadline"], "2099-07-01")
        original = versions[receipt["schema"]]
        self.save(dict(receipt, item="更正"), "--replace", original)
        self.save(receipt, "--replace", original, fail=True)
        self.save(dict(receipt, id="other-receipt", person_id="another"))
        result = self.cli("plan", "-", data=self.request)
        self.assertIn("已确认心愿", result["choices"][0]["reasons"])
        self.assertEqual(result["choices"][0]["candidate"]["item"], wish["item"])

    def test_failed_replace(self):
        """Windows 持有读句柄时替换失败，原密文、记录和目录应保持不变。"""
        before = self.db.read_bytes()
        names = set(self.folder.iterdir())
        with self.db.open("rb"):
            self.save(fixture("wish"), fail=True)
        self.assertEqual(self.db.read_bytes(), before)
        self.assertEqual(set(self.folder.iterdir()), names)
        self.cli("history", "gift_wish_v1", "w1", fail=True)
        self.assertEqual(self.save(fixture("wish"))["status"], "confirmed")
        self.cli("export", "gift_wish_v1", "w1", self.folder / "wish.json", "--confirm", fail=True)
        self.assertEqual(set(self.folder.iterdir()), names)
