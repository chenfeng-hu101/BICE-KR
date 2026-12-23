import pathlib, json, re, hashlib

kb = pathlib.Path(r"E:\SteamLibrary\mod_projects\kr_blackice")
s124 = kb / "sources" / "blackice_test"
cm = kb / "runtime_lab" / "current_mod"
b1210 = pathlib.Path(r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613")
out = pathlib.Path(r"E:\SteamLibrary\mod_projects\BICE-KR")

def sha_short(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]

# 1. Build 12.4.0 -> 12.10.1 adaptation manifest for critical subdirs
dirs = [
    "common/technologies",
    "common/technology_tags",
    "common/units/equipment",
    "common/units/equipment/modules",
    "common/scripted_effects",
    "common/scripted_triggers",
    "common/on_actions",
    "common/dynamic_modifiers",
    "common/synchronized_dynamic_tokens",
    "interface",
]
manifest = {"base_from": "Blackice HOI IV TEST 12.4.0", "target": "Blackice HOI IV TEST 12.10.1 (1851181613)", "supported_version": "1.20.2.0", "categories": {}}
conflicts = []

for d in dirs:
    p124, p1210, pcm = s124 / d, b1210 / d, cm / d
    exts = {".gui", ".gfx"} if d == "interface" else {".txt"}
    f124 = {p.name: p for p in p124.glob("*") if p.is_file() and p.suffix in exts} if p124.exists() else {}
    f1210 = {p.name: p for p in p1210.glob("*") if p.is_file() and p.suffix in exts} if p1210.exists() else {}
    fcm = {p.name: p for p in pcm.glob("*") if p.is_file() and p.suffix in exts} if pcm.exists() else {}

    added = sorted(set(f1210) - set(f124))
    removed = sorted(set(f124) - set(f1210))
    upstream_changed = []
    cm_modified = []
    three_way_conflicts = []
    for k in sorted(set(f124) & set(f1210)):
        h124, h1210 = sha_short(f124[k]), sha_short(f1210[k])
        if h124 != h1210:
            upstream_changed.append(k)
            if k in fcm:
                hcm = sha_short(fcm[k])
                if hcm != h124:
                    three_way_conflicts.append({"file": f"{d}/{k}", "h124": h124, "h1210": h1210, "hcm": hcm})
    for k in sorted(set(fcm) - set(f124)):
        cm_modified.append(k)

    manifest["categories"][d] = {
        "added_in_12_10_1": added,
        "removed_in_12_10_1": removed,
        "upstream_changed": upstream_changed,
        "kr_bice_custom_files": cm_modified,
        "three_way_conflicts": three_way_conflicts,
    }
    conflicts.extend(three_way_conflicts)

(out / "adaptation" / "bice_12_4_vs_12_10_1_manifest.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
)

# 2. Scan folder occupied bounding boxes in BICE 12.10.1
folders_info = {}
for p in sorted((b1210 / "common/technologies").glob("*.txt")):
    txt = p.read_text(encoding="utf-8-sig", errors="replace")
    # parse top-level tech blocks cheaply
    for m in re.finditer(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", txt, re.M):
        tid = m.group(1)
        start = m.start()
        end = min(len(txt), start + 6000)
        depth = 0
        pos = txt.find("{", start)
        for j in range(pos, len(txt)):
            c = txt[j]
            if c == "{": depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    end = j + 1
                    break
        blk = txt[start:end]
        for fm in re.finditer(r"folder\s*=\s*\{\s*name\s*=\s*(\w+)\s+position\s*=\s*\{\s*x\s*=\s*(-?\d+)\s+y\s*=\s*(-?\d+)\s*\}", blk):
            fn, fx, fy = fm.group(1), int(fm.group(2)), int(fm.group(3))
            info = folders_info.setdefault(fn, {"count": 0, "min_x": fx, "max_x": fx, "min_y": fy, "max_y": fy, "coords": []})
            info["count"] += 1
            info["min_x"] = min(info["min_x"], fx)
            info["max_x"] = max(info["max_x"], fx)
            info["min_y"] = min(info["min_y"], fy)
            info["max_y"] = max(info["max_y"], fy)
            info["coords"].append([fx, fy, tid])

(out / "adaptation" / "bice_12_10_1_folder_bounds.json").write_text(
    json.dumps(folders_info, ensure_ascii=False, indent=2), encoding="utf-8"
)

print(f"Manifest saved. Three-way conflicts: {len(conflicts)}")
for c in conflicts[:40]:
    print("  CONFLICT:", c["file"])
print("\nFolder bounds (armour/naval):")
for fn, info in sorted(folders_info.items()):
    if any(k in fn for k in ["armour", "armor", "tank", "naval"]):
        print(f"  {fn}: n={info['count']} x=[{info['min_x']}..{info['max_x']}] y=[{info['min_y']}..{info['max_y']}]")
