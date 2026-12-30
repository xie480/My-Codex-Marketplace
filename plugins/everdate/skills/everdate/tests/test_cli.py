"""跨进程合成工作流与授权边界回归。"""

import json
import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit
from io import StringIO

from everdate import oauth, google, vault, core
from everdate.plan import plan
from private_env import isolate


class CliTests(TestCase):
    """通过独立进程验证用户和 Dots 可执行的命令。"""

    def setUp(self):
        """将测试文档复制到独立包外私有目录。"""
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.db = self.base / "private.db"
        isolate(self, self.base)
        for f in (Path(__file__).parent / "fixtures").glob("*.json"):
            copyfile(f, self.base / f.name)

    def cli(self, *args, ok=True):
        """运行子进程，断言退出状态，解析 JSON。"""
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "everdate",
                "--db",
                self.db,
                *args,
            ],
            capture_output=True,
            encoding="utf8",
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0 if ok else 1, proc.stderr + proc.stdout)
        return json.loads(proc.stdout)

    def test_workflow(self):
        """从新库走完建档、试查、准备、策划、交接和取消。"""
        p = self.base
        self.cli("save", p / "event.json")
        query = ("due", "--at", "2026-12-24T16:00:00Z")
        (row,) = self.cli(*query)
        key = (row["key"], row["date"])
        confirm = "--confirm"
        schedule = self.cli("plan", *key, p / "plan.json", confirm)
        self.assertEqual(schedule["primary"]["time"][0], "2027-01-01T15:00:00+08:00")
        self.assertEqual(schedule["alternative"]["cost"], 80)
        self.cli("prepare", *key, "ready", confirm)
        self.assertEqual(self.cli(*query), [])
        self.cli("import", p / "profile.json", "fixture", confirm)
        self.cli("export", "profiles", "demo-person", p / "out.json", confirm)
        self.assertEqual(
            self.cli("import", p / "out.json", "fixture", confirm), "unchanged"
        )
        self.cli("export", "profiles", "demo-person", p / "out.json", confirm, ok=False)
        self.cli("share", *key, "demo-person", "见面", p / "shared.json", confirm)
        self.assertEqual(
            self.cli("import", p / "shared.json", "fixture", confirm), "created"
        )
        doc = self.cli("show", "occasions", key[0], confirm)["doc"]
        self.assertEqual(doc["preparation_status"], "ready")
        self.assertNotIn("interests", doc)
        self.cli("cancel", "garden", "1", confirm)
        self.assertFalse(self.cli("list", "2027-01-01", "2027-12-31"))
        self.assertFalse(self.cli("claim", confirm))

    def test_limits(self):
        """缺资料时保留未知，时间不足或超预算时排除活动。"""
        row = dict(title="day", timezone="Asia/Shanghai", date="2027-01-01")
        data = json.loads((self.base / "plan.json").read_text(encoding="utf8"))
        self.assertEqual(plan(row, {})["location"], "未知")
        self.assertEqual(plan(row, data | dict(budget=10))["primary"], "未知")
        data["mine"][0][1] = "2027-01-01T15:30+08:00"
        self.assertEqual(plan(row, data)["primary"], "未知")

    def test_private_claim(self):
        """两个真实 CLI 进程竞争领取，检查完整目录中持久状态不出现明文。"""
        inputs = self.base / "inputs"
        inputs.mkdir()
        doc = dict(
            id="stable-synthetic-id",
            title="Private_Sunflower_生日",
            type="birthday",
            date=str(datetime.now(timezone.utc).date()),
            timezone="UTC",
            leads=[0],
        )
        event = inputs / "birthday.json"
        event.write_text(json.dumps(doc), encoding="utf8")
        self.cli("save", event)
        self.cli(
            "import", self.base / "profile.json", "origin-private-marker", "--confirm"
        )
        with ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(self.cli, "claim", "--confirm") for _ in range(2)]
            results = [job.result() for job in jobs]
        self.assertEqual(sorted(map(len, results)), [0, 1])
        (item,) = results[0] + results[1]
        self.assertEqual(self.cli("claim", "--confirm"), [])
        self.assertEqual(self.cli("events")[0]["title"], doc["title"])
        self.assertTrue(self.db.read_bytes().startswith(vault.MAGIC))
        for path in [self.db, Path(str(self.db) + ".lock")]:
            raw = path.read_bytes()
            for marker in (
                "SQLite format 3",
                doc["id"],
                doc["title"],
                "demo-person",
                "小栀",
                "origin-private-marker",
                item["delivery_id"],
                item["key"],
            ):
                self.assertNotIn(marker.encode(), raw)
                self.assertNotIn(json.dumps(marker)[1:-1].encode(), raw)
        self.assertEqual(list(self.base.glob(".everdate-*")), [])
        self.assertFalse(Path(str(self.db) + "-journal").exists())

    def test_delivery_cycle(self):
        """独立进程领取、退出、失败释放、过期接管、拒绝旧确认并幂等确认。"""
        path = self.base / "today.json"
        event = dict(
            id="today",
            title="demo",
            type="met",
            timezone="UTC",
            date=str(datetime.now(timezone.utc).date()),
            leads=[0],
        )
        path.write_text(json.dumps(event), encoding="utf8")
        self.cli("save", path)
        (first,) = self.cli("claim", "--confirm")
        token = first["delivery_id"]
        self.assertEqual(self.cli("check", token, first["claim_id"])["id"], "today")
        self.cli("release", token, first["claim_id"], "--confirm")
        (second,) = self.cli("claim", "--confirm")
        self.assertEqual(second["delivery_id"], token)
        self.assertNotEqual(first["claim_id"], second["claim_id"])
        self.cli("ack", token, first["claim_id"], "--confirm", ok=False)
        # 仅在隔离库推进租约到期条件，真实 CLI 仍使用系统时钟。
        with core.database(self.db) as state:
            state["deliveries"][token]["expires_at"] = "2020-01-01T00:00:00+00:00"
        with ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(self.cli, "claim", "--confirm") for _ in range(2)]
            (third,) = [row for job in jobs for row in job.result()]
        self.assertEqual(third["delivery_id"], token)
        self.cli("release", token, second["claim_id"], "--confirm", ok=False)
        self.cli("check", token, second["claim_id"], ok=False)
        for _ in range(2):
            self.assertEqual(
                self.cli("ack", token, third["claim_id"], "--confirm"), "acknowledged"
            )
        self.assertFalse(self.cli("claim", "--confirm"))
        self.assertFalse(self.cli("due"))

    def test_delivery_invalidation(self):
        """准备、改期和取消后旧宿主不得发送或确认。"""
        path = self.base / "today.json"
        event = dict(
            id="today",
            title="demo",
            type="met",
            timezone="UTC",
            date=str(datetime.now(timezone.utc).date()),
            leads=[0],
        )
        path.write_text(json.dumps(event), encoding="utf8")
        self.cli("save", path)
        (first,) = self.cli("claim", "--confirm")
        self.cli("prepare", first["key"], first["date"], "ready", "--confirm")
        self.cli("check", first["delivery_id"], first["claim_id"], ok=False)
        self.assertFalse(self.cli("claim", "--confirm"))
        self.cli("prepare", first["key"], first["date"], "pending", "--confirm")
        (second,) = self.cli("claim", "--confirm")
        self.cli("ack", first["delivery_id"], first["claim_id"], "--confirm", ok=False)
        tomorrow = datetime.now(timezone.utc).date() + timedelta(days=1)
        path.write_text(
            json.dumps(event | dict(date=str(tomorrow), leads=[1])), encoding="utf8"
        )
        self.cli("save", path, "--revision", "1")
        self.cli("check", second["delivery_id"], second["claim_id"], ok=False)
        (third,) = self.cli("claim", "--confirm")
        self.assertNotEqual(second["delivery_id"], third["delivery_id"])
        self.cli("cancel", "today", "2", "--confirm")
        self.cli("ack", third["delivery_id"], third["claim_id"], "--confirm", ok=False)
        with core.database(self.db) as state:
            self.assertEqual(state["deliveries"], {})

    def test_wrong_key_and_damage(self):
        """新建两把真实独立密钥，错钥、截断、篡改和模式更换均不得写回。"""
        folder = self.base / "other-secrets"
        folder.mkdir(mode=0o700)
        good, bad = folder / "good.key", folder / "bad.key"
        self.cli("key-create", self.base / "unsafe.key", "--confirm", ok=False)
        for path in (good, bad):
            self.cli("key-create", path, "--confirm")
        self.cli("key-create", good, "--confirm", ok=False)
        os.environ[vault.KEY_ENV] = str(good)
        self.cli("save", self.base / "event.json")
        original = self.db.read_bytes()
        for other in (str(bad), None, str(folder / "missing")):
            if other is None:
                os.environ.pop(vault.KEY_ENV)
            else:
                os.environ[vault.KEY_ENV] = other
            self.cli("cancel", "garden", "1", "--confirm", ok=False)
            self.assertEqual(self.db.read_bytes(), original)
        os.environ[vault.KEY_ENV] = str(good)
        for damaged in (original[:-1], original[:-1] + bytes([original[-1] ^ 1]), b""):
            self.db.write_bytes(damaged)
            self.cli("cancel", "garden", "1", "--confirm", ok=False)
            self.assertEqual(self.db.read_bytes(), damaged)
        self.db.write_bytes(original)
        self.assertFalse(self.cli("events")[0]["cancelled"])
        if os.name != "nt":
            good.chmod(0o644)
            self.cli("events", ok=False)
            self.assertEqual(self.db.read_bytes(), original)

    def test_plaintext(self):
        """旧 SQLite 和授权 JSON 均原样拒绝，不能给空数据库重新初始化。"""
        db = sqlite3.connect(self.db)
        with db:
            db.execute("CREATE TABLE state(id INTEGER PRIMARY KEY,body TEXT)")
            db.execute("INSERT INTO state VALUES(1,'{}')")
        db.close()
        original = self.db.read_bytes()
        self.cli("save", self.base / "event.json", ok=False)
        self.assertEqual(self.db.read_bytes(), original)
        old = self.base / "old.json"
        old.write_bytes(b'{"refresh_token":"old-token"}')
        old.chmod(0o600)
        with self.assertRaises(ValueError), patch("everdate.google.request") as request:
            google.Google(old, google.SYNC)
        request.assert_not_called()
        self.assertEqual(old.read_bytes(), b'{"refresh_token":"old-token"}')

    def test_sync_rollback(self):
        """跨进程复核部分远端成功、本地失败时游标与密文均未改变。"""
        self.cli("save", self.base / "event.json")
        with core.database(self.db) as state:
            google.create(
                state["google"], Mock(return_value={"id": "synthetic-calendar"}), "UTC"
            )
            google.publish(state, "garden", "2026-01-01", "2026-12-31")
            state["google"]["token"] = "private-cursor"
        before = self.db.read_bytes()
        self.assertNotIn(b"private-cursor", before)
        code = """
import sys
from unittest.mock import Mock
from urllib.error import HTTPError
from everdate import core,google
api=Mock(side_effect=[dict(nextSyncToken="next"),dict(etag="first"),HTTPError("mock",503,"stop",None,None)])
try:
    with core.database(sys.argv[1]) as state:
        google.sync(state,api)
except HTTPError as err:
    assert err.code==503 and api.call_count==3
else:
    raise AssertionError("expected write failure")
"""
        subprocess.run(
            [sys.executable, "-B", "-c", code, self.db], check=True, timeout=15
        )
        self.assertEqual(self.db.read_bytes(), before)
        self.assertEqual(self.cli("calendar")["mapped"], 0)
        with core.database(self.db) as state:
            self.assertEqual(state["google"]["token"], "private-cursor")

    def test_atomic_failure(self):
        """替换失败保留原件，暂存文件也必须是密文。"""
        self.cli("save", self.base / "event.json")
        before = self.db.read_bytes()

        def fail(source, target):
            """模拟文件系统拒绝替换，同时检查暂存文件内容。"""
            self.assertEqual(target, self.db)
            self.assertTrue(source.read_bytes().startswith(vault.MAGIC))
            self.assertNotIn(b"private-field", source.read_bytes())
            raise PermissionError

        with (
            self.assertRaises(PermissionError),
            patch("everdate.vault.os.replace", fail),
        ):
            with core.database(self.db) as state:
                state["google"]["token"] = "private-field"
        self.assertEqual(self.db.read_bytes(), before)
        self.assertEqual(list(self.base.glob(".everdate-*")), [])

    @patch("everdate.oauth.request")
    @patch("everdate.oauth.HTTPServer")
    def test_auth(self, server, request):
        """模拟回环回调与换码，检查 PKCE 和授权文件内容。"""
        listener = server.return_value.__enter__.return_value
        listener.server_port = 8080

        def callback():
            """仅向模拟监听器提供合成授权码。"""
            listener.code = "demo"

        listener.handle_request.side_effect = callback
        src = self.base / "desktop.json"
        dest = self.base / "auth.json"
        src.write_text(
            json.dumps(dict(installed=dict(client_id="sample", client_secret="test"))),
            encoding="utf8",
        )
        request.return_value = dict(
            scope=google.SYNC, refresh_token="synthetic", access_token="temporary"
        )
        with patch("sys.stderr", new_callable=StringIO) as stream:
            oauth.authorize(src, dest, google.SYNC)
        params = parse_qs(urlsplit(stream.getvalue().strip()).query)
        self.assertEqual(params["code_challenge_method"], ["S256"])
        self.assertEqual(params["scope"], [google.SYNC])
        self.assertNotIn(b"synthetic", dest.read_bytes())
        self.assertNotIn(b"temporary", dest.read_bytes())
        record = google.read_auth(dest)
        self.assertNotIn("access_token", record)
        self.assertEqual(record["refresh_token"], "synthetic")
        code = """
import sys
from unittest.mock import patch
from everdate import google
with patch("everdate.google.request",return_value=dict(access_token="short-lived",scope=google.SYNC)) as request:
    assert google.Google(sys.argv[1],google.SYNC).access=="short-lived"
    assert b"refresh_token=synthetic" in request.call_args.args[0].data
"""
        subprocess.run([sys.executable, "-B", "-c", code, dest], check=True, timeout=15)
        self.assertNotIn(b"short-lived", dest.read_bytes())
        self.assertNotIn(b"client_secret", dest.read_bytes())
        self.assertNotIn(b"refresh_token", dest.read_bytes())
        with self.assertRaises(ValueError):
            vault.unseal(dest.read_bytes(), vault.DATABASE, vault.external_key(dest))
        corrupted = dest.read_bytes()[:-1]
        dest.write_bytes(corrupted)
        with patch("everdate.google.request") as network, self.assertRaises(ValueError):
            google.Google(dest, google.SYNC)
        network.assert_not_called()
        self.assertEqual(dest.read_bytes(), corrupted)
        self.assertIn(
            "code_verifier", parse_qs(request.call_args.args[0].data.decode())
        )
