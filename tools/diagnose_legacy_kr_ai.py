# -*- coding: utf-8 -*-
"""
Deep diagnostic of a legacy kr_blackice AI tree against BICE 12.10.1.
Cross-platform CLI: pass `--legacy-kr <path>` and optionally `--bice <path>`.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

from env_paths import read_text_safe, resolve_bice_dir


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy-kr", type=Path, required=True, help="Path to legacy kr_blackice mod directory")
    parser.add_argument("--bice", type=Path, default=None, help="Path to BICE 12.10.1 (Steam Workshop 1851181613)")
    args = parser.parse_args()

    kr = args.legacy_kr.expanduser().resolve()
    bice = resolve_bice_dir(args.bice)
    if not kr.is_dir():
        print(f"[ERROR] Legacy KR directory not found: {kr}", file=sys.stderr)
        return 1
    if bice is None:
        print("[ERROR] Could not locate BICE 12.10.1. Set BICE_DIR or pass --bice <path>.", file=sys.stderr)
        return 1

    b_units = set()
    for p in (bice / "common/units").glob("*.txt"):
        b_units.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", read_text_safe(p), re.M))
    b_eqs = set()
    for p in (bice / "common/units/equipment").glob("*.txt"):
        b_eqs.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", read_text_safe(p), re.M))
    b_mods = set()
    for p in (bice / "common/units/equipment/modules").glob("*.txt"):
        b_mods.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", read_text_safe(p), re.M))
    b_techs = set()
    for p in (bice / "common/technologies").glob("*.txt"):
        b_techs.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", read_text_safe(p), re.M))

    kr_units = set()
    if (kr / "common/units").is_dir():
        for p in (kr / "common/units").glob("KR_*.txt"):
            kr_units.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", read_text_safe(p), re.M))
    print(f"KR custom units ({len(kr_units)}): {sorted(kr_units)[:25]}")

    print("\n=== 1. LEGACY KR AI_TEMPLATES AUDIT ===")
    tpl_dir = kr / "common/ai_templates"
    if tpl_dir.is_dir():
        for p in sorted(tpl_dir.glob("KR_*.txt")):
            txt = read_text_safe(p)
            roles = re.findall(r"^\s*role\s*=\s*([a-zA-Z0-9_]+)", txt, re.M)
            always_no = len(re.findall(r"can_upgrade_in_field\s*=\s*\{[^}]*always\s*=\s*no", txt))
            quota_refs = sorted(set(re.findall(r"(kr\d+_[a-zA-Z0-9_]+)", txt)))
            bad_units = set()
            kr_only_units = set()
            for blk in re.finditer(r"(?:regiments|support|regimental_support)\s*=\s*\{([^}]*)\}", txt):
                for u in re.findall(r"([a-zA-Z0-9_]+)\s*=\s*\d+", blk.group(1)):
                    if u not in b_units:
                        if u in kr_units:
                            kr_only_units.add(u)
                        else:
                            bad_units.add(u)
            print(
                f"  {p.name:32s} | bytes={p.stat().st_size:6d} | roles={len(roles):2d} "
                f"| can_upg_no={always_no:2d} | kr_units={sorted(kr_only_units)[:5]} "
                f"| bad_units={sorted(bad_units)[:5]} | triggers/flags={len(quota_refs)}"
            )

    print("\n=== 2. LEGACY KR AI_EQUIPMENT (KR_GER_naval_118.txt) AUDIT ===")
    p_nav = kr / "common/ai_equipment/KR_GER_naval_118.txt"
    if p_nav.is_file():
        txt = read_text_safe(p_nav)
        types = re.findall(r"\btype\s*=\s*([a-zA-Z0-9_]+)", txt)
        bad_types = sorted(set(t for t in types if t not in b_eqs))
        mods = re.findall(r"(?:fixed_ship_[a-z0-9_]+|custom_slot_\d+)\s*=\s*([a-zA-Z0-9_]+)", txt)
        bad_mods = sorted(set(m for m in mods if m != "empty" and m not in b_mods))
        disabled = len(re.findall(r"enable\s*=\s*\{\s*always\s*=\s*no\s*\}", txt))
        print(f"  designs={len(types)}, always_no={disabled}, bad_types={bad_types[:10]}, bad_mods={bad_mods[:10]}")

    print("\n=== 3. LEGACY KR ARMOR/PRODUCTION/NAVAL AI_STRATEGIES AUDIT ===")
    focus_files = [
        "KR_ai_management_110.txt",
        "KR_armored_093.txt",
        "KR_AUS_armor_412.txt",
        "KR_AUS_arms_355.txt",
        "KR_ENG_continental_armour_444.txt",
        "KR_GER_armor_116.txt",
        "KR_GER_land_industry_564.txt",
        "KR_SRI_armour_676.txt",
        "KR_RUS_production_330.txt",
        "KR_RUS_procurement_432.txt",
        "KR_major_production_342.txt",
        "KR_major_air_armour_350.txt",
        "KR_major_armour_research_398.txt",
        "KR_tank_ai_092.txt",
        "KR_tank_continuity_558.txt",
        "KR_tank_upgrade_365.txt",
        "KR_tracked_ai_356.txt",
        "KR_ai_shipyard_policy_396.txt",
        "KR_unit_limits_410.txt",
        "KR_recruitment_340.txt",
        "KR_queue_priority_457.txt",
        "KR_minor_equipment_245.txt",
    ]
    builtin_cats = {
        "armor", "infantry", "artillery", "fighter", "cas", "tactical_bomber",
        "naval_bomber", "strategic_bomber", "capital_ship", "carrier",
        "screen_ship", "submarine", "convoy", "mechanized", "motorized",
        "anti_tank", "anti_air", "support",
    }
    for fn in focus_files:
        p = kr / "common/ai_strategy" / fn
        if not p.is_file():
            continue
        txt = read_text_safe(p)
        stypes = Counter(re.findall(r"type\s*=\s*([a-zA-Z0-9_]+)", txt))
        eq_refs = set(re.findall(r"type\s*=\s*equipment_(?:variant_)?production_factor\s+id\s*=\s*([a-zA-Z0-9_]+)", txt))
        res_refs = set(re.findall(r"type\s*=\s*research_weight_factor\s+id\s*=\s*([a-zA-Z0-9_]+)", txt))
        bad_eq = sorted(e for e in eq_refs if e not in b_eqs and e not in builtin_cats)
        bad_tech = sorted(t for t in res_refs if t not in b_techs)
        print(
            f"  {fn:34s} | bytes={p.stat().st_size:6d} | top_types={stypes.most_common(4)} "
            f"| bad_eq={len(bad_eq)} {bad_eq[:3]} | bad_tech={len(bad_tech)} {bad_tech[:3]}"
        )

    print("\n=== 4. CHECK SUPPORTING KR SCRIPTED TRIGGERS & EFFECTS FOR AI ===")
    for sub in ("common/scripted_triggers", "common/scripted_effects", "common/units"):
        d = kr / sub
        if not d.is_dir():
            continue
        hits = [
            f.name
            for f in sorted(d.glob("KR_*.txt"))
            if any(
                k in f.name.lower()
                for k in ("ai", "armour", "armor", "tank", "330", "356", "365", "381", "412", "684", "342", "398", "110", "092", "093", "558")
            )
        ]
        print(f"  {sub}: {hits}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
