"""漫字排版模块。按实际墨迹测量，保留原文与显示字形的映射。"""

import re
from itertools import accumulate
import math
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont, ImageColor

SCALE = 3
VERTICAL = str.maketrans(
    "，。！？：；、（）《》「」『』【】…—“”‘’",
    "︐︒︕︖︓︔︑︵︶︽︾﹁﹂﹃﹄︻︼︙︱﹃﹄﹁﹂",
)
OPEN = "（《「『【“‘([{〈"
CLOSE = "，。！？：；、）》」』】”’)]},.!?:;〉…"
TOKEN = re.compile(r"[0-9]+(?:[.:/][0-9]+)*|[A-Za-z]+|…+|—+|\.{2,}|.")
PRESETS = {
    "dialog": {},
    "hand": dict(shape="hand", wave=0.023),
    "dark": dict(fill="#27303b", alpha=235, ink="#ffffff", border="#151921"),
    "whisper": dict(wave=0.035, border="#655d6b"),
    "thought": dict(shape="cloud"),
    "burst": dict(shape="burst", bold=1),
    "caption": dict(shape="box"),
}


def digest(path):
    """返回文件 path 的 SHA-256，用于锁定素材和字体。"""
    return sha256(Path(path).read_bytes()).hexdigest()


@lru_cache(maxsize=32)
def coverage(path, fingerprint):
    """按字体路径及摘要缓存首个字面的 Unicode 覆盖集。"""
    with TTFont(path, fontNumber=0, lazy=True) as font:
        return set(font.getBestCmap())


@lru_cache(maxsize=64)
def face(path, size, fingerprint, weight):
    """用文件、像素字号及摘要取得固定 BASIC 渲染器。"""
    font = ImageFont.truetype(path, size * SCALE, layout_engine=ImageFont.Layout.BASIC)
    with TTFont(path, fontNumber=0, lazy=True) as meta:
        axes = meta["fvar"].axes if "fvar" in meta else []
        if any(axis.axisTag == "wght" for axis in axes):
            values = []
            for axis in axes:
                value = axis.defaultValue
                if axis.axisTag == "wght":
                    value = (
                        weight
                        if weight is not None
                        else min(axis.maxValue, max(400, axis.minValue))
                    )
                    if not axis.minValue <= value <= axis.maxValue:
                        raise ValueError("字重超出字体支持范围")
                values.append(int(value))
            font.set_variation_by_axes(values)
        elif weight is not None and meta["OS/2"].usWeightClass != weight:
            raise ValueError("静态字体与指定字重不符")
    return font


def style(width, options):
    """合并画幅比例、预设和显式属性，拒绝未知样式。"""
    size = options.get("size", round(width * 0.03))
    base = dict(
        preset="dialog",
        shape="round",
        fill="#ffffff",
        ink="#161522",
        border="#23212e",
        alpha=255,
        size=size,
        pad=math.ceil(size * 0.68),
        stroke=max(1, round(size * 0.065)),
        gap=round(size * 0.08),
        leading=round(size * 0.36),
        wave=0.014,
        bold=0,
        weight=None,
        direction="rtl",
    )
    if options.get("weight") is not None and type(options["weight"]) is not int:
        raise ValueError("字重必须为整数")
    if options.keys() - base.keys():
        raise ValueError(f"未知样式字段 {options.keys() - base.keys()}")
    s = base | PRESETS[options.get("preset", "dialog")] | options
    for key in ("fill", "ink", "border"):
        if len(ImageColor.getrgb(s[key])) != 3:
            raise ValueError("请分开指定 RGB 和 alpha")
    for key in ("size", "pad", "stroke", "gap", "leading", "bold", "alpha"):
        if type(s[key]) is not int or s[key] < 0:
            raise ValueError(f"无效样式 {key}")
    if not (
        1 <= size <= width
        and s["bold"] <= size // 5
        and 0 < s["stroke"] < s["pad"]
        and s["alpha"] <= 255
        and 0 <= s["wave"] <= 0.05
        and s["direction"] in ("rtl", "ltr", "horizontal")
        and s["shape"] in ("round", "cloud", "burst", "box", "hand")
    ):
        raise ValueError("字号、边距、轮廓或方向无效")
    return s


def glyph(token, s, fonts):
    """测量原文 token 在样式 s 下的墨迹，返回字体索引、方向和尺寸。"""
    vertical = s["direction"] != "horizontal"
    display = token.translate(VERTICAL) if vertical else token
    rotate = vertical and token.isascii() and not (token.isdigit() and len(token) <= 2)
    for i, (path, h) in enumerate(fonts):
        if all(ord(c) in coverage(path, h) for c in display):
            break
    else:
        raise ValueError(f"字体缺字 {token!r} ({display!r})")
    font = face(path, s["size"], h, s["weight"])
    stack = vertical and token[0] in "…—"
    unit = display[0] if stack else display
    x, y, r, b = font.getbbox(unit, stroke_width=s["bold"] * SCALE)
    w = max(r - x, math.ceil(font.getlength(unit)))
    height = b - y
    if stack:
        height = max(height, s["size"] * SCALE) * len(token)
    if rotate:
        w, height = height, w
    return dict(
        raw=token,
        display=display,
        font=i,
        rotate=rotate,
        stack=stack,
        w=math.ceil(w / SCALE),
        h=math.ceil(height / SCALE),
    )


# 常见数量补语和口语短语只参与评分，用户显式分列仍优先。
PHRASES = (
    "一点",
    "一下",
    "一些",
    "一起",
    "一个",
    "已经",
    "怎么",
    "可以",
    "不要",
    "什么",
    "真的",
    "因为",
    "所以",
    "时候",
    "今天",
    "明天",
    "现在",
    "等等",
    "好像",
    "没事",
    "这里",
    "那里",
    "知道",
    "喜欢",
    "还是",
    "一定",
    "我们",
    "你们",
    "他们",
    "没有",
    "只是",
    "不是",
    "再见",
    "谢谢",
    "请问",
)


def groupings(groups, requested):
    """按禁则组生成双向贪心分列，显式词组计数必须恰好覆盖全部原文。"""
    if requested is not None:
        if not requested or any(type(n) is not int or n < 1 for n in requested):
            raise ValueError("lines 必须是正整数数组")
        lines = []
        line = []
        for group in groups:
            line.extend(group)
            if len(lines) >= len(requested) or len(line) > requested[len(lines)]:
                raise ValueError("lines 与台词长度或标点禁则冲突")
            if len(line) == requested[len(lines)]:
                lines.append(line)
                line = []
        if line or len(lines) != len(requested):
            raise ValueError("lines 没有完整覆盖原文")
        yield lines
        return
    lengths = [sum(c["length"] for c in group) for group in groups]
    longest = max(lengths)
    seen = set()
    for backward in (False, True):
        order = list(zip(groups, lengths))
        if backward:
            order.reverse()
        limits = {max(longest, n) for n in accumulate(length for _, length in order)}
        for limit in sorted(limits, reverse=True):
            lines = [[]]
            used = 0
            for group, length in order:
                if used + length > limit:
                    lines.append([])
                    used = 0
                lines[-1].extend(reversed(group) if backward else group)
                used += length
            if backward:
                lines = [line[::-1] for line in reversed(lines)]
            key = tuple(map(len, lines))
            if key not in seen:
                seen.add(key)
                yield lines


def variants(text, s, fonts, requested=None):
    """按原文、样式和字体枚举各行宽上限的禁则合法分行，返回尺寸和惩罚。"""
    if not text.strip() or any(ord(c) < 32 for c in text):
        raise ValueError("请提供非空单段原文，不支持控制字符或硬换行")
    vertical = s["direction"] != "horizontal"
    cells = [glyph(t, s, fonts) for t in TOKEN.findall(text)]
    groups = []
    for cell in cells:
        raw = cell["raw"]
        if groups and (raw[0] in CLOSE or groups[-1][-1]["raw"][-1] in OPEN):
            groups[-1].append(cell)
        else:
            groups.append([cell])
        cell["length"] = (
            max(s["size"] if vertical else 1, cell["h" if vertical else "w"]) + s["gap"]
        )
    for lines in groupings(groups, requested):
        used = [sum(c["length"] for c in line) for line in lines]
        cross = max(s["size"], max(c["w" if vertical else "h"] for c in cells))
        span = max(used) - s["gap"]
        extent = len(lines) * cross + (len(lines) - 1) * s["leading"]
        width, height = (extent, span) if vertical else (span, extent)
        placed = []
        for i, line in enumerate(lines):
            column = len(lines) - 1 - i if s["direction"] == "rtl" else i
            a = (max(used) - used[i]) / 2
            b = column * (cross + s["leading"]) + cross / 2
            for c in line:
                center = a + (c["length"] - s["gap"]) / 2
                x, y = (b, center) if vertical else (center, b)
                placed.append(c | dict(x=x - width / 2, y=y - height / 2))
                a += c["length"]
        # 超椭圆内接文字矩形，给波动与放射凹口额外留白。
        factor = {"box": 1, "hand": 1.31, "round": 1.29, "cloud": 1.39, "burst": 1.53}[
            s["shape"]
        ]
        w, h = [math.ceil((v + 2 * s["pad"]) * factor) for v in (width, height)]
        cost = (1 - min(used) / max(used)) * 2 + abs(
            math.log(w / h * (1.4 if vertical else 0.72))
        )
        cost += sum(0.18 for line in lines[:-1] if line[-1]["raw"][-1] not in CLOSE)
        # 细长条在手机上会放大孤字感；优先让短句在自然停顿处换列。
        # 横排的整组时间或拉丁词自然更宽，避免强行折成下沉的孤行。
        wide_run = not vertical and any(
            len(c["raw"]) > 1 and c["raw"].isascii() for c in cells
        )
        aspect_limit = 3.5 if wide_run else 2.45
        cost += max(0, max(w / h, h / w) - aspect_limit)
        for left, right in zip(lines, lines[1:]):
            if (
                any(c["raw"][-1] in "，。？！、；：,!?;" for c in left[:-1])
                and left[-1]["raw"][-1] not in CLOSE
            ):
                cost += 1.25
            if left[-1]["raw"][-1] + right[0]["raw"][0] in PHRASES:
                cost += 3
        if len(lines) > 1:
            # 句号不能把单独一个汉字伪装成长度合适的收尾。
            cost += sum(
                1.6
                for line in lines
                if sum(c["raw"][0] not in OPEN + CLOSE for c in line) == 1
            )
        yield dict(w=w, h=h, cells=placed, lines=list(map(len, lines)), cost=cost)


def text_mask(layout, s, fonts):
    """按布局与字体生成高分辨率文字蒙版，不缩放字形。"""
    mask = Image.new("L", (layout["w"] * SCALE, layout["h"] * SCALE))
    for c in layout["cells"]:
        path, h = fonts[c["font"]]
        font = face(path, s["size"], h, s["weight"])
        value = c["display"]
        stroke = s["bold"] * SCALE
        unit = value[0] if c["stack"] else value
        x, y, r, b = font.getbbox(unit, stroke_width=stroke)
        if not unit.strip():
            continue
        tile = Image.new("L", (r - x, b - y))
        ImageDraw.Draw(tile).text(
            (-x, -y), unit, font=font, fill=255, stroke_width=stroke
        )
        if c["rotate"]:
            tile = tile.transpose(Image.Transpose.ROTATE_270)
        n = len(value) if c["stack"] else 1
        for j in range(n):
            dx = mask.width / 2 + c["x"] * SCALE
            dy = mask.height / 2 + (c["y"] + ((j + 0.5) / n - 0.5) * c["h"]) * SCALE
            mask.paste(tile, (round(dx - tile.width / 2), round(dy - tile.height / 2)))
    return mask
