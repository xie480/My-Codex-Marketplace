"""单用户面试档案、模拟主持、复盘及训练路由。"""
from bridge import OUTCOMES, dispatch, finish, validate_algo
from planning import ALGO, BAGU, PILOT, identity, minutes, observe, plan, timestamp, validate
from vault import fields, require, string

READS = {"show", "agenda", "contract"}
STAGES = ("自我介绍", "公司岗位", "项目深挖", "八股", "场景设计", "算法", "反问")
ARCHIVE = "id company department role round time jd resume daily"
STATUS = ("准备中", "已面试", "取消")


def archive(state, data):
    """新建独立轮次，未知部门和简历显式为 null。"""
    fields(data, ARCHIVE)
    for key in ("id", "company", "role", "round", "jd"):
        string(data[key])
    for key in ("department", "resume"):
        if data[key] is not None:
            string(data[key])
    timestamp(data["time"])
    minutes(data["daily"])
    require(data["id"] not in state["interviews"])
    state["interviews"][data["id"]] = dict(data, status=STATUS[0], points=[], history=[], reviews=[], result=None)
    return data["id"]


def invalidate(state, iid):
    """档案更新后旧计划不可继续下发，保留原始任务。"""
    for task in state["training_tasks"].values():
        if iid in task["interviews"] and task["status"] in ("待调度", "未接入"):
            task["status"] = "已替换"


def update(state, record, action, data):
    """保留变更前的证据和时间，按轮次更新备战信息。"""
    if action == "analyze":
        fields(data, "id points")
        points = data["points"]
        require(record["status"] == STATUS[0] and isinstance(points, list) and points)
        for point in points:
            validate(point, record)
        require(len({p["topic"] for p in points}) == len(points))
        change = dict(points=points)
    else:
        fields(data, "id", "time daily status result")
        change = {k: v for k, v in data.items() if k != "id"}
        require(change)
        if "time" in change:
            timestamp(change["time"])
        if "daily" in change:
            minutes(change["daily"])
        if "status" in change:
            require(change["status"] in STATUS)
        if "result" in change:
            string(change["result"])
    record["history"].append(dict(rev=state["rev"], before={k: record[k] for k in change}))
    record.update(change)
    invalidate(state, record["id"])
    return record["id"]


def mock(state, action, data):
    """按阶段保存原问原答和追问，专项只允许关联对应任务或显式跳过。"""
    mocks = state["mocks"]
    mid = string(data["mock"])
    if action == "begin":
        fields(data, "id mock")
        require(mid not in mocks and data["id"] in state["interviews"])
        mocks[mid] = dict(id=data["id"], turns=[], index=0, reviewed=False)
    session = mocks[mid]
    index = session["index"]
    if action == "turn":
        require(index < len(STAGES))
        stage = STAGES[index]
        require(data["stage"] == stage)
        if stage in ("八股", "算法"):
            if "task" in data:
                fields(data, "mock stage task")
                task = state["training_tasks"][data["task"]]
                require(task["owner"] == (BAGU if stage == "八股" else ALGO) and session["id"] in task["interviews"]
                        and task["status"] in ("进行中", "已完成"))
            else:
                fields(data, "mock stage skip")
                string(data["skip"])
        else:
            fields(data, "mock stage question answer more")
            string(data["question"])
            string(data["answer"])
            require(type(data["more"]) is bool)
        session["turns"].append(data)
        if not data.get("more"):
            session["index"] += 1
    index = session["index"]
    return dict(next=STAGES[index] if index < len(STAGES) else None, count=len(session["turns"]))


def review(state, record, data):
    """用授权原答或已完成的模拟记录比对预测，未知项不会被当作失败。"""
    fields(data, "id source consent items", "mock result")
    source = data["source"]
    require(data["consent"] is True and source in ("回忆", "录音转写", "模拟"))
    require(isinstance(data["items"], list) and data["items"])
    if source == "模拟":
        session = state["mocks"][data["mock"]]
        require(session["id"] == record["id"] and not session["reviewed"]
                and session["index"] == len(STAGES) and "result" not in data)
        session["reviewed"] = True
    else:
        require("mock" not in data and record["status"] != "取消")
        if "result" in data:
            record["result"] = string(data["result"])
        record["status"] = "已面试"
        invalidate(state, record["id"])
    predictions = {p["topic"]: p for p in record["points"]}
    hits, unexpected = set(), set()
    ref = [record["id"], len(record["reviews"]) + 1]
    for row in data["items"]:
        fields(row, "topic question answer outcome cause next")
        topic = string(row["topic"])
        for k in ("question", "cause", "next"):
            string(row[k])
        require(row["outcome"] in OUTCOMES)
        if row["answer"] is None:
            require(row["outcome"] == "未知")
        else:
            string(row["answer"])
        if source == "模拟":
            require(any(t.get("question") == row["question"] and t.get("answer") == row["answer"]
                        for t in session["turns"]))
        if topic in predictions:
            hits.add(topic)
            key = identity(predictions[topic], record["id"])
        else:
            unexpected.add(topic)
            key = [PILOT, topic, None, None, None, None]
        # 面试观察单列，不能冒充专项 Skill 的独立判题。
        if key[0] != PILOT:
            key = [PILOT, *key[1:]]
        observe(state, key, row["outcome"], ref)
    summary = dict(hit=sorted(hits), unexpected=sorted(unexpected),
                   unreported=sorted(predictions.keys() - hits),
                   next=[r["next"] for r in data["items"] if r["outcome"] != "独立完成"])
    record["reviews"].append(dict(data, summary=summary))
    return summary


def handle(state, action, data):
    """只路由明确列出的操作，读接口不暴露请求账本。"""
    if action == "show":
        fields(data, "", "section id")
        view = {k: v for k, v in state.items() if k not in ("receipts", "rev")}
        if "section" in data:
            view = view[data["section"]]
        return view[data["id"]] if "id" in data else view
    if action == "contract":
        return validate_algo(data)
    if action == "archive":
        return archive(state, data)
    if action == "plan":
        return plan(state, data)
    if action == "dispatch":
        return dispatch(state, data)
    if action == "cancel":
        fields(data, "task")
        task = state["training_tasks"][data["task"]]
        require(task["status"] == "进行中")
        task["status"] = "已中止"
        return task["id"]
    if action in ("collect", "finish"):
        return finish(state, action, data)
    if action in ("begin", "turn", "agenda"):
        if action == "agenda":
            fields(data, "mock")
        return mock(state, action, data)
    record = state["interviews"][data["id"]]
    if action in ("analyze", "update"):
        return update(state, record, action, data)
    require(action == "review")
    return review(state, record, data)
