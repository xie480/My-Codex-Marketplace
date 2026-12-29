"""Windows 私有存储。事务内只落盘当前账户加密的快照。"""
import ctypes as c
import hashlib
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

VERSION = 1
UI_FORBIDDEN = 1


class Blob(c.Structure):
    """DPAPI 数据缓冲区，长度按字节计。"""

    _fields_ = [("size", c.c_uint32), ("data", c.c_void_p)]


def protect(data, decrypt=False):
    """用当前账户保护或解封 bytes，系统拒绝时终止事务。"""
    lib = c.windll.crypt32
    fn = lib.CryptUnprotectData if decrypt else lib.CryptProtectData
    buffer = c.create_string_buffer(data)
    source = Blob(len(data), c.addressof(buffer))
    result = Blob()
    if not fn(c.byref(source), None, None, None, None, UI_FORBIDDEN, c.byref(result)):
        raise OSError("DPAPI")
    try:
        return c.string_at(result.data, result.size)
    finally:
        c.windll.kernel32.LocalFree(c.c_void_p(result.data))


def encode(value):
    """将 JSON 值编码为稳定字节供请求比对和加密。"""
    return json.dumps(value, sort_keys=True, allow_nan=False, ensure_ascii=False).encode()


class Invalid(ValueError):
    """协议拒绝，仅包含可公开的固定信息。"""


def require(condition, reason="字段或状态不符合协议"):
    """条件不成立时返回固定错误信息，避免回显用户资料。"""
    if not condition:
        raise Invalid(reason)


def string(value):
    """检查必填文本并保留原文。"""
    require(isinstance(value, str) and value.strip())
    return value


def fields(obj, names, optional=""):
    """限制对象字段，避免外部直接写入系统状态。"""
    required = set(names.split())
    require(isinstance(obj, dict) and required <= obj.keys() <= required.union(optional.split()))


def execute(q, handle, reads):
    """处理版本化请求，返回修订及结果。失败自动回滚。"""
    require(type(q["v"]) is int and q["v"] == VERSION, "版本不支持")
    action = string(q["action"])
    writing = action not in reads
    fields(q, "v action data" + (" request rev" if writing else ""))
    require(isinstance(q["data"], dict))
    root = Path(os.environ.get("INTERVIEWPILOT_HOME", os.path.join(os.environ["LOCALAPPDATA"], "InterviewPilot")))
    require(root.is_absolute())
    path = root / "private.sqlite3"
    if action == "init":
        root.mkdir(parents=True, exist_ok=True)
    else:
        require(path.is_file(), "未找到库，请核对目录和权限")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE" if writing else "BEGIN")
        # 已有表但快照丢失表示数据异常，不能按首次使用重建。
        fresh = action == "init" and not db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
        if fresh:
            db.execute("CREATE TABLE vault(id INTEGER PRIMARY KEY, body BLOB NOT NULL)")
        row = db.execute("SELECT body FROM vault WHERE id=1").fetchone()
        require(fresh or row, "库中缺少快照，请核对备份")
        state = json.loads(protect(row[0], True)) if row else dict(
            v=VERSION, rev=0, interviews={}, profile={}, training_tasks={},
            training_results={}, mocks={}, receipts={}, plans=[]
        )
        require(state["v"] == VERSION)
        if not writing:
            return dict(rev=state["rev"], data=handle(state, action, q["data"]))
        key = string(q["request"])
        digest = hashlib.sha256(encode(q)).hexdigest()
        previous = state["receipts"].get(key)
        if previous:
            require(previous["digest"] == digest, "幂等键冲突")
            return previous["response"]
        require(type(q["rev"]) is int and q["rev"] == state["rev"], "修订冲突，请回读")
        if action == "init":
            require(not row and not q["data"], "库已存在或参数无效")
            data = {"initialized": True}
        else:
            data = handle(state, action, q["data"])
        state["rev"] += 1
        response = dict(rev=state["rev"], data=data)
        state["receipts"][key] = dict(digest=digest, response=response)
        db.execute("REPLACE INTO vault VALUES(1,?)", (protect(encode(state)),))
        return response
