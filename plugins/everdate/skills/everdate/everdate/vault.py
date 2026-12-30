"""私有存储层，认证整个数据库映像或授权记录，磁盘只接触密文。"""

import ctypes
import os
import secrets
import stat
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = Path(__file__).resolve().parents[1]
MAGIC = b"EverDate\x01"
DATABASE = b"database"
OAUTH = b"oauth"
KEY_ENV = "EVERDATE_KEY_FILE"
KEY_SIZE = 32
NONCE_SIZE = 12
TAG_SIZE = 16
LOCK_TIMEOUT = 10
POLL_SECONDS = 0.05
NO_UI = 1


def private(path):
    """解析包外绝对路径，拒绝指向项目的链接。"""
    p = Path(path)
    if not p.is_absolute() or p.is_symlink():
        raise ValueError("EverDate 需要包外绝对路径")
    p = p.resolve()
    if p.is_relative_to(ROOT):
        raise ValueError("EverDate 私有文件不得在项目内")
    return p


class Blob(ctypes.Structure):
    """Windows DPAPI 的 DATA_BLOB，保存字节数和缓冲区指针。"""

    _fields_ = [("size", ctypes.c_uint32), ("data", ctypes.c_void_p)]


def dpapi(data, *, protect):
    """以 Windows 当前用户保护或解封密钥，失败时禁止切换模式。"""
    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    call = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    buf = ctypes.create_string_buffer(data)
    source = Blob(len(data), ctypes.addressof(buf))
    result = Blob()
    if not call(
        ctypes.byref(source), None, None, None, None, NO_UI, ctypes.byref(result)
    ):
        raise ValueError("EverDate 当前用户无法保护或解封密钥")
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        kernel.LocalFree(ctypes.c_void_p(result.data))


def check_directory(directory):
    """POSIX 密钥目录限当前用户独占，拒绝可由其他用户替换的路径。"""
    info = directory.stat()
    if os.name != "nt" and (info.st_uid != os.geteuid() or info.st_mode & 0o077):
        raise ValueError("EverDate 密钥目录须归当前用户所有且权限为 700")


def create_key(path):
    """独占创建随机密钥，Windows 再由当前账户保护，绝不输出密钥。"""
    target = private(path)
    check_directory(target.parent)
    key = AESGCM.generate_key(bit_length=256)
    data = dpapi(key, protect=True) if os.name == "nt" else key
    with os.fdopen(
        os.open(
            target,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0),
            0o600,
        ),
        "wb",
    ) as out:
        out.write(data)


def external_key(target):
    """读取单独目录中的显式密钥，限制路径、所有者、权限与文件类型。"""
    if KEY_ENV not in os.environ:
        if os.name == "nt":
            return None
        raise ValueError("EverDate 此环境必须设置 EVERDATE_KEY_FILE")
    path = private(os.environ[KEY_ENV])
    if path.parent == target.parent or path == target:
        raise ValueError("EverDate 密钥必须存放在独立目录")
    check_directory(path.parent)
    with path.open("rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("EverDate 密钥须为独立普通文件")
        if os.name != "nt" and (info.st_uid != os.geteuid() or info.st_mode & 0o077):
            raise ValueError("EverDate 密钥须归当前用户所有且权限为 600 或 400")
        data = source.read(4096)
    key = dpapi(data, protect=False) if os.name == "nt" else data
    if len(key) != KEY_SIZE:
        raise ValueError("EverDate 密钥长度无效")
    return key


def seal(data, purpose, key):
    """使用随机 nonce 及用途绑定加密，默认密钥以 DPAPI 封装在头部。"""
    wrapped = b""
    if key is None:
        key = AESGCM.generate_key(bit_length=256)
        wrapped = dpapi(key, protect=True)
    header = MAGIC + len(wrapped).to_bytes(2, "big") + wrapped
    nonce = secrets.token_bytes(NONCE_SIZE)
    return header + nonce + AESGCM(key).encrypt(nonce, data, header + purpose)


def unseal(data, purpose, key):
    """先验证版本、密钥模式与认证标签，失败时拒绝任何明文回退。"""
    if not data.startswith(MAGIC):
        raise ValueError("EverDate 拒绝旧明文、空文件或未知版本，请保留原件")
    offset = len(MAGIC) + 2
    size = int.from_bytes(data[len(MAGIC) : offset], "big")
    end = offset + size
    if (key is None) != bool(size) or len(data) < end + NONCE_SIZE + TAG_SIZE:
        raise ValueError("EverDate 密钥模式不符或密文不完整")
    if size:
        key = dpapi(data[offset:end], protect=False)
    nonce = data[end : end + NONCE_SIZE]
    try:
        return AESGCM(key).decrypt(
            nonce, data[end + NONCE_SIZE :], data[:end] + purpose
        )
    except InvalidTag as err:
        raise ValueError("EverDate 认证失败，密钥错误或数据损坏") from err


@contextmanager
def exclusive(path):
    """对固定旁路文件加进程锁，避免原子替换数据库后丢失互斥。"""
    lock = private(str(path) + ".lock")
    with lock.open("a+b") as handle:
        handle.seek(0)
        deadline = time.monotonic() + LOCK_TIMEOUT
        while True:
            try:
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except (BlockingIOError, PermissionError) as err:
                if time.monotonic() >= deadline:
                    raise TimeoutError("EverDate 私有库正在使用") from err
                time.sleep(POLL_SECONDS)
        yield


def replace(path, data):
    """同目录落盘并原子替换密文，提交失败时保留原文件。"""
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".everdate-")
    tmp = Path(name)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
