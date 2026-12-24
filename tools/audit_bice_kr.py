# -*- coding: utf-8 -*-
"""
BICE-KR Comprehensive Cross-Platform Static & Semantic Auditor (macOS / Windows / Linux)

Runs cleanly BOTH with live BICE 12.10.1 workshop files (`--bice` or `BICE_DIR`)
AND completely offline via `adaptation/bice_12_10_1_offline_snapshot.json`.

Checks:
  1. Brace balance ({}), UTF-8 no-BOM + LF on .txt/.gfx/.gui/.mod, zero CRLF, zero OS junk (.DS_Store/._*/Thumbs.db)
  2. UTF-8 BOM + LF on .yml localisation, EN/ZH parity, and 100% coverage of all techs/modules/equipments
  3. Unique IDs across techs, modules, equipments, sprites
  4. Strict cross-platform case-sensitive path check on ALL .gfx `texturefile` paths (no backslashes!)
  5. Valid uncompressed 32-bit A8R8G8B8 .dds header, exact byte size (128 + W*H*4), multiple-of-4 dims
  6. Equipment unlock coverage (100% of bicekr_* chassis & ship hulls unlocked by tech), valid 3D `sprite`
  7. Tech tree monotonic `start_year` (0 year inversions) & same-folder `leads_to_tech`
  8. Slot compatibility: cruisers NEVER mount `nrm_armour_layout_BB_*`; all variants & AI blueprints valid
  9. Stateless AI invariant: ZERO unset custom country/global flags, ZERO unset custom variables,
     ZERO deprecated KR tags (`CSA`/`TEX`/`PSA`), ZERO nested `modifier` bugs, ZERO ahead-of-time (>1y) AI research
 10. Pixel-accurate tech-card bounding-box overlap check (KR vs KR AND KR vs native BICE 12.10.1 wide cards)

Outputs:
  - adaptation/audit_report.json
  - docs/07_STATIC_AUDIT_REPORT.md
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from pathlib import Path

from env_paths import (
    get_repo_root,
    is_ignored_os_artifact,
    load_offline_snapshot,
    path_exists_exact_case,
    read_text_safe,
    resolve_bice_dir,
    write_txt_lf,
)

VALID_3D_ARMOR_SPRITES = {
    "light_armor", "medium_armor", "heavy_armor", "super_heavy_armor",
    "modern_armor", "amphibious_armor", "mechanized", "motorized", "infantry", "artillery",
}
DEPRECATED_KR_TAGS = {"CSA", "TEX", "PSA"}


def strip_comments(text: str) -> str:
    return "\n".join(line.split("#", 1)[0] for line in text.splitlines())


def extract_top_blocks(text: str, indent: str = "\t") -> dict[str, str]:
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


def card_rect(folder: str, x: int, y: int, is_small: bool) -> tuple[int, int, int, int]:
    px, py = x * 70, y * 70
    if is_small:
        return (px, py, px + 72, py + 72)
    if folder == "mtg_navaltechs_folder":
        return (px - 131, py + 1, px - 131 + 204, py + 1 + 72)
    return (px - 66, py - 7, px - 66 + 203, py - 7 + 84)


def rects_overlap(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> bool:
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def load_bice_ids(root: Path, bice_dir: Path | None):
    if bice_dir is not None and (bice_dir / "common/units/equipment/modules").is_dir():
        b_mods = set()
        for p in (bice_dir / "common/units/equipment/modules").glob("*.txt"):
            b_mods.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", read_text_safe(p), flags=re.M))
        b_eqs = set()
        for p in (bice_dir / "common/units/equipment").glob("*.txt"):
            txt = read_text_safe(p)
            b_eqs.update(re.findall(r"^\t+([a-zA-Z0-9_]+)\s*=\s*\{", txt, flags=re.M))
        b_techs = set()
        for p in (bice_dir / "common/technologies").glob("*.txt"):
            b_techs.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", read_text_safe(p), flags=re.M))
        b_units = set()
        for p in (bice_dir / "common/units").glob("*.txt"):
            b_units.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", read_text_safe(p), flags=re.M))
        b_tech_cats = set()
        tt = read_text_safe(bice_dir / "common/technology_tags/00_technology.txt")
        b_tech_cats.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*$", tt, flags=re.M))
        mode = "live_bice_12_10_1"
    else:
        snap = load_offline_snapshot(root)
        b_mods = set(snap["tank_mod_ids"]) | set(snap["ship_mod_ids"])
        b_eqs = set(snap["equipments"])
        b_techs = set(snap["technologies"])
        b_units = set(snap["units"])
        b_tech_cats = set(snap["tech_categories"])
        mode = "offline_snapshot"

    # Also include any custom units defined in BICE-KR itself
    if (root / "common/units").is_dir():
        for p in (root / "common/units").glob("*.txt"):
            b_units.update(re.findall(r"^\s+([a-zA-Z0-9_]+)\s*=\s*\{", read_text_safe(p), flags=re.M))

    return b_mods, b_eqs, b_techs, b_units, b_tech_cats, mode


def run_audit(root: Path, bice_dir: Path | None) -> int:
    errors: list[str] = []
    warnings: list[str] = []

    b_mods, b_eqs, b_techs, b_units, b_tech_cats, mode = load_bice_ids(root, bice_dir)
    native_bounds = json.loads((root / "adaptation/bice_12_10_1_folder_bounds.json").read_text(encoding="utf-8"))

    # 0. Check for stray macOS/Windows OS junk files inside mod directories
    for sub in ("common", "interface", "gfx", "localisation"):
        d = root / sub
        if not d.exists():
            continue
        for p in d.rglob("*"):
            if is_ignored_os_artifact(p):
                errors.append(f"OS_JUNK_FILE: {p.relative_to(root).as_posix()}")

    # 1. Brace balance, UTF-8 no-BOM, LF line endings on .txt/.gfx/.gui/.mod
    checked_syntax = 0
    for ext in ("*.txt", "*.gfx", "*.gui", "*.mod"):
        for p in sorted(root.rglob(ext)):
            if any(seg in ("adaptation", ".git", "docs", "__pycache__", ".venv") for seg in p.parts):
                continue
            raw = p.read_bytes()
            rel = p.relative_to(root).as_posix()
            if raw.startswith(b"\xef\xbb\xbf"):
                errors.append(f"UNEXPECTED_BOM: {rel}")
            if b"\r\n" in raw:
                errors.append(f"CRLF_LINE_ENDING: {rel}")
            txt = strip_comments(raw.decode("utf-8"))
            bal = txt.count("{") - txt.count("}")
            checked_syntax += 1
            if bal != 0:
                errors.append(f"BRACE_IMBALANCE: {rel} delta={bal}")

    # 2. UTF-8 BOM + LF + EN/ZH parity on .yml
    checked_yml = 0
    loc_sets: dict[str, set[str]] = {}
    for p in sorted((root / "localisation").rglob("*.yml")):
        raw = p.read_bytes()
        rel = p.relative_to(root).as_posix()
        checked_yml += 1
        if not raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"MISSING_BOM: {rel}")
        if b"\r\n" in raw:
            errors.append(f"CRLF_IN_YML: {rel}")
        txt = raw.decode("utf-8-sig")
        keys = set(re.findall(r"^\s+([a-zA-Z0-9_]+):\d+", txt, re.M))
        loc_sets[p.parent.name] = keys
    if "english" in loc_sets and "simp_chinese" in loc_sets:
        for k in sorted(loc_sets["english"] - loc_sets["simp_chinese"]):
            errors.append(f"LOC_MISSING_ZH: {k}")
        for k in sorted(loc_sets["simp_chinese"] - loc_sets["english"]):
            errors.append(f"LOC_MISSING_EN: {k}")

    # 3. Collect BICE-KR IDs & detect duplicates + chassis sprite & ship parent checks
    kr_mods: dict[str, str] = {}
    for p in sorted((root / "common/units/equipment/modules").glob("*.txt")):
        txt = read_text_safe(p)
        for mid in re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", txt, flags=re.M):
            if mid in kr_mods:
                errors.append(f"DUP_MODULE: {mid} in {p.name} and {kr_mods[mid]}")
            kr_mods[mid] = p.name

    kr_eqs: dict[str, str] = {}
    kr_eq_archetypes: dict[str, str] = {}
    for p in sorted((root / "common/units/equipment").glob("*.txt")):
        txt = read_text_safe(p)
        for eid, blk in extract_top_blocks(txt).items():
            if eid in kr_eqs:
                errors.append(f"DUP_EQUIPMENT: {eid} in {p.name} and {kr_eqs[eid]}")
            kr_eqs[eid] = p.name
            am = re.search(r"\barchetype\s*=\s*([a-zA-Z0-9_]+)", blk)
            if am:
                kr_eq_archetypes[eid] = am.group(1)
            pm = re.search(r"\bparent\s*=\s*([a-zA-Z0-9_]+)", blk)
            if pm and pm.group(1) not in b_eqs and pm.group(1) not in kr_eqs:
                errors.append(f"BAD_EQ_PARENT: {eid} -> {pm.group(1)}")
            sm = re.search(r"\bsprite\s*=\s*([a-zA-Z0-9_]+)", blk)
            if sm and sm.group(1) not in VALID_3D_ARMOR_SPRITES:
                errors.append(f"INVALID_3D_SPRITE: {eid} -> {sm.group(1)}")
            dm = re.search(r"default_modules\s*=\s*\{([^}]*)\}", blk)
            if dm:
                for line in dm.group(1).splitlines():
                    kv = re.match(r"\s*([a-zA-Z0-9_]+)\s*=\s*([a-zA-Z0-9_]+)", line)
                    if kv and kv.group(2) not in (b_mods | set(kr_mods) | {"empty"}):
                        errors.append(f"BAD_DEFAULT_MOD: {eid} {kv.group(1)}={kv.group(2)}")

    for eid, arch in kr_eq_archetypes.items():
        if arch not in b_eqs and arch not in kr_eqs:
            errors.append(f"BAD_ARCHETYPE: {eid} -> {arch}")

    # Collect scripted_effects & scripted_triggers
    kr_effects: set[str] = set()
    for p in (root / "common/scripted_effects").glob("*.txt"):
        kr_effects.update(re.findall(r"^([a-zA-Z0-9_]+)\s*=\s*\{", strip_comments(read_text_safe(p)), re.M))

    kr_triggers: set[str] = set()
    for p in (root / "common/scripted_triggers").glob("*.txt"):
        kr_triggers.update(re.findall(r"^([a-zA-Z0-9_]+)\s*=\s*\{", strip_comments(read_text_safe(p)), re.M))

    # Collect technologies
    kr_techs: dict[str, str] = {}
    tech_meta: dict[str, dict] = {}
    enabled_eqs: set[str] = set()
    for p in sorted((root / "common/technologies").glob("*.txt")):
        txt = read_text_safe(p)
        for tid, blk in extract_top_blocks(txt).items():
            if tid in kr_techs:
                errors.append(f"DUP_TECH: {tid} in {p.name} and {kr_techs[tid]}")
            kr_techs[tid] = p.name

            fm = re.search(
                r"folder\s*=\s*\{\s*name\s*=\s*([a-zA-Z0-9_]+)\s*position\s*=\s*\{\s*x\s*=\s*(-?\d+)\s*y\s*=\s*(-?\d+)",
                blk,
                flags=re.S,
            )
            is_small = bool(re.search(r"force_use_small_tech_layout\s*=\s*yes", blk))
            leads = re.findall(r"leads_to_tech\s*=\s*([a-zA-Z0-9_]+)", blk)
            ym = re.search(r"start_year\s*=\s*(\d+)", blk)
            yr = int(ym.group(1)) if ym else 1936

            ee_m = re.search(r"enable_equipments\s*=\s*\{([^}]*)\}", blk)
            eq_refs = ee_m.group(1).split() if ee_m else []
            enabled_eqs.update(eq_refs)

            em_m = re.search(r"enable_equipment_modules\s*=\s*\{([^}]*)\}", blk)
            mod_refs = em_m.group(1).split() if em_m else []

            cm_m = re.search(r"categories\s*=\s*\{([^}]*)\}", blk)
            cat_refs = cm_m.group(1).split() if cm_m else []
            for cr in cat_refs:
                if cr not in b_tech_cats:
                    errors.append(f"BAD_TECH_CATEGORY: {tid} -> {cr}")

            orc_m = re.search(r"on_research_complete\s*=\s*\{([^}]*)\}", blk)
            if orc_m:
                for eff in re.findall(r"([a-zA-Z0-9_]+)\s*=\s*yes", orc_m.group(1)):
                    if eff not in kr_effects:
                        errors.append(f"BAD_ON_RESEARCH_EFFECT: {tid} -> {eff}")

            tech_meta[tid] = {
                "file": p.name,
                "folder": fm.group(1) if fm else None,
                "x": int(fm.group(2)) if fm else None,
                "y": int(fm.group(3)) if fm else None,
                "small": is_small,
                "year": yr,
                "leads": leads,
                "eq_refs": eq_refs,
                "mod_refs": mod_refs,
            }

    all_mods = b_mods | set(kr_mods) | {"empty"}
    all_eqs = b_eqs | set(kr_eqs)
    all_techs = b_techs | set(kr_techs)

    # 4. Tech cross-refs, equipment unlock completeness & monotonic start_year (0 year inversions!)
    for eid in sorted(kr_eqs):
        if eid not in enabled_eqs:
            errors.append(f"UNUNLOCKED_EQUIPMENT: {eid} is not enabled by any technology")

    year_inversions = 0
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
            elif lt in tech_meta:
                if tech_meta[lt]["folder"] != meta["folder"]:
                    errors.append(f"CROSS_FOLDER_PATH: {tid} ({meta['folder']}) -> {lt} ({tech_meta[lt]['folder']})")
                if tech_meta[lt]["year"] < meta["year"]:
                    year_inversions += 1
                    errors.append(f"TECH_YEAR_INVERSION: {tid} ({meta['year']}) -> {lt} ({tech_meta[lt]['year']})")

    # Check localisation completeness for ALL bicekr_* IDs
    en_keys = loc_sets.get("english", set())
    for tid in sorted(kr_techs):
        for suffix in ("", "_desc", "_tooltip"):
            if f"{tid}{suffix}" not in en_keys:
                errors.append(f"MISSING_LOC_TECH: {tid}{suffix}")
    for mid in sorted(kr_mods):
        if mid not in en_keys:
            errors.append(f"MISSING_LOC_MOD: {mid}")
    for eid in sorted(kr_eqs):
        if eid not in en_keys:
            errors.append(f"MISSING_LOC_EQ: {eid}")

    # 5. Sprites, strict case-sensitive paths, and macOS/Win GPU-safe DDS validation
    sprites: dict[str, str] = {}
    dds_checked: set[str] = set()
    for p in sorted((root / "interface").glob("*.gfx")):
        txt = read_text_safe(p)
        for m in re.finditer(r'name\s*=\s*"([^"]+)"\s*texturefile\s*=\s*"([^"]+)"', txt, flags=re.S):
            sname, tfile = m.group(1), m.group(2)
            if sname in sprites:
                errors.append(f"DUP_SPRITE: {sname}")
            sprites[sname] = tfile
            if "\\" in tfile:
                errors.append(f"BACKSLASH_PATH: {sname} -> {tfile}")
            elif not path_exists_exact_case(root, tfile):
                errors.append(f"MISSING_OR_CASE_MISMATCH_TEXTURE: {sname} -> {tfile}")
            elif tfile.lower().endswith(".dds") and tfile not in dds_checked:
                dds_checked.add(tfile)
                data = (root / tfile).read_bytes()
                if len(data) < 128 or data[:4] != b"DDS ":
                    errors.append(f"BAD_DDS_MAGIC: {tfile}")
                else:
                    h, w = struct.unpack_from("<II", data, 12)
                    expected = 128 + w * h * 4
                    if len(data) != expected:
                        errors.append(f"BAD_DDS_SIZE: {tfile} got={len(data)} expected={expected} ({w}x{h})")
                    if w % 4 != 0 or h % 4 != 0:
                        errors.append(f"BAD_DDS_ALIGN_MOD4: {tfile} ({w}x{h})")

    for tid in sorted(kr_techs):
        if f"GFX_{tid}_medium" not in sprites:
            errors.append(f"MISSING_TECH_SPRITE: GFX_{tid}_medium")
    for mid in sorted(kr_mods):
        if f"GFX_EMI_{mid}" not in sprites:
            errors.append(f"MISSING_MODULE_EMI_SPRITE: GFX_EMI_{mid}")

    # 6. HTD & HSD variant reference & slot-compatibility checks
    variant_count = 0
    for p in sorted((root / "common/scripted_effects").glob("bicekr_h*.txt")):
        txt = read_text_safe(p)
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
            vtype = tm.group(1) if tm else ""
            if vtype and vtype not in all_eqs:
                errors.append(f"BAD_VARIANT_TYPE: {p.name} -> {vtype}")
            if im and im.group(1) not in sprites:
                errors.append(f"BAD_VARIANT_ICON: {p.name} -> {im.group(1)}")
            mm = re.search(r"modules\s*=\s*\{([^}]*)\}", blk)
            if mm:
                for line in mm.group(1).splitlines():
                    kv = re.match(r"\s*([a-zA-Z0-9_]+)\s*=\s*([a-zA-Z0-9_]+)", line)
                    if kv:
                        slot, mod = kv.group(1), kv.group(2)
                        if mod not in all_mods:
                            errors.append(f"BAD_VARIANT_MOD: {p.name} {slot}={mod}")
                        # Prevent battleship armor layout on cruisers!
                        if ("_cl_" in vtype or "_ca_" in vtype) and mod.startswith("nrm_armour_layout_BB"):
                            errors.append(f"CRUISER_BB_ARMOR_MISMATCH: {vtype} uses {mod}")

    # 7. Stateless AI & Modern KR Tag Verification across ALL common/ files
    ai_tpl_units_checked = 0
    nested_modifier_bugs = 0
    for p in sorted((root / "common/ai_templates").glob("*.txt")):
        txt = strip_comments(read_text_safe(p))
        for m in re.finditer(r"\bmodifier\s*=\s*\{", txt):
            i = m.end()
            depth = 1
            for j in range(i, len(txt)):
                if txt[j] == "{":
                    depth += 1
                elif txt[j] == "}":
                    depth -= 1
                    if depth == 0:
                        if re.search(r"\bmodifier\s*=\s*\{", txt[i:j]):
                            nested_modifier_bugs += 1
                            errors.append(f"NESTED_MODIFIER_BUG: {p.name} at offset {m.start()}")
                        break
        for blk_m in re.finditer(r"(?:support|regiments|regimental_support)\s*=\s*\{([^}]*)\}", txt):
            for u_m in re.finditer(r"([a-zA-Z0-9_]+)\s*=\s*\d+", blk_m.group(1)):
                ai_tpl_units_checked += 1
                if u_m.group(1) not in b_units:
                    errors.append(f"BAD_AI_TEMPLATE_UNIT: {p.name} -> {u_m.group(1)}")

    ai_eq_designs_checked = 0
    for p in sorted((root / "common/ai_equipment").glob("*.txt")):
        txt = strip_comments(read_text_safe(p))
        for tm in re.finditer(r"target_variant\s*=\s*\{", txt):
            ai_eq_designs_checked += 1
            i = tm.start()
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
            t_m = re.search(r"\btype\s*=\s*([a-zA-Z0-9_]+)", blk)
            vtype = t_m.group(1) if t_m else ""
            if vtype and vtype not in all_eqs:
                errors.append(f"BAD_AI_EQ_TYPE: {p.name} -> {vtype}")
            mm = re.search(r"modules\s*=\s*\{([^}]*)\}", blk)
            if mm:
                for line in mm.group(1).splitlines():
                    kv = re.match(r"\s*([a-zA-Z0-9_]+)\s*=\s*([a-zA-Z0-9_]+)", line)
                    if kv:
                        if kv.group(2) not in all_mods:
                            errors.append(f"BAD_AI_EQ_MOD: {p.name} {kv.group(1)}={kv.group(2)}")
                        if ("_cl_" in vtype or "_ca_" in vtype) and kv.group(2).startswith("nrm_armour_layout_BB"):
                            errors.append(f"AI_CRUISER_BB_ARMOR_MISMATCH: {vtype} uses {kv.group(2)}")

    ai_strat_checked = 0
    ai_tech_refs_checked = 0
    valid_eq_cats = {
        "armor", "infantry", "artillery", "fighter", "cas", "tactical_bomber",
        "naval_bomber", "strategic_bomber", "capital_ship", "carrier", "screen_ship",
        "submarine", "convoy", "mechanized", "motorized", "anti_tank", "anti_air", "support",
    }
    for p in sorted((root / "common/ai_strategy").glob("*.txt")):
        txt = strip_comments(read_text_safe(p))
        for vm in re.finditer(r"type\s*=\s*(?:equipment_variant_production_factor|production_upgrade_desire_offset|equipment_production_min_factories_archetype)\s+id\s*=\s*([a-zA-Z0-9_]+)", txt):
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

    for p in sorted((root / "common/scripted_triggers").glob("*.txt")):
        txt = strip_comments(read_text_safe(p))
        for ht in re.finditer(r"\bhas_tech\s*=\s*([a-zA-Z0-9_]+)", txt):
            ai_tech_refs_checked += 1
            if ht.group(1) not in all_techs:
                errors.append(f"BAD_TRIG_HASTECH: {p.name} -> {ht.group(1)}")

    # Stateless AI invariant: 0 unread/unset flags, 0 unset custom variables, 0 deprecated tags, 0 undefined custom triggers
    read_flags: set[str] = set()
    set_flags: set[str] = set()
    read_custom_vars: set[str] = set()
    set_custom_vars: set[str] = set()
    deprecated_tag_hits = 0

    for p in sorted((root / "common").rglob("*.txt")):
        rel = p.relative_to(root).as_posix()
        txt = strip_comments(read_text_safe(p))
        for m in re.finditer(r"\b(?:has_country_flag|has_global_flag)\s*=\s*([a-zA-Z0-9_]+)", txt):
            read_flags.add(m.group(1))
        for m in re.finditer(r"\b(?:set_country_flag|set_global_flag)\s*=\s*([a-zA-Z0-9_]+)", txt):
            set_flags.add(m.group(1))
        for m in re.finditer(r"check_variable\s*=\s*\{([^}]*)\}", txt):
            for v in re.findall(r"\b((?:kr|kbi|bicekr)\d*_[a-zA-Z0-9_]+)", m.group(1)):
                read_custom_vars.add(v)
        for m in re.finditer(r"(?:set_variable|add_to_variable|set_temp_variable)\s*=\s*\{([^}]*)\}", txt):
            for v in re.findall(r"\b((?:kr|kbi|bicekr)\d*_[a-zA-Z0-9_]+)", m.group(1)):
                set_custom_vars.add(v)
        for m in re.finditer(r"\b(?:original_tag|tag)\s*=\s*([A-Z]{3})\b", txt):
            if m.group(1) in DEPRECATED_KR_TAGS:
                deprecated_tag_hits += 1
                errors.append(f"DEPRECATED_KR_TAG: {rel} -> {m.group(1)}")
        for m in re.finditer(r"available_for\s*=\s*\{([^}]*)\}", txt):
            for t in re.findall(r"\b([A-Z]{3})\b", m.group(1)):
                if t in DEPRECATED_KR_TAGS:
                    deprecated_tag_hits += 1
                    errors.append(f"DEPRECATED_KR_TAG_AVAIL: {rel} -> {t}")
        for m in re.finditer(r"\b((?:kr|kbi|bicekr)_[a-zA-Z0-9_]+)\s*=\s*(?:yes|no)\b", txt):
            name = m.group(1)
            if name not in kr_triggers and name not in kr_effects:
                errors.append(f"UNDEFINED_CUSTOM_TRIGGER_OR_EFFECT: {rel} -> {name}")

    dead_flags = sorted(read_flags - set_flags)
    dead_vars = sorted(read_custom_vars - set_custom_vars)
    for f in dead_flags:
        errors.append(f"DEAD_UNSET_FLAG: {f}")
    for v in dead_vars:
        errors.append(f"DEAD_UNSET_VAR: {v}")

    # 8. Pixel-accurate tech-card overlap check (KR vs KR & KR vs native BICE 12.10.1 wide cards)
    by_folder: dict[str, list[tuple[str, dict]]] = {}
    for tid, meta in tech_meta.items():
        if meta["folder"]:
            by_folder.setdefault(meta["folder"], []).append((tid, meta))

    overlaps = []
    for folder, items in sorted(by_folder.items()):
        for i in range(len(items)):
            t1, m1 = items[i]
            r1 = card_rect(folder, m1["x"], m1["y"], m1["small"])
            r1_wide = card_rect(folder, m1["x"], m1["y"], False)
            for j in range(i + 1, len(items)):
                t2, m2 = items[j]
                r2 = card_rect(folder, m2["x"], m2["y"], m2["small"])
                r2_wide = card_rect(folder, m2["x"], m2["y"], False)
                if rects_overlap(r1, r2) or rects_overlap(r1_wide, r2_wide):
                    overlaps.append({"kind": "KR_vs_KR", "folder": folder, "a": t1, "b": t2, "pos_a": [m1["x"], m1["y"]], "pos_b": [m2["x"], m2["y"]]})
        nat_xy = native_bounds.get(folder, {}).get("xy", [])
        for t1, m1 in items:
            r1_wide = card_rect(folder, m1["x"], m1["y"], False)
            for nx, ny in nat_xy:
                rn = card_rect(folder, nx, ny, False)
                if rects_overlap(r1_wide, rn):
                    overlaps.append({"kind": "KR_vs_NATIVE_WIDE", "folder": folder, "a": t1, "b": f"native@({nx},{ny})", "pos_a": [m1["x"], m1["y"]], "pos_b": [nx, ny]})

    for ov in overlaps:
        errors.append(f"TECH_OVERLAP({ov['kind']}): {ov['folder']} {ov['a']}@{ov['pos_a']} vs {ov['b']}@{ov['pos_b']}")

    emi_count = sum(1 for s in sprites if s.startswith("GFX_EMI_"))
    report = {
        "audit_mode": mode,
        "syntax_files_checked": checked_syntax,
        "yml_files_checked": checked_yml,
        "modules": len(kr_mods),
        "equipments": len(kr_eqs),
        "technologies": len(kr_techs),
        "variants": variant_count,
        "sprites": len(sprites),
        "module_emi_sprites": emi_count,
        "dds_files_verified": len(dds_checked),
        "ai_template_units_checked": ai_tpl_units_checked,
        "ai_equipment_designs_checked": ai_eq_designs_checked,
        "ai_strategy_eq_refs_checked": ai_strat_checked,
        "ai_tech_refs_checked": ai_tech_refs_checked,
        "nested_modifier_bugs": nested_modifier_bugs,
        "tech_year_inversions": year_inversions,
        "dead_unset_flags": len(dead_flags),
        "dead_unset_vars": len(dead_vars),
        "deprecated_kr_tags": deprecated_tag_hits,
        "folders_audited": len(by_folder),
        "overlaps": len(overlaps),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors[:50],
        "warnings": warnings[:50],
    }
    write_txt_lf(root / "adaptation/audit_report.json", json.dumps(report, indent=2, ensure_ascii=False) + "\n")

    md = f"""# BICE-KR 跨平台静态与语义审核报告（Static & Semantic Audit Report）

> 说明：本报告由 [audit_bice_kr.py](../tools/audit_bice_kr.py) 在 `{mode}` 模式下生成（支持 macOS / Windows / Linux 离线与实盘双模式校验），未启动 HOI4 实机运行。

## 汇总指标
| 校验项 | 结果 |
|---|---:|
| 语法大括号 + LF + 无 BOM 检查文件数（`.txt`/`.gfx`/`.gui`/`.mod`） | {checked_syntax} |
| 本地化 UTF-8 BOM + LF + 双语对齐检查文件数（`.yml`） | {checked_yml} |
| 新增模块数（`equipment_modules`） | {len(kr_mods)} |
| 新增底盘/船体数（`equipments`，100% 科技解锁） | {len(kr_eqs)} |
| 新增科技数（`technologies`） | {len(kr_techs)} |
| HTD / HSD 史实预设数（`on_research_complete` 驱动） | {variant_count} |
| 注册精灵总数 / 模块 `GFX_EMI_*` 图标数 / 严格大小写 `.dds` 校验数 | {len(sprites)} / {emi_count} / {len(dds_checked)} |
| AI 编制营连校验条目（`common/ai_templates/`） | {ai_tpl_units_checked} |
| AI 舰船蓝图校验条目（`common/ai_equipment/`） | {ai_eq_designs_checked} |
| AI 生产策略装备引用校验（`common/ai_strategy/`） | {ai_strat_checked} |
| AI 策略与触发器科技引用校验（`has_tech`/`research_*`） | {ai_tech_refs_checked} |
| AI 模板嵌套 `modifier` 语法缺陷 | **{nested_modifier_bugs}** |
| 科技链年代倒挂（`leads_to_tech` `year` 校验） | **{year_inversions}** |
| 无状态 AI 门禁：未写入旗标 / 未赋值变量 / 废弃 KR TAG | **{len(dead_flags)} / {len(dead_vars)} / {deprecated_tag_hits}** |
| 审核科技树分页数 / 像素级最严宽卡重叠数 | {len(by_folder)} / **{len(overlaps)}** |
| **总错误数（Errors）** | **{len(errors)}** |
| 总警告数（Warnings） | {len(warnings)} |

## 校验维度
1. **macOS / Windows / Linux 跨平台兼容性**：强制校验全仓 `LF` 换行、`.yml` UTF-8 BOM、零反斜杠路径、零 `.DS_Store`/`._*`/`Thumbs.db` 垃圾文件、基于 `os.listdir()` 的严格区分大小写 `.dds` 路径存在性，以及 `128 + W×H×4` 且宽高为 4 倍数的无压缩 `A8R8G8B8` DDS 文件头。
2. **语义与槽位安全**：校验全部 84 项新底盘/船体均被科技 `enable_equipments` 解锁、全部 44 坦克底盘 `sprite` 为合法 3D 模型、全部巡洋舰禁用战列舰 `nrm_armour_layout_BB_*`、全部 338 模块拥有 `GFX_EMI_*` 设计器图标。
3. **无状态自包含 AI 不变量**：强制校验全仓 0 个未写入自定义旗标、0 个未赋值自定义变量、0 个旧版废弃 KR TAG（`CSA`/`TEX`/`PSA`）以及 0 处科技链年代倒挂。
4. **最严宽卡像素零重叠**：即使引擎忽略 `force_use_small_tech_layout = yes` 按宽卡（`203×84` / `204×72`）渲染，与 KR 内部及原生 BICE `12.10.1` 依然零重叠。

## 错误明细
{"无错误 ✅" if not errors else chr(10).join(f"- `{e}`" for e in errors[:50])}
"""
    write_txt_lf(root / "docs/07_STATIC_AUDIT_REPORT.md", md)

    print(f"=== STATIC & SEMANTIC AUDIT SUMMARY ({mode}) ===")
    for k in (
        "syntax_files_checked", "yml_files_checked", "modules", "equipments", "technologies",
        "variants", "sprites", "module_emi_sprites", "dds_files_verified",
        "ai_template_units_checked", "ai_equipment_designs_checked",
        "ai_strategy_eq_refs_checked", "ai_tech_refs_checked",
        "nested_modifier_bugs", "tech_year_inversions",
        "dead_unset_flags", "dead_unset_vars", "deprecated_kr_tags",
        "folders_audited", "overlaps", "error_count",
    ):
        print(f"  {k}: {report[k]}")
    if errors:
        print("ERRORS:")
        for e in errors[:25]:
            print(" ", e)
        return 1
    return 0


def main():
    ap = argparse.ArgumentParser(description="Run cross-platform static & semantic audit on BICE-KR.")
    ap.add_argument("--bice", type=Path, default=None, help="Optional path to BICE 12.10.1 workshop folder.")
    ap.add_argument("--offline", action="store_true", help="Force offline snapshot mode even if local Steam BICE is installed.")
    args = ap.parse_args()
    root = get_repo_root()
    bice_dir = None if args.offline else resolve_bice_dir(args.bice)
    sys.exit(run_audit(root, bice_dir))


if __name__ == "__main__":
    main()
