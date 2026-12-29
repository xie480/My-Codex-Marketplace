"""从真实 stdin 入口逐次重开，全部使用隔离合成数据。"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import unittest
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "scripts" / "pilot.py"
TEMP = Path(r"D:\Codex\InterviewPilot\acceptance")
JD = "数据库与设计"
SECRET = "SYNTHETIC-private-7788"


def call(entry, payload, env):
    """运行一次真实 CLI，返回状态和解析后的响应。"""
    result = subprocess.run([sys.executable, "-B", str(entry)], env=env,
                            input=json.dumps(payload).encode(), capture_output=True, timeout=40)
    if result.stderr:
        raise AssertionError(result.stderr.decode(errors="replace"))
    return result.returncode, json.loads(result.stdout)


def point(topic="设计", owner="InterviewPilot", scope="公共", **extra):
    """按指定域创建最小岗位对照。"""
    return dict(topic=topic, owner=owner, scope=scope, jd=JD, resume=SECRET,
                project="合成仓库未核实", gap="缺口", minutes=20, difficulty="中等",
                focus="边界", sources=[dict(kind="推断", basis="JD")], **extra)


class Acceptance(unittest.TestCase):
    """检验本地持久化、主持流程、权限与跨工具联动。"""

    def setUp(self):
        """每例使用新的双库目录，绝不沿用个人库。"""
        self.root = TEMP / uuid4().hex
        self.root.mkdir(parents=True)
        self.env = dict(os.environ, INTERVIEWPILOT_HOME=str(self.root),
                        BAGU_DRILL_DATA_DIR=str(self.root / "bagu"),
                        TMP=str(self.root), TEMP=str(self.root))
        self.algo = self.env.pop("ALGODRILL_ROOT", None)
        self.env["ALGODRILL_HOME"] = str(self.root / "algo")
        self.rev = 0
        self.send("init")

    def send(self, action, fail=False, **data):
        """自动附加测试修订号，负例要求明确拒绝。"""
        q = dict(v=1, action=action, data=data)
        if action not in ("show", "agenda", "contract"):
            q.update(rev=self.rev, request=uuid4().hex)
        code, response = call(ENTRY, q, self.env)
        self.assertEqual(code, int(fail), response)
        if fail:
            self.assertIn("error", response)
            return
        self.rev = response["rev"]
        return response["data"]

    def archive(self, iid="a", hours=12):
        """创建虚构公司轮次。"""
        due = datetime.now(timezone.utc) + timedelta(hours=hours)
        self.send("archive", id=iid, company="样本", department=None, role="后端",
                  round="一面", time=due.isoformat(), daily=60, jd=JD, resume=SECRET)

    def test_lock_and_replay(self):
        """两个进程同一修订只能成功一次，原包重送不新增。"""
        self.archive()
        requests = [dict(v=1, rev=self.rev, action="update", request=str(i),
                         data=dict(id="a", daily=i)) for i in (4, 5)]
        with ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(call, ENTRY, q, self.env) for q in requests]
        results = [job.result() for job in jobs]
        codes = [r[0] for r in results]
        self.assertEqual(sorted(codes), [0, 1])
        index = codes.index(0)
        q = requests[index]
        self.assertEqual(call(ENTRY, q, self.env), results[index])
        q["data"]["daily"] = 6
        self.assertEqual(call(ENTRY, q, self.env)[0], 1)
        self.assertEqual(len(self.send("show", section="interviews", id="a")["history"]), 1)

    def test_sealed(self):
        """文件无合成明文，破坏密文后拒绝读取。"""
        self.archive()
        path = self.root / "private.sqlite3"
        self.assertNotIn(SECRET.encode(), path.read_bytes())
        db = sqlite3.connect(path)
        with db:
            db.execute("UPDATE vault SET body=randomblob(50)")
        db.close()
        self.send("show", fail=True)

    def test_empty_vault(self):
        """库表失去快照时禁止显示空画像或静默重建。"""
        db = sqlite3.connect(self.root / "private.sqlite3")
        with db:
            db.execute("DELETE FROM vault")
        db.close()
        self.send("show", fail=True)
        self.send("init", fail=True)

    def test_transcript(self):
        """合成原帖只验证结构，转写观察不能写专项判题。"""
        self.archive()
        source = dict(kind="原帖", basis="合成结构测试", match="测试轮次",
                      url="https://example.invalid/post", published="2020-01-01", accessed="2020-01-02")
        predicted = point("滑窗", "AlgoDrill") | dict(sources=[source])
        self.send("analyze", id="a", points=[predicted])
        self.send("analyze", id="a", points=[predicted | dict(gap="优势")])
        row = dict(topic="滑窗", question="如何维护窗口", answer=None,
                   outcome="独立完成", cause="回忆不清", next="另行复测")
        self.send("review", id="a", source="录音转写", items=[row], consent=True, fail=True)
        row.update(outcome="未知")
        self.send("review", id="a", source="录音转写", items=[row], consent=True)
        view = self.send("show")
        self.assertFalse(view["training_results"])
        self.assertEqual(view["interviews"]["a"]["history"][-1]["before"]["points"], [predicted])
        self.assertEqual({json.loads(k)[0] for k in view["profile"]}, {"InterviewPilot"})

    def test_plan(self):
        """合并公共项、保留专项，排除过期场次，限制总时长。"""
        for iid, hours in [("a", 12), ("b", 72), ("c", -1)]:
            self.archive(iid, hours)
            self.send("analyze", id=iid, points=[point(), point("项目", scope="专项"), point("算法", "AlgoDrill")])
        tasks = self.send("plan", minutes=55)["tasks"]
        self.assertEqual(sum(t["minutes"] for t in tasks), 55)
        self.assertEqual(len(tasks), 4)
        self.assertEqual(tasks[0]["interviews"], ["a", "b"])
        self.assertEqual(len([t for t in tasks if t["key"][1] == "项目"]), 2)
        algo = next(t for t in tasks if t["owner"] == "AlgoDrill")
        self.assertEqual(algo["status"], "未接入")
        self.send("dispatch", task=algo["id"], fail=True)
        self.send("update", id="a", status="取消")
        self.send("dispatch", task=tasks[0]["id"], fail=True)
        self.assertEqual(self.send("plan", minutes=5)["tasks"][0]["interviews"], ["b"])

    def test_deadline(self):
        """剩余不足十分钟时不能排满四十分钟。"""
        self.archive(hours=0.15)
        self.send("analyze", id="a", points=[point(), point("场景")])
        tasks = self.send("plan", minutes=40)["tasks"]
        self.assertTrue(0 < sum(t["minutes"] for t in tasks) <= 9)

    def test_daily(self):
        """重排扣除当天已投入的任务额度。"""
        self.archive()
        self.send("update", id="a", daily=25)
        self.send("analyze", id="a", points=[point(), point("场景")])
        task = self.send("plan", minutes=20)["tasks"][0]
        self.send("dispatch", task=task["id"])
        self.assertEqual(self.send("plan", minutes=20)["tasks"][0]["minutes"], 5)

    def test_evidence(self):
        """拒绝伪造原文、伪造面经、跨域字段及未授权记录。"""
        self.archive()
        for patch in [dict(jd="未提及"), dict(resume="虚构"),
                      dict(sources=[dict(kind="原帖", basis="传言")]), dict(level="熟练")]:
            self.send("analyze", id="a", points=[point() | patch], fail=True)
        self.send("review", id="a", source="回忆", consent=False, items=[{}], fail=True)
        self.send("profile", id="a", fail=True)
        self.assertEqual(self.send("show", section="interviews", id="a")["points"], [])

    def test_history(self):
        """重排避开进行中任务，保留三次证据及弱项。"""
        self.archive()
        self.send("analyze", id="a", points=[point(), point("场景")])
        self.send("update", id="a", daily=100)
        for outcome in ("独立完成", "独立完成", "需补强"):
            tasks = self.send("plan", minutes=60)["tasks"]
            tid = next(t["id"] for t in tasks if t["key"][1] == "设计")
            self.send("dispatch", task=tid)
            self.assertEqual(len(self.send("plan", minutes=60)["tasks"]), 1)
            self.send("collect", task=tid, consent=True, sid="x", tid="x", fail=True)
            answer = dict(task=tid, question="为何", answer="合成", reason="观察", outcome=outcome)
            self.send("finish", **answer)
            self.send("finish", **answer, fail=True)
        profiles = self.send("show", section="profile")
        by_topic = {json.loads(k)[1]: v for k, v in profiles.items()}
        self.assertEqual(by_topic["场景"], dict(level="未测试", evidence=[]))
        profile = by_topic["设计"]
        self.assertEqual(len(profile["evidence"]), 3)
        self.assertEqual(profile["level"], "熟练")
        self.assertEqual(self.send("plan", minutes=10)["tasks"][0]["key"][1], "场景")

    def test_mock_review(self):
        """多轮主持不返回评分，结束后比对实际问答并复盘。"""
        self.archive()
        self.send("analyze", id="a", points=[point()])
        self.send("begin", id="a", mock="m")
        item = dict(topic="设计", question="怎么选", answer="看成本", outcome="需补强",
                    cause="缺数据", next="量化")
        review = dict(id="a", source="模拟", consent=True, mock="m", items=[item])
        self.send("review", **review, fail=True)
        for i, stage in enumerate(("自我介绍", "公司岗位", "项目深挖", "项目深挖", "八股", "场景设计", "算法", "反问")):
            self.assertEqual(self.send("agenda", mock="m")["next"], stage)
            data = dict(skip="未接入") if stage in ("八股", "算法") else dict(
                question="怎么选", answer="看成本", more=i == 2)
            self.assertEqual(set(self.send("turn", mock="m", stage=stage, **data)), {"next", "count"})
        self.assertEqual(self.send("review", **review)["hit"], ["设计"])
        self.send("review", **review, fail=True)
        real = self.send("review", id="a", source="回忆", consent=True, items=[item, item | dict(topic="意外")])
        self.assertEqual(real["unexpected"], ["意外"])
        self.assertIsNone(self.send("show", section="interviews", id="a")["result"])
        self.assertEqual(self.send("plan", minutes=10)["tasks"], [])

    def test_contract(self):
        """算法样例不能写入任何真实训练结果。"""
        fixture = json.loads((ROOT / "tests/algo.json").read_text(encoding="utf8"))
        self.assertEqual(self.send("contract", **fixture), dict(valid=True, connected=False))
        fixture["result"]["owner"] = "InterviewPilot"
        self.send("contract", **fixture, fail=True)
        self.assertEqual(self.send("show", section="training_results"), {})

    def test_bagu(self):
        """用公开包和合成原答实际经过八股 CLI 全链路。"""
        if not self.env.get("BAGU_DRILL_ROOT"):
            self.skipTest("未配置八股源码")
        entry = Path(self.env["BAGU_DRILL_ROOT"]) / "scripts/drill.py"
        response = {}

        def drill(action, write=True, **data):
            """按八股回执推进真实隔离库，返回该步数据。"""
            nonlocal response
            if write:
                data.update(request=response["next"], rev=response["rev"])
            code, response = call(entry, dict(action=action, **data), self.env)
            self.assertEqual(code, 0, response)
            return response["data"]

        (self.root / "bagu").mkdir()
        drill("init", False)
        batch = drill("seed", name="mysql")
        stack = dict(stack="MySQL", version="8.4")
        drill("confirm", **stack, token=batch["token"], complete=True)
        config = dict(stack, scene="校招", role="后端", job="Java 后端", rank="应届",
                      mode="从浅至深", reply="评分、分析与参考回答")
        # 先在测试库查看实际候选，不假定资料顺序。
        probe = drill("start", select=config, confirmed=True)["sid"]
        pid = drill("candidate", False, sid=probe)["candidate"]
        drill("end", sid=probe)
        self.archive()
        self.send("analyze", id="a", points=[point("数据库", "bagu-drill", pid=pid, **stack)])
        tid = self.send("plan", minutes=20)["tasks"][0]["id"]
        packet = self.send("dispatch", task=tid)
        self.assertNotIn(SECRET, str(packet))
        self.send("finish", task=tid, fail=True)
        sid = drill("start", select=config, confirmed=True)["sid"]
        pick = drill("candidate", False, sid=sid)
        self.assertEqual(pick["candidate"], packet["pid"])
        turn = drill("ask", sid=sid, pid=pid, snapshot=pick["snapshot"], question="如何分析实际现象？")
        ref = dict(sid=sid, tid=turn["tid"])
        drill("answer", **ref, slot=0, text="没想起来")
        material = drill("evidence", False, **ref)["material"]
        marks = [dict(hit=False, quote="", reason="未作答") for _ in material["rubric"]]
        part = dict(score=0, reason="没有给出依据", marks=marks, kind="独立")
        drill("grade", **ref, grade=dict(score=0, reason="未作答", category="错误", parts=[part]))
        self.send("collect", task=tid, **ref, consent=True, fail=True)
        drill("end", sid=sid)
        self.send("collect", task=tid, **ref, consent=False, fail=True)
        self.send("collect", task=tid, **ref, consent=True, outcome="独立完成", fail=True)
        self.send("collect", task=tid, sid=probe, tid=ref["tid"], consent=True, fail=True)
        result = self.send("collect", task=tid, **ref, consent=True)
        self.assertEqual(result["outcome"], "需补强")
        self.assertIn("没想起来", str(result["answers"]))
        self.assertEqual(self.send("plan", minutes=20)["tasks"][0]["level"], "薄弱")

    def test_algo(self):
        """真实跨进程派发和 JDK 提交，拒绝错域、错场次及重复回收。"""
        if not self.algo:
            self.skipTest("未配置算法源码")
        self.env["ALGODRILL_ROOT"] = self.algo
        entry = Path(self.algo) / "app.py"
        self.archive()
        self.send("analyze", id="a", points=[point("滑窗", "AlgoDrill"), point("算法", "AlgoDrill")])
        tasks = self.send("plan", minutes=40)["tasks"]
        self.assertEqual(len(tasks), 2)
        first, second = [t["id"] for t in tasks]
        packet = self.send("dispatch", task=first, company="腾讯", role="Java")
        other = self.send("dispatch", task=second)
        self.assertNotIn(SECRET, str(packet))
        sid = packet["ticket"]
        code, view = call(entry, dict(action="view", sid=sid), self.env)
        self.assertEqual(code, 0)
        key = view["tasks"][0]["problem"]
        self.assertEqual(call(entry, dict(action="hint", sid=sid, problem=key), self.env)[0], 1)
        source = (entry.parent / "answers" / key / "Main.java").read_text("utf8")
        request = dict(action="submit", sid=sid, problem=key, source=source,
                       trusted=True, independent=True, rev=0)
        code, receipt = call(entry, request, self.env)
        self.assertEqual(code, 0, receipt)
        self.assertEqual(receipt["verdict"], "AC")
        ref = dict(submission=receipt["submission"], consent=True)
        self.send("collect", task=second, **ref, fail=True)
        self.send("collect", task=first, **ref, verdict="AC", fail=True)
        self.send("collect", task=first, **dict(ref, consent=False), fail=True)
        self.send("finish", task=first, fail=True)
        result = self.send("collect", task=first, **ref)
        self.assertEqual(result["answer"], source)
        self.assertEqual(result["outcome"], "独立完成")
        self.send("collect", task=first, **ref, fail=True)
        self.assertEqual(len(self.send("show", section="training_results")), 1)
        self.assertNotEqual(other["ticket"], sid)
