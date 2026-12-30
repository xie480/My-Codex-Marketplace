"""隔离的 Google API 契约测试，不连接网络。"""

from unittest import TestCase
from unittest.mock import Mock, patch
from urllib.error import HTTPError
import json
from pathlib import Path
from everdate import google as g
from everdate.core import digest, save, occurrences, day


def error(code):
    """生成指定状态的 HTTP 异常。"""
    return HTTPError("mock", code, "mock", None, None)


def page(token, *items):
    """用给定条目构造最后一页。"""
    return dict(nextSyncToken=token, items=items)


class GoogleTests(TestCase):
    """验证真实适配器的请求形状、条件更新与恢复。"""

    def setUp(self):
        """创建合成专用日历和单日映射。"""
        self.s = dict(events={}, google={}, prepared={}, overrides={})
        self.google = self.s["google"]
        self.raw = json.loads(
            (Path(__file__).parent / "fixtures/event.json").read_text(encoding="utf8")
        )
        save(self.s, self.raw)
        g.create(self.google, Mock(return_value={"id": "a@b"}), "Asia/Shanghai")
        (self.row,) = g.publish(self.s, "garden", "2026-12-01", "2027-02-01")
        self.key = self.row["key"]
        api = Mock(side_effect=[page("t1"), dict(etag="v1")])
        self.assertEqual(g.sync(self.s, api)["inserted"], 1)
        self.body = api.call_args.kwargs["body"]
        self.assertEqual(
            set(self.body), {"id", "summary", "start", "end", "visibility", "reminders"}
        )
        self.assertEqual(self.body["end"]["date"], "2027-01-02")
        self.assertEqual(self.body["reminders"], {"useDefault": False})
        self.assertEqual(api.call_args.args[1], "/calendars/a%40b/events")

    def test_incremental(self):
        """增量分页携带同一游标，过期后全量不重复插入。"""
        api = Mock(side_effect=[dict(nextPageToken="p"), page("t2")])
        self.assertFalse(g.sync(self.s, api)["full"])
        self.assertEqual(api.call_args.kwargs["params"]["pageToken"], "p")
        self.assertEqual(api.call_args.kwargs["params"]["syncToken"], "t1")
        api = Mock(side_effect=[error(410), page("t3", self.body | dict(etag="v1"))])
        self.assertTrue(g.sync(self.s, api)["full"])
        self.assertNotIn("syncToken", api.call_args.kwargs["params"])
        self.assertEqual(api.call_count, 2)

    def test_remote_invalidates_delivery(self):
        """接受 Google 改期后撤销本次领取，不能误认原日期。"""
        self.s["deliveries"] = {"sample": dict(id="garden", key=self.key)}
        new = self.body | dict(
            etag="v2", start=dict(date="2027-01-05"), end=dict(date="2027-01-06")
        )
        g.sync(self.s, Mock(return_value=page("t2", new)))
        self.assertIn("sample", self.s["deliveries"])
        g.resolve(
            self.s, self.key, digest(self.google["conflicts"][self.key]), "remote"
        )
        self.assertFalse(self.s["deliveries"])

    def test_move(self):
        """远程移动需要核对后才改变本地实例。"""
        new = self.body | dict(
            etag="v2", start=dict(date="2027-01-05"), end=dict(date="2027-01-06")
        )
        g.sync(self.s, Mock(return_value=page("t2", new)))
        self.assertEqual(g.desired(self.s)[self.key]["date"], "2027-01-01")
        conflict = self.google["conflicts"][self.key]
        with self.assertRaises(ValueError):
            g.resolve(self.s, self.key, "wrong", "remote")
        g.resolve(self.s, self.key, digest(conflict), "remote")
        self.assertEqual(g.desired(self.s)[self.key]["date"], "2027-01-05")
        self.assertFalse(occurrences(self.s, day("2027-01-01"), day("2027-01-01")))

    def test_missing(self):
        """全量缺失需确认，接受删除只影响当前周年。"""
        g.sync(self.s, Mock(side_effect=[error(410), page("t2")]))
        g.resolve(
            self.s, self.key, digest(self.google["conflicts"][self.key]), "remote"
        )
        self.assertFalse(g.desired(self.s))
        self.assertTrue(occurrences(self.s, day("2028-01-01"), day("2028-01-01")))

    def test_local(self):
        """本地编辑与撤回必须携带对应版本。"""
        save(self.s, self.raw | dict(title="new"), 1)
        api = Mock(side_effect=[page("t2"), dict(etag="v2")])
        g.sync(self.s, api)
        self.assertEqual(api.call_args.args[0], "PUT")
        self.assertEqual(api.call_args.kwargs["etag"], "v1")
        self.s["events"]["garden"]["cancelled"] = True
        api = Mock(side_effect=[page("t3"), {}])
        g.sync(self.s, api)
        self.assertEqual(api.call_args.args[0], "DELETE")
        self.assertEqual(api.call_args.kwargs["etag"], "v2")
        self.google["enabled"] = False
        with self.assertRaises(ValueError):
            g.sync(self.s, api)

    def test_recovery(self):
        """重复写入只认领完全相同的远端内容。"""
        self.google["mapping"].clear()
        api = Mock(side_effect=[page("t2"), error(409), self.body | dict(etag="v3")])
        g.sync(self.s, api)
        self.assertEqual(self.google["mapping"][self.key]["etag"], "v3")
        self.google["mapping"].clear()
        with self.assertRaises(ValueError):
            g.sync(
                self.s,
                Mock(
                    side_effect=[
                        page("t3"),
                        error(409),
                        self.body | dict(etag="v4", summary="other"),
                    ]
                ),
            )
        self.assertEqual(self.google["token"], "t2")

    def test_interrupted_cancel(self):
        """写入中断后撤回授权，远端残留先进入冲突，再按用户确认删除。"""
        self.google["mapping"].clear()
        g.publish(self.s, "garden", "2026-12-01", "2027-02-01")
        self.google["ranges"].clear()
        api = Mock(return_value=page("t2", self.body | dict(etag="v2")))
        self.assertEqual(g.sync(self.s, api)["conflicts"], 1)
        self.assertEqual(api.call_count, 1)
        g.resolve(self.s, self.key, digest(self.google["conflicts"][self.key]), "local")
        api = Mock(side_effect=[page("t3"), {}])
        self.assertEqual(g.sync(self.s, api)["deleted"], 1)
        self.assertEqual(api.call_args.kwargs["etag"], "v2")

    def test_failed_page(self):
        """第二页失败不得推进游标或推送本地写入。"""
        api = Mock(side_effect=[dict(nextPageToken="p"), error(503)])
        with self.assertRaises(HTTPError):
            g.sync(self.s, api)
        self.assertEqual(self.google["token"], "t1")
        self.assertEqual(api.call_count, 2)

    @patch("everdate.google.request")
    @patch("everdate.google.read_auth")
    def test_transport(self, read, request):
        """在 HTTP 边界验证 OAuth、条件请求和独立忙闲权限。"""
        read.return_value = dict(
            scope=g.SYNC,
            client_id="id",
            client_secret="secret",
            refresh_token="synthetic",
        )
        request.return_value = dict(scope=g.SYNC, access_token="short")
        api = g.Google("/unused", g.SYNC)
        api("PUT", "/calendars/id/events/key", etag="a", body=dict(summary="x"))
        req = request.call_args.args[0]
        self.assertEqual(req.get_header("If-match"), "a")
        self.assertEqual(req.get_header("Authorization"), "Bearer short")
        with self.assertRaises(ValueError):
            api("POST", "/freeBusy")
        read.return_value["scope"] = g.BUSY
        request.side_effect = [
            dict(scope=g.BUSY, access_token="short"),
            dict(calendars=dict(primary=dict(busy=[]))),
        ]
        self.assertEqual(
            g.busy(
                g.Google("/unused", g.BUSY),
                "2027-01-01T00:00:00Z",
                "2027-01-02T00:00:00Z",
            ),
            [],
        )
        self.assertEqual(request.call_args.args[0].full_url, g.API + "/freeBusy")
