"""桌面 OAuth 授权，回调只监听 IPv4 回环地址。"""

import base64
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import secrets
import sys
from urllib.parse import parse_qs, urlsplit, urlencode
from urllib.request import Request

from .core import private, read, require, string
from .google import TOKEN, request
from . import vault

AUTHORIZE = "https://accounts.google.com/o/oauth2/v2/auth"


class Callback(BaseHTTPRequestHandler):
    """只接收当前授权发起的回调，不记录 URL。"""

    def log_message(self, *args):
        """忽略标准 HTTP 日志，避免把授权码写入终端。"""
        return None

    def do_GET(self):
        """校验回调路径、随机状态与单个授权码。"""
        parts = urlsplit(self.path)
        params = parse_qs(parts.query)
        codes = params.get("code", [])
        if (
            parts.path != "/"
            or params.get("state") != [self.server.state]
            or len(codes) != 1
            or "error" in params
        ):
            self.send_error(400)
            return
        self.server.code = codes[0]
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b"Code received. Close this tab and check the terminal.")


def authorize(client, output, scope):
    """以 PKCE 换取单一权限的刷新令牌，独占创建包外私密文件。"""
    target = private(output)
    require(not target.exists() and target.parent.is_dir(), "输出路径不可用")
    key = vault.external_key(target)
    app = read(client)["installed"]
    credentials = {k: string(app[k]) for k in ("client_id", "client_secret")}
    verifier = secrets.token_urlsafe(64)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .decode()
        .rstrip("=")
    )
    with HTTPServer(("127.0.0.1", 0), Callback) as server:
        server.timeout = 180
        server.state = secrets.token_urlsafe()
        server.code = None
        redirect = f"http://127.0.0.1:{server.server_port}/"
        params = dict(
            client_id=credentials["client_id"],
            redirect_uri=redirect,
            response_type="code",
            scope=scope,
            state=server.state,
            code_challenge=challenge,
            code_challenge_method="S256",
            prompt="consent",
            access_type="offline",
        )
        print(AUTHORIZE + "?" + urlencode(params), file=sys.stderr, flush=True)
        server.handle_request()
        require(server.code, "授权未完成或已超时")
        form = credentials | dict(
            redirect_uri=redirect,
            code=server.code,
            code_verifier=verifier,
            grant_type="authorization_code",
        )
    token = request(Request(TOKEN, data=urlencode(form).encode()))
    require(token["scope"].split() == [scope], "请仅授权当前用途")
    record = credentials | dict(
        scope=scope, refresh_token=string(token["refresh_token"])
    )
    encrypted = vault.seal(json.dumps(record).encode(), vault.OAUTH, key)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(target, flags, 0o600), "wb") as out:
        out.write(encrypted)
    return "authorized"
