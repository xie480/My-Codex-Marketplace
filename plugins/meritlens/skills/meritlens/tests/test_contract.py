"""检查公开 Skill 的入口、引用和必要约束，不模拟模型输出。"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SkillContract(unittest.TestCase):
    """验证交付包中的静态契约，所有检查只读仓库内公开文件。"""

    def test_routing(self):
        """检查触发描述覆盖六类意图，并确保入口直达全部研究指南。"""
        entry = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        header, body = entry.split("---")[1:]
        self.assertIn("name: meritlens", header)
        for intent in ("单品", "品牌内", "跨品牌", "需求", "避雷", "升级"):
            self.assertIn(intent, header)
        guides = {path.relative_to(ROOT).as_posix() for path in (ROOT / "references").rglob("*.md")}
        self.assertEqual(guides, set(re.findall(r"\]\(([^)]+)\)", body)))
        self.assertNotIn("tests/", entry)

    def test_boundaries(self):
        """防止关键授权条件、证据限制和报告栏目在编辑中被误删。"""
        required = {
            "research": ("最新评价", "追加评价", "负面评价", "登录墙", "禁止推算", "不重复计数"),
            "evaluation": ("硬上限", "待核实", "召回", "剩余支持期"),
            "profile": ("默认不读写", "相同键值不写", "递增版本", "仓库外"),
            "integrations": ("notify=false", "不能代替本人授权", "不外发", "未确认 Finora 可导出"),
            "report": ("决定", "范围", "对比", "风险", "时机", "改变决定的条件"),
        }
        for guide, terms in required.items():
            content = (ROOT / "references" / f"{guide}.md").read_text(encoding="utf-8")
            for term in terms:
                with self.subTest(guide=guide, term=term):
                    self.assertIn(term, content)

    def test_sample_separation(self):
        """检查公开实证与合成场景分目录保存且不互相引用。"""
        public = (ROOT / "tests/public/airpods.md").read_text(encoding="utf-8")
        synthetic = (ROOT / "tests/synthetic/cases.md").read_text(encoding="utf-8")
        self.assertIn("合成场景", synthetic)
        self.assertNotIn("https://", synthetic)
        self.assertNotIn("synthetic", public)
        for domain in ("www.apple.com.cn", "www.rtings.com", "consumer.huawei.com"):
            self.assertIn(f"https://{domain}/", public)
