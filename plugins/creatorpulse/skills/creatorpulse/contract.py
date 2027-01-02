"""创脉本地事件契约。所有时间规范为北京时间。"""

import csv
import json
import re
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

ZONE = timezone(timedelta(hours=8))
VIDEO = set("completion5 bounce2 duration completion".split())
PHOTO = {"images", "expand", "swipe"}
COMMON = set("plays likes comments shares saves gained ctr interaction".split())
ACCOUNT = set("followers net lost returning posts active peer_index".split())
PUBLIC = set("likes comments shares saves followers plays".split())
RATES = set("interaction completion completion5 bounce2 ctr expand swipe".split())
MISSING = set("unknown login threshold private delayed offline denied dash".split())
TAGS = set(
    "ip character genre theme emotion series episode aspect cover title topics bgm material holiday event interval fans narrative visual".split()
)
FIELDS = {
    "work": "account work published media status pages tags inferred url",
    "snapshot": "account source scope period metrics intervention",
    "peer": "tier genre evidence",
    "trend": "ip character theme evidence reason expires condition feasible fiction",
    "comment": "work category subject count evidence quality",
    "experiment": "goal hypothesis variable works window samples result confidence advice state",
    "block": "source reason state",
    "draft": "draft ip character material direction feasible",
    "link": "work published draft state",
    "signal": "dimension value origin state advice confidence works start end",
}
OPTIONAL = {"snapshot": {"intervention"}, "work": {"pages", "tags", "inferred", "url"}}
ENUM = {
    "work.media": "photo video",
    "work.status": "public private review deleted inaccessible",
    "snapshot.source": "public center export",
    "snapshot.scope": "stage overview daily fans window realtime",
    "snapshot.intervention": "test manual",
    "peer.tier": "candidate similar growing mature removed",
    "trend.fiction": "canon IF",
    "comment.category": "character emotion sequel reading quality title negative other",
    "comment.quality": "valid duplicate bot noise",
    "experiment.state": "planned unverified tested replicated retired",
    "block.state": "open resolved",
    "block.source": "center public export",
    "link.state": "candidate confirmed revoked",
    "signal.origin": "adopt ignore platform model experiment",
    "signal.state": "enabled disabled pending",
    "signal.dimension": "ip character theme series emotion cover slot",
}
ID = r"[\w.-]{1,100}"


def require(ok, message):
    """条件不满足时用指定原因拒绝整批，无返回值。"""
    if not ok:
        raise ValueError(message)


def instant(value):
    """解析带偏移的时间字符串，返回本地时间，拒绝无时区输入。"""
    t = datetime.fromisoformat(value)
    require(t.tzinfo, "缺少时区")
    return t.astimezone(ZONE)


def unique(pairs):
    """对象键值对转字典，拒绝重复键。"""
    require(len(dict(pairs)) == len(pairs), "重复键")
    return dict(pairs)


def read(path):
    """从 UTF-8 JSON 或严格表头 CSV 读取事件列表，坏行报错。"""
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        if path.endswith(".csv"):
            reader = csv.DictReader(f, strict=True)
            require(
                reader.fieldnames == "kind id rev at data".split(),
                "未知导出表头，请先核对映射",
            )
            rows = []
            for row in reader:
                require(None not in row, "多余列")
                row["data"] = json.loads(row["data"], object_pairs_hook=unique)
                row["rev"] = int(row["rev"])
                rows.append(row)
        else:
            rows = json.load(f, object_pairs_hook=unique)
    require(type(rows) is list and rows, "需要非空事件数组")
    return rows


def identifier(v):
    """校验稳定 ID，非法输入抛错。"""
    require(isinstance(v, str) and re.fullmatch(ID, v), "ID 格式错误")


def validate(row, owner, works, drafts):
    """按绑定账号及已有作品、稿件校验单条记录，返回规范事件。"""
    require(set(row) == set("kind id rev at data".split()), "事件字段错误")
    k, i, r, d = row["kind"], row["id"], row["rev"], row["data"]
    identifier(i)
    require(
        type(r) is int and r >= 1 and k in FIELDS and type(d) is dict, "类型或版本错误"
    )
    at = instant(row["at"])
    require(at <= datetime.now(ZONE), "未来观测")
    row["at"] = at.isoformat()
    fields = set(FIELDS[k].split())
    if k == "snapshot" and "work" in d:
        fields.add("work")
    require(fields - OPTIONAL.get(k, set()) <= d.keys() <= fields, "字段不匹配 " + k)
    require(
        not re.search(
            r"cookie|token|password|authorization|bearer|sessionid|密码|凭据",
            json.dumps(d, ensure_ascii=False),
            re.I,
        ),
        "拒绝敏感字段",
    )
    for name, v in d.items():
        choices = ENUM.get(k + "." + name)
        if choices:
            require(v in choices.split(), "无效 " + name)
        if name in {"tags", "inferred"}:
            require(
                type(v) is dict
                and v.keys() <= TAGS
                and all(type(x) is str and x.strip() for x in v.values()),
                "标签错误",
            )
        elif name == "metrics":
            require(type(v) is dict and v, "指标缺失")
        elif name == "works":
            require(
                type(v) is list
                and len(set(v)) == len(v)
                and all(x in works and works[x]["account"] == owner for x in v),
                "本人样本错误",
            )
        elif name in {"pages", "samples", "count"}:
            require(type(v) is int and v >= int(name != "samples"), "计数错误")
        elif name == "feasible":
            require(type(v) is bool, "需布尔值")
        else:
            require(type(v) is str and v.strip() and len(v) <= 500, "文本错误 " + name)
        if name in {"account", "work", "draft"}:
            identifier(v)
        if name in {"published", "expires", "start", "end"}:
            d[name] = instant(v).isoformat()
        if name == "confidence":
            require(v in {"low", "medium", "high"}, "可信度错误")
    if k == "work":
        require(
            i == d["work"] and instant(d["published"]) <= at, "作品身份或发布时间错误"
        )
        require(d["media"] == "photo" or "pages" not in d, "视频无页数")
        require(
            not (d.get("tags", {}).keys() & d.get("inferred", {}).keys()),
            "推断与确认冲突",
        )
        if "url" in d:
            require(
                re.fullmatch(
                    r"https://www\.douyin\.com/(video|note)/" + re.escape(i), d["url"]
                ),
                "非规范作品链接",
            )
        if i in works:
            require(
                all(works[i][x] == d[x] for x in ("account", "published", "media")),
                "作品身份变更",
            )
    elif "work" in d:
        work = works[d["work"]]
        require(instant(work["published"]) <= at, "早于发布")
        if k == "link":
            require(
                work["account"] == owner
                and d["published"] == work["published"]
                and d["draft"] in drafts
                and i == d["work"],
                "配对错误",
            )
    if k == "draft":
        require(i == d["draft"], "稿件 ID 不匹配")
    if k == "peer":
        require(i != owner, "本人不能作为对标")
    if k == "experiment":
        require(d["samples"] == len(d["works"]), "样本量必须对应作品")
        require(d["samples"] >= 5 or d["confidence"] == "low", "小样本仅低置信")
    if k == "trend":
        require(instant(d["expires"]) > at, "热点期限错误")
    if k == "signal":
        require(instant(d["start"]) <= instant(d["end"]) <= at, "证据区间错误")
    if k != "snapshot":
        return row
    source, scope = d["source"], d["scope"]
    require(source == "public" or d["account"] == owner, "越权后台")
    allowed = COMMON | ACCOUNT | VIDEO
    if "work" in d:
        require(
            work["account"] == d["account"] and scope in {"stage", "window"},
            "作品口径错误",
        )
        allowed = COMMON | (VIDEO if work["media"] == "video" else PHOTO)
    else:
        require(scope != "stage", "阶段需要作品")
    if "intervention" in d:
        require(scope in {"stage", "realtime"}, "仅即时观测可标记干预")
    if scope == "realtime":
        allowed = {"followers", "likes", "posts"}
    if scope in {"stage", "realtime"}:
        require(d["period"] == "lifetime", "阶段需累计值")
    else:
        start, end = map(datetime.fromisoformat, d["period"].split("/"))
        require(
            start <= end
            and end.date() <= at.date()
            and d["period"] == start.date().isoformat() + "/" + end.date().isoformat(),
            "统计区间错误",
        )
        if scope != "window":
            require(start == end, "日结仅一天")
            refresh = end.replace(
                tzinfo=ZONE, hour=12 if scope == "overview" else 10
            ) + timedelta(days=1)
            require(
                at >= refresh or all(x == "delayed" for x in d["metrics"].values()),
                "日结尚未刷新",
            )
    for metric, v in d["metrics"].items():
        require(
            metric in allowed
            and (source != "public" or metric in PUBLIC or scope == "realtime"),
            "不适用指标 " + metric,
        )
        if isinstance(v, str):
            require(v in MISSING, "未知缺失原因")
            continue
        require(
            type(v) in (int, float)
            and math.isfinite(v)
            and (v >= 0 or metric == "net"),
            "非法指标",
        )
        if metric == "active":
            require(type(v) is int and v < 24, "活跃时段需为小时")
        if metric in RATES:
            require(v <= 1, "比例应为 0 到 1")
        elif metric not in {"duration", "images", "peer_index"}:
            require(type(v) is int, "计数需整数")
    return row


def native(path, mapping):
    """按用户核准的映射解析官方 CSV，仅转换已声明的指标与标识。"""
    with Path(mapping).open(encoding="utf-8-sig") as f:
        config = json.load(f, object_pairs_hook=unique)
    require(
        set(config)
        == {
            "headers",
            "account",
            "scope",
            "period",
            "at",
            "batch",
            "work_column",
            "metrics",
        },
        "映射字段错误",
    )
    rows = []
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        require(
            reader.fieldnames == config["headers"]
            and len(set(reader.fieldnames)) == len(reader.fieldnames),
            "原生表头变化",
        )
        for row in reader:
            require(None not in row and None not in row.values(), "列数不一致")
            d = {k: config[k] for k in ("account", "scope", "period")}
            d.update(source="export", metrics={})
            if config["work_column"]:
                d["work"] = row[config["work_column"]]
            used = set()
            for metric, column in config["metrics"].items():
                require(column not in used, "重复映射")
                used.add(column)
                v = row[column].strip()
                if v in {"-", "—", ""}:
                    value = "dash" if v else "unknown"
                elif v.endswith("%"):
                    require(metric in RATES, "非比例字段")
                    value = float(v[:-1]) / 100
                elif metric in RATES | {"images", "duration", "peer_index"}:
                    value = float(v)
                else:
                    value = int(v)
                d["metrics"][metric] = value
            rows.append(
                dict(
                    kind="snapshot",
                    id=config["batch"] + "." + d.get("work", "account"),
                    at=config["at"],
                    rev=1,
                    data=d,
                )
            )
    require(rows, "空导出")
    return rows
