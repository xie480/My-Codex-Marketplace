"""从 Skill 索引返回专项候选，只读状态，不执行清单中的命令。"""
import argparse
import json
from pathlib import Path
import re
import sys

INDEX = Path(__file__).resolve().parents[1] / "SKILL.md"
ROW = re.compile(r"^[^|\n]+ \| (技术|场景) \| \[[^\]]+\]\(references/([a-z0-9-]+)\.md\) \| ([^\n]+)$", re.M)


def routes():
    """从入口表生成分组映射，索引冲突时拒绝静默覆盖。"""
    result = {"技术": {}, "场景": {}}
    for group, key, aliases in ROW.findall(INDEX.read_text(encoding="utf-8")):
        for alias in [key, *aliases.split(",")]:
            term = alias.strip().casefold()
            if not term or term in result[group]:
                raise ValueError("invalid routing index")
            result[group][term] = key
    if not all(result.values()):
        raise ValueError("missing routing index")
    return result


def confirmed(status, mapping):
    """读取 Atlas v1 已确认使用项，只返回匹配键和待复核的组内位置。"""
    profile = status["profile"]
    if (not profile or profile["schema"] != 1 or profile["confirmed"] is not True
            or status["ignored"] is not True or status["changed"] or status["scanner_changed"]):
        raise ValueError("review profile with ScaleAtlas")
    if not isinstance(profile["stack"]["used"], list):
        raise ValueError("invalid used stack")
    keys = set()
    review = []
    for position, item in enumerate(profile["stack"]["used"]):
        if item.get("confidence") != "confirmed":
            review.append(position)
            continue
        matches = {mapping[value.strip().casefold()] for value in (item.get("component"), item.get("package"))
                   if isinstance(value, str) and value.strip().casefold() in mapping}
        # 两个字段指向不同技术时不能扩大审查范围，须先核实画像。
        if len(matches) != 1:
            review.append(position)
            continue
        keys.update(matches)
    return keys, review


def main():
    """解析显式作用域或 stdin 状态，输出相对路径与未匹配位置，漏项返回 2。"""
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--stack", nargs="+", default=[])
    source.add_argument("--status", action="store_true")
    parser.add_argument("--scenario", nargs="+", default=[])
    args = parser.parse_args()
    if not (args.stack or args.status or args.scenario):
        parser.error("specify --stack, --status or --scenario")
    mapping = routes()
    keys = set()
    review = {}
    if args.status:
        keys, unknown = confirmed(json.loads(sys.stdin.buffer.read()), mapping["技术"])
        if unknown:
            review["used"] = unknown
    for name, values, group in (("stack", args.stack, "技术"), ("scenario", args.scenario, "场景")):
        for i, value in enumerate(values):
            key = mapping[group].get(value.strip().casefold())
            if key:
                keys.add(key)
            else:
                review.setdefault(name, []).append(i)
    print(json.dumps(dict(candidates=[f"references/{key}.md" for key in sorted(keys)], review=review)))
    return 2 if review or not keys else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        sys.exit("Invalid index or status. Verify ScaleAtlas profile and current checkout.")
