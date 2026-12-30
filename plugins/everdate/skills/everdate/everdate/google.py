"""Google Calendar 私有日历及独立忙闲授权。"""

import json
import os
from datetime import datetime, timedelta
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler

from .core import day, digest, drop_claims, occurrences, require, string
from . import vault

API = "https://www.googleapis.com/calendar/v3"
TOKEN = "https://oauth2.googleapis.com/token"
SYNC = "https://www.googleapis.com/auth/calendar.app.created"
BUSY = "https://www.googleapis.com/auth/calendar.freebusy"
FIELDS = "id,etag,status,summary,start(date),end(date),recurrence,visibility,reminders,attendees(responseStatus)"


class NoRedirect(HTTPRedirectHandler):
    """拒绝将凭据随重定向转发给其他主机。"""

    def redirect_request(self, *args):
        """拒绝任意重定向请求，交由标准 HTTP 错误处理。"""
        return None


def request(req):
    """执行限时 HTTPS 请求，返回 JSON 或删除成功的空对象。"""
    with build_opener(NoRedirect).open(req, timeout=20) as response:
        return {} if response.status == 204 else json.load(response)


def read_auth(path):
    """只解密授权用途的密文，拒绝旧 JSON 与被替换的数据库。"""
    target = vault.private(path)
    if os.name != "nt":
        require(not target.stat().st_mode & 0o077, "授权文件需要 chmod 600")
    key = vault.external_key(target)
    return json.loads(vault.unseal(target.read_bytes(), vault.OAUTH, key))


class Google:
    """只访问固定 Google 端点，令牌只驻留进程内。"""

    def __init__(self, path, scope):
        """从受保护的授权文件换取单一作用域的短期令牌。"""
        data = read_auth(path)
        require(data["scope"] == scope, "授权用途不符")
        form = {
            k: string(data[k]) for k in ("client_id", "client_secret", "refresh_token")
        }
        token = request(
            Request(
                TOKEN, data=urlencode(form | dict(grant_type="refresh_token")).encode()
            )
        )
        require(token.get("scope", "").split() == [scope], "授权范围不符或未返回 scope")
        self.access = string(token["access_token"])
        self.scope = scope

    def __call__(self, method, path, params=None, body=None, etag=None):
        """按作用域发送 Calendar 请求，可使用 etag 条件更新。"""
        require((path == "/freeBusy") == (self.scope == BUSY))
        headers = {
            "Authorization": "Bearer " + self.access,
            "Content-Type": "application/json",
        }
        if etag:
            headers["If-Match"] = etag
        url = API + path + ("?" + urlencode(params) if params else "")
        return request(
            Request(
                url,
                data=json.dumps(body).encode() if body is not None else None,
                headers=headers,
                method=method,
            )
        )


def busy(api, start, end):
    """查询本人主日历忙时段，失效或部分失败时拒绝推断空闲。"""
    a, b = map(datetime.fromisoformat, (start, end))
    require(a.tzinfo and b.tzinfo and a < b)
    result = api(
        "POST",
        "/freeBusy",
        body=dict(timeMin=start, timeMax=end, items=[dict(id="primary")]),
    )
    cal = result["calendars"]["primary"]
    require(not cal.get("errors"), "忙闲查询不完整")
    return cal["busy"]


def create(g, api, zone):
    """首次创建专用次日历，不接受任意已有日历标识。"""
    from zoneinfo import ZoneInfo

    ZoneInfo(zone)
    require(not g, "已绑定专用日历")
    cal = api(
        "POST",
        "/calendars",
        params={"fields": "id"},
        body=dict(summary="EverDate", timeZone=zone),
    )
    g.update(
        calendar=string(cal["id"]),
        enabled=True,
        mapping={},
        ranges={},
        serial={},
        conflicts={},
    )
    return g["calendar"]


def publish(state, event_id, start, end):
    """确认一个事件的公开范围，拒绝无意缩小导致的批量删除。"""
    g = state["google"]
    require(g.get("enabled") and not state["events"][event_id]["cancelled"])
    a, b = day(start), day(end)
    old = g["ranges"].get(event_id)
    require(not old or (start <= old[0] and end >= old[1]), "缩小范围前请先撤回并同步")
    rows = [r for r in occurrences(state, a, b) if r["id"] == event_id]
    g["ranges"][event_id] = [start, end]
    # 发布授权先于网络请求持久化，便于在写入中断后识别已撤回的实例。
    reserve(g, rows)
    return rows


def reserve(g, rows):
    """按已授权实例预留远端 ID，保留尚未完成写入的映射。"""
    for row in rows:
        key = row["key"]
        if key not in g["mapping"]:
            g.setdefault("pending", {})[key] = digest([key, g["serial"].get(key, 0)])


def pull(api, path, token):
    """完整读取各页，增量游标过期只进行一次全量重建。"""
    params = {
        "showDeleted": "true",
        "fields": f"nextPageToken,nextSyncToken,items({FIELDS})",
    }
    if token:
        params["syncToken"] = token
    events = {}
    while True:
        try:
            page = api("GET", path, params=params.copy())
        except HTTPError as err:
            if token and err.code == 410:
                return pull(api, path, None)
            raise
        for row in page.get("items", []):
            events[row["id"]] = row
        if not page.get("nextPageToken"):
            return events, string(page["nextSyncToken"]), not token
        params["pageToken"] = page["nextPageToken"]


def payload(row):
    """构建不含档案、备注与提醒的全天事件，结束日不包含在内。"""
    return dict(
        summary=row["title"],
        start=dict(date=row["date"]),
        end=dict(date=str(day(row["date"]) + timedelta(days=1))),
        visibility="private",
        reminders=dict(useDefault=False),
    )


def remote(row):
    """提取可供人工核对的远端字段，不持久保存参与者详情。"""
    if not row or row.get("status") == "cancelled":
        return None
    return dict(
        title=row.get("summary"),
        date=row.get("start", {}).get("date"),
        end=row.get("end", {}).get("date"),
        etag=string(row["etag"]),
        series=bool(row.get("recurrence")),
        guests=bool(row.get("attendees")),
        private=row.get("visibility") == "private",
        alerts=row.get("reminders", {}).get("useDefault", True)
        or bool(row.get("reminders", {}).get("overrides")),
    )


def desired(state):
    """仅汇总授权范围内的实例，同一窗口只展开一次。"""
    windows = {}
    result = {}
    for eid, (a, b) in state["google"]["ranges"].items():
        if (a, b) not in windows:
            windows[a, b] = occurrences(state, day(a), day(b))
        for r in windows[a, b]:
            if r["id"] == eid:
                result[r["key"]] = r
    return result


def sync(state, api):
    """先拉取再推送，未确认差异冻结，全部成功才推进游标。"""
    g = state["google"]
    require(g.get("enabled"), "同步已关闭")
    path = "/calendars/" + quote(g["calendar"], safe="") + "/events"
    changes, token, full = pull(api, path, g.get("token"))
    wanted = desired(state)
    mapping = g["mapping"]
    conflicts = g["conflicts"]
    pending = g.setdefault("pending", {})
    # 上次提交中断后即使用户立即取消，也能发现远端残留，必须核对后才删除。
    for key, rid in list(pending.items()):
        if key in wanted or key in mapping:
            continue
        seen = remote(changes.get(rid))
        if seen:
            mapping[key] = dict(rid=rid, etag=seen["etag"], body=None)
            conflicts[key] = dict(remote=seen, local=None)
        del pending[key]
    counts = dict(inserted=0, updated=0, deleted=0)
    for key in sorted(mapping.keys() | wanted.keys()):
        local = wanted.get(key)
        link = mapping.get(key)
        rid = link["rid"] if link else digest([key, g["serial"].get(key, 0)])
        url = path + "/" + rid
        if link:
            if full or rid in changes:
                seen = remote(changes.get(rid))
                if not seen or seen["etag"] != link["etag"]:
                    if not seen and not local:
                        retire(g, key)
                        continue
                    conflicts[key] = dict(remote=seen, local=local)
            if key in conflicts:
                conflicts[key]["local"] = local
                continue
            if not local:
                try:
                    api("DELETE", url, etag=link["etag"])
                except HTTPError as err:
                    if err.code not in (404, 410):
                        raise
                retire(g, key)
                counts["deleted"] += 1
                continue
            if link["body"] == payload(local):
                continue
            saved = api(
                "PUT",
                url,
                params=dict(fields="etag"),
                body=payload(local),
                etag=link["etag"],
            )
            counts["updated"] += 1
        else:
            try:
                saved = api(
                    "POST",
                    path,
                    params=dict(fields="etag"),
                    body=payload(local) | dict(id=rid),
                )
                counts["inserted"] += 1
            except HTTPError as err:
                if err.code != 409:
                    raise
                # 前次写入可能已在 Google 成功，但本地提交失败。先核对再认领。
                saved = api("GET", url, params=dict(fields=FIELDS))
                seen = remote(saved)
                require(
                    seen
                    and not seen["guests"]
                    and not seen["series"]
                    and all(saved.get(k) == v for k, v in payload(local).items()),
                    "远端 ID 冲突，需人工核对",
                )
        mapping[key] = dict(rid=rid, etag=string(saved["etag"]), body=payload(local))
        pending.pop(key, None)
    g["token"] = token
    return counts | dict(full=full, conflicts=len(conflicts))


def retire(g, key):
    """从映射移除实例并递增代次，避免复用远端墓碑 ID。"""
    del g["mapping"][key]
    g["serial"][key] = g["serial"].get(key, 0) + 1
    g["conflicts"].pop(key, None)


def resolve(state, key, version, choice):
    """按已审阅摘要处理单实例冲突，远端变更仍由下次同步复核。"""
    g = state["google"]
    conflict = g["conflicts"][key]
    local, seen = conflict["local"], conflict["remote"]
    require(
        version == digest(conflict) and desired(state).get(key) == local,
        "冲突已变化，请重新同步核对",
    )
    link = g["mapping"][key]
    if seen:
        require(
            not seen["series"] and not seen["guests"],
            "请先在专用日历中移除参与者或重复规则",
        )
        link["etag"] = seen["etag"]
        link["body"] = None
    else:
        retire(g, key)
    if choice == "remote":
        require(local, "本地已撤回，请核对后选择 local")
        override = dict(id=local["id"], year=local["year"], cancelled=not seen)
        if seen:
            when = day(seen["date"])
            a, b = g["ranges"][local["id"]]
            require(
                a <= str(when) <= b and seen["end"] == str(when + timedelta(days=1)),
                "仅支持授权区间内的单日全天事件",
            )
            override.update(title=string(seen["title"]), date=str(when))
            if seen["private"] and not seen["alerts"]:
                link["body"] = payload(override)
        if not seen or seen["date"] != local["date"]:
            drop_claims(state, local["id"], key)
        state["overrides"][key] = override
    else:
        require(choice == "local")
        if local and not seen:
            reserve(g, [local])
    g["conflicts"].pop(key, None)
    return choice
