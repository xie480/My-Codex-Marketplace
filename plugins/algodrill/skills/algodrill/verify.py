"""逐题编译参考解及仅能复现样例的错误程序。"""

import json
import sys
from functools import partial

from bank import BANK, BASE, check
from judge import judge


def verify(key):
    """用同一判题入口核对题号 key 的正反程序。"""
    cases = BANK[key]["cases"]
    source = (BASE / "answers" / key / "Main.java").read_text("utf8")
    wrong = (
        "public class Main { public static void main(String[] args){ System.out.print("
        + json.dumps(cases[0]["output"])
        + "); } }"
    )
    for code, expected in [(source, "AC"), (wrong, "WA")]:
        r = judge(code, cases, partial(check, key), trusted=True)
        if r["verdict"] != expected:
            print(
                key,
                expected,
                r["verdict"],
                r["passed"],
                repr(r["stdout"][:100]),
                r["stderr"][:200],
                flush=True,
            )
            return False
    print(key, "PASS", len(cases), flush=True)
    return True


if __name__ == "__main__":
    keys = sys.argv[1:] or list(BANK)
    results = [verify(key) for key in keys]
    print(sum(results), len(results))
    sys.exit(not all(results))
