"""单页布局模块。使用带保护间距的矩形包围盒和有界回溯搜索。"""

import math
from itertools import accumulate
from PIL import ImageFilter, ImageOps
from lettering import variants, style

from paint import layers, Unusable

SEARCH_LIMIT = 150_000
GRID = 12
SHORT_VERTICAL_MIN = 2
SHORT_VERTICAL_MAX = 6


def box(rect, canvas):
    """验证画幅内的半开矩形，返回坐标，非法区域直接报错。"""
    x, y, r, b = rect
    if not all(type(v) is int for v in rect) or not (
        0 <= x < r <= canvas[0] and 0 <= y < b <= canvas[1]
    ):
        raise ValueError(f"区域越界或格式错误 {rect}")
    return rect


def hits(a, b, g):
    """两包围盒间隙小于 g 时返回真。"""
    return not (
        a[2] + g <= b[0] or b[2] + g <= a[0] or a[3] + g <= b[1] or b[3] + g <= a[1]
    )


def detail_map(image):
    """从图像亮度边缘建立小型积分图，近似衡量候选区细节。"""
    side = 96
    gray = ImageOps.grayscale(image).resize((side, side)).filter(ImageFilter.FIND_EDGES)
    sums = [[0] * (side + 1)]
    for y in range(side):
        row = accumulate(gray.getpixel((x, y)) for x in range(side))
        sums.append([0] + [a + b for a, b in zip(row, sums[-1][1:])])

    def score(rect):
        """返回 rect 的平均边缘强度。"""
        x, y, r, b = [round(v * side / image.size[i % 2]) for i, v in enumerate(rect)]
        return (sums[b][r] - sums[b][x] - sums[y][r] + sums[y][x]) / max(
            1, (r - x) * (b - y)
        )

    return score


def bounds(rect, tail, s):
    """把显式尾尖及描边并入碰撞区域。"""
    if tail is None:
        return rect
    x, y, r, b = rect
    u, v = tail
    margin = s["stroke"] + 2
    if s["shape"] == "cloud" or (
        x - margin <= u <= r + margin and y - margin <= v <= b + margin
    ):
        raise ValueError("云形禁用尾巴，其他尾尖需在气泡外")
    return [
        min(x, u - margin),
        min(y, v - margin),
        max(r, u + margin),
        max(b, v + margin),
    ]


def axis_positions(length, extent, g, areas, axis, preferred):
    """沿当前轴采样网格、偏好中心和保护区两侧的合法临界位置及空隙中心。"""
    end = length - extent - g
    edges = {g, end}
    for area in areas:
        edges.update((area[axis] - extent - g, area[axis + 2] + g))
    valid = sorted(v for v in edges if g <= v <= end)
    points = set(valid)
    points.update((a + b) // 2 for a, b in zip(valid, valid[1:]))
    points.update(g + round((end - g) * i / GRID) for i in range(GRID + 1))
    if preferred:
        points.add(max(g, min(end, preferred[axis] - extent // 2)))
    return sorted(points)


def candidates(item, page, fonts, image, detail, index):
    """为单句生成位置和排版候选，指定坐标或列结构时锁定该约束。"""
    width, height = image.size
    g = page["margin"]
    s = style(width, page["style"] | item.get("style", {}))
    phone = page["phone"]
    scale = min(1, phone["width"] / width)
    display = s["size"] * scale
    if display < phone["min_size"]:
        raise ValueError(
            f"{item['id']} 手机显示字号 {display:.2f}px 低于 {phone['min_size']}px，原图字号至少 {math.ceil(phone['min_size'] / scale)}px"
        )
    for key in ("tail", "at", "prefer"):
        point = item.get(key)
        if point is not None and (
            len(point) != 2 or any(type(v) is not int for v in point)
        ):
            raise ValueError(f"{key} 需要两个整数坐标")
    tail = item.get("tail")
    anchor = item.get("at")
    preferred = item.get("prefer")
    failures = set()
    choices = []
    for layout in variants(item["text"], s, fonts, item.get("lines")):
        w, h = layout["w"], layout["h"]
        if w + 2 * g > width or h + 2 * g > height:
            failures.add("画幅不足")
            continue
        if anchor is not None:
            positions = [anchor]
        else:
            xs = axis_positions(width, w, g, page["protect"], 0, preferred)
            ys = axis_positions(height, h, g, page["protect"], 1, preferred)
            positions = ((x, y) for y in ys for x in xs)
        for x, y in positions:
            rect = [x, y, x + w, y + h]
            try:
                region = bounds(rect, tail, s)
            except ValueError as err:
                failures.add(str(err))
                continue
            if (
                region[0] < g
                or region[1] < g
                or region[2] > width - g
                or region[3] > height - g
            ):
                failures.add("越界或贴边")
                continue
            if any(hits(region, area, g) for area in page["protect"]):
                failures.add("保护区或间距冲突")
                continue
            cx, cy = x + w / 2, y + h / 2
            progress = index / max(1, len(page["bubbles"]) - 1)
            target = preferred or [
                width
                * (
                    0.83 - 0.66 * progress
                    if page["flow"] == "rtl"
                    else 0.17 + 0.66 * progress
                ),
                height * (0.13 + 0.57 * progress),
            ]
            distance = math.hypot((cx - target[0]) / width, (cy - target[1]) / height)
            cost = (
                layout["cost"]
                + detail(rect) * 0.09
                + distance * (12 if preferred else 4)
            )
            # 合法区内尽量再留呼吸空间，不因软评分改变硬间距。
            clearance = min(x, y, width - x - w, height - y - h)
            for left, top, right, bottom in page["protect"]:
                clearance = min(
                    clearance, max(left - x - w, x - right, top - y - h, y - bottom)
                )
            cost += 0.45 * max(0, 1 - clearance / (2 * g))
            if tail:
                cost += math.dist((cx, cy), tail) / width * 4
            choices.append(
                (
                    cost,
                    dict(
                        id=item["id"],
                        text=item["text"],
                        order=index + 1,
                        style=s,
                        tail=tail,
                        at=[x, y],
                        region=region,
                        layout=layout,
                    ),
                )
            )
    if not choices:
        raise ValueError(
            f"{item['id']} 无候选：{sorted(failures)}，检查列结构、坐标或画布空间"
        )
    return sorted(choices, key=lambda pair: pair[0])


def solve(page, fonts, image):
    """在给定页面、字体和底图上联合选位，返回有序气泡或报告冲突。"""
    g = page["margin"]
    if type(g) is not int or g < 3 or page["flow"] not in ("rtl", "ltr"):
        raise ValueError("margin 至少 3，flow 仅限 rtl/ltr")
    for area in page["protect"]:
        box(area, image.size)
    items = page["bubbles"]
    if not items or len({b["id"] for b in items}) != len(items):
        raise ValueError("需要有序台词和唯一 ID")
    detail = detail_map(image)
    menus = [
        candidates(item, page, fonts, image, detail, i) for i, item in enumerate(items)
    ]
    # 只有同时存在单列和多列候选的短句需要分阶段搜索。
    # 显式分列（包括回放快照）及原本就只能多列的气泡不参与竞争。
    single_menus = {}
    for i, (item, options) in enumerate(zip(items, menus)):
        visible = sum(not char.isspace() for char in item["text"])
        if (
            "lines" in item
            or options[0][1]["style"]["direction"] == "horizontal"
            or not SHORT_VERTICAL_MIN <= visible <= SHORT_VERTICAL_MAX
        ):
            continue
        singles = [pair for pair in options if len(pair[1]["layout"]["lines"]) == 1]
        if singles and len(singles) < len(options):
            single_menus[i] = singles
    # 后续最低代价用于剪枝，即使首选位置无解也可回到更早的气泡重新选位。
    lower = [0.0] * (len(items) + 1)
    for i in reversed(range(len(items))):
        lower[i] = lower[i + 1] + menus[i][0][0]
    best = None
    best_score = math.inf
    checks = 0
    reasons = set()
    verified = {}
    templates = {}

    def search(prev, score, remaining):
        """在剩余可分列句数 remaining 内按累计代价回溯，记录最优完整解。"""
        nonlocal best, best_score, checks
        i = len(prev)
        if i == len(items):
            best, best_score = prev, score
            return
        options = single_menus.get(i, menus[i]) if remaining == 0 else menus[i]
        for cost, c in options:
            if checks >= SEARCH_LIMIT or score + cost + lower[i + 1] >= best_score:
                break
            checks += 1
            x, y = c["at"]
            if any(hits(c["region"], p["region"], g) for p in prev):
                reasons.add(f"{c['id']} 与前序气泡间距冲突")
                continue
            if prev:
                p = prev[-1]
                px, py = p["at"]
                if y < py + g or (
                    y < py + p["layout"]["h"] + g
                    and (px - x if page["flow"] == "rtl" else x - px) < g
                ):
                    reasons.add(f"{c['id']} 阅读顺序冲突")
                    continue
            # 所有图层包围盒严格分离，单个位置的结果与搜索前缀无关。
            key = id(c)
            if key not in verified:
                try:
                    layers(image, c, fonts, templates)
                    verified[key] = True
                except Unusable as err:
                    reasons.add(str(err))
                    verified[key] = False
            if verified[key]:
                split = i in single_menus and len(c["layout"]["lines"]) > 1
                search(prev + [c], score + cost, remaining - int(split))

    # 先遍历整页单列方案，再逐句放宽；候选预算耗尽时不得假定单列无解。
    for allowed in range(len(single_menus) + 1):
        search([], 0, allowed)
        if best is not None or checks >= SEARCH_LIMIT:
            break
    if best is None:
        if checks >= SEARCH_LIMIT:
            reasons.add("候选搜索达到预算，请补充位置偏好或明确分列")
        raise ValueError("；".join(sorted(reasons)))
    return best
