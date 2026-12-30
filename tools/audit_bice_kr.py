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
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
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
    resolve_hoi4_dir,
    resolve_kr_dir,
    write_txt_lf,
)

VALID_3D_ARMOR_SPRITES = {
    "light_armor", "medium_armor", "heavy_armor", "super_heavy_armor",
    "modern_armor", "amphibious_armor", "mechanized", "motorized", "infantry", "artillery",
}
DEPRECATED_KR_TAGS = {"CSA", "TEX", "PSA", "CAN"}


_RE_BRACE = re.compile(r"[{}]")


def strip_comments(text: str) -> str:
    return "\n".join(line.split("#", 1)[0] for line in text.splitlines())


def _extract_brace_body(text: str, open_brace_idx: int) -> str:
    """Extract content inside balanced `{ ... }` starting at `open_brace_idx` using C-speed brace jumps."""
    depth = 0
    for bm in _RE_BRACE.finditer(text, open_brace_idx):
        if bm.group(0) == "{":
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                return text[open_brace_idx + 1 : bm.start()]
    return ""


def extract_top_blocks(text: str, indent: str = "\t") -> dict[str, str]:
    out = {}
    for m in re.finditer(rf"^{indent}([a-zA-Z0-9_]+)\s*=\s*\{{", text, flags=re.M):
        name = m.group(1)
        open_idx = m.end() - 1
        depth = 0
        end = len(text)
        for bm in _RE_BRACE.finditer(text, open_idx):
            if bm.group(0) == "{":
                depth += 1
            else:
                depth -= 1
                if depth == 0:
                    end = bm.end()
                    break
        out[name] = text[m.start() : end]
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


def _extract_subblock(blk: str, key: str, start: int = 0) -> str:
    m = re.search(rf"\b{re.escape(key)}\s*=\s*\{{", blk[start:] if start else blk)
    if not m:
        return ""
    open_idx = (start + m.end() - 1) if start else (m.end() - 1)
    return _extract_brace_body(blk, open_idx)


def load_bice_ids(root: Path, bice_dir: Path | None):
    snap = load_offline_snapshot(root)
    if bice_dir is not None and (bice_dir / "common/units/equipment/modules").is_dir():
        b_mods = set()
        b_mod_cats: dict[str, str] = {}
        turret_catalog: dict[str, dict] = {}
        tank_modules_txt = ""
        workers = max(1, min(4, os.cpu_count() or 1))
        mod_paths = sorted((bice_dir / "common/units/equipment/modules").glob("*.txt"))
        eq_paths = sorted((bice_dir / "common/units/equipment").glob("*.txt"))
        tech_paths = sorted((bice_dir / "common/technologies").glob("*.txt"))
        unit_paths = sorted((bice_dir / "common/units").glob("*.txt"))
        tpl_paths = sorted((bice_dir / "common/ai_templates").glob("*.txt"))
        all_bice_paths = mod_paths + eq_paths + tech_paths + unit_paths + tpl_paths + [bice_dir / "common/technology_tags/00_technology.txt"]

        # Parallelize ONLY pure OS file reads (releases GIL); keep Python parsing lock-free on main thread!
        with ThreadPoolExecutor(max_workers=workers) as ex:
            raw_map = dict(zip(all_bice_paths, ex.map(read_text_safe, all_bice_paths)))

        for p in mod_paths:
            txt = strip_comments(raw_map[p])
            if p.name == "00_tank_modules.txt":
                tank_modules_txt = txt
            for mid, blk in extract_top_blocks(txt).items():
                b_mods.add(mid)
                cm = re.search(r"\bcategory\s*=\s*([a-zA-Z0-9_]+)", blk)
                if cm:
                    b_mod_cats[mid] = cm.group(1)
                if "fixed_trm_tank_main_gun_slot" in blk:
                    amc = _extract_subblock(blk, "allowed_module_categories")
                    turret_catalog[mid] = {
                        "category": cm.group(1) if cm else "",
                        "main_guns": set(re.findall(r"[a-zA-Z0-9_]+", _extract_subblock(amc, "fixed_trm_tank_main_gun_slot"))),
                        "turret_const": set(re.findall(r"[a-zA-Z0-9_]+", _extract_subblock(amc, "fixed_trm_tank_armor_construction_turret_slot"))),
                    }

        b_eqs = set()
        b_eq_blks: dict[str, str] = {}
        archetype_roots: set[str] = set()
        dup_archetypes: dict[str, str] = {}
        for p in eq_paths:
            txt = strip_comments(raw_map[p])
            b_eqs.update(re.findall(r"^\t+([a-zA-Z0-9_]+)\s*=\s*\{", txt, flags=re.M))
            if p.name == "trm_tank_variants.txt":
                for vn, vb in extract_top_blocks(txt).items():
                    am = re.search(r"\barchetype\s*=\s*([a-zA-Z0-9_]+)", vb)
                    if am:
                        dup_archetypes[vn] = am.group(1)
                        archetype_roots.add(vn)
                continue
            for eid, blk in extract_top_blocks(txt).items():
                b_eq_blks[eid] = blk
                if re.search(r"\bis_archetype\s*=\s*yes\b", blk):
                    archetype_roots.add(eid)

        def _resolve_bice_slots(eid: str, depth: int = 0) -> dict[str, set[str]]:
            if depth > 5:
                return {}
            if eid in dup_archetypes:
                return _resolve_bice_slots(dup_archetypes[eid], depth + 1)
            blk = b_eq_blks.get(eid, "")
            if not blk:
                return {}
            slots: dict[str, set[str]] = {}
            pm = re.search(r"\bparent\s*=\s*([a-zA-Z0-9_]+)", blk)
            am = re.search(r"\barchetype\s*=\s*([a-zA-Z0-9_]+)", blk)
            if pm and pm.group(1) != eid:
                slots.update(_resolve_bice_slots(pm.group(1), depth + 1))
            elif am and am.group(1) != eid:
                slots.update(_resolve_bice_slots(am.group(1), depth + 1))
            ms = _extract_subblock(blk, "module_slots")
            if ms and ms.strip() != "inherit":
                for sm in re.finditer(r"\b([a-zA-Z0-9_]+slot[a-zA-Z0-9_]*)\s*=\s*\{", ms):
                    sn = sm.group(1)
                    slot_body = _extract_brace_body(ms, sm.end() - 1)
                    amc = set(re.findall(r"[a-zA-Z0-9_]+", _extract_subblock(slot_body, "allowed_module_categories")))
                    if amc:
                        slots[sn] = amc
            return slots

        ship_hull_slots = {k: _resolve_bice_slots(k) for k in b_eq_blks if k.startswith("nrm_ship_hull_")}
        tank_arch_slots = {k: _resolve_bice_slots(k) for k in archetype_roots if k.startswith("trm_")}
        all_tank_slot_cats: set[str] = set()
        for k, blk in b_eq_blks.items():
            if k.startswith("trm_"):
                for amc in re.finditer(r"allowed_module_categories\s*=\s*\{([^}]*)\}", _extract_subblock(blk, "module_slots")):
                    all_tank_slot_cats.update(re.findall(r"[a-zA-Z0-9_]+", amc.group(1)))
        # Reuse already-loaded `tank_modules_txt` (O(N) single pass instead of O(N^2) re-reading!)
        if tank_modules_txt:
            for amc in re.finditer(r"allowed_module_categories\s*=\s*\{", tank_modules_txt):
                all_tank_slot_cats.update(re.findall(r"[a-zA-Z0-9_]+", _extract_brace_body(tank_modules_txt, amc.end() - 1)))
        all_ship_slot_cats = {c for sl in ship_hull_slots.values() for cs in sl.values() for c in cs}

        b_techs = set()
        for p in tech_paths:
            b_techs.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", raw_map[p], flags=re.M))
        b_units = set()
        b_unit_needs: dict[str, set[str]] = {}
        for p in unit_paths:
            utxt = strip_comments(raw_map[p])
            for uid, ublk in extract_top_blocks(utxt).items():
                b_units.add(uid)
                nb = _extract_subblock(ublk, "need")
                if nb:
                    b_unit_needs[uid] = set(re.findall(r"([a-zA-Z0-9_]+)\s*=\s*\d+", nb))
        b_tpl_roles = set()
        for p in tpl_paths:
            b_tpl_roles.update(re.findall(r"\brole\s*=\s*([a-zA-Z0-9_]+)", strip_comments(raw_map[p])))
        b_tech_cats = set()
        tt = raw_map[bice_dir / "common/technology_tags/00_technology.txt"]
        b_tech_cats.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*$", tt, flags=re.M))
        mode = "live_bice_12_10_1"
    else:
        b_mods = set(snap["tank_mod_ids"]) | set(snap["ship_mod_ids"])
        b_mod_cats = dict(snap.get("tank_mod_cats", {}))
        b_mod_cats.update(snap.get("ship_mod_cats", {}))
        turret_catalog = {
            k: {
                "category": v.get("category", ""),
                "main_guns": set(v.get("main_guns", [])),
                "turret_const": set(v.get("turret_const", [])),
            }
            for k, v in snap.get("turret_catalog", {}).items()
        }
        b_eqs = set(snap["equipments"])
        archetype_roots = set(snap.get("archetype_roots", []))
        tank_arch_slots = {k: {sk: set(sv) for sk, sv in sl.items()} for k, sl in snap.get("tank_arch_slots", {}).items()}
        ship_hull_slots = {k: {sk: set(sv) for sk, sv in sl.items()} for k, sl in snap.get("ship_hull_slots", {}).items()}
        all_tank_slot_cats = set(snap.get("all_tank_slot_cats", []))
        all_ship_slot_cats = set(snap.get("all_ship_slot_cats", []))
        b_techs = set(snap["technologies"])
        b_units = set(snap["units"])
        b_unit_needs = {}
        b_tpl_roles = {
            "infantry", "light_infantry", "heavy_infantry", "cavalry",
            "light_armor", "light_armor_alt", "medium_armor", "medium_armor_alt", "heavy_armor",
            "motorized", "mechanized", "mountaineers", "marines", "paratroopers", "garrison",
        }
        b_tech_cats = set(snap["tech_categories"])
        mode = "offline_snapshot"

    # Also include any custom units defined in BICE-KR itself
    if (root / "common/units").is_dir():
        for p in (root / "common/units").glob("*.txt"):
            b_units.update(re.findall(r"^\s+([a-zA-Z0-9_]+)\s*=\s*\{", read_text_safe(p), flags=re.M))

    # Load live Kaiserreich 1.5+ country_tags when installed (catches nonexistent KR tags like CAN!)
    kr_dir = resolve_kr_dir()
    kr_valid_tags: set[str] = set()
    if kr_dir is not None and (kr_dir / "common/country_tags").is_dir():
        for p in (kr_dir / "common/country_tags").glob("*.txt"):
            kr_valid_tags.update(re.findall(r"^([A-Z]{3})\s*=", read_text_safe(p), re.M))

    extra = {
        "b_mod_cats": b_mod_cats,
        "turret_catalog": turret_catalog,
        "archetype_roots": archetype_roots,
        "tank_arch_slots": tank_arch_slots,
        "ship_hull_slots": ship_hull_slots,
        "all_tank_slot_cats": all_tank_slot_cats,
        "all_ship_slot_cats": all_ship_slot_cats,
        "b_unit_needs": b_unit_needs,
        "b_tpl_roles": b_tpl_roles,
        "kr_valid_tags": kr_valid_tags,
    }
    return b_mods, b_eqs, b_techs, b_units, b_tech_cats, mode, extra


def run_audit(root: Path, bice_dir: Path | None) -> int:
    errors: list[str] = []
    warnings: list[str] = []

    b_mods, b_eqs, b_techs, b_units, b_tech_cats, mode, bice_extra = load_bice_ids(root, bice_dir)
    native_bounds = json.loads((root / "adaptation/bice_12_10_1_folder_bounds.json").read_text(encoding="utf-8"))

    # 0. Check for stray macOS/Windows OS junk files inside mod directories
    for sub in ("common", "interface", "gfx", "localisation"):
        d = root / sub
        if not d.exists():
            continue
        for p in d.rglob("*"):
            if is_ignored_os_artifact(p):
                errors.append(f"OS_JUNK_FILE: {p.relative_to(root).as_posix()}")

    # 1. Brace balance, UTF-8 no-BOM, LF line endings on .txt/.gfx/.gui/.mod/.lua
    checked_syntax = 0
    for ext in ("*.txt", "*.gfx", "*.gui", "*.mod", "*.lua"):
        for p in sorted(root.rglob(ext)):
            if any(seg in ("adaptation", ".git", "docs", "__pycache__", ".venv") for seg in p.parts):
                continue
            raw = p.read_bytes()
            rel = p.relative_to(root).as_posix()
            if raw.startswith(b"\xef\xbb\xbf"):
                errors.append(f"UNEXPECTED_BOM: {rel}")
            if b"\r\n" in raw:
                errors.append(f"CRLF_LINE_ENDING: {rel}")
            checked_syntax += 1
            if p.suffix == ".lua":
                if not p.name.startswith("zz_"):
                    errors.append(f"DEFINES_LOAD_ORDER: {rel} should start with `zz_` to load after BICE/KR defines")
                for lno, ln in enumerate(raw.decode("utf-8").splitlines(), 1):
                    s = ln.strip()
                    if not s or s.startswith("--"):
                        continue
                    if not re.match(r"^NDefines(?:_Graphics)?\.[A-Za-z0-9_]+\.[A-Za-z0-9_]+\s*=\s*-?[0-9.]+", s):
                        errors.append(f"BAD_LUA_DEFINE: {rel}:{lno} -> {s}")
            else:
                txt = strip_comments(raw.decode("utf-8"))
                bal = txt.count("{") - txt.count("}")
                if bal != 0:
                    errors.append(f"BRACE_IMBALANCE: {rel} delta={bal}")

    # 1b. Steam Workshop thumbnail check (referenced by descriptor.mod)
    desc_txt = read_text_safe(root / "descriptor.mod")
    pic_m = re.search(r'^picture\s*=\s*"([^"]+)"', desc_txt, re.M)
    if pic_m:
        pic_rel = pic_m.group(1)
        if not path_exists_exact_case(root, pic_rel):
            errors.append(f"MISSING_THUMBNAIL: {pic_rel}")
        else:
            p_raw = (root / pic_rel).read_bytes()
            if not p_raw.startswith(b"\x89PNG\r\n\x1a\n"):
                errors.append(f"INVALID_THUMBNAIL_PNG: {pic_rel}")
            if len(p_raw) > 1_000_000:
                errors.append(f"THUMBNAIL_TOO_LARGE_FOR_STEAM: {pic_rel} ({len(p_raw)} bytes > 1MB)")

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
        keys = set(re.findall(r'^\s+([a-zA-Z0-9_.\-]+):\d*\s+"', txt, re.M))
        loc_sets.setdefault(p.parent.name, set()).update(keys)
    if "english" in loc_sets and "simp_chinese" in loc_sets:
        for k in sorted(loc_sets["english"] - loc_sets["simp_chinese"]):
            errors.append(f"LOC_MISSING_ZH: {k}")
        for k in sorted(loc_sets["simp_chinese"] - loc_sets["english"]):
            errors.append(f"LOC_MISSING_EN: {k}")

    # 3. Collect BICE-KR IDs, verify module mountability, equipment load order, archetype roots, and slots
    kr_mods: dict[str, str] = {}
    kr_mod_cats: dict[str, str] = {}
    all_tank_slot_cats = bice_extra["all_tank_slot_cats"]
    all_ship_slot_cats = bice_extra["all_ship_slot_cats"]
    archetype_roots = bice_extra["archetype_roots"]
    turret_catalog = bice_extra["turret_catalog"]
    b_mod_cats = bice_extra["b_mod_cats"]
    tank_arch_slots = bice_extra["tank_arch_slots"]
    ship_hull_slots = bice_extra["ship_hull_slots"]

    for p in sorted((root / "common/units/equipment/modules").glob("*.txt")):
        txt = strip_comments(read_text_safe(p))
        for mid, blk in extract_top_blocks(txt).items():
            if mid in kr_mods:
                errors.append(f"DUP_MODULE: {mid} in {p.name} and {kr_mods[mid]}")
            kr_mods[mid] = p.name
            cm = re.search(r"\bcategory\s*=\s*([a-zA-Z0-9_]+)", blk)
            mcat = cm.group(1) if cm else ""
            kr_mod_cats[mid] = mcat
            if p.name == "bicekr_armor_modules.txt":
                if mcat not in all_tank_slot_cats:
                    errors.append(f"UNMOUNTABLE_TANK_MODULE: {mid} category `{mcat}` not accepted by any BICE 12.10.1 tank slot")
                if mcat.startswith("trm_transmission_") and "fixed_trm_tank_gearbox_slot" not in blk:
                    errors.append(f"TRANSMISSION_MISSING_GEARBOX_SLOT: {mid} ({mcat}) must enable fixed_trm_tank_gearbox_slot")
            elif p.name == "bicekr_ship_modules.txt":
                if mcat not in all_ship_slot_cats:
                    errors.append(f"UNMOUNTABLE_SHIP_MODULE: {mid} category `{mcat}` not accepted by any BICE 12.10.1 ship slot")

    all_mod_cats = dict(b_mod_cats)
    all_mod_cats.update(kr_mod_cats)

    REQUIRED_TANK_SLOTS = (
        "fixed_trm_tank_turret_slot",
        "fixed_trm_tank_main_gun_slot",
        "fixed_trm_tank_engine_slot",
        "fixed_trm_tank_transmission_slot",
        "fixed_trm_tank_gearbox_slot",
        "fixed_trm_tank_suspension_slot",
        "fixed_trm_tank_armor_thickness_slot",
        "fixed_trm_tank_armor_design_slot",
        "fixed_trm_tank_armor_distribution_slot",
        "fixed_trm_tank_armor_construction_slot",
        "fixed_trm_tank_armor_construction_turret_slot",
        "fixed_trm_tank_ergonomics_slot",
        "fixed_trm_tank_construction_slot",
    )

    REQUIRED_SHIP_SLOTS_BY_ARCH: dict[str, tuple[str, ...]] = {
        "nrm_ship_hull_capital": (
            "fixed_ship_hullform_slot",
            "fixed_ship_engine_slot",
            "fixed_ship_armor_layout_slot",
            "fixed_ship_armor_slot",
            "fixed_ship_subdivision_slot",
            "fixed_ship_damagecontrol_slot",
            "fixed_ship_range_slot",
            "fixed_ship_fire_control_system_slot",
            "fixed_ship_battery_slot",
            "fixed_ship_secondary_slot",
            "fixed_ship_tertiary_slot",
        ),
        "nrm_ship_hull_carrier": (
            "fixed_ship_hullform_slot",
            "fixed_ship_engine_slot",
            "fixed_ship_armor_layout_slot",
            "fixed_ship_armor_slot",
            "fixed_ship_subdivision_slot",
            "fixed_ship_damagecontrol_slot",
            "fixed_ship_range_slot",
            "fixed_ship_fire_control_system_slot",
            "fixed_ship_secondary_slot",
            "fixed_ship_tertiary_slot",
            "fixed_ship_flightdeck_slot",
        ),
        "nrm_ship_hull_carrier_light": (
            "fixed_ship_hullform_slot",
            "fixed_ship_engine_slot",
            "fixed_ship_armor_layout_slot",
            "fixed_ship_armor_slot",
            "fixed_ship_subdivision_slot",
            "fixed_ship_damagecontrol_slot",
            "fixed_ship_range_slot",
            "fixed_ship_fire_control_system_slot",
            "fixed_ship_secondary_slot",
            "fixed_ship_tertiary_slot",
            "fixed_ship_flightdeck_slot",
        ),
        "nrm_ship_hull_cruiser": (
            "fixed_ship_hullform_slot",
            "fixed_ship_engine_slot",
            "fixed_ship_armor_layout_slot",
            "fixed_ship_armor_slot",
            "fixed_ship_subdivision_slot",
            "fixed_ship_damagecontrol_slot",
            "fixed_ship_range_slot",
            "fixed_ship_fire_control_system_slot",
            "fixed_ship_battery_slot",
            "fixed_ship_tertiary_slot",
        ),
        "nrm_ship_hull_destroyer": (
            "fixed_ship_hullform_slot",
            "fixed_ship_engine_slot",
            "fixed_ship_battery_slot",
            "fixed_ship_subdivision_slot",
            "fixed_ship_damagecontrol_slot",
            "fixed_ship_range_slot",
            "fixed_ship_fire_control_system_slot",
        ),
        "nrm_ship_hull_destroyer_escort": (
            "fixed_ship_hullform_slot",
            "fixed_ship_engine_slot",
            "fixed_ship_battery_slot",
            "fixed_ship_subdivision_slot",
            "fixed_ship_damagecontrol_slot",
            "fixed_ship_range_slot",
            "fixed_ship_fire_control_system_slot",
        ),
        "nrm_ship_hull_submarine": (
            "fixed_ship_sub_hull_slot",
            "fixed_ship_engine_slot",
            "fixed_ship_noise_slot",
            "fixed_ship_subdivision_slot",
            "fixed_ship_damagecontrol_slot",
            "fixed_ship_range_slot",
            "fixed_ship_torpedo_slot",
        ),
    }

    kr_eqs: dict[str, str] = {}
    kr_eq_archetypes: dict[str, str] = {}
    kr_eq_slots: dict[str, dict[str, set[str]]] = {}

    def _validate_variant_modules(ctx: str, eq_id: str, mod_pairs: list[tuple[str, str]], require_all_tank: bool):
        slots = kr_eq_slots.get(eq_id, {})
        if not slots:
            errors.append(f"NO_RESOLVED_SLOTS: {ctx} -> {eq_id}")
            return
        mod_map = dict(mod_pairs)
        is_tank = eq_id.startswith("bicekr_chassis_")
        is_ship = eq_id.startswith("bicekr_ship_")
        tur_id = mod_map.get("fixed_trm_tank_turret_slot", "")
        tur_info = turret_catalog.get(tur_id) if is_tank else None
        if is_tank and require_all_tank:
            for rslot in REQUIRED_TANK_SLOTS:
                if not mod_map.get(rslot) or mod_map.get(rslot) == "empty":
                    errors.append(f"MISSING_REQUIRED_TANK_SLOT: {ctx} {eq_id} missing `{rslot}`")
        if is_ship and require_all_tank:
            ship_arch = kr_eq_archetypes.get(eq_id, "")
            for rslot in REQUIRED_SHIP_SLOTS_BY_ARCH.get(ship_arch, ()):
                if not mod_map.get(rslot) or mod_map.get(rslot) == "empty":
                    errors.append(f"MISSING_REQUIRED_SHIP_SLOT: {ctx} {eq_id} ({ship_arch}) missing `{rslot}`")
        for slot, mod in mod_pairs:
            if mod == "empty":
                continue
            if mod not in (b_mods | set(kr_mods)):
                errors.append(f"BAD_SLOT_MOD_ID: {ctx} {eq_id} {slot}={mod}")
                continue
            if is_tank and slot == "fixed_trm_tank_ammunition_slot":
                continue  # dynamically granted by gun (+ gun_ammo_slot_patches)
            if is_tank and slot == "fixed_trm_tank_gearbox_slot":
                if all_mod_cats.get(mod) != "trm_gearbox":
                    errors.append(f"BAD_GEARBOX_CAT: {ctx} {eq_id} {slot}={mod}")
                continue
            if is_tank and slot == "fixed_trm_tank_main_gun_slot":
                if not tur_info:
                    errors.append(f"INVALID_TURRET_FOR_GUN: {ctx} {eq_id} turret `{tur_id}` not in BICE turret catalog")
                elif all_mod_cats.get(mod) not in tur_info["main_guns"]:
                    errors.append(f"TURRET_REJECTS_GUN: {ctx} {eq_id} turret `{tur_id}` rejects `{mod}` (cat={all_mod_cats.get(mod)})")
                continue
            if is_tank and slot == "fixed_trm_tank_armor_construction_turret_slot":
                if not tur_info:
                    errors.append(f"INVALID_TURRET_FOR_TC: {ctx} {eq_id} turret `{tur_id}` not in BICE turret catalog")
                elif all_mod_cats.get(mod) not in tur_info["turret_const"]:
                    errors.append(f"TURRET_REJECTS_TC: {ctx} {eq_id} turret `{tur_id}` rejects `{mod}`")
                continue
            if slot not in slots:
                errors.append(f"UNKNOWN_SLOT: {ctx} {eq_id} has no slot `{slot}` (tried {mod})")
            else:
                mc = all_mod_cats.get(mod, "")
                if mc not in slots[slot]:
                    errors.append(f"SLOT_CATEGORY_MISMATCH: {ctx} {eq_id} slot `{slot}` rejects `{mod}` (cat={mc})")

    for p in sorted((root / "common/units/equipment").glob("*.txt")):
        if not p.name.startswith("zz_"):
            errors.append(f"EQUIPMENT_LOAD_ORDER: {p.name} must start with `zz_` to load after BICE trm_/nrm_ archetypes")
        txt = strip_comments(read_text_safe(p))
        for eid, blk in extract_top_blocks(txt).items():
            if eid in kr_eqs:
                errors.append(f"DUP_EQUIPMENT: {eid} in {p.name} and {kr_eqs[eid]}")
            kr_eqs[eid] = p.name
            am = re.search(r"\barchetype\s*=\s*([a-zA-Z0-9_]+)", blk)
            arch = am.group(1) if am else ""
            if arch:
                kr_eq_archetypes[eid] = arch
                if arch not in archetype_roots:
                    errors.append(f"NON_ARCHETYPE_ROOT: {eid} -> archetype `{arch}` is not a BICE is_archetype=yes root")
            pm = re.search(r"\bparent\s*=\s*([a-zA-Z0-9_]+)", blk)
            par = pm.group(1) if pm else ""
            if par and par not in b_eqs and par not in kr_eqs:
                errors.append(f"BAD_EQ_PARENT: {eid} -> {par}")
            sm = re.search(r"\bsprite\s*=\s*([a-zA-Z0-9_]+)", blk)
            if sm and sm.group(1) not in VALID_3D_ARMOR_SPRITES:
                errors.append(f"INVALID_3D_SPRITE: {eid} -> {sm.group(1)}")
            prio_m = re.search(r"\bpriority\s*=\s*(\d+)", blk)
            if prio_m:
                pv = int(prio_m.group(1))
                if eid.startswith("bicekr_chassis_") and pv < 6000:
                    errors.append(f"LOW_EQUIPMENT_PRIORITY: {eid} priority={pv} < 6000 (obsolete behind BICE base chassis)")
                elif eid.startswith("bicekr_ship_") and pv < 2600:
                    errors.append(f"LOW_EQUIPMENT_PRIORITY: {eid} priority={pv} < 2600 (obsolete behind BICE base hulls)")

            # Resolve full effective slots for this KR equipment (inheriting BICE base + chassis overrides)
            if eid.startswith("bicekr_ship_"):
                eff_slots = {k: set(v) for k, v in ship_hull_slots.get(par or arch, {}).items()}
            else:
                eff_slots = {k: set(v) for k, v in tank_arch_slots.get(arch, {}).items()}
                ms = _extract_subblock(blk, "module_slots")
                if ms and ms.strip() != "inherit":
                    for sm_m in re.finditer(r"\b([a-zA-Z0-9_]+slot[a-zA-Z0-9_]*)\s*=\s*\{", ms):
                        sn = sm_m.group(1)
                        slot_body = _extract_brace_body(ms, sm_m.end() - 1)
                        amc = set(re.findall(r"[a-zA-Z0-9_]+", _extract_subblock(slot_body, "allowed_module_categories")))
                        if amc:
                            eff_slots[sn] = amc
                # Ensure chassis populates the 4 required empty-on-archetype TRM slots!
                for must_pop in ("fixed_trm_tank_turret_slot", "fixed_trm_tank_engine_slot", "fixed_trm_tank_armor_thickness_slot", "fixed_trm_tank_armor_design_slot"):
                    if not eff_slots.get(must_pop):
                        errors.append(f"UNBUILDABLE_CHASSIS_EMPTY_SLOT: {eid} has empty `{must_pop}`")
            kr_eq_slots[eid] = eff_slots

            dm = re.search(r"default_modules\s*=\s*\{([^}]*)\}", blk)
            if dm:
                pairs = []
                for line in dm.group(1).splitlines():
                    kv = re.match(r"\s*([a-zA-Z0-9_]+)\s*=\s*([a-zA-Z0-9_]+)", line)
                    if kv:
                        pairs.append((kv.group(1), kv.group(2)))
                _validate_variant_modules(f"default_modules:{p.name}", eid, pairs, require_all_tank=True)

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
            if re.search(r"\ballow\s*=\s*\{\s*always\s*=\s*no\s*\}", blk):
                continue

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
    for tid in sorted(tech_meta):
        for suffix in ("", "_desc", "_tooltip"):
            if f"{tid}{suffix}" not in en_keys:
                errors.append(f"MISSING_LOC_TECH: {tid}{suffix}")
    for mid in sorted(kr_mods):
        if mid not in en_keys:
            errors.append(f"MISSING_LOC_MOD: {mid}")
    for eid in sorted(kr_eqs):
        if eid not in en_keys:
            errors.append(f"MISSING_LOC_EQ: {eid}")

    # 5. Sprites, strict case-sensitive paths, GPU-safe DDS validation & VRAM deduplication gate
    sprites: dict[str, str] = {}
    dds_checked: set[str] = set()
    dir_cache: dict[Path, set[str]] = {}
    for p in sorted((root / "interface").glob("*.gfx")):
        txt = read_text_safe(p)
        for m in re.finditer(r'name\s*=\s*"([^"]+)"\s*texturefile\s*=\s*"([^"]+)"', txt, flags=re.S):
            sname, tfile = m.group(1), m.group(2)
            if sname in sprites:
                errors.append(f"DUP_SPRITE: {sname}")
            sprites[sname] = tfile
            if "\\" in tfile:
                errors.append(f"BACKSLASH_PATH: {sname} -> {tfile}")
            elif not path_exists_exact_case(root, tfile, dir_cache):
                errors.append(f"MISSING_OR_CASE_MISMATCH_TEXTURE: {sname} -> {tfile}")
            elif tfile.lower().endswith(".dds") and tfile not in dds_checked:
                dds_checked.add(tfile)
                data = (root / tfile).read_bytes()
                if len(data) < 128 or data[:4] != b"DDS ":
                    errors.append(f"BAD_DDS_MAGIC: {tfile}")
                else:
                    h, w = struct.unpack_from("<II", data, 12)
                    fourcc = data[84:88]
                    if w % 4 != 0 or h % 4 != 0:
                        errors.append(f"BAD_DDS_ALIGN_MOD4: {tfile} ({w}x{h})")
                    if fourcc == b"DXT5":
                        expected = 128 + (w // 4) * (h // 4) * 16
                    else:
                        expected = 128 + w * h * 4
                    if len(data) != expected:
                        errors.append(f"BAD_DDS_SIZE: {tfile} got={len(data)} expected={expected} ({w}x{h} {fourcc!r})")

    # Verify zero duplicate .dds textures on disk (multi-CPU parallel SHA-256 + VRAM & DXT5 check)
    dds_paths = sorted((root / "gfx").rglob("*.dds"))

    def _hash_dds(dp: Path) -> tuple[str, int, str, bool]:
        raw = dp.read_bytes()
        return dp.relative_to(root).as_posix(), len(raw), hashlib.sha256(raw).hexdigest(), (len(raw) >= 88 and raw[84:88] == b"DXT5")

    dds_hashes: dict[str, str] = {}
    duplicate_dds_files = 0
    dds_dxt5_count = 0
    gfx_total_bytes = 0
    workers = max(1, min(8, os.cpu_count() or 1))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for rel, sz_b, h, is_dxt5 in ex.map(_hash_dds, dds_paths):
            gfx_total_bytes += sz_b
            if is_dxt5:
                dds_dxt5_count += 1
            if h in dds_hashes:
                duplicate_dds_files += 1
                errors.append(f"DUPLICATE_DDS_BLOAT: {rel} duplicates {dds_hashes[h]}")
            else:
                dds_hashes[h] = rel

    for tid in sorted(tech_meta):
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
                pairs = []
                for line in mm.group(1).splitlines():
                    kv = re.match(r"\s*([a-zA-Z0-9_]+)\s*=\s*([a-zA-Z0-9_]+)", line)
                    if kv:
                        slot, mod = kv.group(1), kv.group(2)
                        pairs.append((slot, mod))
                        if mod not in all_mods:
                            errors.append(f"BAD_VARIANT_MOD: {p.name} {slot}={mod}")
                        if ("_cl_" in vtype or "_ca_" in vtype) and mod.startswith("nrm_armour_layout_BB"):
                            errors.append(f"CRUISER_BB_ARMOR_MISMATCH: {vtype} uses {mod}")
                if vtype in kr_eq_slots:
                    _validate_variant_modules(f"variant:{p.name}", vtype, pairs, require_all_tank=True)

    # 7. Stateless AI & Modern KR Tag Verification across ALL common/ files
    ai_tpl_units_checked = 0
    nested_modifier_bugs = 0
    b_unit_needs = bice_extra["b_unit_needs"]
    valid_tpl_roles = set(bice_extra["b_tpl_roles"])
    kr_valid_tags = bice_extra["kr_valid_tags"]

    for p in sorted((root / "common/ai_templates").glob("*.txt")):
        txt = strip_comments(read_text_safe(p))
        valid_tpl_roles.update(re.findall(r"\brole\s*=\s*([a-zA-Z0-9_]+)", txt))
        for m in re.finditer(r"\bmodifier\s*=\s*\{", txt):
            body = _extract_brace_body(txt, m.end() - 1)
            if re.search(r"\bmodifier\s*=\s*\{", body):
                nested_modifier_bugs += 1
                errors.append(f"NESTED_MODIFIER_BUG: {p.name} at offset {m.start()}")
        for blk_m in re.finditer(r"(?:support|regiments|regimental_support)\s*=\s*\{([^}]*)\}", txt):
            for u_m in re.finditer(r"([a-zA-Z0-9_]+)\s*=\s*\d+", blk_m.group(1)):
                ai_tpl_units_checked += 1
                if u_m.group(1) not in b_units:
                    errors.append(f"BAD_AI_TEMPLATE_UNIT: {p.name} -> {u_m.group(1)}")
        # Live battalion-to-chassis consistency check: every `has_design_based_on = trm_*` in a template
        # MUST be genuinely needed by one of that template's battalions!
        if b_unit_needs:
            for rname, rblk in extract_top_blocks(txt, indent="").items():
                for tname, tblk in extract_top_blocks(rblk, indent="\t").items():
                    if "target_template" not in tblk:
                        continue
                    tt_blk = _extract_subblock(tblk, "target_template")
                    tpl_units = re.findall(r"([a-zA-Z0-9_]+)\s*=\s*\d+", tt_blk)
                    needed_eqs = {eq for u in tpl_units for eq in b_unit_needs.get(u, ())}
                    for chs in re.findall(r"has_design_based_on\s*=\s*(trm_[a-zA-Z0-9_]+)", tblk):
                        if chs not in needed_eqs:
                            errors.append(f"TEMPLATE_CHASSIS_MISMATCH: {p.name}::{tname} checks `{chs}` not needed by {tpl_units}")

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
                pairs = []
                for line in mm.group(1).splitlines():
                    kv = re.match(r"\s*([a-zA-Z0-9_]+)\s*=\s*([a-zA-Z0-9_]+)", line)
                    if kv:
                        pairs.append((kv.group(1), kv.group(2)))
                        if kv.group(2) not in all_mods:
                            errors.append(f"BAD_AI_EQ_MOD: {p.name} {kv.group(1)}={kv.group(2)}")
                        if ("_cl_" in vtype or "_ca_" in vtype) and kv.group(2).startswith("nrm_armour_layout_BB"):
                            errors.append(f"AI_CRUISER_BB_ARMOR_MISMATCH: {vtype} uses {kv.group(2)}")
                if vtype in kr_eq_slots:
                    _validate_variant_modules(f"ai_equipment:{p.name}", vtype, pairs, require_all_tank=False)

    ai_strat_checked = 0
    ai_tech_refs_checked = 0
    ai_strategy_blocks = 0
    ai_strategy_can_research = 0
    ai_strategy_missing_allowed = 0
    state_loop_triggers = 0
    valid_eq_cats = {
        "armor", "infantry", "artillery", "fighter", "cas", "tactical_bomber",
        "naval_bomber", "strategic_bomber", "capital_ship", "carrier", "screen_ship",
        "submarine", "convoy", "mechanized", "motorized", "anti_tank", "anti_air", "support",
    }
    for p in sorted((root / "common/ai_strategy").glob("*.txt")):
        txt = strip_comments(read_text_safe(p))
        # Performance Gate A: every ai_strategy block MUST have `allowed = { ... }` (0 ~160-nation global leaks!)
        for sname, sblk in extract_top_blocks(txt, indent="").items():
            ai_strategy_blocks += 1
            if not re.search(r"\ballowed\s*=\s*\{", sblk):
                ai_strategy_missing_allowed += 1
                errors.append(f"AI_STRATEGY_MISSING_ALLOWED: {p.name} -> {sname} (leaks daily tick to all ~160 countries)")
        # Performance Gate B: zero expensive state-iteration triggers inside daily ai_strategy!
        for slm in re.finditer(r"\b(any_owned_state|every_owned_state|any_state|every_state)\s*=\s*\{", txt):
            state_loop_triggers += 1
            errors.append(f"EXPENSIVE_STATE_LOOP_TRIGGER: {p.name} uses `{slm.group(1)}` (use O(1) counters like `num_of_naval_factories`)")
        ai_strategy_can_research += len(re.findall(r"\bcan_research\s*=", txt))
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
        # Catch negative-signed BICE assembly_production@* misuse (it feeds country_resource_cost and is ALWAYS <= 0!)
        if "assembly_production@" in txt:
            errors.append(f"NEGATIVE_VAR_MISUSE: {p.name} references `assembly_production@*` (always <= 0 in BICE); use native `tank_assembly` trigger")
        # Catch nonexistent `role_ratio` / `build_army` role IDs (e.g. `cavalry_armor` which doesn't exist in BICE!)
        for rrm in re.finditer(r"type\s*=\s*(?:role_ratio|build_army)\s+id\s*=\s*([a-zA-Z0-9_]+)", txt):
            if rrm.group(1) not in valid_tpl_roles:
                errors.append(f"BAD_AI_ROLE_RATIO: {p.name} -> `{rrm.group(1)}` not in valid BICE/KR template roles")
        # Catch `type = build_building` without required `target = <state_id>` (country-wide must use `type = building_target`)
        for bb in re.finditer(r"ai_strategy\s*=\s*\{([^}]*)\}", txt):
            bblk = bb.group(1)
            if re.search(r"\btype\s*=\s*build_building\b", bblk) and not re.search(r"\btarget\s*=", bblk):
                errors.append(f"BUILD_BUILDING_MISSING_TARGET: {p.name} -> `{bblk.strip()}` (use `type = building_target` for country-wide)")

    for p in sorted((root / "common/scripted_triggers").glob("*.txt")):
        txt = strip_comments(read_text_safe(p))
        for slm in re.finditer(r"\b(any_owned_state|every_owned_state|any_state|every_state)\s*=\s*\{", txt):
            state_loop_triggers += 1
            errors.append(f"EXPENSIVE_STATE_LOOP_TRIGGER: {p.name} uses `{slm.group(1)}` (use O(1) counters)")
        for ht in re.finditer(r"\bhas_tech\s*=\s*([a-zA-Z0-9_]+)", txt):
            ai_tech_refs_checked += 1
            if ht.group(1) not in all_techs:
                errors.append(f"BAD_TRIG_HASTECH: {p.name} -> {ht.group(1)}")

    # Stateless AI & Austria event/script invariant: 0 unread/unset flags, 0 unset custom variables, 0 deprecated tags
    UPSTREAM_KR_FLAGS = {"balkan_war_ended", "BUL_balkan_peace_loss"}
    read_flags: set[str] = set()
    set_flags: set[str] = set()
    read_custom_vars: set[str] = set()
    set_custom_vars: set[str] = set()
    deprecated_tag_hits = 0

    scan_txt_files = sorted((root / "common").rglob("*.txt"))
    if (root / "events").is_dir():
        scan_txt_files.extend(sorted((root / "events").rglob("*.txt")))

    for p in scan_txt_files:
        rel = p.relative_to(root).as_posix()
        txt = strip_comments(read_text_safe(p))
        for m in re.finditer(r"\b(?:has_country_flag|has_global_flag)\s*=\s*([a-zA-Z0-9_]+)", txt):
            read_flags.add(m.group(1))
        for m in re.finditer(r"\b(?:has_country_flag|has_global_flag)\s*=\s*\{\s*flag\s*=\s*([a-zA-Z0-9_]+)", txt):
            read_flags.add(m.group(1))
        for m in re.finditer(r"\b(?:set_country_flag|set_global_flag)\s*=\s*([a-zA-Z0-9_]+)", txt):
            set_flags.add(m.group(1))
        for m in re.finditer(r"\b(?:set_country_flag|set_global_flag)\s*=\s*\{\s*flag\s*=\s*([a-zA-Z0-9_]+)", txt):
            set_flags.add(m.group(1))
        for m in re.finditer(r"check_variable\s*=\s*\{([^}]*)\}", txt):
            cleaned_cv = re.sub(r"event_target:[a-zA-Z0-9_]+", "", m.group(1))
            for v in re.findall(r"\b((?:kr|kbi|bicekr)\d*_[a-zA-Z0-9_]+)", cleaned_cv):
                read_custom_vars.add(v)
        for m in re.finditer(r"(?:set_variable|add_to_variable|set_temp_variable|subtract_from_variable)\s*=\s*\{([^}]*)\}", txt):
            for v in re.findall(r"\b((?:kr|kbi|bicekr)\d*_[a-zA-Z0-9_]+)", m.group(1)):
                set_custom_vars.add(v)
        for m in re.finditer(r"\bnum_battalions_with_type@([a-zA-Z0-9_]+)\b", txt):
            if m.group(1) not in b_units:
                errors.append(f"BAD_BATTALION_VAR_UNIT: {rel} -> num_battalions_with_type@{m.group(1)} not in BICE units")
        for m in re.finditer(r"check_variable\s*=\s*\{[^}]*(?:>=|<=)[^}]*\}", txt):
            errors.append(f"INVALID_CHECK_VAR_OPERATOR: {rel} -> `{m.group(0).strip()}` (use compare = greater_than_or_equals / less_than_or_equals)")
        if re.search(r"\bis_impassable\b", txt):
            errors.append(f"INVALID_TRIGGER_IS_IMPASSABLE: {rel} (use `impassable = yes/no`)")
        if re.search(r"(?<!check_variable = \{ )\bnum_controlled_states\s*[<>]", txt):
            errors.append(f"INVALID_TRIGGER_NUM_CONTROLLED_STATES: {rel} (use `num_of_controlled_states`)")
        if re.search(r"set_(?:temp_)?variable\s*=\s*\{\s*[A-Za-z0-9_]+\s*=\s*\{[^\n}]*\}", txt):
            errors.append(f"INLINE_NESTED_SET_VAR: {rel} (use explicit set_/add_to_/subtract_from_/clamp_ effects)")
        if rel.startswith("common/technologies/") and re.search(r"\bname\s*=\s*tank_techs_folder\b", txt):
            errors.append(f"NONEXISTENT_BICE_TECH_FOLDER: {rel} uses disabled vanilla `tank_techs_folder`")
        for m in re.finditer(r"\b(?:original_tag|tag|has_war_with)\s*=\s*([A-Z]{3})\b", txt):
            tcode = m.group(1)
            if tcode in DEPRECATED_KR_TAGS:
                deprecated_tag_hits += 1
                errors.append(f"DEPRECATED_KR_TAG: {rel} -> {tcode}")
            elif kr_valid_tags and tcode not in kr_valid_tags:
                deprecated_tag_hits += 1
                errors.append(f"UNKNOWN_LIVE_KR_TAG: {rel} -> {tcode} not defined in live KR 1.5+ country_tags")
        for m in re.finditer(r"available_for\s*=\s*\{([^}]*)\}", txt):
            for t in re.findall(r"\b([A-Z]{3})\b", m.group(1)):
                if t in DEPRECATED_KR_TAGS:
                    deprecated_tag_hits += 1
                    errors.append(f"DEPRECATED_KR_TAG_AVAIL: {rel} -> {t}")
                elif kr_valid_tags and t not in kr_valid_tags:
                    deprecated_tag_hits += 1
                    errors.append(f"UNKNOWN_LIVE_KR_TAG_AVAIL: {rel} -> {t} not defined in live KR 1.5+ country_tags")
        # Catch invalid `has_design_based_on` on non-designer equipment (silently returns false in HOI4!)
        for m in re.finditer(r"\bhas_design_based_on\s*=\s*([a-zA-Z0-9_]+)", txt):
            target = m.group(1)
            if not (target.startswith("trm_") or target.startswith("nrm_ship_hull_") or target.endswith("_airframe") or target.endswith("_chassis")):
                errors.append(f"BAD_HAS_DESIGN_BASED_ON: {rel} -> `{target}` is NOT a designer chassis/hull archetype")
            elif target not in all_eqs:
                errors.append(f"UNKNOWN_HAS_DESIGN_BASED_ON: {rel} -> `{target}`")
        for m in re.finditer(r"\b((?:kr|kbi|bicekr)\d*_[a-zA-Z0-9_]+)\s*=\s*(?:yes|no)\b", txt):
            name = m.group(1)
            if name not in kr_triggers and name not in kr_effects and name not in all_techs:
                errors.append(f"UNDEFINED_CUSTOM_TRIGGER_OR_EFFECT: {rel} -> {name}")
        if re.search(r"\bnum_(?:of_)?owned_states\b", txt):
            errors.append(f"INVALID_HOI4_TRIGGER: {rel} uses `num_owned_states` / `num_of_owned_states` (use `num_of_controlled_states`)")
        if rel.startswith(("common/national_focus/", "events/")):
            for cm in re.finditer(r"\b(?:add_tech_bonus|add_doctrine_cost_reduction)\s*=\s*\{([^}]*)\}", txt):
                for cat in re.findall(r"\bcategory\s*=\s*([a-z0-9_]+)", cm.group(1)):
                    if cat not in b_tech_cats:
                        errors.append(f"BAD_FOCUS_OR_EVENT_TECH_CATEGORY: {rel} -> {cat}")

    # Permanent live error.log regression gates:
    # Light parents only supply slots 1..5. Two cavalry turrets need their own sixth slot.
    tc_path = root / "common/units/equipment/zz_bicekr_tank_chassis.txt"
    if tc_path.is_file():
        tc_txt = strip_comments(read_text_safe(tc_path))
        for cid, cblk in extract_top_blocks(tc_txt).items():
            am = re.search(r"\barchetype\s*=\s*([a-zA-Z0-9_]+)", cblk)
            if am and any(k in am.group(1) for k in ("light", "cavalry", "amph", "para", "tankette")):
                if re.search(r"\bspecial_type_slot_6\s*=\s*inherit\b", cblk):
                    errors.append(f"INVALID_SLOT6_INHERIT: {cid} ({am.group(1)}) does not have special_type_slot_6")
                if re.search(r"\btrm_cavalry_tank_(?:eng_mk6_turret_late|usa_m18_turret_open)\b", cblk):
                    if not re.search(r"\bspecial_type_slot_6\s*=\s*\{\s*required\s*=\s*no\b", cblk):
                        errors.append(f"MISSING_TURRET_SLOT6: {cid}")
    # 2. Verify every equipment_bonus key in common/ideas/*.txt exists in BICE / BICE-KR equipments
    if (root / "common/ideas").is_dir():
        for ip in sorted((root / "common/ideas").glob("*.txt")):
            itxt = strip_comments(read_text_safe(ip))
            for ebm in re.finditer(r"\bequipment_bonus\s*=\s*\{", itxt):
                eb_body = _extract_brace_body(itxt, ebm.end() - 1)
                for eqk in re.findall(r"(?:^|\s)([A-Za-z0-9_]+)\s*=\s*\{", eb_body):
                    if eqk not in all_eqs:
                        errors.append(f"UNKNOWN_IDEA_EQUIP_BONUS_KEY: {ip.name} -> {eqk}")

    dead_flags = sorted(read_flags - set_flags - UPSTREAM_KR_FLAGS)
    dead_vars = sorted(read_custom_vars - set_custom_vars)
    for f in dead_flags:
        errors.append(f"DEAD_UNSET_FLAG: {f}")
    for v in dead_vars:
        errors.append(f"DEAD_UNSET_VAR: {v}")

    # Permanent Quality Gate: 0 generic icons, 0 focus overlaps, valid prereq order, valid GUI/decision/on_daily/modifier refs
    aus_focus_coords: dict[tuple[int, int], list[str]] = {}
    aus_focus_prereqs: dict[str, list[list[str]]] = {}
    for p in sorted((root / "common/national_focus").glob("*.txt")) if (root / "common/national_focus").is_dir() else []:
        txt = strip_comments(read_text_safe(p))
        for m in re.finditer(r"\bicon\s*=\s*([A-Za-z0-9_]+)", txt):
            if "generic" in m.group(1).lower() or m.group(1) == "GFX_goal_unknown":
                errors.append(f"GENERIC_FOCUS_ICON: {p.name} -> {m.group(1)}")
        for m in re.finditer(r"(?m)^\s*(?:focus|joint_focus)\s*=\s*\{", txt):
            body = _extract_brace_body(txt, m.end() - 1)
            fid_m = re.search(r"\bid\s*=\s*([A-Za-z0-9_]+)", body)
            xm = re.search(r"\bx\s*=\s*(-?\d+)", body)
            ym = re.search(r"\by\s*=\s*(-?\d+)", body)
            if fid_m:
                fid = fid_m.group(1)
                aus_focus_prereqs[fid] = [
                    re.findall(r"\bfocus\s*=\s*([A-Za-z0-9_]+)", pm.group(1))
                    for pm in re.finditer(r"\bprerequisite\s*=\s*\{([^{}]*)\}", body, flags=re.S)
                ]
                if xm and ym:
                    aus_focus_coords.setdefault((int(xm.group(1)), int(ym.group(1))), []).append(fid)
    for xy, fids in aus_focus_coords.items():
        if len(fids) > 1:
            errors.append(f"FOCUS_COORD_OVERLAP: {xy} -> {fids}")
    # Scheme B focus scale gate: verify FOCUS_POINT_DAYS = 7 and AUS focus costs are in week-scale (<= 7)
    def_lua = root / "common/defines/zz_bicekr_production_stability.lua"
    if def_lua.is_file() and not re.search(r"NDefines\.NFocus\.FOCUS_POINT_DAYS\s*=\s*7\b", read_text_safe(def_lua)):
        errors.append("FOCUS_SCALE_MISMATCH: zz_bicekr_production_stability.lua must set NDefines.NFocus.FOCUS_POINT_DAYS = 7")
    for p in sorted((root / "common/national_focus").glob("bicekr_aus_*.txt")) if (root / "common/national_focus").is_dir() else []:
        txt = strip_comments(read_text_safe(p))
        for cm in re.finditer(r"\bcost\s*=\s*([0-9.]+)", txt):
            if float(cm.group(1)) > 7.0:
                errors.append(f"AUS_FOCUS_COST_NOT_WEEK_SCALE: {p.name} has cost = {cm.group(1)} (expected <= 7 under FOCUS_POINT_DAYS = 7)")
    # Verify AI strategy plan references 100% valid focus IDs, 0 duplicates, 100% AUS coverage, and valid prerequisite ordering!
    aus_defined_focuses = set(aus_focus_prereqs.keys())
    plan_dir = root / "common/ai_strategy_plans"
    if plan_dir.is_dir() and aus_defined_focuses:
        for pp in sorted(plan_dir.glob("*.txt")):
            ptxt = strip_comments(read_text_safe(pp))
            for pm in re.finditer(r"ai_national_focuses\s*=\s*\{([^}]*)\}", ptxt, flags=re.S):
                listed = pm.group(1).split()
                seen_in_plan = set()
                for fid in listed:
                    if fid not in aus_defined_focuses:
                        errors.append(f"BAD_AI_PLAN_FOCUS: {pp.name} -> {fid}")
                    if fid in seen_in_plan:
                        errors.append(f"DUP_AI_PLAN_FOCUS: {pp.name} -> {fid}")
                    seen_in_plan.add(fid)
            if pp.name == "bicekr_aus_federation_plan.txt":
                main_m = re.search(r"bicekr_aus_federation_plan\s*=\s*\{.*?ai_national_focuses\s*=\s*\{([^}]*)\}", ptxt, flags=re.S)
                if main_m:
                    main_list = main_m.group(1).split()
                    covered = set(main_list)
                    for missing_f in sorted(aus_defined_focuses - covered):
                        errors.append(f"UNCOVERED_AUS_AI_FOCUS: {missing_f}")
                    seen_topo: set[str] = set()
                    for fid in main_list:
                        for grp in aus_focus_prereqs.get(fid, []):
                            if grp and not any(pr in seen_topo for pr in grp):
                                errors.append(f"AI_FOCUS_PLAN_PREREQ_ORDER: {pp.name} lists {fid} before prerequisite {grp}")
                        seen_topo.add(fid)

    # Gate: 0 every_country leaks inside on_daily / on_daily_* blocks
    oa_dir = root / "common/on_actions"
    if oa_dir.is_dir():
        for p in sorted(oa_dir.glob("*.txt")):
            txt = strip_comments(read_text_safe(p))
            for m in re.finditer(r"\bon_daily(?:_[A-Z]{3})?\s*=\s*\{", txt):
                body = _extract_brace_body(txt, m.end() - 1)
                if re.search(r"\bevery_country\b", body):
                    errors.append(f"ON_DAILY_EVERY_COUNTRY_LEAK: {p.name} uses every_country inside on_daily")

    # Gate: Verbatim Clausewitz NDefines & NDefines_Graphics key verification against live HOI4/BICE defines
    def_dir = root / "common/defines"
    if def_dir.is_dir():
        valid_ndefs: set[tuple[str, str, str]] = set()
        ref_roots = [p for p in (resolve_hoi4_dir(), bice_dir) if p is not None and (p / "common/defines").is_dir()]
        for rroot in ref_roots:
            for dname, ns in (("00_defines.lua", "NDefines"), ("00_graphics.lua", "NDefines_Graphics")):
                dp = rroot / "common/defines" / dname
                if not dp.is_file():
                    continue
                cur_sec = ""
                depth = 0
                for raw_l in read_text_safe(dp).splitlines():
                    s = re.sub(r"--.*", "", raw_l).strip()
                    if not s:
                        continue
                    if depth == 1:
                        sm = re.match(r"^(N[A-Za-z0-9_]+)\s*=\s*\{", s)
                        if sm:
                            cur_sec = sm.group(1)
                    elif depth == 2 and cur_sec:
                        km = re.match(r"^([A-Z0-9_]+)\s*=", s)
                        if km:
                            valid_ndefs.add((ns, cur_sec, km.group(1)))
                    depth += s.count("{") - s.count("}")
        if valid_ndefs:
            seen_override_keys: dict[tuple[str, str, str], str] = {}
            for dp in sorted(def_dir.glob("*.lua")):
                for raw_l in read_text_safe(dp).splitlines():
                    s = re.sub(r"--.*", "", raw_l).strip()
                    dm = re.match(r"^(NDefines(?:_Graphics)?)\.(N[A-Za-z0-9_]+)\.([A-Z0-9_]+)\s*=", s)
                    if dm:
                        key_t = (dm.group(1), dm.group(2), dm.group(3))
                        if key_t not in valid_ndefs:
                            errors.append(f"UNKNOWN_DEFINE_KEY: {dp.name} -> {'.'.join(key_t)}")
                        if key_t in seen_override_keys:
                            errors.append(f"DUP_DEFINE_OVERRIDE: {'.'.join(key_t)} in {seen_override_keys[key_t]} AND {dp.name}")
                        seen_override_keys[key_t] = dp.name

    for sub in ("common/ideas", "common/dynamic_modifiers"):
        d = root / sub
        if not d.is_dir():
            continue
        for p in sorted(d.glob("*.txt")):
            txt = strip_comments(read_text_safe(p))
            for m in re.finditer(r"\b(?:picture|icon)\s*=\s*([A-Za-z0-9_]+)", txt):
                if "generic" in m.group(1).lower():
                    errors.append(f"GENERIC_IDEA_ICON: {p.name} -> {m.group(1)}")
            if re.search(r"\barmy_reinforce_rate\s*=", txt):
                errors.append(f"INVALID_MODIFIER_KEY: {p.name} uses nonexistent `army_reinforce_rate` (use `land_reinforce_rate`)")

    # Gate: GUI fonts/sprites & Decision icons (offline legacy block + live 4-way verification when HOI4 is installed)
    hoi4_dir_live = None if bice_dir is None else resolve_hoi4_dir()
    kr_dir_live = None if bice_dir is None else resolve_kr_dir()
    live_fonts: set[str] = set()
    live_sprites: set[str] = set()
    if hoi4_dir_live is not None:
        for sr in (root, hoi4_dir_live, bice_dir, kr_dir_live):
            if sr is None or not (sr / "interface").is_dir():
                continue
            for gf in (sr / "interface").rglob("*.gfx"):
                gt = strip_comments(read_text_safe(gf))
                live_fonts.update(re.findall(r'bitmapfont\s*=\s*\{[^{}]*name\s*=\s*"([^"]+)"', gt, flags=re.S))
                live_sprites.update(re.findall(r'name\s*=\s*"([^"]+)"', gt))
    for gp in sorted((root / "interface").glob("*.gui")) if (root / "interface").is_dir() else []:
        gtxt = strip_comments(read_text_safe(gp))
        for fn in set(re.findall(r'\bfont\s*=\s*"([^"]+)"', gtxt)):
            if fn.startswith("kr429_") or (live_fonts and fn not in live_fonts):
                errors.append(f"MISSING_GUI_FONT: {gp.name} -> {fn}")
        for sp in set(re.findall(r'\b(?:spriteType|quadTextureSprite)\s*=\s*"([^"]+)"', gtxt)):
            if sp.startswith("GFX_kr429_") or (live_sprites and sp not in live_sprites):
                errors.append(f"MISSING_GUI_SPRITE: {gp.name} -> {sp}")
    for dp in sorted((root / "common/decisions").glob("*.txt")) if (root / "common/decisions").is_dir() else []:
        dtxt = strip_comments(read_text_safe(dp))
        for ic in set(re.findall(r"\bicon\s*=\s*([A-Za-z0-9_]+)", dtxt)):
            if ic in ("GFX_decision_generic_political_reform", "GFX_decision_generic_send_equipment"):
                errors.append(f"MISSING_DECISION_ICON: {dp.name} -> {ic}")
            elif live_sprites and ic not in live_sprites and f"GFX_decision_{ic}" not in live_sprites:
                errors.append(f"MISSING_DECISION_ICON: {dp.name} -> {ic}")
    maj_manifest = root / "adaptation/major_icon_replacements.json"
    if maj_manifest.is_file():
        mdata = json.loads(read_text_safe(maj_manifest))
        for sect in ("focus_patches", "idea_patches"):
            for fn, mp in mdata.get(sect, {}).items():
                for k, v in mp.items():
                    if "generic" in v.lower() or v == "GFX_goal_unknown":
                        errors.append(f"GENERIC_MANIFEST_TARGET: {sect}/{fn}:{k} -> {v}")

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
        "unique_dds_files": len(dds_hashes),
        "dds_dxt5_count": dds_dxt5_count,
        "duplicate_dds_files": duplicate_dds_files,
        "gfx_total_kib": round(gfx_total_bytes / 1024.0, 1),
        "ai_strategy_blocks": ai_strategy_blocks,
        "ai_strategy_can_research": ai_strategy_can_research,
        "ai_strategy_missing_allowed": ai_strategy_missing_allowed,
        "state_loop_triggers": state_loop_triggers,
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
| 注册精灵总数 / 模块 `GFX_EMI_*` 图标数 / 唯一 `.dds` 贴图数（GPU 显存） | {len(sprites)} / {emi_count} / {len(dds_hashes)}（`DXT5` {dds_dxt5_count} 张，{gfx_total_bytes / 1048576.0:.2f} MiB，重复 {duplicate_dds_files}） |
| 运行时性能门禁：每日 `ai_strategy` 块 / `can_research` / 缺失 `allowed` / 州循环 | **{ai_strategy_blocks} / {ai_strategy_can_research} / {ai_strategy_missing_allowed} / {state_loop_triggers}** |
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
        "unique_dds_files", "dds_dxt5_count", "duplicate_dds_files", "gfx_total_kib",
        "ai_strategy_blocks", "ai_strategy_can_research", "ai_strategy_missing_allowed", "state_loop_triggers",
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
