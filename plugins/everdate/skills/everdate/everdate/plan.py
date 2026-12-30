"""依据用户核对过的时间、费用与活动生成备选方案。"""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .core import require, string

UNKNOWN = "未知"


def slots(values, row):
    """将带偏移量的双方时段转为 UTC 区间，限定纪念日。"""
    zone = ZoneInfo(row["timezone"])
    require(type(values) is list)
    result = []
    for pair in values:
        require(type(pair) is list and len(pair) == 2)
        a, b = [datetime.fromisoformat(string(x)) for x in pair]
        require(a.tzinfo and b.tzinfo and a < b)
        require(
            str(a.astimezone(zone).date()) == row["date"]
            and str((b - timedelta(microseconds=1)).astimezone(zone).date())
            == row["date"],
            "时段不在纪念日当天",
        )
        result.append((a.astimezone(timezone.utc), b.astimezone(timezone.utc)))
    return result


def plan(row, data):
    """按共同空档和预算筛选用户提供的候选，返回首选及备选。"""
    require(
        data.keys()
        <= {"location", "mine", "theirs", "budget", "currency", "activities", "source"}
    )
    mine = slots(data.get("mine", []), row)
    theirs = slots(data.get("theirs", []), row)
    common = sorted(
        (max(a, c), min(b, d))
        for a, b in mine
        for c, d in theirs
        if max(a, c) < min(b, d)
    )
    zone = ZoneInfo(row["timezone"])
    budget = data.get("budget")
    require(budget is None or type(budget) is int and budget >= 0)
    options = []
    activities = data.get("activities", [])
    require(type(activities) is list)
    for item in activities:
        require(
            type(item) is dict
            and {"name", "minutes", "cost"}
            <= item.keys()
            <= {"name", "minutes", "cost", "source"}
        )
        cost = item["cost"]
        duration = item["minutes"]
        require(
            type(cost) is int
            and cost >= 0
            and type(duration) is int
            and 0 < duration <= 1440
        )
        if budget is not None and cost > budget:
            continue
        interval = timedelta(minutes=duration)
        window = next((a for a, b in common if b - a >= interval), None)
        if mine and theirs and not window:
            continue
        time = (
            [
                window.astimezone(zone).isoformat(),
                (window + interval).astimezone(zone).isoformat(),
            ]
            if window
            else UNKNOWN
        )
        options.append(
            dict(
                name=string(item["name"]),
                time=time,
                cost=cost,
                minutes=duration,
                source=string(item.get("source", UNKNOWN)),
            )
        )
    return dict(
        title=row["title"],
        date=row["date"],
        timezone=row["timezone"],
        location=string(data.get("location", UNKNOWN)),
        mine=data.get("mine") or UNKNOWN,
        theirs=data.get("theirs") or UNKNOWN,
        common=[
            [a.astimezone(zone).isoformat(), b.astimezone(zone).isoformat()]
            for a, b in common
        ]
        if mine and theirs
        else UNKNOWN,
        budget=budget if budget is not None else UNKNOWN,
        currency=string(data.get("currency", UNKNOWN)),
        source=string(data.get("source", UNKNOWN)),
        primary=options[0] if options else UNKNOWN,
        alternative=options[1] if len(options) > 1 else UNKNOWN,
    )
