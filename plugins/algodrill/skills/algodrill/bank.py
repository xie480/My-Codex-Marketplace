"""版本化的本地题库与多解比较规则。"""

import json
import math
from collections import Counter, deque
from pathlib import Path

BASE = Path(__file__).resolve().parent
BANK = json.loads((BASE / "bank.json").read_text("utf8"))
VERSION = "1.0"


def balanced(tokens, values):
    """按层序解析 tokens，核对中序 values 与每层高度差。"""
    if not values:
        return not tokens
    children = [[None, None] for _ in tokens]
    queue = deque([0])
    for i, v in enumerate(tokens[1:], 1):
        parent = queue[0]
        children[parent][(i - 1) % 2] = i if v != "null" else None
        if i % 2 == 0:
            queue.popleft()
        if v != "null":
            queue.append(i)
    order = []

    def height(i):
        """返回结点 i 的高度，不平衡则拒绝。"""
        if i is None:
            return 0
        left = height(children[i][0])
        order.append(int(tokens[i]))
        r = height(children[i][1])
        if abs(left - r) > 1:
            raise ValueError()
        return 1 + max(left, r)

    height(0)
    return order == values


def check(key, case, out):
    """按题号验证实际输出，格式错误视为答案错误。"""
    i = int(key)
    expected = case["output"]
    inp = case["input"].split()
    a, b = expected.split(), out.split()
    try:
        if i == 1:
            x, y = map(int, b)
            return (
                x != y
                and min(x, y) >= 0
                and max(x, y) < int(inp[0])
                and int(inp[x + 1]) + int(inp[y + 1]) == int(inp[-1])
            )
        if i in (4, 295):
            return len(a) == len(b) and all(
                math.isclose(float(x), float(y), abs_tol=1e-6, rel_tol=0)
                for x, y in zip(a, b)
            )
        if i in (5, 76):
            s = out.strip()
            if not expected.strip():
                return not s
            return (
                len(s) == len(expected.strip())
                and s in case["input"].splitlines()[0]
                and (s == s[::-1] if i == 5 else Counter(inp[1]) <= Counter(s))
            )
        if i == 347:
            k = int(inp[1])
            h = Counter(map(int, inp[2:]))
            return len(b) == len(set(map(int, b))) == k and sum(
                h[int(x)] for x in b
            ) == sum(v for _, v in h.most_common(k))
        if i == 108:
            return balanced(b, list(map(int, inp[1:])))
        if i in (15, 17, 22, 39, 46, 49, 51, 78, 131):

            def groups(text):
                """保留答案重数，仅消除题意允许的顺序差异。"""
                return Counter(
                    tuple(sorted(row.split()) if i in (15, 39, 49, 78) else row.split())
                    for row in text.splitlines()
                    if row.strip() or i == 78
                )

            return groups(expected) == groups(out)
        if i in (48, 56, 73, 102, 118, 138):
            return [r.split() for r in expected.splitlines() if r.strip()] == [
                r.split() for r in out.splitlines() if r.strip()
            ]
        return a == b
    except (ValueError, IndexError, RecursionError, OverflowError):
        return False
