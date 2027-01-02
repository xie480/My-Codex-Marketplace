"""透明图层模块。轮廓和文字独立绘制，底图始终保持原尺寸。"""

import math
from hashlib import sha256
from PIL import Image, ImageDraw, ImageColor, ImageChops
from lettering import SCALE, text_mask


def outline(bubble):
    """从气泡 ID 和轮廓样式生成闭合路径，在指向尾尖处替换短弧。"""
    s = bubble["style"]
    w, h = bubble["layout"]["w"], bubble["layout"]["h"]
    phase = sha256(str(bubble["id"]).encode()).digest()[0] / 255 * math.tau
    exponent = {"hand": 0.72, "box": 0.15, "round": 0.64, "cloud": 0.66, "burst": 0.62}[
        s["shape"]
    ]
    points = []
    count = 40 if s["shape"] == "burst" else 360
    inset = s["stroke"] + 2
    for i in range(count):
        angle = math.tau * i / count
        radius = 1 - s["wave"] * (1 + math.sin(3 * angle + phase))
        if s["shape"] == "hand":
            # 低频偏心与不同相位的局部起伏叠加，半径不超出安全框。
            variation = (
                0.48 * math.sin(3 * angle + phase)
                + 0.31 * math.sin(2 * angle - phase)
                + 0.21 * math.cos(5 * angle + phase)
            )
            radius = 1 - s["wave"] * (1 + variation)
        if s["shape"] == "cloud":
            radius -= 0.08 * (1 - abs(math.sin(6 * angle)))
        if s["shape"] == "burst" and i % 2:
            radius -= 0.16
        points.append(
            tuple(
                length / 2
                + (length / 2 - inset) * radius * math.copysign(abs(v) ** exponent, v)
                for length, v in zip((w, h), (math.cos(angle), math.sin(angle)))
            )
        )
    if bubble["tail"]:
        tip = tuple(a - b for a, b in zip(bubble["tail"], bubble["at"]))
        nearest = min(range(count), key=lambda i: math.dist(points[i], tip))
        cut = max(1, count // 34)
        points = [tip] + [
            points[(nearest + i) % count] for i in range(cut, count - cut + 1)
        ]
    return points


def luminance(rgb):
    """将 sRGB 三通道转成相对亮度。"""
    channels = [v / 255 for v in rgb]
    return sum(
        k * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
        for k, v in zip((0.2126, 0.7152, 0.0722), channels)
    )


class Unusable(ValueError):
    """渲染模块中仅当前候选不可用的边界或对比度错误。"""


def template(bubble, fonts):
    """按候选和字体生成透明框与字形，边距不足时拒绝。"""
    s = bubble["style"]
    x, y = bubble["at"]
    a, b, r, d = bubble["region"]
    tile = Image.new("RGBA", ((r - a) * SCALE, (d - b) * SCALE))
    draw = ImageDraw.Draw(tile)
    points = [
        (round((x - a + u) * SCALE), round((y - b + v) * SCALE))
        for u, v in outline(bubble)
    ]
    draw.polygon(points, fill=(*ImageColor.getrgb(s["fill"]), s["alpha"]))
    draw.line(
        points + [points[0]],
        fill=s["border"],
        width=s["stroke"] * SCALE,
        joint="curve",
    )
    mask = text_mask(bubble["layout"], s, fonts)
    offset = ((x - a) * SCALE, (y - b) * SCALE)
    # 文字周边必须完全处于内部，低透明度时另检合成底色。
    inside = Image.new("L", tile.size)
    stroke = (s["stroke"] + 4) * SCALE
    ImageDraw.Draw(inside).polygon(points, fill=255, outline=0, width=stroke)
    interior = inside.crop((*offset, offset[0] + mask.width, offset[1] + mask.height))
    if not mask.getbbox() or ImageChops.subtract(mask, interior).getbbox():
        raise Unusable(f"{bubble['id']} 文字贴边，请增大 pad")
    frame = tile.resize((r - a, d - b), Image.Resampling.LANCZOS)

    return frame, mask.resize(
        (mask.width // SCALE, mask.height // SCALE), Image.Resampling.LANCZOS
    )


def layers(source, bubble, fonts, cache=None):
    """按当前底图逐位置检查对比度，仅复用同一无尾布局的透明模板。"""
    s = bubble["style"]
    x, y = bubble["at"]
    a, b, _, _ = bubble["region"]
    if cache is None or bubble["tail"]:
        frame, alpha = template(bubble, fonts)
    else:
        key = id(bubble["layout"])
        if key not in cache:
            try:
                cache[key] = template(bubble, fonts)
            except Unusable as err:
                cache[key] = str(err)
        if isinstance(cache[key], str):
            raise Unusable(cache[key])
        frame, alpha = cache[key]
    area = (x, y, x + alpha.width, y + alpha.height)
    under = frame.crop((x - a, y - b, area[2] - a, area[3] - b))
    background = Image.alpha_composite(source.crop(area), under)

    ink = luminance(ImageColor.getrgb(s["ink"]))
    for pixel, opacity in zip(background.getdata(), alpha.getdata()):
        if opacity < 32:
            continue
        level = luminance(pixel[:3])
        if pixel[3] < 255 or (max(ink, level) + 0.05) / (min(ink, level) + 0.05) < 4.5:
            raise Unusable(
                f"{bubble['id']} 底色透明或文字对比度不足，请调整 alpha 或配色"
            )
    text = Image.new("RGBA", alpha.size, s["ink"])
    text.putalpha(alpha)
    return frame, text


def render(source, bubbles, fonts):
    """返回透明底框、文字、合并层及成品，检查文字覆盖处合成底色和边界。"""
    frames = Image.new("RGBA", source.size)
    letters = Image.new("RGBA", source.size)
    for bubble in bubbles:
        frame, text = layers(source, bubble, fonts)
        x, y = bubble["at"]
        a, b, _, _ = bubble["region"]
        frames.paste(frame, (a, b))
        letters.paste(text, (x, y))
    overlay = Image.alpha_composite(frames, letters)
    return dict(
        frames=frames,
        letters=letters,
        overlay=overlay,
        final=Image.alpha_composite(source, overlay),
    )
