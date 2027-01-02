"""漫字 CLI。每次操作写入唯一目录，每页单独保存可重放快照。"""

import argparse
import json
import sys
from pathlib import Path
from tempfile import mkdtemp
from io import BytesIO
from hashlib import sha256

from PIL import Image, ImageDraw, ImageStat
from fontTools.ttLib import TTLibError
from layout import solve, box
from lettering import digest
from paint import render

VERSION = "0.1.0"
PHONE = 390
MIN_PHONE_SIZE = 11.5


def read(path):
    """读取 UTF-8 JSON 文件，接受 Windows BOM。"""
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, data):
    """独占创建 JSON 快照，已有路径抛出异常。"""
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def open_art(path, expected=None):
    """从同一份只读字节核对哈希并解码，拒绝有方向歧义或会降位深的输入。"""
    data = Path(path).read_bytes()
    fingerprint = sha256(data).hexdigest()
    if expected is not None and expected != fingerprint:
        raise ValueError("源图哈希不匹配")
    with Image.open(BytesIO(data)) as im:
        if (
            im.format not in ("PNG", "JPEG")
            or im.mode not in ("RGB", "RGBA")
            or im.getexif().get(274, 1) != 1
            or getattr(im, "is_animated", False)
            or (im.format == "PNG" and data[24] != 8)
        ):
            raise ValueError("只支持正常方向 8-bit RGB/RGBA 静态 PNG 或 RGB JPEG")
        return im.convert("RGBA"), fingerprint


def revision(old, patch):
    """从旧快照重建锁定布局，只释放指定 ID 的必要排版参数。"""
    if old["version"] != VERSION:
        raise ValueError("工程版本不匹配")
    if not old.get("sha256"):
        raise ValueError("工程缺少源图哈希")
    page = {k: v for k, v in old.items() if k != "bubbles"}
    page["bubbles"] = []
    found = False
    if patch is not None and (
        patch.keys() - {"id", "text", "style", "at", "tail"} or "id" not in patch
    ):
        raise ValueError("修改仅限 id、text、style、at、tail")
    for b in old["bubbles"]:
        item = {k: b[k] for k in ("id", "text", "style", "tail", "at")}
        if patch is not None and patch["id"] == b["id"]:
            found = True
            changes = patch.get("style", {})
            if "preset" in changes:
                item["style"] = {
                    k: b["style"][k]
                    for k in (
                        "size",
                        "weight",
                        "direction",
                        "leading",
                        "gap",
                        "pad",
                        "stroke",
                    )
                }
            item.update({k: v for k, v in patch.items() if k != "style"})
            item["style"] = item["style"] | changes
            # 纯移动、尾尖或颜色调整不能触发重新断行。
            if "text" not in patch and not changes.keys() - {
                "fill",
                "alpha",
                "border",
                "ink",
            }:
                item["lines"] = b["layout"]["lines"]
        else:
            item["lines"] = b["layout"]["lines"]
        page["bubbles"].append(item)
    if patch is not None and not found:
        raise ValueError("找不到指定气泡")
    page["revision"] += 1
    return page


def export(page, root):
    """校验单页绑定、渲染并生成快照，返回独立结果目录。"""
    source, h = open_art(page["source"], page.get("sha256"))
    fonts = page["fonts"]
    for path, expected in fonts:
        if digest(path) != expected:
            raise ValueError("字体哈希不匹配")
    if "canvas" in page and tuple(page["canvas"]) != source.size:
        raise ValueError("工程画布与源图尺寸不匹配")
    page["sha256"] = h
    page["canvas"] = source.size
    page.setdefault("margin", max(4, round(source.width * 0.025)))
    for bubble in page["bubbles"]:
        if bubble.keys() - {"id", "text", "style", "tail", "at", "prefer", "lines"}:
            raise ValueError(f"未知气泡参数 {bubble['id']}")
    phone = page.setdefault("phone", {})
    if phone.keys() - {"width", "min_size"}:
        raise ValueError("phone 只接受 width 和 min_size")
    phone.setdefault("width", PHONE)
    phone.setdefault("min_size", MIN_PHONE_SIZE)
    if (
        type(phone["width"]) is not int
        or phone["width"] <= 0
        or type(phone["min_size"]) not in (int, float)
        or not 0 < phone["min_size"] < float("inf")
    ):
        raise ValueError("手机宽度必须为正整数，字号下限必须为正数")
    page["bubbles"] = solve(page, fonts, source)
    images = render(source, page["bubbles"], fonts)
    if digest(page["source"]) != h:
        raise ValueError("渲染期间原图变化")
    width = min(phone["width"], source.width)
    images["phone"] = images["final"].resize(
        (width, max(1, round(source.height * width / source.width))),
        Image.Resampling.LANCZOS,
    )
    dest = Path(mkdtemp(prefix=f"v{page['revision']}-", dir=root))
    for name, image in images.items():
        with (dest / f"{name}.png").open("xb") as f:
            image.save(f, format="PNG", icc_profile=source.info.get("icc_profile"))
    save(dest / "project.json", page)
    return dest


def batch(data, base):
    """按清单所在目录解析路径，验证系列页标识，逐页产生初版任务。"""
    if data.keys() - {"series", "fonts", "pages", "style", "phone"}:
        raise ValueError("未知清单字段，检查页面与系列参数层级")
    fonts = []
    for name in data["fonts"]:
        path = str((base / name).resolve())
        fonts.append((path, digest(path)))
    pages = data["pages"]
    if not pages or len({p["id"] for p in pages}) != len(pages):
        raise ValueError("至少一页且页 ID 唯一")
    for page in pages:
        if page.keys() - {
            "id",
            "source",
            "sha256",
            "style",
            "flow",
            "protect",
            "bubbles",
            "margin",
        }:
            raise ValueError("未知页面参数，请核实保护区和样式")
        yield dict(
            version=VERSION,
            revision=1,
            series=data.get("series"),
            phone=data.get("phone", {}).copy(),
            id=page["id"],
            fonts=fonts,
            source=str((base / page["source"]).resolve()),
            sha256=page.get("sha256"),
            style=data.get("style", {}) | page.get("style", {}),
            flow=page.get("flow", "rtl"),
            protect=page["protect"],
            bubbles=page["bubbles"],
        ) | ({"margin": page["margin"]} if "margin" in page else {})


def sample(data, base):
    """从人工圈选的三个纯色区域取中位色，以字框高度估算字号。"""
    im, _ = open_art(base / data["source"])
    result = {}
    for key in ("fill", "ink", "border"):
        region = im.crop(box(data[key], im.size))
        result[key] = "#%02x%02x%02x" % tuple(ImageStat.Stat(region).median[:3])
    x, y, r, b = box(data["glyph"], im.size)
    result.update(size=b - y, shape=data["shape"])
    return dict(
        style=result, estimated=["size", "shape (agent)"], unknown=["font", "alpha"]
    )


def demo(root, font):
    """在新目录生成两幅几何插画和对应系列清单，返回清单路径。"""
    dest = Path(mkdtemp(prefix="demo-", dir=root))
    pages = []
    for i, cx in enumerate((330, 486)):
        art = Image.new("RGB", (832, 1176), "#e1edf1")
        draw = ImageDraw.Draw(art)
        draw.ellipse((cx - 234, 310, cx + 234, 778), fill="#ffb477")
        draw.polygon(
            [(0, 870), (cx, 650), (832, 780), (832, 1176), (0, 1176)], fill="#648e99"
        )
        draw.polygon([(0, 975), (832, 850), (832, 1176), (0, 1176)], fill="#21435a")
        draw.rectangle((cx - 44, 520, cx + 44, 738), fill="#fff4d3")
        draw.polygon([(cx - 69, 520), (cx, 458), (cx + 69, 520)], fill="#a64436")
        draw.rectangle((cx - 24, 544, cx + 24, 588), fill="#243e53")
        filename = f"bay{i}.png"
        art.save(dest / filename)
        lines = [("看……是灯塔！", "已经18:30了。"), ("等一下——", "灯亮了！")][i]
        pages.append(
            dict(
                id=f"bay{i}",
                source=filename,
                sha256=digest(dest / filename),
                protect=[[cx - 234, 310, cx + 234, 778]],
                flow="ltr" if i else "rtl",
                bubbles=[
                    dict(id="a", text=lines[0]),
                    dict(
                        id="b",
                        text=lines[1],
                        style=dict(preset="dark", direction="horizontal"),
                    ),
                ],
            )
        )
    save(
        dest / "series.json",
        dict(
            fonts=[str(font.resolve(strict=True))],
            series="海湾",
            style=dict(size=27),
            pages=pages,
        ),
    )
    return dest / "series.json"


def main():
    """解析命令行并输出产物路径，单页失败时报告页 ID 并保留成功页。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("demo", "build", "edit", "replay", "sample"):
        cmd = sub.add_parser(name)
        cmd.add_argument("input", type=Path, help="demo 用字体路径，其余用 JSON")
        if name == "edit":
            cmd.add_argument("patch", type=Path)
        if name != "sample":
            cmd.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action == "sample":
        print(
            json.dumps(sample(read(args.input), args.input.parent), ensure_ascii=False)
        )
        return 0
    args.output.mkdir(parents=True, exist_ok=True)
    if args.action == "demo":
        print(demo(args.output, args.input))
        return 0
    data = read(args.input)
    if args.action == "build":
        pages = batch(data, args.input.parent)
    else:
        patch = read(args.patch) if args.action == "edit" else None
        pages = [revision(data, patch)]
    failed = False
    for page in pages:
        try:
            dest = export(page, args.output)
            print(json.dumps(dict(id=page["id"], path=str(dest)), ensure_ascii=False))
        except ERRORS as error:
            print(f"{page['id']}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


ERRORS = (
    ValueError,
    KeyError,
    TypeError,
    AttributeError,
    OSError,
    TTLibError,
    OverflowError,
    Image.DecompressionBombError,
)
if __name__ == "__main__":
    try:
        sys.exit(main())
    except ERRORS as err:
        sys.exit(f"输入或文件错误: {err}")
