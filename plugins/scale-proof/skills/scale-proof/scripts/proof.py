"""ScaleProof 只读 Atlas 状态，绑定执行计划并归档脱敏的实测结果。"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys

PASS, FAIL, SHORT, SKIP = "通过", "失败", "环境不足", "未执行"
HEADER = "# ScaleProof v1\n"
ID = r"[a-zA-Z][a-zA-Z0-9_-]{0,39}"
RT = "min avg p50 p95 p99 max".split()
PHASES = ("race", "step", "spike", "soak")


def require(condition, reason):
    """条件不满足时用固定原因中止，避免回显输入。"""
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    """拒绝输入中相同对象内的重复字段，防止后值改写阈值。"""
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate fields")
    return result


def decode(data):
    """解析计划和结果，所有层级均保留唯一键约束。"""
    return json.loads(data, object_pairs_hook=unique)


def timestamp(value):
    """解析带偏移的 ISO 时间，不将错误原文带入日志。"""
    require(isinstance(value, str) and re.fullmatch(
        r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)", value), "invalid timestamp")
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        raise ValueError("invalid timestamp") from None


def digest(data):
    """返回文件字节的版本摘要。"""
    return hashlib.sha256(data).hexdigest()


def encode(value):
    """将报告对象编码为稳定的 UTF-8 字节。"""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False).encode()


def now():
    """返回当前 UTC 时间。"""
    return datetime.now(timezone.utc)


def safe(path, directory=False):
    """检查单层路径并返回原路径，拒绝链接、重解析点和共享文件。"""
    if os.path.lexists(path):
        info = path.lstat()
        require(not path.is_symlink() and not getattr(info, "st_reparse_tag", 0), "unsafe link")
        require(path.is_dir() if directory else path.is_file() and info.st_nlink == 1, "unsafe path")
    return path


def context(args):
    """调用指定的可信 Atlas，从当前 checkout 取得持久目录和状态。"""
    command = [sys.executable, "-I", "-B", args.atlas, "status", args.root]
    state = json.loads(subprocess.check_output(command))
    folder = safe(Path(state["owner"]) / ".project-context", True)
    for name in ("reports", "test-scripts"):
        safe(folder / name, True)
    for name in ("profile.md", "performance-baseline.md"):
        safe(folder / name)
    return folder, state


def clean(state):
    """判断可否绑定到干净的已提交 Git 快照。"""
    if state["head"] in (None, "unborn"):
        return False
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    cmd = ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", state["root"],
           "status", "--porcelain", "--untracked-files=all", "--ignore-submodules=none"]
    return not subprocess.check_output(cmd, env=env)


def number(value, integer=False):
    """检查非负有限指标，计数必须为整数。"""
    require((type(value) is int or not integer and type(value) is float)
            and math.isfinite(value) and value >= 0, "invalid metric")
    return value


def label(value):
    """只接受短的非敏感别名，不收集路径、请求体或自由文本。"""
    require(re.fullmatch(ID, value) and not re.search(
        r"(?i)password|token|secret|credential|api[_-]?key|[a-z0-9]{30}", value), "invalid alias")


def fields(value, keys):
    """严格约束 JSON 对象字段，阻止额外数据落盘。"""
    require(isinstance(value, dict) and set(value) == set(keys.split()), "invalid fields: " + keys)


def lab_metric(key):
    """校验实验室指标别名，拒绝把代理时延直接标成现场 INP。"""
    label(key)
    normalized = key.lower().replace("_", "").replace("-", "")
    require(not re.fullmatch(r"(?:p\d+)?inp(?:ms)?(?:p\d+)?(?:ms)?", normalized),
            "report field INP separately from lab samples")


def check_browser(stage):
    """检查独立的页面计划，预算按每次测量的上限约定。"""
    fields(stage, "api phase samples budgets")
    label(stage["api"])
    require(number(stage["samples"], True) and isinstance(stage["budgets"], dict)
            and stage["budgets"], "browser budgets")
    for key, limit in stage["budgets"].items():
        lab_metric(key)
        number(limit)


def browser_row(stage, result, elapsed):
    """保留每次冷暖加载或交互的实测值，缺项不可算作通过。"""
    fields(result, "seconds samples assertions")
    require(0 < number(result["seconds"]) <= elapsed, "window outside run")
    samples = result["samples"]
    checks = result["assertions"]
    require(isinstance(samples, list) and isinstance(checks, dict), "browser evidence")
    missing = len(samples) < stage["samples"] or not checks
    failed = False
    maxima = {}
    for key, value in checks.items():
        label(key)
        require(type(value) is bool, "browser assertion")
        failed |= not value
    for sample in samples:
        require(isinstance(sample, dict), "browser sample")
        for key, value in sample.items():
            lab_metric(key)
            if value is not None:
                maxima[key] = max(maxima.get(key, 0), number(value))
        for key, limit in stage["budgets"].items():
            if sample.get(key) is None:
                missing = True
            elif sample[key] > limit:
                failed = True
    return dict(status=FAIL if failed else SHORT if missing else PASS,
                sample_count=len(samples), maxima=maxima, evidence=result)


STEP_MIN = 10
SOAK_MIN = 60
BUCKET_SECONDS = 10
UNITS = {
    "users": "users?|人|用户", "online": "online|人|在线",
    "concurrency": "concurrent|并发|在途", "data": "rows?|条|行",
    "target_qps": "qps|starts/s|请求/秒", "peak_qps": "qps|starts/s|请求/秒",
}


def business_numbers(business):
    """只提取已确认字段中单个带明确单位的数，不解析区间、推算活跃度或保存原文。"""
    values = {}
    for key, units in UNITS.items():
        raw = business.get(key)
        if not isinstance(raw, str):
            continue
        match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(万|亿)?\s*(?:" + units + ")?", raw.strip(), re.I)
        if match:
            value = float(match[1]) * {None: 1, "万": 10000, "亿": 100000000}[match[2]]
            if math.isfinite(value) and value > 0 and (key.endswith("qps") or value.is_integer()):
                values[key] = value if key.endswith("qps") else int(value)
    return values


def confirmed_business_numbers(profile):
    """Read confirmed numeric targets with a matching text basis, never infer missing new fields."""
    business = profile["business"]
    if "business_targets" not in profile:
        # Legacy exact values are useful context, not confirmed structured capacity targets.
        return business_numbers(business), "legacy_text", []
    records = profile["business_targets"]
    require(isinstance(records, dict) and not (records.keys() - UNITS.keys()), "invalid business targets")
    values, stale = {}, []
    for key, record in records.items():
        if record is None:
            continue
        fields(record, "value basis")
        value = record["value"]
        require(type(value) in ((int, float) if key.endswith("qps") else (int,))
                and 0 < value <= 2**53 - 1 and math.isfinite(value), "invalid business target")
        require(record["basis"] is None or isinstance(record["basis"], str), "invalid business basis")
        if record["basis"] != business.get(key):
            stale.append(key)
        else:
            values[key] = value
    return values, "confirmed_structured", sorted(stale)


def check_capacity(plan):
    """校验显式容量计划的授权上限、业务分配与资源恢复门槛，超限时禁止开测。"""
    cap = plan["capacity"]
    fields(cap, "source users max_starts_s max_concurrency targets")
    label(cap["source"])
    number(cap["users"], True)
    rate = number(cap["max_starts_s"])
    clients = number(cap["max_concurrency"], True)
    targets = cap["targets"]
    require(isinstance(targets, dict) and targets and rate and clients, "capacity limits")
    stages = list(plan["stages"].values())
    require(all(s["phase"] in ("step", "soak") for s in stages)
            and set(targets) == {s["api"] for s in stages}, "capacity stages")
    for api, spec in targets.items():
        fields(spec, "share_bp concurrency assertions recovery")
        require(number(spec["share_bp"], True) and number(spec["concurrency"], True), "api allocation")
        require(isinstance(spec["assertions"], list) and spec["assertions"]
                and isinstance(spec["recovery"], dict) and spec["recovery"], "required evidence")
        for key in spec["assertions"]:
            label(key)
        for key, limit in spec["recovery"].items():
            label(key)
            number(limit)
    require(sum(spec["share_bp"] for spec in targets.values()) == 10000, "mix must total 10000 bp")
    # 取各接口最高计划档之和作保守上界，不按用户规模自动提压。
    for field, ceiling in (("starts_s", rate), ("concurrency", clients)):
        require(all(s[field] > 0 for s in stages) and
                sum(max(s[field] for s in stages if s["api"] == api) for api in targets) <= ceiling,
                "plan exceeds approval or lacks load bounds")


def coverage(plan, state, verified=None):
    """生成按接口分配的画像目标与计划差距，实测时再核对同档组合是否可用。"""
    values, target_source, stale = confirmed_business_numbers(state["profile"])
    issues = []
    apis = {}
    if "capacity" not in plan:
        # 仅做专项对照，不把全局目标分摊给缺少业务比例的接口。
        for stage in plan["stages"].values():
            if stage["phase"] != "browser":
                apis.setdefault(stage["api"], []).append(dict(phase=stage["phase"],
                    starts_s=stage["starts_s"], concurrency=stage["concurrency"]))
        return dict(scope="专项", conclusion="部分覆盖", business=values,
                    gaps=["no_capacity_plan"], targets=apis, target_source=target_source)
    cap = plan["capacity"]
    if target_source != "confirmed_structured":
        issues.append("unconfirmed_structured_targets")
    issues.extend("stale_target_" + key for key in stale)
    for key in ("target_qps", "concurrency", "users", "data"):
        if key not in values:
            issues.append("unresolved_" + key)
    if values.get("peak_qps", 0) > values.get("target_qps", 0):
        issues.append("peak_above_target_review")
    if state["profile"].get("head") != state["head"]:
        issues.append("profile_revision")
    if cap["users"] < values.get("users", 0) or plan["rows"] < values.get("data", 0):
        issues.append("dataset_short")
    rate = values.get("target_qps", 0)
    clients = values.get("concurrency", 0)
    if rate > cap["max_starts_s"] or clients > cap["max_concurrency"]:
        issues.append("approval_below_target")
    if sum(t["concurrency"] for t in cap["targets"].values()) < clients:
        issues.append("concurrency_allocation")
    for api, spec in cap["targets"].items():
        target = rate * spec["share_bp"] / 10000
        stages = [s for s in plan["stages"].values() if s["api"] == api]
        phases = {s["phase"] for s in stages if s["starts_s"] >= target
                  and s["concurrency"] >= spec["concurrency"]}
        planned = phases == {"step", "soak"}
        apis[api] = dict(starts_s=target, concurrency=spec["concurrency"], share_bp=spec["share_bp"],
                         planned=planned, verified=None if verified is None else api in verified)
        if not planned:
            issues.append("plan_short_" + api)
        if verified is not None and api not in verified:
            issues.append("unverified_" + api)
    return dict(scope="容量", business=values, source=cap["source"], target_source=target_source, targets=apis, gaps=issues,
                conclusion="部分覆盖" if issues else "待实测" if verified is None else "数值达标，待复核")


def validate(plan):
    """验证环境、复验参数及各窗口的预先约定。"""
    keys = "approved_isolated environment limits dataset rows mix command script days stages"
    fields(plan, keys + (" capacity" if "capacity" in plan else ""))
    require(plan["approved_isolated"] is True, "isolation approval required")
    for key in ("environment", "dataset", "mix"):
        label(plan[key])
    require(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]{0,39}\.(py|js|sh|ps1)", plan["script"]), "script name")
    label(plan["script"].split(".")[0])
    # 命令仅用于展示，参数限定为脚本内定义的方案别名。
    require(re.fullmatch(r"(python -I -B|node|k6 run|bash|pwsh -File) " + re.escape(plan["script"])
                         + r"( [a-zA-Z][a-zA-Z0-9_-]{0,24})?", plan["command"]), "command")
    for word in plan["command"].split():
        if word[0].isalpha() and "." not in word:
            label(word)
    require(isinstance(plan["limits"], dict) and plan["limits"], "resource limits")
    for key, value in plan["limits"].items():
        label(key)
        number(value)
    number(plan["rows"], True)
    require(0 < number(plan["days"], True) <= 365, "validity days")
    require(isinstance(plan["stages"], dict) and plan["stages"], "empty plan")
    for name, stage in plan["stages"].items():
        label(name)
        if isinstance(stage, dict) and stage.get("phase") == "browser":
            check_browser(stage)
            continue
        fields(stage, "api phase starts_s concurrency seconds samples p95_ms error_rate")
        label(stage["api"])
        require(stage["phase"] in PHASES, "phase")
        require(number(stage["starts_s"]) + number(stage["concurrency"], True) > 0, "load target")
        require(number(stage["seconds"]) and number(stage["samples"], True)
                and number(stage["p95_ms"]) and number(stage["error_rate"]) <= 1, "thresholds")
    if "capacity" in plan:
        check_capacity(plan)


def snapshot(folder, state, plan):
    """绑定实际脚本、画像、基线、checkout 和提交，拒绝画像漂移。"""
    validate(plan)
    require(state["ignored"] and state["profile"] and not state["changed"]
            and not state["scanner_changed"], "check profile and ignore rules with ScaleAtlas")
    script = safe(folder / "test-scripts" / plan["script"])
    baseline = folder / "performance-baseline.md"
    return dict(head=state["head"], fingerprint=state["fingerprint"],
                checkout=digest(state["root"].encode()), clean=clean(state),
                skipped=bool(state["skipped"]), profile=digest((folder / "profile.md").read_bytes()),
                script=digest(script.read_bytes()), previous=digest(baseline.read_bytes()) if baseline.exists() else None)


def evaluate(stage, result, elapsed):
    """按单接口单窗口实测数值判定，缺测、未达负载与断言失败分开。"""
    if result is None:
        return dict(status=SKIP)
    if stage.get("phase") == "browser":
        return browser_row(stage, result, elapsed)
    fields(result, "seconds starts dropped completed errors concurrency rt_ms assertions resources stable bottleneck")
    duration = number(result["seconds"])
    require(0 < duration <= elapsed, "window outside run")
    starts, drops, completed, errors, concurrency = [
        number(result[key], True) for key in ("starts", "dropped", "completed", "errors", "concurrency")]
    require(errors <= completed <= starts and concurrency <= starts and (not starts or concurrency > 0), "invalid counts")
    rt = result["rt_ms"]
    if completed:
        fields(rt, " ".join(RT))
        low, avg, p50, p95, p99, high = [number(rt[key]) for key in RT]
        require(low <= p50 <= p95 <= p99 <= high and low <= avg <= high, "RT order")
    else:
        require(rt is None, "unexpected RT")
    label(result["bottleneck"])
    for group in ("assertions", "resources"):
        require(isinstance(result[group], dict), "metric object")
        for key, value in result[group].items():
            label(key)
            if group == "assertions":
                require(type(value) is bool, "assertion")
            else:
                number(value)
    require(type(result["stable"]) is bool or result["stable"] is None, "stability")
    rate = number(starts / duration)
    error = errors / completed if completed else None
    checks = result["assertions"]
    failed = (False in checks.values() or result["stable"] is False or
              completed and (error > stage["error_rate"] or p95 > stage["p95_ms"]))
    short = (rate < stage["starts_s"] or drops or completed != starts or
             concurrency < stage["concurrency"] or duration < stage["seconds"] or
             completed < stage["samples"] or not checks or not result["resources"]
             or result["stable"] is None)
    return dict(status=FAIL if failed else SHORT if short else PASS,
                actual_starts_s=rate, completed_s=completed / duration, error_rate=error,
                load_shortfall=bool(drops or rate < stage["starts_s"] or concurrency < stage["concurrency"]),
                evidence=result)


def begin(folder, state, plan):
    """归档开测前计划并返回不可复用的运行编号。"""
    base = folder / "performance-baseline.md"
    if base.exists():
        parse_baseline(base.read_text(encoding="utf-8"))
    version = snapshot(folder, state, plan)
    payload = encode(dict(plan=plan, version=version, start=now().isoformat()))
    run = digest(payload)[:24]
    reports = folder / "reports"
    reports.mkdir(exist_ok=True)
    with (reports / (run + ".json")).open("xb") as stream:
        stream.write(payload)
    return dict(run=run, version=version, baseline=state["baseline"], coverage=coverage(plan, state))


def parse_baseline(body):
    """逐字段检查 v1 头、报告链接和摘要行，未知内容不得覆盖。"""
    match = re.fullmatch(
        re.escape(HEADER) + r"commit: (?:[0-9a-f]{40,64}|unborn|unverified)\n"
        r"fingerprint: [0-9a-f]{64}\nmeasured_at: (\S+)\nvalid_until: (\S+)\n"
        r"conditions: ([a-f0-9]{64})\nstatus: (通过|失败|环境不足|未执行)\n"
        r"report: ([0-9a-f]{24}\.md) ([0-9a-f]{64})\n\n"
        r"\[查看实测证据\]\(reports/\5\)\n\n最高通过稳态档实测 starts/s（下界） (\{[^\n]*\})\n", body)
    require(match, "unknown baseline; preserve and review")
    require(timestamp(match[1]) <= timestamp(match[2]), "invalid validity")
    for api, rate in decode(match[7]).items():
        label(api)
        number(rate)
    return match.groups()[2:6]


def history(base, state, key):
    """只将头部、条件和历史报告摘要匹配的成功记录列为人工复核候选。"""
    if not base.exists():
        return "缺失"
    conditions, status, name, expected = parse_baseline(base.read_text(encoding="utf-8"))
    if state["baseline"] == "expired":
        return "过期"
    if state["baseline"] != "verify_environment_and_workload" or conditions != key:
        return "不可比"
    old = safe(base.parent / "reports" / name)
    if status == PASS and old.exists() and digest(old.read_bytes()) == expected:
        return "待核对部署、数据与证据"
    return "不可比"


def qualify(stage, row, trace, plan, elapsed):
    """逐窗复核时间桶、在途下界与预设断言，缺证据降级，恢复超限判失败。"""
    if row["status"] != PASS:
        return
    spec = plan["capacity"]["targets"][stage["api"]]
    data = row["evidence"]
    seconds = data["seconds"]
    resources = data["resources"]
    if any(resources[k] > limit for k, limit in spec["recovery"].items() if k in resources):
        row.update(status=FAIL, reason="recovery_limit")
        return
    if (not trace or not set(spec["assertions"]) <= data["assertions"].keys()
            or not spec["recovery"].keys() <= resources.keys()):
        row.update(status=SHORT, reason="missing_evidence")
        return
    fields(trace, "environment offset starts floor")
    require(trace["environment"] == plan["environment"], "mixed environments")
    offset = number(trace["offset"])
    require(offset + seconds <= elapsed, "trace outside run")
    floor = number(trace["floor"], True)
    counts = trace["starts"]
    require(floor <= data["concurrency"] and isinstance(counts, list) and counts
            and sum(number(n, True) for n in counts) == data["starts"], "trace totals")
    row["trace"] = trace
    minimum = STEP_MIN if stage["phase"] == "step" else SOAK_MIN
    if (seconds < minimum or seconds > len(counts) * BUCKET_SECONDS
            or floor < stage["concurrency"] or min(counts) * len(counts) < seconds * stage["starts_s"]):
        row.update(status=SHORT, reason="duration_or_sustained_load")


def stable_pairs(stages, rows):
    """同接口同目标所有重复均须通过，阶梯结束后才能进入独立持续窗。"""
    groups = {}
    for name, stage in stages.items():
        if stage["phase"] in ("step", "soak"):
            key = (stage["api"], stage["starts_s"], stage["concurrency"])
            groups.setdefault(key, []).append(name)
    pairs = {}
    for key, names in groups.items():
        if {stages[n]["phase"] for n in names} != {"step", "soak"}:
            continue
        if not all(rows[n]["status"] == PASS and "trace" in rows[n] for n in names):
            continue
        ordered = sorted(names, key=lambda n: rows[n]["trace"]["offset"])
        last = -1
        previous = None
        for name in ordered:
            row = rows[name]
            offset = row["trace"]["offset"]
            if offset < last or (previous is None and stages[name]["phase"] != "step"):
                break
            last = offset + row["evidence"]["seconds"]
            previous = name
        else:
            if stages[previous]["phase"] == "soak" and len({rows[n]["trace"]["environment"] for n in names}) == 1:
                pairs[key] = names
    return pairs


def stable_rates(stages, rows):
    """只汇总经 qualify 复核且成对的实测档，保留速率下界。"""
    highest = {}
    for (api, _, _), names in stable_pairs(stages, rows).items():
        bound = min(rows[n]["actual_starts_s"] for n in names)
        highest[api] = max(highest.get(api, 0), bound)
    return highest


def verified_mix(plan, rows, goals):
    """按相同时间边界核对接口组合，禁止把分开执行的单接口峰值相加。"""
    stages = plan["stages"]
    cap = plan["capacity"]
    batches = {}
    for name, row in rows.items():
        if "trace" not in row:
            continue
        stage = stages[name]
        key = (row["trace"]["offset"], row["evidence"]["seconds"], stage["phase"])
        batch = batches.setdefault(key, {})
        require(stage["api"] not in batch, "duplicate simultaneous api")
        batch[stage["api"]] = name
    last = -1
    for (offset, seconds, _), batch in sorted(batches.items()):
        require(offset >= last, "unaligned capacity windows")
        last = offset + seconds
        data = [rows[n]["evidence"] for n in batch.values()]
        buckets = [rows[n]["trace"]["starts"] for n in batch.values()]
        require(len({len(b) for b in buckets}) == 1, "unaligned buckets")
        if (any(sum(group) * len(buckets[0]) > cap["max_starts_s"] * seconds for group in zip(*buckets)) or
                sum(d["concurrency"] for d in data) > cap["max_concurrency"]):
            for n in batch.values():
                rows[n].update(status=FAIL, reason="approval_exceeded")
    valid = {n for (api, rate, clients), names in stable_pairs(stages, rows).items()
             if rate >= goals[api]["starts_s"] and clients >= goals[api]["concurrency"] for n in names}
    # 同一档的两个阶段均需出现完整业务组合。数量取整允许一条请求误差。
    phases = {}
    for (_, _, phase), batch in batches.items():
        if batch.keys() != goals.keys() or not valid.issuperset(batch.values()):
            continue
        total = sum(rows[n]["evidence"]["starts"] for n in batch.values())
        if any(abs(rows[n]["evidence"]["starts"] * 10000 - total * goals[a]["share_bp"]) > 10000
               for a, n in batch.items()):
            continue
        level = tuple(sorted((a, stages[n]["starts_s"], stages[n]["concurrency"]) for a, n in batch.items()))
        phases.setdefault(level, set()).add(phase)
    return set(goals) if {"step", "soak"} in phases.values() else set()


def archive_header(base):
    """覆盖前按原始字节摘要保留 v1 头，兼容旧 RUN 中已有的 previous 字段。"""
    if not base.exists():
        return
    raw = base.read_bytes()
    target = safe(base.parent / "reports" / (digest(raw) + ".v1"))
    if target.exists():
        require(target.read_bytes() == raw, "baseline archive changed")
    else:
        with target.open("xb") as stream:
            stream.write(raw)


def windows_for(plan, rows, api):
    """只提取指定接口的目标和实测摘要，不重复整份证据。"""
    summary = {}
    for name, stage in plan["stages"].items():
        if stage["api"] != api:
            continue
        row = rows[name]
        data = row.get("evidence", {})
        stats = {k: data[k] for k in ("seconds", "starts", "completed", "dropped", "concurrency",
                                      "errors", "rt_ms", "bottleneck") if k in data}
        stats.update({k: row[k] for k in ("status", "actual_starts_s", "completed_s", "error_rate",
                                          "sample_count", "maxima", "reason") if k in row})
        if "trace" in row:
            stats["floor"] = row["trace"]["floor"]
        summary[name] = dict(target=stage, actual=stats)
    return summary


def api_key(plan, version, api):
    """独立接口比较时忽略无关窗口，保留混合容量计划中的所有共同负载。"""
    conditions = dict(plan)
    if "capacity" not in plan:
        conditions["stages"] = {n: s for n, s in plan["stages"].items() if s["api"] == api}
    return digest(encode([conditions, version["profile"], version["script"], version["head"]]))


def journal(folder, state, only=None, current=None):
    """沿 v1 头与报告的双向摘要关系读取历史，断链时保持旧文件且明确标记。"""
    base = safe(folder / "performance-baseline.md")
    items = {}
    if not base.exists():
        return dict(interfaces=items)
    reports = folder / "reports"
    profile = safe(folder / "profile.md")
    revision = digest(profile.read_bytes()) if profile.exists() else None
    usable = (state["ignored"] and not state["changed"] and not state["scanner_changed"]
              and not state["skipped"] and clean(state))
    seen = set()
    raw = base.read_bytes()
    while True:
        header = raw.decode("utf-8").replace("\r\n", "\n")
        conditions, status, name, checksum = parse_baseline(header)
        require(name not in seen, "baseline cycle")
        seen.add(name)
        report = safe(reports / name)
        if not report.exists() or digest(data := report.read_bytes()) != checksum:
            return dict(interfaces=items, gap="missing_or_changed_report")
        saved = decode(data.split(b"~~~json\n", 1)[-1].split(b"\n~~~", 1)[0])
        plan, version = saved["plan"], saved["version"]
        require(saved["report"] == name and saved["status"] == status and
                digest(encode([plan, version["profile"], version["script"]])) == conditions,
                "inconsistent report")
        validate(plan)
        expiry = header.splitlines()[4].split()[1]
        path = safe(folder / "test-scripts" / plan["script"])
        same = (usable and version["clean"] and not version["skipped"] and revision == version["profile"]
                and state["head"] == version["head"] and state["fingerprint"] == version["fingerprint"]
                and path.exists() and digest(path.read_bytes()) == version["script"])
        for api in sorted({s["api"] for s in plan["stages"].values()}):
            if only and api != only:
                continue
            records = items.setdefault(api, [])
            key = api_key(plan, version, api)
            if status != PASS or timestamp(expiry) <= now():
                verdict = "过期"
            elif not same or (records and records[0]["conditions"] != key):
                verdict = "不可比"
            elif records:
                verdict = "已取代"
            elif current and api_key(*current, api) != key:
                verdict = "不可比"
            else:
                verdict = "待核对部署、数据与证据"
            # 旧报告的单档结论没有独立稳态证据，历史值只在原文件保留。
            scope = saved.get("coverage", {}).get("scope", "旧版专项")
            bound = saved["highest_stable_starts_s"].get(api) if scope == "容量" else None
            records.append(dict(report=name, status=status, comparison=verdict, scope=scope,
                                measured_at=saved["measured_at"], valid_until=expiry, conditions=key,
                                environment=plan["environment"], limits=plan["limits"], dataset=plan["dataset"],
                                rows=plan["rows"], mix=plan["mix"], commit=version["head"],
                                profile=version["profile"], script=version["script"], stable_starts_s=bound,
                                windows=windows_for(plan, saved["rows"], api)))
        previous = version["previous"]
        if previous is None:
            return dict(interfaces=items)
        require(re.fullmatch("[a-f0-9]{64}", previous), "invalid predecessor")
        archive = safe(reports / (previous + ".v1"))
        if not archive.exists() or digest(raw := archive.read_bytes()) != previous:
            return dict(interfaces=items, gap="legacy_or_changed_header")


def overview(plan, summary):
    """生成分窗口 Markdown 概览，保留原 JSON 围栏供旧读取器解析。"""
    coverage = summary["coverage"]
    lines = ["# ScaleProof", "", f"范围 {coverage['scope']} · 窗口汇总 {summary['status']} · "
             f"规模 {coverage['conclusion']} · 环境 {plan['environment']} · 数据行 {plan['rows']}", ""]
    if coverage["gaps"]:
        lines.extend(["待核对 " + ", ".join(coverage["gaps"]), ""])
    lines.extend(["接口 | 窗口 | 阶段 | 状态 | 秒 | 完成数 | 目标/启动/完成每秒 | 目标/峰值在途 | RT ms 最小/均值/P50/P95/P99/最大 | 错误率",
                  "---|---|---|---|---|---|---|---|---|---"])
    for name, stage in plan["stages"].items():
        row = summary["rows"][name]
        data = row.get("evidence", {})
        cells = [stage["api"], name, stage["phase"], row["status"], str(data.get("seconds", "—")),
                 str(data.get("completed", row.get("sample_count", "—")))]
        if "actual_starts_s" in row:
            rt = data["rt_ms"]
            cells.extend([f"{stage['starts_s']}/{row['actual_starts_s']:.3f}/{row['completed_s']:.3f}",
                          f"{stage['concurrency']}/{data['concurrency']}",
                          "/".join(f"{rt[k]:.3f}" for k in RT) if rt else "—",
                          f"{row['error_rate']:.3%}" if row["error_rate"] is not None else "—"])
        else:
            cells.extend(["—"] * 4)
        lines.append(" | ".join(cells))
    lines.extend(["", "稳态下界 starts/s " + (json.dumps(summary["highest_stable_starts_s"])
                  if summary["highest_stable_starts_s"] else "未建立"), "", "~~~json", ""])
    return "\n".join(lines).encode()


def record(folder, state, run, results):
    """复核运行上下文，先独占写历史报告，再原子更新最新测量索引。"""
    require(re.fullmatch("[0-9a-f]{24}", run), "run id")
    reports = folder / "reports"
    payload = safe(reports / (run + ".json")).read_bytes()
    require(digest(payload)[:24] == run, "plan changed")
    session = decode(payload)
    fields(session, "start version plan")
    plan = session["plan"]
    version = snapshot(folder, state, plan)
    require(session["version"] == version, "snapshot changed")
    start = timestamp(session["start"])
    traces = {}
    if "capacity" in plan:
        fields(results, "measured_at windows traces")
        traces = results["traces"]
        require(isinstance(traces, dict) and traces.keys() <= plan["stages"].keys(), "unexpected trace")
    elif any(stage["phase"] == "browser" for stage in plan["stages"].values()):
        fields(results, "measured_at windows environment")
        require(results["environment"] == plan["environment"], "browser environment changed")
    else:
        fields(results, "measured_at windows")
    end = timestamp(results["measured_at"])
    require(start <= end <= now(), "invalid measurement time")
    results = results["windows"]
    elapsed = (end - start).total_seconds()
    require(isinstance(results, dict) and results.keys() <= plan["stages"].keys(), "unexpected stages")
    rows = {name: evaluate(stage, results.get(name), elapsed) for name, stage in plan["stages"].items()}
    scale = coverage(plan, state)
    eligible = version["clean"] and not version["skipped"]
    if "capacity" in plan:
        for name, row in rows.items():
            qualify(plan["stages"][name], row, traces.get(name), plan, elapsed)
        verified = verified_mix(plan, rows, scale["targets"])
        scale = coverage(plan, state, verified)
        if not eligible:
            scale["gaps"].append("unverified_checkout")
            scale["conclusion"] = "部分覆盖"
    highest = stable_rates(plan["stages"], rows)
    statuses = {row["status"] for row in rows.values()}
    status = next(item for item in (FAIL, SHORT, SKIP, PASS) if item in statuses)
    if "capacity" in plan and status == PASS and scale["gaps"]:
        status = SHORT
    if status != PASS:
        scale["conclusion"] = "未通过" if status == FAIL else "部分覆盖"
    key = digest(encode([plan, version["profile"], version["script"]]))
    base = folder / "performance-baseline.md"
    comparison = history(base, state, key)
    if not eligible:
        comparison = "不可比"
    prior = journal(folder, state, current=(plan, version))
    comparisons = {s["api"]: prior["interfaces"][s["api"]][0]["comparison"]
                   if s["api"] in prior["interfaces"] else "缺失" for s in plan["stages"].values()}
    report = reports / (run + ".md")
    summary = dict(status=status, comparison=comparison, highest_stable_starts_s=highest,
                   report=report.name, rows=rows, coverage=scale, api_comparison=comparisons)
    payload = encode(dict(**summary, **session, measured_at=end.isoformat()))
    with report.open("xb") as stream:
        stream.write(overview(plan, summary) + payload + b"\n~~~\n")
    # 全部未执行时不刷新历史测量时间。失败也必须使旧成功结论失效。
    if results and any(value is not None for value in results.values()):
        # 保留真实提交。不可复用的测量立即过期，Atlas 无需理解私有状态字段。
        expires = end + timedelta(days=plan["days"]) if eligible and status == PASS else end
        commit = version["head"] or "unverified"
        body = (HEADER + f"commit: {commit}\nfingerprint: {version['fingerprint']}\n"
                f"measured_at: {end.isoformat()}\nvalid_until: {expires.isoformat()}\n"
                f"conditions: {key}\nstatus: {status}\nreport: {report.name} {digest(report.read_bytes())}\n"
                f"\n[查看实测证据](reports/{report.name})\n\n最高通过稳态档实测 starts/s（下界） "
                + json.dumps(highest) + "\n")
        temp = folder / (run + ".tmp")
        with temp.open("xb") as stream:
            stream.write(body.encode())
        archive_header(base)
        os.replace(temp, base)
    return summary


def main():
    """解析用户入口，返回成功、未通过或输入错误退出码。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["status", "begin", "record", "history"])
    parser.add_argument("root")
    parser.add_argument("--atlas", required=True)
    parser.add_argument("--run")
    parser.add_argument("--api")
    args = parser.parse_args()
    require((args.action == "record") == bool(args.run), "only record requires --run")
    folder, state = context(args)
    if args.api is not None:
        require(args.action == "history", "only history accepts --api")
        label(args.api)
    if args.action == "history":
        output = journal(folder, state, args.api)
    elif args.action == "status":
        output = state
    else:
        value = decode(sys.stdin.buffer.read().decode("utf-8-sig"))
        if args.action == "begin":
            output = begin(folder, state, value)
        else:
            output = record(folder, state, args.run, value)
    print(json.dumps(output, ensure_ascii=True, indent=2))
    return 0 if output.get("status", PASS) == PASS else 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.CalledProcessError, TypeError, KeyError, ValueError, OverflowError, RecursionError) as error:
        sys.exit("ScaleProof: " + (str(error) if type(error) is ValueError else type(error).__name__))
