"""InterviewPilot 唯一 JSON 标准输入入口。"""
import json
import sqlite3
import sys

from vault import execute, Invalid
from workflow import handle, READS


def main():
    """接收一条 UTF-8 请求，失败返回非零状态且不回显私有内容。"""
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        request = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        result = execute(request, handle, READS)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (OSError, sqlite3.Error):
        message = "系统拒绝访问、库忙或无法解密，请核对账户与目录"
    except Invalid as exc:
        message = str(exc)
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError, IndexError):
        message = "请求字段或结构不符合协议"
    print(json.dumps(dict(error=message), ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
