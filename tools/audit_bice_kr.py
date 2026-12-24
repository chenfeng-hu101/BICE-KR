# -*- coding: utf-8 -*-
"""
BICE-KR Comprehensive Static Auditor
Checks:
  1. Brace balance ({}) across all .txt / .gfx / .gui files
  2. UTF-8 BOM on all .yml localisation files
  3. Unique IDs across techs, modules, equipments, sprites
  4. Cross-references:
     - enable_equipments / enable_equipment_modules resolve in BICE 12.10.1 U BICE-KR
     - path.leads_to_tech exists AND shares the same folder
     - equipment archetype exists in BICE 12.10.1
     - create_equipment_variant type & modules resolve in BICE 12.10.1 U BICE-KR
     - GFX_* sprites referenced in variants & auto tech icons exist in .gfx + .dds on disk
     - Every .dds file has valid 'DDS ' magic and exact uncompressed A8R8G8B8 byte size (128 + W*H*4)
  5. Pixel-accurate tech-card bounding-box overlap check:
     - Checks ALL BICE-KR cards against each other AND against EVERY native BICE 12.10.1 card
     - Uses real countrytechtreeview.gui geometry:
       slotsize = 70x70 px
       small card (force_use_small_tech_layout = yes) = 72x72 px at (x*70, y*70)
       wide trm_armour_* card = 203x84 px at (x*70-66, y*70-7)
       wide mtg_navaltechs_folder card = 204x72 px at (x*70-131, y*70+1)
Outputs:
  - adaptation/audit_report.json
  - docs/07_STATIC_AUDIT_REPORT.md
"""

import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(r"E:\SteamLibrary\mod_projects\BICE-KR")
BICE = Path(r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613")
BOUNDS_PATH = ROOT / "adaptation" / "bice_12_10_1_folder_bounds.json"


def strip_comments(text: str) -> str:
    return "\n".join(line.split("#", 1)[0] for line in text.splitlines())


def extract_top_blocks(text: str, indent="\t"):
    out = {}
    for m in re.finditer(rf"^{indent}([a-zA-Z0-9_]+)\s*=\s*\{{", text, flags=re.M):
        name = m.group(1)
        i = m.start()
        depth = 0
        started = False
        end = len(text)
        for j in range(i, len(text)):
            if text[j] == "{":
                depth += 1
                started = True
            elif text[j] == "}":
                depth -= 1
                if started and depth == 0:
                    end = j + 1
                    break
        out[name] = text[i:end]
    return out


def card_rect(folder: str, x: int, y: int, is_small: bool):
    px, py = x * 70, y * 70
    if is_small:
        return (px, py, px + 72, py + 72)
    if folder == "mtg_navaltechs_folder":
        return (px - 131, py + 1, px - 131 + 204, py + 1 + 72)
    return (px - 66, py - 7, px - 66 + 203, py - 7 + 84)


def rects_overlap(a, b) -> bool:
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def load_bice_ids():
    b_mods = set()
    for p in (BICE / "common" / "units" / "equipment" / "modules").glob("*.txt"):
        txt = p.read_text(encoding="utf-8-sig", errors="replace")
        b_mods.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", txt, flags=re.M))
    b_eqs = set()
    for p in (BICE / "common" / "units" / "equipment").glob("*.txt"):
        txt = p.read_text(encoding="utf-8-sig", errors="replace")
        b_eqs.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", txt, flags=re.M))
    b_techs = set()
    for p in (BICE / "common" / "technologies").glob("*.txt"):
        txt = p.read_text(encoding="utf-8-sig", errors="replace")
        b_techs.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", txt, flags=re.M))
    b_units = set()
    for p in (BICE / "common" / "units").glob("*.txt"):
        txt = p.read_text(encoding="utf-8-sig", errors="replace")
        b_units.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", txt, flags=re.M))
    # Also include BICE-KR / ported KR custom support units
    for p in (ROOT / "common" / "units").glob("*.txt"):
        txt = p.read_text(encoding="utf-8-sig", errors="replace")
        b_units.update(re.findall(r"^\s+([a-zA-Z0-9_]+)\s*=\s*\{", txt, flags=re.M))
    b_eqs_indented = set()
    for p in (BICE / "common" / "units" / "equipment").glob("*.txt"):
        txt = p.read_text(encoding="utf-8-sig", errors="replace")
        b_eqs_indented.update(re.findall(r"^\t+([a-zA-Z0-9_]+)\s*=\s*\{", txt, flags=re.M))
    b_eqs |= b_eqs_indented
    b_tech_cats = set()
    tt = (BICE / "common" / "technology_tags" / "00_technology.txt").read_text(encoding="utf-8-sig", errors="replace")
    b_tech_cats.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*$", tt, flags=re.M))
    return b_mods, b_eqs, b_techs, b_units, b_tech_cats


def main():
    errors = []
    warnings = []

    b_mods, b_eqs, b_techs, b_units, b_tech_cats = load_bice_ids()
    native_bounds = json.loads(BOUNDS_PATH.read_text(encoding="utf-8"))

    # 1. Brace balance
    checked_syntax = 0
    for ext in ("*.txt", "*.gfx", "*.gui"):
        for p in ROOT.rglob(ext):
            if "adaptation" in p.parts or ".git" in p.parts or "docs" in p.parts:
                continue
            txt = strip_comments(p.read_text(encoding="utf-8-sig"))
            bal = txt.count("{") - txt.count("}")
            checked_syntax += 1
            if bal != 0:
                errors.append(f"BRACE_IMBALANCE: {p.relative_to(ROOT)} delta={bal}")

    # 2. UTF-8 BOM on .yml
    checked_yml = 0
    for p in (ROOT / "localisation").rglob("*.yml"):
        raw = p.read_bytes()
        checked_yml += 1
        if not raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"MISSING_BOM: {p.relative_to(ROOT)}")

    # 3. Collect BICE-KR IDs & detect duplicates
    kr_mods = {}
    for p in (ROOT / "common" / "units" / "equipment" / "modules").glob("*.txt"):
        txt = p.read_text(encoding="utf-8")
        for mid in re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", txt, flags=re.M):
            if mid in kr_mods:
                errors.append(f"DUP_MODULE: {mid} in {p.name} and {kr_mods[mid]}")
            kr_mods[mid] = p.name

    kr_eqs = {}
    kr_eq_archetypes = {}
    for p in (ROOT / "common" / "units" / "equipment").glob("*.txt"):
        txt = p.read_text(encoding="utf-8")
        blocks = extract_top_blocks(txt)
        for eid, blk in blocks.items():
            if eid in kr_eqs:
                errors.append(f"DUP_EQUIPMENT: {eid} in {p.name} and {kr_eqs[eid]}")
            kr_eqs[eid] = p.name
            am = re.search(r"\barchetype\s*=\s*([a-zA-Z0-9_]+)", blk)
            if am:
                kr_eq_archetypes[eid] = am.group(1)

    for eid, arch in kr_eq_archetypes.items():
        if arch not in b_eqs and arch not in kr_eqs:
            errors.append(f"BAD_ARCHETYPE: {eid} -> {arch}")

    # Check equipment `parent` and `default_modules`
    for p in (ROOT / "common" / "units" / "equipment").glob("*.txt"):
        txt = p.read_text(encoding="utf-8")
        for eid, blk in extract_top_blocks(txt).items():
            pm = re.search(r"\bparent\s*=\s*([a-zA-Z0-9_]+)", blk)
            if pm and pm.group(1) not in b_eqs and pm.group(1) not in kr_eqs:
                errors.append(f"BAD_EQ_PARENT: {eid} -> {pm.group(1)}")
            dm = re.search(r"default_modules\s*=\s*\{([^}]*)\}", blk)
            if dm:
                for line in dm.group(1).splitlines():
                    kv = re.match(r"\s*([a-zA-Z0-9_]+)\s*=\s*([a-zA-Z0-9_]+)", line)
                    if kv and kv.group(2) not in (b_mods | set(kr_mods.keys()) | {"empty"}):
                        errors.append(f"BAD_DEFAULT_MOD: {eid} {kv.group(1)}={kv.group(2)}")

    kr_techs = {}
    tech_meta = {}
    for p in (ROOT / "common" / "technologies").glob("*.txt"):
        txt = p.read_text(encoding="utf-8")
        blocks = extract_top_blocks(txt)
        for tid, blk in blocks.items():
            if tid in kr_techs:
                errors.append(f"DUP_TECH: {tid} in {p.name} and {kr_techs[tid]}")
            kr_techs[tid] = p.name

            fm = re.search(r"folder\s*=\s*\{\s*name\s*=\s*([a-zA-Z0-9_]+)\s*position\s*=\s*\{\s*x\s*=\s*(-?\d+)\s*y\s*=\s*(-?\d+)", blk, flags=re.S)
            is_small = bool(re.search(r"force_use_small_tech_layout\s*=\s*yes", blk))
            leads = re.findall(r"leads_to_tech\s*=\s*([a-zA-Z0-9_]+)", blk)

            ee_m = re.search(r"enable_equipments\s*=\s*\{([^}]*)\}", blk)
            eq_refs = ee_m.group(1).split() if ee_m else []

            em_m = re.search(r"enable_equipment_modules\s*=\s*\{([^}]*)\}", blk)
            mod_refs = em_m.group(1).split() if em_m else []

            cm_m = re.search(r"categories\s*=\s*\{([^}]*)\}", blk)
            cat_refs = cm_m.group(1).split() if cm_m else []
            for cr in cat_refs:
                if cr not in b_tech_cats:
                    errors.append(f"BAD_TECH_CATEGORY: {tid} -> {cr}")

            tech_meta[tid] = {
                "file": p.name,
                "folder": fm.group(1) if fm else None,
                "x": int(fm.group(2)) if fm else None,
                "y": int(fm.group(3)) if fm else None,
                "small": is_small,
                "leads": leads,
                "eq_refs": eq_refs,
                "mod_refs": mod_refs,
            }

    all_mods = b_mods | set(kr_mods.keys()) | {"empty"}
    all_eqs = b_eqs | set(kr_eqs.keys())
    all_techs = b_techs | set(kr_techs.keys())

    # 4. Tech cross-refs & paths
    for tid, meta in tech_meta.items():
        if meta["folder"] is None:
            errors.append(f"TECH_NO_FOLDER: {tid}")
        for er in meta["eq_refs"]:
            if er not in all_eqs:
                errors.append(f"BAD_ENABLE_EQ: {tid} -> {er}")
        for mr in meta["mod_refs"]:
            if mr not in all_mods:
                errors.append(f"BAD_ENABLE_MOD: {tid} -> {mr}")
        for lt in meta["leads"]:
            if lt not in all_techs:
                errors.append(f"BAD_PATH_TARGET: {tid} -> {lt}")
            elif lt in tech_meta and tech_meta[lt]["folder"] != meta["folder"]:
                errors.append(f"CROSS_FOLDER_PATH: {tid} ({meta['folder']}) -> {lt} ({tech_meta[lt]['folder']})")

    # 5. Sprites & DDS verification
    sprites = {}
    for p in (ROOT / "interface").glob("*.gfx"):
        txt = p.read_text(encoding="utf-8")
        for m in re.finditer(r'name\s*=\s*"([^"]+)"\s*texturefile\s*=\s*"([^"]+)"', txt, flags=re.S):
            sname, tfile = m.group(1), m.group(2)
            if sname in sprites:
                errors.append(f"DUP_SPRITE: {sname}")
            sprites[sname] = tfile
            tp = ROOT / tfile
            if not tp.exists():
                errors.append(f"MISSING_TEXTURE: {sname} -> {tfile}")
            elif tp.suffix.lower() == ".dds":
                data = tp.read_bytes()
                if len(data) < 128 or data[:4] != b"DDS ":
                    errors.append(f"BAD_DDS_MAGIC: {tfile}")
                else:
                    h, w = struct.unpack_from("<II", data, 12)
                    expected = 128 + w * h * 4
                    if len(data) != expected:
                        errors.append(f"BAD_DDS_SIZE: {tfile} got={len(data)} expected={expected} ({w}x{h})")

    # Ensure every tech has GFX_<tid>_medium
    for tid in kr_techs:
        med = f"GFX_{tid}_medium"
        if med not in sprites:
            errors.append(f"MISSING_TECH_SPRITE: {med}")

    # 6. HTD & HSD variant reference checks
    variant_count = 0
    for p in (ROOT / "common" / "scripted_effects").glob("bicekr_h*.txt"):
        txt = p.read_text(encoding="utf-8")
        for m in re.finditer(r"create_equipment_variant\s*=\s*\{", txt):
            variant_count += 1
            i = m.start()
            depth = 0
            started = False
            end = len(txt)
            for j in range(i, len(txt)):
                if txt[j] == "{":
                    depth += 1
                    started = True
                elif txt[j] == "}":
                    depth -= 1
                    if started and depth == 0:
                        end = j + 1
                        break
            blk = txt[i:end]
            tm = re.search(r"\btype\s*=\s*([a-zA-Z0-9_]+)", blk)
            im = re.search(r'\bicon\s*=\s*"([^"]+)"', blk)
            if tm and tm.group(1) not in all_eqs:
                errors.append(f"BAD_VARIANT_TYPE: {p.name} -> {tm.group(1)}")
            if im and im.group(1) not in sprites:
                errors.append(f"BAD_VARIANT_ICON: {p.name} -> {im.group(1)}")
            mm = re.search(r"modules\s*=\s*\{([^}]*)\}", blk)
            if mm:
                for line in mm.group(1).splitlines():
                    kv = re.match(r"\s*([a-zA-Z0-9_]+)\s*=\s*([a-zA-Z0-9_]+)", line)
                    if kv and kv.group(2) not in all_mods:
                        errors.append(f"BAD_VARIANT_MOD: {p.name} {kv.group(1)}={kv.group(2)}")

    # 6b. AI Templates, AI Equipment, AI Strategy & Scripted Trigger cross-checks
    ai_tpl_units_checked = 0
    nested_modifier_bugs = 0
    for p in (ROOT / "common" / "ai_templates").glob("*.txt"):
        txt = strip_comments(p.read_text(encoding="utf-8"))
        # Detect invalid nested `modifier = { ... modifier = {` syntax
        for m in re.finditer(r"\bmodifier\s*=\s*\{", txt):
            i = m.end()
            depth = 1
            for j in range(i, len(txt)):
                if txt[j] == "{":
                    depth += 1
                elif txt[j] == "}":
                    depth -= 1
                    if depth == 0:
                        inner = txt[i:j]
                        if re.search(r"\bmodifier\s*=\s*\{", inner):
                            nested_modifier_bugs += 1
                            errors.append(f"NESTED_MODIFIER_BUG: {p.name} at offset {m.start()}")
                        break
        for blk_m in re.finditer(r"(?:support|regiments|regimental_support)\s*=\s*\{([^}]*)\}", txt):
            for u_m in re.finditer(r"([a-zA-Z0-9_]+)\s*=\s*\d+", blk_m.group(1)):
                ai_tpl_units_checked += 1
                if u_m.group(1) not in b_units:
                    errors.append(f"BAD_AI_TEMPLATE_UNIT: {p.name} -> {u_m.group(1)}")

    ai_eq_designs_checked = 0
    for p in (ROOT / "common" / "ai_equipment").glob("*.txt"):
        txt = strip_comments(p.read_text(encoding="utf-8"))
        for tm in re.finditer(r"target_variant\s*=\s*\{", txt):
            ai_eq_designs_checked += 1
            i = tm.start()
            depth = 0; started = False; end = len(txt)
            for j in range(i, len(txt)):
                if txt[j] == "{": depth += 1; started = True
                elif txt[j] == "}":
                    depth -= 1
                    if started and depth == 0: end = j + 1; break
            blk = txt[i:end]
            t_m = re.search(r"\btype\s*=\s*([a-zA-Z0-9_]+)", blk)
            if t_m and t_m.group(1) not in all_eqs:
                errors.append(f"BAD_AI_EQ_TYPE: {p.name} -> {t_m.group(1)}")
            mm = re.search(r"modules\s*=\s*\{([^}]*)\}", blk)
            if mm:
                for line in mm.group(1).splitlines():
                    kv = re.match(r"\s*([a-zA-Z0-9_]+)\s*=\s*([a-zA-Z0-9_]+)", line)
                    if kv and kv.group(2) not in all_mods:
                        errors.append(f"BAD_AI_EQ_MOD: {p.name} {kv.group(1)}={kv.group(2)}")

    ai_strat_checked = 0
    ai_tech_refs_checked = 0
    valid_eq_cats = {
        "armor", "infantry", "artillery", "fighter", "cas", "tactical_bomber",
        "naval_bomber", "strategic_bomber", "capital_ship", "carrier", "screen_ship",
        "submarine", "convoy", "mechanized", "motorized", "anti_tank", "anti_air", "support",
        "kr667_trade_equipment",
    }
    for p in (ROOT / "common" / "ai_strategy").glob("*.txt"):
        txt = strip_comments(p.read_text(encoding="utf-8"))
        for vm in re.finditer(r"type\s*=\s*(?:equipment_variant_production_factor|production_upgrade_desire_offset)\s+id\s*=\s*([a-zA-Z0-9_]+)", txt):
            ai_strat_checked += 1
            if vm.group(1) not in all_eqs and vm.group(1) not in valid_eq_cats:
                errors.append(f"BAD_AI_STRAT_EQ: {p.name} -> {vm.group(1)}")
        for rm in re.finditer(r"type\s*=\s*(?:research_tech|research_weight_factor)\s+id\s*=\s*([a-zA-Z0-9_]+)", txt):
            ai_tech_refs_checked += 1
            if rm.group(1) not in all_techs:
                errors.append(f"BAD_AI_STRAT_TECH: {p.name} -> {rm.group(1)}")
        for ht in re.finditer(r"\b(?:has_tech|can_research|is_researching_technology)\s*=\s*([a-zA-Z0-9_]+)", txt):
            ai_tech_refs_checked += 1
            if ht.group(1) not in all_techs:
                errors.append(f"BAD_AI_STRAT_HASTECH: {p.name} -> {ht.group(1)}")

    # Verify all has_tech inside ported scripted_triggers resolve too
    for p in (ROOT / "common" / "scripted_triggers").glob("*.txt"):
        txt = strip_comments(p.read_text(encoding="utf-8"))
        for ht in re.finditer(r"\bhas_tech\s*=\s*([a-zA-Z0-9_]+)", txt):
            ai_tech_refs_checked += 1
            if ht.group(1) not in all_techs:
                errors.append(f"BAD_TRIG_HASTECH: {p.name} -> {ht.group(1)}")

    # 7. Pixel-accurate tech-card overlap check (KR vs KR AND KR vs native BICE 12.10.1)
    by_folder = {}
    for tid, meta in tech_meta.items():
        if meta["folder"]:
            by_folder.setdefault(meta["folder"], []).append((tid, meta))

    overlaps = []
    for folder, items in sorted(by_folder.items()):
        # KR vs KR
        for i in range(len(items)):
            t1, m1 = items[i]
            r1 = card_rect(folder, m1["x"], m1["y"], m1["small"])
            for j in range(i + 1, len(items)):
                t2, m2 = items[j]
                r2 = card_rect(folder, m2["x"], m2["y"], m2["small"])
                if rects_overlap(r1, r2):
                    overlaps.append({"kind": "KR_vs_KR", "folder": folder, "a": t1, "b": t2, "pos_a": [m1["x"], m1["y"]], "pos_b": [m2["x"], m2["y"]]})
        # KR vs native (assume native could be wide card for worst-case conservative check!)
        nat_xy = native_bounds.get(folder, {}).get("xy", [])
        for t1, m1 in items:
            r1 = card_rect(folder, m1["x"], m1["y"], m1["small"])
            for nx, ny in nat_xy:
                rn = card_rect(folder, nx, ny, False)  # worst-case wide native card
                if rects_overlap(r1, rn):
                    overlaps.append({"kind": "KR_vs_NATIVE_WIDE", "folder": folder, "a": t1, "b": f"native@({nx},{ny})", "pos_a": [m1["x"], m1["y"]], "pos_b": [nx, ny]})

    for ov in overlaps:
        errors.append(f"TECH_OVERLAP({ov['kind']}): {ov['folder']} {ov['a']}@{ov['pos_a']} vs {ov['b']}@{ov['pos_b']}")

    report = {
        "syntax_files_checked": checked_syntax,
        "yml_files_checked": checked_yml,
        "modules": len(kr_mods),
        "equipments": len(kr_eqs),
        "technologies": len(kr_techs),
        "variants": variant_count,
        "sprites": len(sprites),
        "ai_template_units_checked": ai_tpl_units_checked,
        "ai_equipment_designs_checked": ai_eq_designs_checked,
        "ai_strategy_eq_refs_checked": ai_strat_checked,
        "ai_tech_refs_checked": ai_tech_refs_checked,
        "nested_modifier_bugs": nested_modifier_bugs,
        "folders_audited": len(by_folder),
        "overlaps": len(overlaps),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors[:50],
        "warnings": warnings[:50],
    }
    (ROOT / "adaptation" / "audit_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    md = f"""# BICE-KR 静态审核报告（Static Audit Report）

> 说明：本报告为离线脚本静态校验结果（[audit_bice_kr.py](../tools/audit_bice_kr.py)），未启动 HOI4 实机运行。

## 汇总指标
| 校验项 | 结果 |
|---|---:|
| 语法大括号检查文件数（`.txt`/`.gfx`/`.gui`） | {checked_syntax} |
| 本地化 BOM 检查文件数（`.yml`） | {checked_yml} |
| 新增模块数（`equipment_modules`） | {len(kr_mods)} |
| 新增底盘/船体数（`equipments`） | {len(kr_eqs)} |
| 新增科技数（`technologies`） | {len(kr_techs)} |
| HTD / HSD 史实预设数（`create_equipment_variant`） | {variant_count} |
| 注册精灵与 `.dds` 校验数 | {len(sprites)} |
| AI 编制营连校验条目（`common/ai_templates/`） | {ai_tpl_units_checked} |
| AI 舰船蓝图校验条目（`common/ai_equipment/`） | {ai_eq_designs_checked} |
| AI 生产策略装备引用校验（`common/ai_strategy/`） | {ai_strat_checked} |
| AI 策略与触发器科技引用校验（`has_tech`/`research_*`） | {ai_tech_refs_checked} |
| AI 模板嵌套 `modifier` 语法缺陷检出 | **{nested_modifier_bugs}** |
| 审核科技树分页数 | {len(by_folder)} |
| 像素级卡片重叠数（含 KR vs 原生宽卡最严校验） | **{len(overlaps)}** |
| **总错误数（Errors）** | **{len(errors)}** |
| 总警告数（Warnings） | {len(warnings)} |

## 校验方法
1. 按 `BICE 12.10.1` `countrytechtreeview.gui` 真实尺寸建模：`slotsize = 70×70 px`，小卡片 `72×72 px`，`trm_armour_*` 宽卡片 `203×84 px`（偏移 `-66, -7`），`mtg_navaltechs_folder` 宽卡片 `204×72 px`（偏移 `-131, +1`）。
2. 所有 `create_equipment_variant` 的 `type` / `icon` / `modules` 全部对照 `BICE 12.10.1 ∪ BICE-KR` 实盘全集校验。
3. 所有 `.dds` 贴图逐文件校验 `b"DDS "` 头及 `128 + W×H×4` 字节精确匹配。

## 错误明细
{"无错误 ✅" if not errors else chr(10).join(f"- `{e}`" for e in errors[:50])}
"""
    (ROOT / "docs" / "07_STATIC_AUDIT_REPORT.md").write_text(md, encoding="utf-8")

    print("=== STATIC AUDIT SUMMARY ===")
    for k in ("syntax_files_checked", "yml_files_checked", "modules", "equipments", "technologies", "variants", "sprites", "ai_template_units_checked", "ai_equipment_designs_checked", "ai_strategy_eq_refs_checked", "ai_tech_refs_checked", "nested_modifier_bugs", "folders_audited", "overlaps", "error_count"):
        print(f"  {k}: {report[k]}")
    if errors:
        print("ERRORS:")
        for e in errors[:20]:
            print(" ", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
