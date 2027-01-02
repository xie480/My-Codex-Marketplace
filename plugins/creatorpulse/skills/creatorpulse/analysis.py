"""同口径分析和决策，所有推导仅使用截止时可见的记录。"""

from collections import defaultdict, Counter
from datetime import timedelta
from statistics import median, quantiles
from contract import instant, require

STAGES = (1, 6, 24, 72, 168)
ENGAGEMENT = ("likes", "comments", "shares", "saves")
MIN_SAMPLE = 5
CONTROLS = ("genre", "fans", "holiday", "event", "interval", "topics")
DIMENSIONS = (
    "ip",
    "character",
    "series",
    "theme",
    "emotion",
    "aspect",
    "cover",
    "title",
    "bgm",
    "visual",
    "narrative",
    "topics",
    "pages",
    "slot",
)


def age_hours(end, start):
    """两个绝对时间返回实际间隔小时数。"""
    return (end - start).total_seconds() / 3600


def stage(age):
    """实际年龄落在目标前后两成内才返回阶段，否则返回空。"""
    return next((s for s in STAGES if abs(age - s) <= s * 0.2), None)


def numbers(metrics):
    """仅返回可用数值，不把缺失当作零。"""
    return {k: v for k, v in metrics.items() if not isinstance(v, str)}


def derived(metrics):
    """同快照以播放为分母计算独立比例，缺字段则省略。"""
    m = numbers(metrics)
    out = {}
    if m.get("plays"):
        if all(k in m for k in ENGAGEMENT):
            out["actions_per_play"] = sum(m[k] for k in ENGAGEMENT) / m["plays"]
        if "gained" in m:
            out["gained_per_play"] = m["gained"] / m["plays"]
    return out


def stats(values):
    """数值样本返回中位数及包含端点的四分位数。"""
    if not values:
        return {"n": 0}
    out = dict(n=len(values), median=median(values))
    if len(values) > 1:
        out["q1"], _, out["q3"] = quantiles(values, n=4, method="inclusive")
    return out


def periods(now, period):
    """按本地滚动日期生成上期、本期起点，月按日历月回退。"""
    if period != "month":
        step = timedelta(days=1 if period == "day" else 7)
        return now - 2 * step, now - step
    dates = [now]
    for _ in range(2):
        prev = dates[-1].replace(day=1) - timedelta(days=1)
        dates.append(prev.replace(day=min(prev.day, dates[-1].day)))
    return dates[2], dates[1]


def latest_values(points):
    """从按时间排列的观测返回各来源逐指标最近可用值及证据。"""
    result = defaultdict(dict)
    for p in points:
        for metric, value in numbers(p["metrics"]).items():
            result[p["source"]][metric] = dict(
                value=value,
                at=p["at"],
                ref=p["ref"],
                stage=p.get("stage"),
                intervention=p.get("intervention"),
            )
    return result


def trajectories(current, owner, now):
    """按作品及来源排序快照，返回轨迹、日结序列、缺口与补核计划。"""
    paths = defaultdict(list)
    accounts = {}
    realtime = []
    previous = {}
    missing = []
    snapshots = sorted(current["snapshot"].values(), key=lambda x: x["at"])
    seen = set()
    for row in snapshots:
        d = row["data"]
        ref = row["id"]
        key = (d["account"], d.get("work"), d["source"], d["scope"], d["period"])
        unique = (*key, row["at"])
        require(unique not in seen, "同一观测有多个 ID，请核对 " + ref)
        seen.add(unique)
        unavailable = {k: v for k, v in d["metrics"].items() if isinstance(v, str)}
        if unavailable:
            missing.append(dict(ref=ref, fields=unavailable))
        point = dict(ref=ref, at=row["at"], **d, computed=derived(d["metrics"]))
        if d["scope"] == "realtime":
            channel = (d["account"], d["source"])
            before = previous.get(channel)
            if before and not (before.get("intervention") or d.get("intervention")):
                old = numbers(before["metrics"])
                point["delta"] = {
                    k: v - old[k] for k, v in numbers(d["metrics"]).items() if k in old
                }
                point["from_ref"] = before["ref"]
            previous[channel] = point
            realtime.append(point)
            continue
        if d["scope"] != "stage":
            accounts[key] = point
            continue
        work = current["work"][d["work"]]["data"]
        age = age_hours(instant(row["at"]), instant(work["published"]))
        point.update(hours=age, stage=stage(age))
        series = paths[d["work"], d["source"]]
        if d.get("intervention"):
            point["computed"] = {}
        if series and not (d.get("intervention") or series[-1].get("intervention")):
            before = series[-1]
            m = numbers(d["metrics"])
            old = numbers(before["metrics"])
            point["delta"] = {k: m[k] - old[k] for k in m.keys() & old.keys()}
            if "plays" in point["delta"]:
                point["plays_hour"] = point["delta"]["plays"] / (age - before["hours"])
        series.append(point)
    plan = []
    for i, row in current["work"].items():
        w = row["data"]
        if w["account"] != owner or w["status"] != "public":
            continue
        published = instant(w["published"])
        for channel, sources in (
            ("public", ["public"]),
            ("center", ["center", "export"]),
        ):
            points = [
                p
                for s in sources
                for p in paths.get((i, s), [])
                if numbers(p["metrics"])
            ]
            gaps = [s for s in STAGES if s not in {p["stage"] for p in points}]
            age = age_hours(now, published)
            missed = [s for s in gaps if s * 1.2 < age]
            due = [s for s in gaps if s <= age <= s * 1.2]
            future = [s for s in gaps if s > age]
            # 一次当前核查可覆盖多次遗漏，历史缺口继续保留。
            recheck = bool(
                missed and not any(p["hours"] > max(missed) * 1.2 for p in points)
            )
            plan.append(
                dict(
                    work=i,
                    channel=channel,
                    missed=missed,
                    due=due,
                    check_once=recheck or bool(due),
                    next_at=(published + timedelta(hours=min(future))).isoformat()
                    if future
                    else None,
                )
            )
    return (
        paths,
        sorted(accounts.values(), key=lambda p: p["period"]),
        missing,
        plan,
        realtime,
    )


def compare(points, works, owner, peers):
    """比较同来源、同媒体与同龄作品，返回基准样本和观察性诊断。"""
    index = defaultdict(list)
    for p in points:
        w = works[p["work"]]
        tags = w.get("tags", {})
        if p["stage"] and tags.get("genre"):
            key = (p["source"], p["stage"], w["media"], tags["genre"])
            index[key].append(p)
    for group in index.values():
        for p in group:
            if p["account"] != owner:
                continue
            w = works[p["work"]]
            tags = w["tags"]
            cohort = []
            public = []
            for q in group:
                other = works[q["work"]]
                if q["work"] == p["work"] or q["at"] > p["at"]:
                    continue
                if q["account"] != owner:
                    if peers.get(q["account"], {}).get("tier") == "similar":
                        public.append(q)
                    continue
                if other["published"] >= w["published"]:
                    continue
                labels = other.get("tags", {})
                if all(tags.get(k) == labels.get(k) for k in CONTROLS):
                    cohort.append(q)
            p["similar_refs"] = [q["ref"] for q in public]
            p["peer_likes"] = stats(
                [
                    q["metrics"]["likes"]
                    for q in public
                    if "likes" in numbers(q["metrics"])
                ]
            )
            p["uncontrolled"] = [k for k in CONTROLS if k not in tags]
            p["baseline"] = [q["ref"] for q in cohort]
            p["distribution"] = {}
            flags = []
            for metric in (
                "plays",
                "actions_per_play",
                "gained_per_play",
                "plays_hour",
                "swipe",
                "ctr",
                "images",
                "saves",
                "shares",
                "comments",
            ):
                sample = []
                for q in [*cohort, p]:
                    value = q.get(
                        metric,
                        q["computed"].get(metric, numbers(q["metrics"]).get(metric)),
                    )
                    if q is not p:
                        if value is not None:
                            sample.append(value)
                        continue
                    summary = stats(sample)
                    p["distribution"][metric] = summary
                    if value is not None and len(sample) >= MIN_SAMPLE:
                        if value > summary["q3"]:
                            flags.append(metric + "↑")
                        elif value < summary["q1"]:
                            flags.append(metric + "↓")
            p["observations"] = flags
            for first, second, label in (
                ("plays↓", "actions_per_play↑", "低曝光高互动"),
                ("plays↑", "actions_per_play↓", "高曝光低互动"),
            ):
                if first in flags and second in flags:
                    flags.append(label)


def summarize(points, works):
    """对各来源、阶段、标签分组，给出样本证据和播放转化分布。"""
    groups = defaultdict(list)
    for p in points:
        w = works[p["work"]]
        labels = dict(
            w.get("tags", {}), slot=instant(w["published"]).hour, pages=w.get("pages")
        )
        for key in DIMENSIONS:
            if labels.get(key) is not None:
                groups[
                    p["source"],
                    p["stage"],
                    w["media"],
                    labels.get("genre"),
                    key,
                    labels[key],
                ].append(p)
    out = []
    for key, group in groups.items():
        out.append(
            dict(
                group=key,
                refs=[p["ref"] for p in group],
                plays=stats(
                    [
                        p["metrics"]["plays"]
                        for p in group
                        if "plays" in numbers(p["metrics"])
                    ]
                ),
                conversion=stats(
                    [
                        p["computed"]["gained_per_play"]
                        for p in group
                        if "gained_per_play" in p["computed"]
                    ]
                ),
            )
        )
    return out


def last_year(t):
    """返回去年同一当地日时，闰日取二月末。"""
    try:
        return t.replace(year=t.year - 1)
    except ValueError:
        return t.replace(year=t.year - 1, day=28)


def notices(paths, history, blocks, args, owner, accounts):
    """按显式阈值与状态变化生成可去重事件，返回候选通知。"""
    out = [
        dict(event="blocked", id=i, rev=r["rev"])
        for i, r in blocks.items()
        if r["data"]["state"] == "open"
    ]
    last = {}
    for r in history:
        if r["kind"] == "work" and r["data"]["account"] == owner:
            i = r["id"]
            status = r["data"]["status"]
            if i in last and last[i] != status:
                out.append(dict(event="status", work=i, rev=r["rev"], status=status))
            last[i] = status
    for (work, source), series in paths.items():
        p = series[-1]
        if p["account"] != owner:
            continue
        for key, limit, value in (
            ("growth", args.growth, p.get("plays_hour")),
            ("interaction", args.interaction, p["computed"].get("actions_per_play")),
        ):
            if limit is not None:
                require(limit > 0, "阈值必须为正")
                if value is not None and value >= limit:
                    # 连续越线只提示一次，回落后再越线才产生新事件。
                    first = p
                    for prior in reversed(series[:-1]):
                        score = (
                            prior.get("plays_hour")
                            if key == "growth"
                            else prior["computed"].get("actions_per_play")
                        )
                        if score is None or score < limit:
                            break
                        first = prior
                    out.append(
                        dict(event=key, work=work, source=source, ref=first["ref"])
                    )
    if args.low is not None:
        require(args.low > 0, "低迷阈值必须为正")
        for source in ("center", "export"):
            days = [
                p
                for p in accounts
                if p["source"] == source and p["scope"] == "daily" and "work" not in p
            ][-3:]
            if len(days) == 3 and all(
                numbers(p["metrics"]).get("plays", args.low) < args.low for p in days
            ):
                first, last_day = [
                    instant(p["period"][:10] + "T00:00:00+08:00")
                    for p in (days[0], days[-1])
                ]
                if (last_day - first).days == 2:
                    out.append(
                        dict(event="low", source=source, through=days[-1]["period"])
                    )
    return out


def feedback(current, points, args):
    """仅导出指定已启用信号的聚合证据与确认配对，拒绝无依据请求。"""
    row = current["signal"][args.id]
    d = row["data"]
    require(
        not any(
            s["data"]["state"] == "disabled"
            and s["data"]["dimension"] == d["dimension"]
            and s["data"]["value"] == d["value"]
            for s in current["signal"].values()
        ),
        "同类信号已停用",
    )
    require(
        d["state"] == "enabled" and d["origin"] in {"platform", "experiment"},
        "仅限已启用实测信号",
    )
    refs = []
    for p in points:
        w = current["work"][p["work"]]["data"]
        labels = dict(w.get("tags", {}), slot=str(instant(w["published"]).hour))
        if (
            p["work"] in d["works"]
            and d["start"] <= p["at"] <= d["end"]
            and labels.get(d["dimension"]) == d["value"]
            and "plays" in numbers(p["metrics"])
        ):
            refs.append(p)
    require(refs and set(d["works"]) == {p["work"] for p in refs}, "样本缺失或标签不符")
    links = {}
    for i in d["works"]:
        link = current["link"].get(i, {}).get("data", {})
        if link.get("state") == "confirmed":
            links[i] = link["draft"]
    small = (
        len(d["works"]) < MIN_SAMPLE
        or len(
            {
                (p["source"], p["stage"], current["work"][p["work"]]["data"]["media"])
                for p in refs
            }
        )
        > 1
    )
    return dict(
        version=1,
        id=args.id,
        rev=row["rev"],
        updated=row["at"],
        **{**d, "confidence": "low" if small else d["confidence"]},
        pending=small,
        links=links,
        evidence=[
            dict(
                ref=p["ref"],
                source=p["source"],
                work=p["work"],
                stage=p["stage"],
                plays=p["metrics"]["plays"],
                conversion=p["computed"].get("gained_per_play"),
            )
            for p in refs
        ],
    )


def recommend(now, groups, data, comments, accounts, owner):
    """组合历史、事件、素材与显式偏好，返回待用户选择的投稿实验。"""
    comments = [c for c in comments if data["work"][c["work"]]["account"] == owner]
    signals = list(data["signal"].values())
    excluded = {
        (s["dimension"], s["value"])
        for s in signals
        if s["state"] == "disabled" or s["origin"] == "ignore"
    }
    enabled = [s for s in signals if s["state"] == "enabled" and s["origin"] == "adopt"]
    drafts = [
        d
        for d in data["draft"].values()
        if d["feasible"]
        and ("ip", d["ip"]) not in excluded
        and ("character", d["character"]) not in excluded
    ]
    trends = [
        t
        for t in data["trend"].values()
        if t["feasible"]
        and instant(t["expires"]) > now
        and not any((k, t[k]) in excluded for k in ("ip", "character", "theme"))
    ]
    reliable = [
        g
        for g in groups
        if g["plays"]["n"] >= MIN_SAMPLE
        and g["group"][1] == 24
        and (g["group"][-2], str(g["group"][-1])) not in excluded
    ]
    slots = [g for g in reliable if g["group"][-2] == "slot"]
    buckets = defaultdict(list)
    for g in slots:
        buckets[g["group"][:4]].append(g)
    comparable = next((v for v in buckets.values() if len(v) > 1), [])
    chosen = max(comparable, key=lambda g: g["plays"]["median"]) if comparable else None
    activity = [
        p for p in accounts if "active" in numbers(p["metrics"]) and "work" not in p
    ]
    hour = (
        chosen["group"][-1]
        if chosen
        else (activity[-1]["metrics"]["active"] if activity else 19)
    )
    if ("slot", str(hour)) in excluded:
        chosen = None
        hour = next(
            (h for h in (19, 12, 20, 18, 13) if ("slot", str(h)) not in excluded), None
        )
    if hour is None:
        return dict(proposed=None, reason="可选时段均已停用")
    when = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    if when <= now:
        when += timedelta(days=1)

    def priority(d):
        """对可行稿件返回采用、系列请求、热点及历史支持的排序依据。"""
        return (
            any(d.get(s["dimension"]) == s["value"] for s in enabled),
            any(
                c["category"] == "sequel" and c["subject"] in (d["ip"], d["character"])
                for c in comments
            ),
            any(
                t["ip"] == d["ip"]
                and t["character"] == d["character"]
                and instant(t["expires"]) > when
                for t in trends
            ),
            any(
                g["group"][-2] in ("ip", "character")
                and d[g["group"][-2]] == g["group"][-1]
                for g in reliable
            ),
        )

    ranked = sorted(drafts, key=priority, reverse=True)
    return dict(
        proposed=when.isoformat(),
        alternate_hour=next(
            (
                h
                for h in (12, 19, 20, 18, 13)
                if h != hour and ("slot", str(h)) not in excluded
            ),
            None,
        ),
        basis=chosen,
        confidence="观察性关联" if chosen else "探索假设",
        plan="固定角色、体裁和页数，轮换两个时段，比较24小时播放中位数与每播放吸粉量；不同时改封面。",
        content=ranked[0]["direction"]
        if ranked
        else "试作单角色竖幅插画，以表情反差作首图，标题点明情境，手机预览核对小字。",
        drafts=[dict(**d, reasons=priority(d)) for d in ranked],
        events=[t for t in trends if instant(t["expires"]) > when],
        audience=comments,
        history=reliable,
        active=activity[-1:],
        account=accounts[-3:],
        references=[x for x in data["peer"].values() if x["tier"] != "removed"],
        caution="活动到期或人设不符时撤回，IF 明示；BGM 需平台内核验。用户决定是否发布。",
    )


def analyze(current, history, args, now):
    """依据命令及截止时间生成分析视图、报告或待确认反馈。"""
    owner = args.owner
    data = {k: {i: r["data"] for i, r in rows.items()} for k, rows in current.items()}
    works = data["work"]
    paths, accounts, missing, plan, realtime = trajectories(current, owner, now)
    public = {key: v for key, v in paths.items() if works[key[0]]["status"] == "public"}
    accounts = [
        p
        for p in accounts
        if p["account"] == owner
        and ("work" not in p or works[p["work"]]["status"] == "public")
    ]
    blocks = current["block"]
    if args.action == "plan":
        yesterday = (now.date() - timedelta(days=1)).isoformat()
        daily = {
            scope: (
                "pending"
                if now.hour < hour
                else "recorded"
                if any(
                    p["scope"] == scope
                    and p["period"] == yesterday + "/" + yesterday
                    and numbers(p["metrics"])
                    for p in accounts
                )
                else "check_once"
            )
            for scope, hour in (("overview", 12), ("daily", 10), ("fans", 10))
        }
        return dict(
            stages=plan,
            daily=daily,
            blocks=blocks,
            refresh_hours=dict(overview=12, daily=10, fans=10),
        )
    if args.action == "alerts":
        return notices(public, history, blocks, args, owner, accounts)
    # 每个阶段只选距离目标最近的一次，避免高频采集放大单篇权重。
    selected = {}
    for series in public.values():
        for p in series:
            s = p["stage"]
            key = (p["work"], p["source"], s)
            if (
                not p.get("intervention")
                and s
                and (
                    key not in selected
                    or abs(p["hours"] - s) < abs(selected[key]["hours"] - s)
                )
            ):
                selected[key] = p
    actual = sorted(
        [p for series in public.values() for p in series if p["account"] == owner],
        key=lambda p: p["at"],
    )
    realtime = [p for p in realtime if p["account"] == owner]
    points = list(selected.values())
    own = [p for p in points if p["account"] == owner]
    if args.action == "feedback":
        return feedback(current, own, args)
    compare(points, works, owner, data["peer"])
    counts = Counter()
    evidence = defaultdict(list)
    for c in data["comment"].values():
        if c["quality"] == "valid" and works[c["work"]]["status"] == "public":
            key = (c["work"], c["category"], c["subject"])
            counts[key] += c["count"]
            evidence[key].append(c["evidence"])
    comments = [
        dict(work=k[0], category=k[1], subject=k[2], n=v, evidence=evidence[k])
        for k, v in counts.items()
    ]
    groups = summarize(own, works)
    advice = recommend(now, groups, data, comments, accounts, owner)
    if args.action == "recommend":
        return advice
    start0, start = periods(now, args.period)

    def slice_period(left, right):
        """按观测时间及官方日结日期分别筛选，返回可追溯区间摘要。"""
        observed = [p for p in actual if left < instant(p["at"]) <= right]
        live = [p for p in realtime if left < instant(p["at"]) <= right]
        by_work = defaultdict(list)
        for p in observed:
            by_work[p["work"]].append(p)
        recent = [p for p in own if left < instant(p["at"]) <= right]
        dates = [
            p
            for p in accounts
            if left.date().isoformat() <= p["period"][:10]
            and p["period"][-10:] < right.date().isoformat()
        ]
        totals = defaultdict(dict)
        for p in dates:
            if p["scope"] != "window" and "work" not in p:
                for k, v in numbers(p["metrics"]).items():
                    if k in {"net", "plays", "gained", "lost", "posts"}:
                        totals["/".join([p["source"], p["scope"], k])][p["period"]] = v
        return dict(
            start=left.isoformat(),
            end=right.isoformat(),
            new=[
                i
                for i, w in works.items()
                if w["account"] == owner and left < instant(w["published"]) <= right
            ],
            accounts=dates,
            totals={
                k: dict(days=len(v), value=sum(v.values())) for k, v in totals.items()
            },
            highlights=[
                p["ref"] for p in recent if "plays↑" in p.get("observations", [])
            ],
            review=[p["ref"] for p in recent if "plays↓" in p.get("observations", [])],
            changes=[p for p in observed if "delta" in p],
            observations=observed,
            latest_works={i: latest_values(v) for i, v in by_work.items()},
            realtime=live,
            latest_account=latest_values(live),
            groups=summarize(recent, works),
        )

    latest = slice_period(start, now)
    previous = slice_period(start0, start)
    year = slice_period(last_year(start), last_year(now))
    changes = {}
    annual = {}
    days = (now.date() - start.date()).days
    for k, v in latest["totals"].items():
        prior_year = year["totals"].get(k)
        if (
            prior_year
            and v["days"]
            == prior_year["days"]
            == days
            == (last_year(now).date() - last_year(start).date()).days
        ):
            annual[k] = v["value"] - prior_year["value"]
        prior = previous["totals"].get(k)
        if (
            prior
            and v["days"]
            == prior["days"]
            == days
            == (start.date() - start0.date()).days
        ):
            changes[k] = v["value"] - prior["value"]
    result = dict(
        cutoff=now.isoformat(),
        period=args.period,
        current=latest,
        previous=previous,
        change=changes,
        year_ago=year,
        year_change=annual,
        sources=sorted({r["data"]["source"] for r in current["snapshot"].values()}),
        missing=missing,
        blocks=blocks,
        gaps=plan,
        confidence="仅描述观察；不足5篇不判断异常分位。缺日不补零，日结按统计日期，阶段按实际观测时间。",
        refresh_pending=now.hour < 12,
        advice=advice,
        experiments=current["experiment"],
        signals=current["signal"],
    )
    if args.action == "analyze":
        if args.id:
            require(args.id in works, "作品不存在")
        result.update(
            works={i: w for i, w in works.items() if not args.id or args.id == i},
            paths=[v for (i, _), v in public.items() if not args.id or args.id == i],
            groups=groups,
            accounts=accounts,
            realtime=realtime,
            comments=comments,
            peers=data["peer"],
            trends=current["trend"],
            links=current["link"],
        )
    return result
