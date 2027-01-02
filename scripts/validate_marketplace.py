"""Verify declared Marketplace packages without installing or executing them."""
import hashlib
import json
import pathlib
import re
root=pathlib.Path(__file__).resolve().parents[1]
m=json.loads((root/".agents/plugins/marketplace.json").read_text(encoding="utf-8"))
lock=json.loads((root/"sources.lock.json").read_text(encoding="utf-8"))
assert m["name"]=="my-codex-marketplace"
locked={e["id"]:e for e in lock["sources"]}
seen=set()
def inside(base,relative):
    assert relative.startswith("./")
    target=(base/relative).resolve()
    assert target.is_relative_to(base.resolve())
    return target
for item in m["plugins"]:
    name=item["name"]
    assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",name) and name not in seen
    seen.add(name)
    spec=locked[name]
    assert re.fullmatch(r"[0-9a-f]{40}",spec["commit"])
    if "source_archive_sha256" in spec:
        assert re.fullmatch(r"[0-9a-f]{64}",spec["source_archive_sha256"])
        assert spec["source_archive_url"] == spec["repository"].replace("https://github.com/", "https://codeload.github.com/") + "/zip/" + spec["commit"]
    else:
        assert re.fullmatch(r"[0-9a-f]{64}",spec["release_zip_sha256"])
    assert item["policy"]["installation"]=="AVAILABLE"
    source=item["source"]
    if source["source"]=="url":
        assert source["sha"]==spec["commit"] and source["url"]==spec["repository"]+".git"
        print(name, spec["version"], "pinned Git source")
        continue
    package=inside(root,source["path"])
    manifest=json.loads((package/".codex-plugin/plugin.json").read_text(encoding="utf-8-sig"))
    assert manifest["name"]==name and manifest["version"]==spec["version"]
    assert manifest["license"]=="MIT"
    assert (package/"LICENSE").is_file()
    for key in ("composerIcon","logo"):
        assert inside(package,manifest["interface"][key]).is_file()
    skills=inside(package,manifest["skills"])
    # Source-locked plugin trees can be verified offline independently of the
    # original release archive. The digest binds ordered relative names and
    # exact bytes via their individual SHA-256 hashes.
    if "skill_tree_sha256" in spec:
        bundled=sorted((p for p in skills.rglob("*") if p.is_file()),
                       key=lambda p:p.relative_to(skills).as_posix())
        payload="".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  "
                        f"{p.relative_to(skills).as_posix()}\n" for p in bundled)
        assert len(bundled)==spec["skill_file_count"], f"Skill file count mismatch: {name}"
        assert hashlib.sha256(payload.encode("utf-8")).hexdigest()==spec["skill_tree_sha256"], f"Skill digest mismatch: {name}"
    files=list(skills.glob("*/SKILL.md"))
    assert files, f"Missing skills in {name}"
    for path in files:
        text=path.read_text(encoding="utf-8-sig")
        assert text.startswith("---") and re.search(r"^name:\s*\S+",text,re.M)
        assert re.search(r"^description:\s*\S+",text,re.M)
    print(name,spec["version"],len(files),"skill(s)")
assert seen==set(locked)
assert len(seen)==19, "Expected nineteen plugins"
print("Marketplace structure verified:",len(seen),"plugins")
