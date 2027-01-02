"""只使用人工合成图的 CLI 回归及排版边界测试。"""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops
from fontTools.ttLib import TTFont
from lettering import variants, style, digest, PRESETS
from mangaletter import read, save
from layout import hits

FONT = os.environ["MANGALETTER_FONT"]


def load(path):
    """将指定文件解码成独立 RGBA 图像。"""
    with Image.open(path) as im:
        return im.convert("RGBA")


class LetterTests(unittest.TestCase):
    """从用户入口核对导出、重放和冲突，并检查字形与几何约束。"""

    def cli(self, *args, fail=False):
        """运行真实 CLI，检查返回码，返回标准输出或预期的错误。"""
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-B", "mangaletter.py", *args],
            capture_output=True,
            encoding="utf8",
        )
        self.assertEqual(result.returncode, int(fail), result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr if fail else result.stdout.strip()

    def setUp(self):
        """每个用例独立生成系列，记录原图校验值。"""
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.manifest = Path(self.cli("demo", FONT, self.root))
        self.data = read(self.manifest)
        self.first = self.data["pages"][0]
        self.src = self.manifest.parent / self.first["source"]
        self.fonts = [(FONT, digest(FONT))]

    def build(self, fail=False):
        """写入测试清单并返回页目录或错误说明。"""
        path = self.manifest.with_name("input.json")
        save(path, self.data)
        result = self.cli("build", path, self.root, fail=fail)
        if fail:
            return result
        return [Path(json.loads(line)["path"]) for line in result.splitlines()]

    def test_series(self):
        """原图哈希、图层合成、外部像素、顺序与保护区逐页一致。"""
        paths = self.build()
        self.assertEqual(len(set(paths)), 2)
        for page, path in zip(self.data["pages"], paths):
            project = read(path / "project.json")
            self.assertEqual(page["id"], project["id"])
            self.assertEqual(digest(project["source"]), page["sha256"])
            source = load(project["source"])
            final = load(path / "final.png")
            overlay = load(path / "overlay.png")
            self.assertEqual(final.size, source.size)
            self.assertEqual(load(path / "phone.png").width, 390)
            self.assertEqual(
                Image.alpha_composite(
                    load(path / "frames.png"), load(path / "letters.png")
                ).tobytes(),
                overlay.tobytes(),
            )
            self.assertEqual(
                Image.alpha_composite(source, overlay).tobytes(), final.tobytes()
            )
            outside = overlay.getchannel("A").point(lambda a: 255 if not a else 0)
            self.assertIsNone(
                ImageChops.difference(
                    Image.composite(final, source, outside), source
                ).getbbox(alpha_only=False)
            )
            self.assertEqual(
                [b["text"] for b in project["bubbles"]],
                [b["text"] for b in page["bubbles"]],
            )
            regions = list(page["protect"])
            for b in project["bubbles"]:
                self.assertFalse(
                    any(hits(b["region"], r, project["margin"]) for r in regions)
                )
                regions.append(b["region"])

    def test_edit_and_rollback(self):
        """定向移动后检查其余数据与像素，重放旧版验证回退。"""
        first, second = self.build()
        before = digest(second / "project.json")
        path = first / "project.json"
        old = read(path)
        x, y = old["bubbles"][1]["at"]
        patch = self.root / "patch.json"
        save(patch, dict(id="b", at=[x, y + 96]))
        edited = Path(json.loads(self.cli("edit", path, patch, self.root))["path"])
        new = read(edited / "project.json")
        self.assertEqual(new["revision"], 2)
        self.assertEqual(old["bubbles"][0], new["bubbles"][0])
        self.assertEqual(new["bubbles"][1]["at"], [x, y + 96])
        self.assertEqual(old["bubbles"][1]["layout"], new["bubbles"][1]["layout"])
        self.assertEqual(before, digest(second / "project.json"))
        diff = ImageChops.difference(
            load(first / "final.png"), load(edited / "final.png")
        ).getbbox(alpha_only=False)
        self.assertGreaterEqual(diff[1], y)
        replay = Path(json.loads(self.cli("replay", path, self.root))["path"])
        self.assertEqual(digest(first / "final.png"), digest(replay / "final.png"))

    def test_collision(self):
        """指定气泡与前一个重合时拒绝修改。"""
        first, _ = self.build()
        path = first / "project.json"
        patch = self.root / "patch.json"
        save(patch, dict(id="b", at=[500, 80]))
        self.assertIn("冲突", self.cli("edit", path, patch, self.root, fail=True))
        self.assertFalse(list(self.root.glob("v2-*")))

    def test_source_change(self):
        """替换一页源文件时不输出该页，允许无关页面成功。"""
        self.src.write_bytes((self.manifest.parent / "bay1.png").read_bytes())
        self.assertIn("哈希", self.build(True))
        self.assertEqual(
            [read(p)["id"] for p in self.root.glob("v1-*/project.json")], ["bay1"]
        )

    def test_protection(self):
        """全图保护应返回页标识和冲突。"""
        self.first["protect"] = [[0, 0, 832, 1176]]
        self.assertIn("保护区", self.build(True))

    def test_contrast(self):
        """透明白框露出浅背景时白字不通过。"""
        # 固定在浅色天空，避免自动搜索改用下方深色海面。
        self.first["bubbles"][0]["at"] = [480, 40]
        self.first["bubbles"][0]["style"] = dict(alpha=10, ink="#ffffff")
        self.assertIn("对比度", self.build(True))

    def test_missing_glyph(self):
        """不存在的码点不允许渲染成方框。"""
        self.first["bubbles"][0]["text"] = "\U0010ffff"
        self.assertIn("缺字", self.build(True))

    def test_fallback(self):
        """在临时字体副本移除一个映射，验证明确的后备索引。"""
        path = self.root / "subset.ttf"
        with TTFont(FONT, fontNumber=0) as font:
            for table in font["cmap"].tables:
                table.cmap.pop(ord("海"), None)
            font.save(path)
        fonts = [(str(path), digest(path))] + self.fonts
        cells = next(variants("灯海", style(832, {}), fonts))["cells"]
        self.assertEqual([c["font"] for c in cells], [0, 1])

    def test_breaks(self):
        """对双向列序、成组数字、闭合标点与旋转做反例检查。"""
        for direction in ("ltr", "rtl", "horizontal"):
            text = "（灯）……12点——ABC！"
            choices = list(
                variants(text, style(832, dict(direction=direction)), self.fonts)
            )
            self.assertGreater(len(choices), 1)
            for layout in choices:
                cells = layout["cells"]
                self.assertEqual("".join(c["raw"] for c in cells), text)
                self.assertTrue({"……", "12", "——", "ABC"} <= {c["raw"] for c in cells})
                self.assertEqual(
                    next(c for c in cells if c["raw"] == "ABC")["rotate"],
                    direction != "horizontal",
                )
                n = 0
                for length in layout["lines"]:
                    self.assertNotIn(cells[n]["raw"], ("）", "！", "……"))
                    n += length
                    self.assertNotEqual(cells[n - 1]["raw"], "（")
                if direction != "horizontal" and len(layout["lines"]) > 1:
                    self.assertEqual(cells[0]["x"] > cells[-1]["x"], direction == "rtl")

    def test_styles_and_tail(self):
        """用固定位置验证所有预设和显式尾尖。"""
        self.data["pages"] = [
            self.first
            | dict(
                id=name,
                bubbles=[
                    dict(
                        id="a",
                        text="海湾",
                        at=[100, 50],
                        style=dict(preset=name),
                        tail=[221, 231] if name == "dialog" else None,
                    )
                ],
            )
            for name in PRESETS
        ]
        self.assertEqual(len(self.build()), len(PRESETS))

    def test_sample(self):
        """验证区域实测色和不可推断参数分离。"""
        sample = self.manifest.with_name("sample.json")
        save(
            sample,
            dict(
                source="bay0.png",
                fill=[0, 0, 20, 20],
                ink=[0, 1100, 20, 1120],
                border=[320, 560, 340, 575],
                glyph=[10, 10, 37, 37],
                shape="box",
            ),
        )
        result = json.loads(self.cli("sample", sample))
        self.assertEqual(result["style"]["fill"], "#e1edf1")
        self.assertIn("alpha", result["unknown"])

    def test_bad_input(self):
        """空台词和非法方向不得继续合成。"""
        self.first["bubbles"][0]["text"] = " "
        self.data["pages"][1]["flow"] = "invalid"
        errors = self.build(True)
        self.assertIn("非空", errors)
        self.assertIn("flow", errors)
        self.assertFalse(list(self.root.glob("v1-*")))

    def test_font_hash(self):
        """工程不能重新绑定到哈希不符的字体。"""
        first, _ = self.build()
        project = read(first / "project.json")
        project["fonts"][0][1] = "invalid"
        path = self.root / "wrong.json"
        save(path, project)
        self.assertIn("字体哈希", self.cli("replay", path, self.root, fail=True))

    def test_wrong_order(self):
        """上下顺序倒置时即使两个框不接触也应失败。"""
        self.first["bubbles"][0]["at"] = [530, 830]
        self.first["bubbles"][1]["at"] = [30, 40]
        self.assertIn("阅读顺序", self.build(True))

    def test_corrupt_source(self):
        """非图片文件不能伪装成有效成品。"""
        self.first.pop("sha256")
        self.src.write_bytes(b"bad")
        self.assertIn("bay0", self.build(True))
        self.assertEqual(len(list(self.root.glob("v1-*"))), 1)

    def split_background(self):
        """复现左右各半的深浅底图，返回偏好白底的半透明深色气泡。"""
        art = Image.new("RGB", (832, 1248), "white")
        art.paste((16, 16, 16), (0, 0, 416, 1248))
        art.save(self.src)
        self.first.update(protect=[], sha256=digest(self.src))
        self.data["pages"] = [self.first]
        self.data["style"] = dict(preset="dark", alpha=100, size=25)
        item = dict(id="b", text="测试一下很清楚", prefer=[660, 300])
        self.first["bubbles"] = [item]
        return item

    def test_contrast_reselect(self):
        """偏好浅色侧时应自动改选深色侧，保留文字、配色与字号。"""
        item = self.split_background()
        project = read(self.build()[0] / "project.json")
        b = project["bubbles"][0]
        self.assertLess(b["at"][0], 416)
        self.assertEqual(
            (b["text"], b["style"]["size"], b["style"]["alpha"]),
            (item["text"], 25, 100),
        )

    def test_locked_contrast(self):
        """锁定浅色侧不能悄悄挪到深色侧。"""
        self.split_background()["at"] = [520, 200]
        self.assertIn("对比度", self.build(True))
        self.assertFalse(list(self.root.glob("v1-*")))

    def test_phone_minimum(self):
        """大内边距不能掩盖过小的文字。"""
        self.split_background()
        self.data["style"].update(size=5, pad=18, alpha=255)
        self.assertIn("2.34px", self.build(True))
        self.assertFalse(list(self.root.glob("v1-*")))

    def test_phone_settings(self):
        """显示基准同时影响实际预览宽度和字号检查。"""
        self.split_background()
        self.data["phone"] = dict(width=320, min_size=9.5)
        result = self.build()[0]
        self.assertEqual(load(result / "phone.png").width, 320)
        self.assertEqual(read(result / "project.json")["phone"], self.data["phone"])

    def test_narrow_slot(self):
        """四面保护框只留一个离网格的合法位置，自动选位仍应命中。"""
        self.data["pages"] = [self.first]
        self.first.update(margin=11, bubbles=[dict(id="a", text="海")])
        v = next(variants("海", style(832, self.data["style"]), self.fonts))
        self.first["protect"] = [
            [0, 0, 832, 310],
            [0, 0, 326, 1176],
            [348 + v["w"], 0, 832, 1176],
            [0, 332 + v["h"], 832, 1176],
        ]
        b = read(self.build()[0] / "project.json")["bubbles"][0]
        self.assertEqual(b["at"], [337, 321])

    def test_edge_reselect(self):
        """真实字形贴边时固定同一坐标，尝试其余列结构。"""
        self.data["pages"] = [self.first]
        self.first.update(
            protect=[], bubbles=[dict(id="a", text="这是一次测试。", at=[100, 100])]
        )
        self.data["style"] = dict(size=28, pad=3, stroke=2)
        first = read(self.build()[0] / "project.json")["bubbles"][0]
        self.assertEqual(first["at"], [100, 100])
        self.assertNotEqual(first["layout"]["lines"], [4, 3])
        self.first["bubbles"][0]["lines"] = [4, 3]
        locked = self.manifest.with_name("locked.json")
        save(locked, self.data)
        self.assertIn("贴边", self.cli("build", locked, self.root, fail=True))

    def test_phrase_breaks(self):
        """需要分列时，双向竖排与横排均应保留数量补语。"""
        for direction in ("rtl", "ltr", "horizontal"):
            s = style(832, dict(preset="hand", size=28, pad=11, direction=direction))
            options = variants("再等一下。", s, self.fonts)
            chosen = min(
                (v for v in options if len(v["lines"]) > 1), key=lambda v: v["cost"]
            )
            self.assertEqual(chosen["lines"], [2, 3])
            explicit = next(variants("等我，马上就到！", s, self.fonts, [3, 2, 3]))
            self.assertEqual(explicit["lines"], [3, 2, 3])
            with self.assertRaisesRegex(ValueError, "禁则"):
                next(variants("再等一下。", s, self.fonts, [4, 1]))

    def test_global_reconsideration(self):
        """强烈偏好下方的前句仍需为固定在上半页的后句让位。"""
        self.data["pages"] = [self.first]
        self.first.update(
            protect=[],
            bubbles=[
                dict(id="a", text="来", prefer=[100, 1100]),
                dict(id="b", text="好", at=[80, 165]),
            ],
        )
        a, b = read(self.build()[0] / "project.json")["bubbles"]
        self.assertEqual(b["at"], [80, 165])
        self.assertLessEqual(a["at"][1] + 21, 165)
        self.assertFalse(hits(a["region"], b["region"], 21))

    def short_page(self, direction, text="再等一下。"):
        """用方向和原文建立合成图的无锚点手绘排版任务，返回页面。"""
        return self.first | dict(
            id=direction + text,
            protect=[],
            bubbles=[
                dict(
                    id="a",
                    text=text,
                    style=dict(
                        preset="hand", direction=direction, size=28, pad=11, gap=2
                    ),
                )
            ],
        )

    def test_short_vertical(self):
        """两种列序均优先保留含标点的二至六字短句，不缩字或改字距。"""
        pages = [
            self.short_page(d, t)
            for d in ("rtl", "ltr")
            for t in ("好？", "听见了？", "再等一下。", "我们出发吧！")
        ]
        self.data["pages"] = pages
        paths = self.build()
        self.assertEqual(len(paths), len(pages))
        for page, path in zip(pages, paths):
            b = read(path / "project.json")["bubbles"][0]
            self.assertEqual(b["text"], page["bubbles"][0]["text"])
            self.assertEqual(b["layout"]["lines"], [len(b["text"])])
            self.assertEqual((b["style"]["size"], b["style"]["gap"]), (28, 2))
            self.assertGreater(b["layout"]["h"], b["layout"]["w"])

    def test_short_constrained(self):
        """保护区上方不足一列时，自动换成不拆短语的两列。"""
        page = self.short_page("ltr")
        page["protect"] = [[0, 200, 832, 1176]]
        self.data["pages"] = [page]
        b = read(self.build()[0] / "project.json")["bubbles"][0]
        self.assertEqual(b["layout"]["lines"], [2, 3])
        self.assertEqual(b["style"]["size"], 28)
        self.assertLessEqual(b["region"][3] + 21, 200)

    def test_short_locked_and_horizontal(self):
        """显式两列和横排保持原样，旧工程重放图像不变。"""
        locked = self.short_page("rtl")
        locked["bubbles"][0]["lines"] = [2, 3]
        self.data["pages"] = [locked, self.short_page("horizontal")]
        fixed, horizontal = self.build()
        for path in (fixed, horizontal):
            self.assertEqual(
                read(path / "project.json")["bubbles"][0]["layout"]["lines"], [2, 3]
            )
        replay = Path(
            json.loads(self.cli("replay", fixed / "project.json", self.root))["path"]
        )
        self.assertEqual(digest(fixed / "final.png"), digest(replay / "final.png"))

    def test_short_reconsider(self):
        """首句偏好位置压住后句单列时，整页回溯优先移动首句。"""
        page = self.short_page("rtl")
        page["bubbles"].insert(0, dict(id="first", text="好？", prefer=[580, 275]))
        page["protect"] = [[0, 435, 832, 1176]]
        self.data["pages"] = [page]
        first, last = read(self.build()[0] / "project.json")["bubbles"]
        self.assertEqual(last["layout"]["lines"], [5])
        self.assertLessEqual(first["at"][1] + 21, last["at"][1])
        self.assertLessEqual(last["region"][3] + 21, 435)

    def test_short_order_fallback(self):
        """单列只在前句上方放得下时，按阅读顺序回退到两列。"""
        page = self.short_page("ltr")
        page["bubbles"].insert(0, dict(id="first", text="好？", at=[600, 130]))
        page["protect"] = [[0, 345, 832, 1176]]
        self.data["pages"] = [page]
        first, last = read(self.build()[0] / "project.json")["bubbles"]
        self.assertEqual(first["at"], [600, 130])
        self.assertGreaterEqual(last["at"][1], 151)
        self.assertEqual(last["layout"]["lines"], [2, 3])
        self.assertLessEqual(last["region"][3] + 21, 345)
