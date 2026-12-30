"""Windows 当前用户私库：仅在内存打开 SQLite，磁盘只写 DPAPI 密文。"""
import ctypes
import hashlib
import os
import sqlite3
import struct
import tempfile
from contextlib import closing, contextmanager
from ctypes import wintypes

MAGIC = b"GiftMuse-DPAPI-v1\0"
LENGTH = struct.Struct('<I')
CRYPTPROTECT_UI_FORBIDDEN = 1
DIGEST_SIZE = hashlib.sha256().digest_size


class VaultError(Exception):
    """私库格式或系统加解密错误，仅包含可公开诊断。"""


class DataBlob(ctypes.Structure):
    """映射 Windows DATA_BLOB 的长度和二进制缓冲区。"""

    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]


def transform(data, *, protect):
    """使用当前账户保护或解开字节串，系统拒绝时抛出 VaultError。"""
    if len(data) > 0xFFFFFFFF:
        raise VaultError("私库超出 DPAPI 单次处理范围")
    crypt = ctypes.WinDLL("crypt32.dll")
    release = ctypes.WinDLL("kernel32.dll").LocalFree
    release.argtypes = [ctypes.c_void_p]
    release.restype = ctypes.c_void_p
    operation = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    pointer = ctypes.POINTER(DataBlob)
    operation.argtypes = [
        pointer, ctypes.c_void_p, pointer, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, pointer,
    ]
    operation.restype = wintypes.BOOL
    buffer = ctypes.create_string_buffer(data)
    source = DataBlob(len(data), ctypes.addressof(buffer))
    result = DataBlob()
    try:
        # 不使用 LOCAL_MACHINE，禁止在后台弹出系统交互窗口。
        if not operation(ctypes.byref(source), None, None, None, None,
                         CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(result)):
            raise VaultError("DPAPI 操作失败，请核对 Windows 账户和私库完整性")
        return ctypes.string_at(result.data, result.size)
    finally:
        ctypes.memset(source.data, 0, source.size)
        if result.data:
            ctypes.memset(result.data, 0, result.size)
            release(result.data)


def restore(raw):
    """识别版本并验证受保护的快照摘要，拒绝明文、损坏或其他用途的数据。"""
    if raw.startswith(b"SQLite format 3\0"):
        raise VaultError("拒绝旧版明文 SQLite，请保留原文件并另选新路径")
    if not raw.startswith(MAGIC):
        raise VaultError("私库为空、损坏或版本不支持")
    offset = len(MAGIC) + LENGTH.size
    if len(raw) <= offset or LENGTH.unpack_from(raw, len(MAGIC))[0] != len(raw) - offset:
        raise VaultError("私库长度不匹配")
    payload = transform(raw[offset:], protect=False)
    header = len(MAGIC) + DIGEST_SIZE
    snapshot = payload[header:]
    if not snapshot or payload[:header] != MAGIC + hashlib.sha256(snapshot).digest():
        raise VaultError("私库内容完整性检查失败")
    return snapshot


def persist(path, snapshot):
    """在同目录完成加密写入后原子替换，失败只清理本次临时密文。"""
    payload = MAGIC + hashlib.sha256(snapshot).digest() + snapshot
    sealed = transform(payload, protect=True)
    pending = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with pending:
            pending.write(MAGIC + LENGTH.pack(len(sealed)) + sealed)
            pending.flush()
            os.fsync(pending.fileno())
        os.replace(pending.name, path)
    except OSError:
        os.unlink(pending.name)
        raise


@contextmanager
def vault(path, writing):
    """锁住独立旁文件以串行化读改写，提供内存连接，仅成功新增时保存。"""
    if os.name != "nt" or not hasattr(sqlite3.Connection, "serialize"):
        raise VaultError("需要 Windows DPAPI 和支持 SQLite 序列化的 Python 3.11+")
    import msvcrt

    # 库文件会被替换，锁必须放在路径稳定、无业务内容的独立文件上。
    with path.with_name(path.name + ".lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("PRAGMA temp_store=MEMORY")
            try:
                raw = path.read_bytes()
            except FileNotFoundError:
                if not writing:
                    raise VaultError("私库不存在") from None
            else:
                db.deserialize(restore(raw))
                if db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise VaultError("私库数据结构损坏")
            with db:
                yield db
            if writing and db.total_changes:
                persist(path, db.serialize())
