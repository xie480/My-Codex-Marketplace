"""专项协议边界。只读取已配置的八股 CLI，不接收调用者代填的判分。"""
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

from planning import ALGO, BAGU, PILOT, observe, timestamp
from vault import Invalid, fields, require, string

TIMEOUT_SECONDS = 15
OUTCOMES = ("独立完成", "需补强", "未知")


def drill(action, **data):
    """向可信安装目录发送限定的只读请求，返回原始 data。"""
    root = Path(os.environ.get("BAGU_DRILL_ROOT", ""))
    entry = root / "scripts" / "drill.py"
    require(root.is_absolute() and entry.is_file(), "未找到 bagu-drill，请配置 BAGU_DRILL_ROOT")
    try:
        process = subprocess.run(
            [sys.executable, "-B", "-E", "-s", str(entry)], cwd=root,
            input=json.dumps(dict(action=action, **data)).encode(),
            capture_output=True, timeout=TIMEOUT_SECONDS, check=False
        )
    except subprocess.TimeoutExpired:
        raise Invalid("bagu-drill 读取超时") from None
    require(process.returncode == 0, "bagu-drill 无法读取，请用原入口检查权限、场次和库状态")
    return json.loads(process.stdout)["data"]


def algo(action, **data):
    """仅向受信任绝对路径下的 AlgoDrill 发送派发或回读请求。"""
    root = Path(os.environ.get("ALGODRILL_ROOT", ""))
    entry = root / "app.py"
    require(root.is_absolute() and entry.is_file(), "请配置可信的 ALGODRILL_ROOT")
    try:
        process = subprocess.run(
            [sys.executable, "-B", "-E", "-s", str(entry)], cwd=root,
            input=json.dumps(dict(action=action, **data)).encode(),
            capture_output=True, timeout=TIMEOUT_SECONDS, check=False
        )
    except subprocess.TimeoutExpired:
        raise Invalid("AlgoDrill 响应超时，保留原任务") from None
    require(process.returncode == 0, "AlgoDrill 操作失败，请核对题型、难度、任务和专项库")
    return json.loads(process.stdout)


def collect_algo(task, data, records):
    """从专项库按派发凭据读取提交，只接收本任务的未重复结果。"""
    fields(data, "task submission consent")
    require(data["consent"] is True)
    submission = string(data["submission"])
    reply = algo("result", task=task["id"], ticket=task["ticket"],
                 submission=submission, owner=ALGO)
    require(reply["packet"] == task["packet"])
    require(reply["at"] >= timestamp(task["dispatched"]).timestamp())
    result = reply["result"]
    packet = {k: task["packet"][k] for k in ("v", "id", "owner", "topic", "difficulty", "minutes", "focus")}
    validate_algo(dict(task=packet, result=result))
    require(result["submission"] == submission)
    require(all(r.get("owner") != ALGO or r.get("submission") != submission for r in records.values()))
    success = result["verdict"] == "AC" and result["independent"]
    result["outcome"] = OUTCOMES[2 if result["verdict"] == "UNKNOWN" else 0 if success else 1]
    return result


def dispatch(state, data):
    """生成最小专项交接包，不转发简历，仅按需附加公司和岗位。"""
    task = state["training_tasks"][data["task"]]
    fields(data, "task", "company role" if task["owner"] == ALGO else "")
    require(task["status"] == "待调度", "仅可调度已接入的待调度任务")
    now = datetime.now(timezone.utc)
    for iid in task["interviews"]:
        record = state["interviews"][iid]
        require(record["status"] == "准备中" and timestamp(record["time"]) > now, "面试已过期，请重排")
    owner, topic, stack, version, pid, _ = task["key"]
    packet = {k: task[k] for k in ("v", "id", "owner", "minutes", "difficulty", "focus")}
    packet["topic"] = topic
    if owner == BAGU:
        panel = drill("panel", select=dict(stack=stack, version=version))
        require(not panel["active"] and not panel["finishing"], "请先处理八股未结束场次")
        packet.update(stack=stack, version=version, pid=pid)
    elif owner == ALGO:
        packet["ticket"] = task["ticket"]
        for field in ("company", "role"):
            if field in data:
                packet[field] = string(data[field])
        require(algo("dispatch", packet=packet)["sid"] == task["ticket"])
        task["packet"] = packet
    else:
        require(owner == PILOT)
    task.update(status="进行中", dispatched=now.isoformat())
    return packet


def collect(task, data):
    """按已结束的真实场次和题目核对模块、时间、原答与最终判定。"""
    fields(data, "task sid tid consent")
    require(data["consent"] is True)
    recap = drill("recap", sid=string(data["sid"]))
    session = recap["session"]
    config = session["config"]
    require(session["id"] == data["sid"] and timestamp(session["at"]) >= timestamp(task["dispatched"]))
    require([config["stack"], config["version"]] == task["key"][2:4])
    turns = [t for t in recap["turns"] if t["id"] == string(data["tid"])]
    require(len(turns) == 1)
    turn = turns[0]
    require(turn["pid"] == task["key"][4] and turn["answers"] and turn["grades"])
    grade = turn["grades"][-1]
    require(not grade.get("pending"), "原判待复核")
    success = grade["category"] == "正确" and grade["independent"]
    return dict(sid=session["id"], tid=turn["id"], question=turn["question"],
                follow=turn.get("follow"), answers=turn["answers"], grades=turn["grades"],
                retest_of=turn["parent"], outcome=OUTCOMES[0 if success else 1])


def finish(state, action, data):
    """分别验证本域回答和专项回执，单题不得被重复计入。"""
    task = state["training_tasks"][data["task"]]
    require(task["status"] == "进行中")
    records = state["training_results"]
    if action == "collect" and task["owner"] == ALGO:
        result = collect_algo(task, data, records)
    elif action == "collect":
        require(task["owner"] == BAGU)
        result = collect(task, data)
        require(all(r.get("tid") != result["tid"] for r in records.values()))
    else:
        require(task["owner"] == PILOT)
        fields(data, "task question answer outcome reason", "retest_of")
        for k in ("question", "answer", "reason"):
            string(data[k])
        require(data["outcome"] in OUTCOMES)
        if "retest_of" in data:
            prior = data["retest_of"]
            require(prior in records and state["training_tasks"][prior]["key"] == task["key"])
        result = dict(data)
    result.update(v=1, owner=task["owner"], task=task["id"])
    task["status"] = "已完成"
    records[task["id"]] = result
    observe(state, task["key"], result["outcome"], task["id"])
    return result


def validate_algo(data):
    """纯校验离线契约样例，不下发、不判题、不写画像。"""
    fields(data, "task result")
    task, result = data["task"], data["result"]
    fields(task, "v id owner topic difficulty minutes focus")
    fields(result, "v task owner submission verdict independent retest_of answer")
    for obj in (task, result):
        require(type(obj["v"]) is int and obj["v"] == 1 and obj["owner"] == ALGO)
    require(string(task["id"]) == result["task"])
    for key in ("topic", "difficulty", "focus"):
        string(task[key])
    require(type(task["minutes"]) is int and task["minutes"] > 0)
    string(result["answer"])
    string(result["submission"])
    require(result["verdict"] in ("AC", "WA", "TLE", "MLE", "RE", "CE", "OLE", "UNKNOWN"))
    require(type(result["independent"]) is bool)
    if result["retest_of"] is not None:
        require(string(result["retest_of"]) != result["submission"])
    return dict(valid=True, connected=False)
