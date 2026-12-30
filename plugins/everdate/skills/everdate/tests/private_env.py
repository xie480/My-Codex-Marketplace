"""隔离测试密钥，不能继承用户私有执行环境的密钥路径。"""

import os
from unittest.mock import patch
from everdate import vault


def isolate(case, directory):
    """临时切换到独立密钥环境，测试结束还原进程变量。"""
    env = patch.dict(os.environ)
    env.start()
    case.addCleanup(env.stop)
    os.environ.pop(vault.KEY_ENV, None)
    if os.name != "nt":
        folder = directory / "secrets"
        folder.mkdir(mode=0o700)
        key = folder / "test.key"
        vault.create_key(key)
        os.environ[vault.KEY_ENV] = str(key)
