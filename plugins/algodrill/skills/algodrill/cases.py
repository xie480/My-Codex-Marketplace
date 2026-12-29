"""固定种子生成可由构造直接求解的边界和规模用例。"""

import itertools
import math
import random
import statistics


def extra(key, kind):
    """按题号与规模返回输入和独立计算的预期结果。"""
    i = int(key)
    large = kind == "scale"
    varied = kind == "random"
    rng = random.Random(i + {"edge": 0, "scale": 10000, "random": 20000}[kind])
    n = rng.randint(15, 80) if varied else 2048 if large else 9
    if i in (5, 31, 75):
        n = min(n, {5: 999, 31: 100, 75: 300}[i])
    x = rng.randint(2, 8)
    a = [rng.randint(1, 99) for _ in range(n)]

    def line(seq):
        """将序列序列化为一行。"""
        return " ".join(map(str, seq))

    def case(inp, out):
        """补齐 ACM 行尾。"""
        return dict(input=str(inp) + "\n", output=str(out) + "\n")

    def array(values, out, suffix="", header=""):
        """编码有长度前缀的数组及附加参数。"""
        return case(f"{len(values)}{header}\n{line(values)}{suffix}", out)

    # 随机小规模序列可以枚举全部区间，用作不同于 Java 解法的独立基准。
    if varied and i in (3, 5, 32):
        s = "".join(rng.choices("()" if i == 32 else "abcde", k=n))
        pieces = [s[start:r] for start in range(n) for r in range(start + 1, n + 1)]
        if i == 3:
            return case(s, max(len(t) for t in pieces if len(set(t)) == len(t)))
        if i == 5:
            return case(s, max((t for t in pieces if t == t[::-1]), key=len))

        def paired(t):
            """反复约去相邻括号，判断片段能否完全匹配。"""
            while "()" in t:
                t = t.replace("()", "")
            return not t

        return case(s, max((len(t) for t in pieces if paired(t)), default=0))
    if varied and i in (53, 560, 152):
        nums = [rng.randint(-2, 2) for _ in range(min(n, 20))]
        parts = [
            nums[start:r]
            for start in range(len(nums))
            for r in range(start + 1, len(nums) + 1)
        ]
        if i == 560:
            return array(nums, sum(sum(t) == x for t in parts), f"\n{x}")
        return array(nums, max((math.prod if i == 152 else sum)(t) for t in parts))
    if varied and i == 11:
        return array(
            a, max((j - k) * min(a[k], a[j]) for j in range(n) for k in range(j))
        )
    if varied and i == 42:
        return array(a, sum(min(max(a[: j + 1]), max(a[j:])) - a[j] for j in range(n)))
    if varied and i == 84:
        return array(
            a, max((j - k) * min(a[k:j]) for j in range(1, n + 1) for k in range(j))
        )
    if varied and i == 121:
        return array(a, max(a[j] - a[k] for j in range(n) for k in range(j + 1)))
    if varied and i == 739:
        temp = [30 + v % 70 for v in a]
        return array(
            temp,
            line(
                next((j - k for j in range(k + 1, n) if temp[j] > v), 0)
                for k, v in enumerate(temp)
            ),
        )
    if i == 1:
        return array(a + [0, -x], f"{n} {n + 1}", f"\n{-x}")
    if i == 2:
        return array([9] * min(n, 100), line([0] * min(n, 100) + [1]), "\n1\n1")
    if i == 3:
        return case("ab" * n + "c", 3)
    if i == 4:
        return case(f"{n} 1\n{line(sorted(a))}\n{x}", statistics.median(a + [x]))
    if i == 5:
        return case("a" * n + "b", "a" * n)
    if i == 11:
        return array([x] * n, (n - 1) * x)
    if i == 15:
        return array([0] * n, "0 0 0")
    if i == 17:
        s = "".join(rng.choices("79", k=3)) if varied else "7979" if large else "97"
        return case(
            s,
            "\n".join(
                map(
                    "".join,
                    itertools.product(*["pqrs" if c == "7" else "wxyz" for c in s]),
                )
            ),
        )
    if i == 19:
        return array(a, line(a[1:]), header=f" {n}")
    if i == 20:
        return case("[" * n + "]" * n, "true")
    if i == 21:
        return array(sorted(a), line(sorted(a + [x])), f"\n1\n{x}")
    if i == 22:
        k = rng.randint(6, 7) if varied else 8 if large else 5

        def valid(s):
            """括号余额不能为负且结束归零。"""
            b = 0
            for c in s:
                b += 1 if c == "(" else -1
                if b < 0:
                    return False
            return b == 0

        return case(
            k,
            "\n".join(
                "".join(s) for s in itertools.product("()", repeat=2 * k) if valid(s)
            ),
        )
    if i == 23:
        return case(str(n) + "\n" + "\n".join(f"1 {v}" for v in a), line(sorted(a)))
    if i in (24, 25):
        k = 2 if i == 24 else x
        return array(
            a,
            line(
                v
                for j in range(0, n, k)
                for v in (a[j : j + k][::-1] if j + k <= n else a[j:])
            ),
            header="" if i == 24 else f" {k}",
        )
    if i == 31:
        return array(sorted(a, reverse=True), line(sorted(a)))
    if i == 32:
        return case(")" + "()" * n, 2 * n)
    if i in (33, 153):
        return array(
            list(range(x, n)) + list(range(x)),
            n - x if i == 33 else 0,
            "\n0" if i == 33 else "",
        )
    if i == 34:
        return array([x] * n, f"0 {n - 1}", f"\n{x}")
    if i == 35:
        return array(range(n), n, f"\n{n + 1}")
    if i == 39:
        k = 2 * rng.randint(7, 18) if varied else 40 if large else 10
        return array(
            [2, 3],
            "\n".join(
                line([2] * ((k - 3 * j) // 2) + [3] * j)
                for j in range(0, k // 3 + 1, 2)
            ),
            header=f" {k}",
        )
    if i == 41:
        return array(range(n, 0, -1), n + 1)
    if i == 42:
        return array([x] + [0] * n + [x], x * n)
    if i in (45, 55):
        return array([1] * n, n - 1 if i == 45 else "true")
    if i in (46, 78):
        v = rng.sample(range(20), (7 if i == 46 else 12) if large else 3)
        rows = (
            itertools.permutations(v)
            if i == 46
            else itertools.chain.from_iterable(
                itertools.combinations(v, k) for k in range(len(v) + 1)
            )
        )
        return array(v, "\n".join(map(line, rows)))
    if i in (48, 54, 64, 73, 74, 240, 994):
        m = rng.randint(5, 17) if varied else 40 if large else 3
        row = line([x if i != 994 else 1] * m)
        matrix = "\n".join([row] * m)
        header = f"{m} {m}\n"
        if i == 48:
            return case(f"{m}\n" + matrix, matrix)
        if i == 54:
            return case(header + matrix, line([x] * m * m))
        if i == 64:
            return case(header + matrix, (2 * m - 1) * x)
        if i == 73:
            return case(
                header + matrix.replace(str(x), "0", 1),
                line([0] * m)
                + "\n"
                + "\n".join(["0 " + line([x] * (m - 1))] * (m - 1)),
            )
        if i == 994:
            return case(header + "2" + matrix[1:], 2 * m - 2)
        return case(
            header
            + "\n".join(line(range(j * m, j * m + m)) for j in range(m))
            + f"\n{m * m}",
            "false",
        )
    if i == 49:
        return array(["ab", "ba"] * n, line(["ba", "ab"] * n))
    if i == 51:
        k = rng.randint(6, 7) if varied else 8 if large else 3
        return case(
            k,
            "\n".join(
                line("." * j + "Q" + "." * (k - 1 - j) for j in perm)
                for perm in itertools.permutations(range(k))
                if all(
                    len({j + sign * r for r, j in enumerate(perm)}) == k
                    for sign in (-1, 1)
                )
            ),
        )
    if i == 53:
        return array([-v for v in a], -min(a))
    if i == 56:
        return case(
            str(n) + "\n" + "\n".join(f"{j} {j + x}" for j in range(n)),
            f"0 {n - 1 + x}",
        )
    if i == 62:
        return case(f"2 {min(n, 100)}", min(n, 100))
    if i == 70:
        k = rng.randint(13, 39) if varied else 44 if large else 12
        return case(k, sum(math.comb(k - j, j) for j in range(k // 2 + 1)))
    if i in (72, 1143):
        k = min(500, n)
        return case("a" * k + "\n" + "b" * k, k if i == 72 else 0)
    if i == 75:
        v = [j % 3 for j in a]
        return array(v, line(sorted(v)))
    if i == 76:
        return case("b" * n + "ca\nac", "ca")
    if i == 79:
        m = rng.randint(3, 5) if varied else 6 if large else 2
        return case(f"{m} {m}\n" + ("A" * m + "\n") * m + "A" * m, "true")
    if i == 84:
        return array([x] * n, n * x)
    if i in (94, 98, 101, 102, 104, 105, 108, 114, 124, 199, 226, 230, 236, 437, 543):
        h = rng.randint(4, 8) if varied else 10 if large else 3
        n = 2**h - 1

        def tree(left, r):
            """返回完整搜索树的前序和分层序列。"""
            if left == r:
                return [], []
            mid = (left + r) // 2
            u, a = tree(left, mid)
            v, b = tree(mid + 1, r)
            return [mid] + u + v, [[mid]] + [x + y for x, y in zip(a, b)]

        pre, levels = tree(1, n + 1)
        bfs = line(sum(levels, []))
        order = line(range(1, n + 1))
        if i == 105:
            return case(f"{n}\n{line(pre)}\n{order}", bfs)
        if i == 108:
            return case(f"{n}\n{order}", bfs)
        if i in (124, 437):
            return array(
                [1] * n, 2 * h - 1 if i == 124 else n, "\n1" if i == 437 else ""
            )
        out = {
            94: order,
            98: "true",
            101: "false",
            102: "\n".join(map(line, levels)),
            104: h,
            114: line(pre),
            199: line(r[-1] for r in levels),
            226: line(sum([r[::-1] for r in levels], [])),
            230: n,
            236: pre[0],
            543: 2 * h - 2,
        }
        return case(f"{n}\n{bfs}" + {230: f"\n{n}", 236: f"\n1 {n}"}.get(i, ""), out[i])
    if i == 118:
        k = rng.randint(10, 24) if varied else 30 if large else x
        return case(
            k, "\n".join(line(math.comb(j, b) for b in range(j + 1)) for j in range(k))
        )
    if i == 121:
        return array(sorted(a, reverse=True), 0)
    if i == 128:
        return array(
            a + list(range(1, n + 1)),
            n
            if large
            else max(
                len(list(g))
                for _, g in itertools.groupby(
                    enumerate(sorted(set(a + list(range(1, n + 1))))),
                    lambda z: z[1] - z[0],
                )
            ),
        )
    if i == 131:
        s = (
            "".join(rng.sample("abcdefghijklmnopqrstuvwxyz", 10))
            if varied
            else "abcdefghijklmnop"
            if large
            else "xyz"
        )
        return case(s, line(s))
    if i == 136:
        v = rng.sample(range(1, 30000), n)
        return array(v + v + [0], 0)
    if i == 138:
        rows = "\n".join(f"{v} {j}" for j, v in enumerate(a))
        return case(f"{n}\n{rows}", rows)
    if i == 139:
        return case("a" * min(n, 300) + "b\n2\na aa", "false")
    if i in (141, 142):
        return array(a, "true" if i == 141 else a[x], header=f" {x}")
    if i in (146, 155, 208, 295):
        ops = {
            146: [f"put 1 {x}", "get 1"],
            155: [f"push {x}", "getMin", "pop"],
            208: ["insert abc", "startsWith a"],
            295: [f"addNum {x}", "findMedian"],
        }[i]
        return case(
            ("1 " if i == 146 else "") + str(n * len(ops)) + "\n" + "\n".join(ops * n),
            "\n".join(["true" if i == 208 else str(x)] * n),
        )
    if i == 148:
        return array(a, line(sorted(a)))
    if i == 152:
        return array([-1] * n, 1)
    if i == 160:
        return case(f"{n} {n}\n{line(a)}\n{line(a)}\n0 0", line(a))
    if i == 169:
        return array(a + [x] * (n + 1), x)
    if i == 189:
        return array(a, line(a[-x:] + a[:-x]), header=f" {n + x}")
    if i == 198:
        return array([x] * min(n, 100), x * ((min(n, 100) + 1) // 2))
    if i == 200:
        m = 2 * rng.randint(5, 23) if varied else 100 if large else 4
        return case(
            f"{m} {m}\n" + "\n".join(["10" * (m // 2), "01" * (m // 2)] * (m // 2)),
            m * m // 2,
        )
    if i == 206:
        return array(a, line(reversed(a)))
    if i == 207:
        return case(
            f"{n} {n}\n" + "\n".join(f"{j} {(j + 1) % n}" for j in range(n)), "false"
        )
    if i == 215:
        return array(a, sorted(a)[-x], header=f" {x}")
    if i == 234:
        return array(a + a[::-1], "true")
    if i == 238:
        return array([0] * n, line([0] * n))
    if i == 239:
        return array(
            a, line(max(a[j : j + x]) for j in range(n - x + 1)), header=f" {x}"
        )
    if i == 279:
        return case(n * n if varied else 10000 if large else 9, 1)
    if i == 283:
        return array(a + [0] + a, line(a + a + [0]))
    if i == 287:
        return array(list(range(1, n)) + [x], x)
    if i == 300:
        return array(sorted(a), len(set(a)))
    if i == 322:
        return array(
            [2, 4], -1, header=f" {2 * n + 1 if varied else 9999 if large else 7}"
        )
    if i == 347:
        return array(a + [0] * (n + 1), 0, header=" 1")
    if i == 394:
        return case(f"{min(n, 300)}[2[ab]]", "abab" * min(n, 300))
    if i == 416:
        return array(a[:100] + a[:100], "true")
    if i == 438:
        return case("ab" * n + "\nba", line(range(2 * n - 1)))
    if i == 560:
        return array([0] * n, n * (n + 1) // 2, "\n0")
    if i == 739:
        return array([x + 30] * n, line([0] * n))
    if i == 763:
        return case("a" * min(400, n) + "b", f"{min(400, n)} 1")
    raise KeyError(i)
