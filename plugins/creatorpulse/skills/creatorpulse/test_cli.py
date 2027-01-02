"""包外临时私库上的合成 CLI 回归。"""

import unittest
import tempfile
import subprocess
import sys
import json
from pathlib import Path
from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parent
DEMO = ROOT / "examples/demo.json"
AT = "2026-12-20T18:00:00+08:00"


class CliTest(unittest.TestCase):
    """从独立进程核对存储、分析和反馈边界。"""

    def setUp(self):
        """每个用例创建独立测试库并载入合成文件。"""
        folder = tempfile.TemporaryDirectory(
            dir="D:/Codex" if sys.platform == "win32" else None
        )
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.args = [
            "--mode",
            "test",
            "--owner",
            "demo",
            "--db",
            str(self.folder / "db.sqlite"),
        ]
        self.rows = json.loads(DEMO.read_text(encoding="utf-8-sig"))
        self.cli("init", "--confirm")
        self.cli("import", "--file", DEMO, "--confirm")

    def cli(self, *args, fail=False):
        """调用真实入口，返回成功 JSON 或断言预期失败。"""
        p = subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                "-B",
                ROOT / "creatorpulse.py",
                *args,
                *self.args,
            ],
            capture_output=True,
            encoding="utf8",
        )
        if fail:
            self.assertNotEqual(p.returncode, 0)
            return
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def ingest(self, rows, fail=False):
        """将合成行写入临时输入并返回导入结果。"""
        path = self.folder / "input.json"
        path.write_text(json.dumps(rows), encoding="utf8")
        return self.cli("import", "--confirm", "--file", path, fail=fail)

    def test_atomic(self):
        """跨账号、错媒体、敏感字段及重复自然键都不应部分写入。"""
        for patch in (
            {"account": "other"},
            {"metrics": {"duration": 3}},
            {"token": "bad"},
            {"metrics": {"plays": False}},
            {},
        ):
            row = deepcopy(self.rows[2])
            row["id"] = "new"
            row["data"].update(patch)
            self.ingest([dict(self.rows[-1], id="another"), row], True)
        self.assertEqual(len(self.cli("history")), len(self.rows))

    def test_concurrent(self):
        """同时追加相同版本只有一次新增。"""
        path = self.folder / "race.json"
        path.write_text(json.dumps([dict(self.rows[-1], id="race")]), encoding="utf8")
        with ThreadPoolExecutor(2) as pool:
            futures = [
                pool.submit(self.cli, "import", "--confirm", "--file", path)
                for _ in range(2)
            ]
        self.assertEqual(sorted(f.result()["new"] for f in futures), [0, 1])

    def test_metrics(self):
        """独立核对分母、增量、零值、缺失和阶段。"""
        out = self.cli("analyze", "--id", "demo1")
        a, b = out["paths"][0]
        self.assertEqual(a["computed"], {})
        self.assertEqual(a["metrics"]["images"], "dash")
        self.assertEqual(
            b["computed"], dict(actions_per_play=0.1, gained_per_play=0.02)
        )
        self.assertEqual(b["stage"], 24)
        self.assertAlmostEqual(b["plays_hour"], 100 / 23)
        self.assertEqual(out["comments"][0]["n"], 2)
        self.assertEqual(out["advice"]["confidence"], "探索假设")

    def test_revision(self):
        """修订保留审计，私密后排除且过去视图不受状态变化影响。"""
        row = self.rows[0]
        row["data"]["status"] = "private"
        self.ingest([dict(row, rev=2, at=AT)])
        self.assertEqual(len(self.cli("history", "--id", "demo1")), 3)
        self.assertFalse(self.cli("analyze")["paths"])
        self.assertTrue(self.cli("analyze", "--at", self.rows[1]["at"])["paths"])
        self.cli("feedback", "--confirm", "--id", "pref", fail=True)

    def test_feedback(self):
        """已确认配对可定向反馈，停用后禁止导出。"""
        self.cli("feedback", "--id", "pref", fail=True)
        result = self.cli("feedback", "--id", "pref", "--confirm")
        self.assertTrue(result["pending"])
        self.assertEqual(result["links"], {"demo1": "d1"})
        row = self.rows[6]
        row["data"]["state"] = "disabled"
        self.ingest([dict(row, rev=2)])
        self.cli("feedback", "--id", "pref", "--confirm", fail=True)

    def test_reports(self):
        """验证三种周期、净增负值与历史热点过期。"""
        for period in ("day", "week", "month"):
            out = self.cli("report", "--period", period, "--at", AT)
            self.assertEqual(out["current"]["totals"]["export/fans/net"]["value"], -1)
            self.assertEqual(len(out["advice"]["events"]), 1)
        self.assertFalse(
            self.cli("recommend", "--at", "2026-12-29T12:00:00+08:00")["events"]
        )

    def test_plan(self):
        """离线缺口保留，异常重复拉取静默。"""
        plan = self.cli("plan", "--at", AT)
        self.assertEqual(plan["stages"][1]["missed"], [6])
        self.assertFalse(plan["stages"][1]["check_once"])
        self.assertTrue(plan["stages"][0]["check_once"])
        args = ("alerts", "--growth", "4", "--confirm")
        self.assertEqual(len(self.cli(*args)), 2)
        self.assertFalse(self.cli(*args))

    def test_cohort(self):
        """同名不同 ID 独立，异体裁不计入中位数。"""
        rows = []
        for n in range(6):
            w, _, s = deepcopy(self.rows[:3])
            for row in (w, s):
                row["id"] += str(n)
                row["data"]["work"] = "demo1" + str(n)
                row["at"] = row["at"].replace("-19T", "-10T").replace("-20T", "-11T")
            w["data"]["published"] = w["at"]
            if n == 5:
                w["data"]["tags"]["genre"] = "其他"
            s["data"]["metrics"]["plays"] = 10 * (n + 1)
            rows.extend([w, s])
        self.ingest(rows)
        p = self.cli("analyze", "--id", "demo1")["paths"][0][-1]
        self.assertEqual(p["distribution"]["plays"], dict(n=5, median=30, q1=20, q3=40))
        self.assertIn("plays↑", p["observations"])

    def test_native(self):
        """显式 CSV 映射核对百分比、表头漂移与干跑回滚。"""
        path = self.folder / "demo.csv"
        mapping = self.folder / "mapping.json"
        config = dict(
            headers=["ID", "划走"],
            account="demo",
            scope="stage",
            period="lifetime",
            at=AT,
            batch="csv",
            work_column="ID",
            metrics={"swipe": "划走"},
        )
        mapping.write_text(json.dumps(config), encoding="utf8")
        path.write_text("ID,划走\ndemo1,30%", encoding="utf8")
        args = ("--file", path, "--mapping", mapping)
        self.assertEqual(self.cli("validate", *args)["new"], 1)
        self.assertEqual(self.cli("import", *args, "--confirm")["new"], 1)
        self.assertEqual(
            self.cli("history", "--id", "csv.demo1")[0]["data"]["metrics"]["swipe"], 0.3
        )
        path.write_text("ID,变化\ndemo1,30%", encoding="utf8")
        self.cli("validate", *args, fail=True)

    def test_changes(self):
        """独立核对去年同期和上期差额，缺日时不算周差。"""
        rows = []
        for i, (day, value) in enumerate([("2026-12-18", 2), ("2025-12-19", 4)]):
            row = deepcopy(self.rows[3])
            row["id"] = "old" + str(i)
            row["data"].update(period=day + "/" + day, metrics={"net": value})
            rows.append(row)
        self.ingest(rows)
        out = self.cli("report", "--at", AT)
        self.assertEqual(out["change"], {"export/fans/net": -3})
        self.assertEqual(out["year_change"], {"export/fans/net": -5})
        self.assertFalse(self.cli("report", "--period", "week", "--at", AT)["change"])

    def test_burst(self):
        """同一增长事件持续越线不重复通知。"""
        args = ("alerts", "--growth", "4", "--confirm")
        self.cli(*args)
        row = deepcopy(self.rows[2])
        row["data"]["metrics"]["plays"] = 110
        self.ingest([dict(row, id="later", at="2026-12-20T19:00:00+08:00")])
        self.assertFalse(self.cli(*args))

    def test_replay(self):
        """原时点更正后仍可按账本版本重现旧指标。"""
        before = self.cli("analyze", "--at", AT)
        row = self.rows[2]
        row["data"]["metrics"]["plays"] = 250
        self.ingest([dict(row, rev=2)])
        self.assertEqual(
            before,
            self.cli("analyze", "--at", AT, "--through", str(before["revision"])),
        )
        self.assertEqual(self.cli("analyze")["paths"][0][-1]["metrics"]["plays"], 250)

    def test_actual_observation(self):
        """非标准公开观测保留实际时间和赞数，不能进入同龄比较。"""
        row = deepcopy(self.rows[1])
        row.update(id="outside", at="2026-12-19T19:27:00+08:00")
        row["data"].update(source="public", metrics={"likes": 17})
        self.ingest([row])
        for period in ("day", "week", "month"):
            report = self.cli("report", "--at", AT, "--period", period)["current"]
            point = next(p for p in report["observations"] if p["ref"] == "outside")
            self.assertIsNone(point["stage"])
            self.assertEqual(point["hours"], 1.45)
            self.assertEqual(point["metrics"], {"likes": 17})
            self.assertNotIn("baseline", point)
            self.assertFalse(any("outside" in g["refs"] for g in report["groups"]))
            self.assertEqual(
                report["latest_works"]["demo1"]["public"]["likes"]["ref"], "outside"
            )

    def test_realtime(self):
        """同日账号累计观测按来源独立、保留缺失与更正，不计入日结。"""
        rows = []
        for i, (source, values) in enumerate(
            [
                ("public", {"followers": 30, "likes": 18, "posts": 3}),
                ("center", {"followers": 90}),
                ("public", {"followers": 34, "likes": "dash", "posts": 3}),
            ]
        ):
            rows.append(
                dict(
                    kind="snapshot",
                    id="now" + str(i),
                    rev=1,
                    at=f"2026-12-20T1{i}:00:00+08:00",
                    data=dict(
                        source=source,
                        account="demo",
                        scope="realtime",
                        period="lifetime",
                        metrics=values,
                    ),
                )
            )
        self.assertEqual(self.ingest(rows)["new"], 3)
        self.assertEqual(self.ingest(rows)["new"], 0)
        self.ingest([dict(rows[0], id="dup")], True)
        rows[2]["rev"] = 2
        rows[2]["data"]["metrics"]["followers"] = 33
        self.ingest(rows[2:])
        report = self.cli("report", "--at", AT)
        current = report["current"]
        self.assertEqual(len(current["realtime"]), 3)
        self.assertEqual(current["realtime"][-1]["delta"], {"followers": 3, "posts": 0})
        self.assertNotIn("delta", current["realtime"][1])
        self.assertEqual(current["latest_account"]["public"]["likes"]["value"], 18)
        self.assertEqual(current["latest_account"]["center"]["followers"]["value"], 90)
        self.assertEqual(
            set(current["totals"]),
            {"export/fans/net", "export/fans/lost", "export/fans/gained"},
        )
        self.assertFalse(report["change"])
        self.assertFalse(report["year_change"])
        for patch in (
            {"work": "demo1"},
            {"account": "other", "source": "center"},
            {"metrics": {"gained": 7}},
        ):
            bad = deepcopy(rows[0])
            bad["data"].update(patch)
            self.ingest([dict(bad, id="bad", at=AT)], True)

    def test_intervention(self):
        """人工干预保留原数，排除受影响样本、增量及阈值提醒。"""
        row = self.rows[2]
        row["data"]["intervention"] = "test"
        self.ingest([dict(row, rev=2)])
        report = self.cli("report", "--at", AT)["current"]
        last = report["observations"][-1]
        self.assertEqual(last["metrics"]["likes"], 6)
        self.assertNotIn("delta", last)
        self.assertFalse(any("s2" in g["refs"] for g in report["groups"]))
        self.assertEqual(len(self.cli("alerts", "--growth", "1", "--confirm")), 1)
        self.assertEqual(
            [
                p["ref"]
                for p in self.cli("feedback", "--id", "pref", "--confirm")["evidence"]
            ],
            ["s1"],
        )
        signal = self.rows[6]
        signal["data"]["start"] = AT
        self.ingest([dict(signal, rev=2)])
        self.cli("feedback", "--id", "pref", "--confirm", fail=True)

    def test_config(self):
        """现有库显式配置后可短调用，拒绝串库、改绑、未确认操作和敏感字段。"""
        old = self.args
        db = old[-1]
        setup = ("config-set", "--public-id", "synthetic_A", "--nickname", "合成甲")
        self.cli(*setup, fail=True)
        self.cli("config-show", fail=True)
        self.cli(*setup, "--confirm")
        copied = self.folder / "copied.sqlite"
        copied.write_bytes(Path(db).read_bytes())
        self.args = ["--profile", str(copied)]
        self.cli("config-verify", fail=True)
        self.args = ["--profile", db]
        profile = self.cli("config-show")
        self.assertEqual(profile["homepage"], "https://www.douyin.com/user/synthetic_A")
        self.assertTrue(self.cli("config-verify")["binding_matches"])
        self.assertEqual(len(self.cli("history")), len(self.rows))
        self.cli("report", "--owner", "other", fail=True)
        self.cli("report", "--mode", "live", fail=True)
        self.cli("report", "--db", str(self.folder / "other.sqlite"), fail=True)
        self.args = old
        self.cli(
            "config-set",
            "--public-id",
            "synthetic_B",
            "--nickname",
            "合成甲",
            "--confirm",
            fail=True,
        )
        self.cli(
            "config-set",
            "--public-id",
            "synthetic_A",
            "--nickname",
            "token=synthetic",
            "--confirm",
            fail=True,
        )
        self.cli(
            "config-set",
            "--public-id",
            "synthetic_A",
            "--nickname",
            "合成乙",
            "--confirm",
        )
        self.assertEqual(self.cli("config-verify")["nickname"], "合成乙")
        self.assertEqual(len(self.cli("history")), len(self.rows))

    def test_refresh(self):
        """日结刷新前拒绝实值，分环境绑定。"""
        self.ingest(
            [dict(self.rows[3], id="early", at="2026-12-20T09:59:00+08:00")], True
        )
        self.args[1] = "live"
        self.cli("history", fail=True)


if __name__ == "__main__":
    unittest.main()
