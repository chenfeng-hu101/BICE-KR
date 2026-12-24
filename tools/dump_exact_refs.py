# -*- coding: utf-8 -*-
"""Dump exact BICE 12.10.1 tank ammo & ship module categories into `adaptation/bice_12_10_1_ammo_refs.json`."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from env_paths import get_repo_root, read_text_safe, resolve_bice_dir, write_txt_lf


def extract_block(text: str, name: str, indent: str = "\t") -> str:
    m = re.search(rf"^{indent}{re.escape(name)}\s*=\s*\{{", text, flags=re.M)
    if not m:
        return ""
    i = m.start()
    depth = 0
    started = False
    for j in range(i, len(text)):
        if text[j] == "{":
            depth += 1
            started = True
        elif text[j] == "}":
            depth -= 1
            if started and depth == 0:
                return text[i : j + 1]
    return ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bice", type=Path, default=None, help="Path to BICE 12.10.1 (Steam Workshop 1851181613)")
    args = parser.parse_args()

    repo = get_repo_root()
    bice = resolve_bice_dir(args.bice)
    if bice is None:
        print("[ERROR] Could not locate BICE 12.10.1. Set BICE_DIR or pass --bice <path>.", file=sys.stderr)
        return 1

    tm = read_text_safe(bice / "common/units/equipment/modules/00_tank_modules.txt")
    print("=== SAMPLE trm_ammo_c_ger_75_kwk40 ===")
    print(extract_block(tm, "trm_ammo_c_ger_75_kwk40")[:1500])

    print("\n=== ALL trm_ammo_* MODULES WITH category/gui_category/parent ===")
    ammo_info = {}
    for m in re.finditer(r"^\t(trm_ammo_[a-zA-Z0-9_]+)\s*=\s*\{", tm, flags=re.M):
        mid = m.group(1)
        blk = extract_block(tm, mid)
        cat = re.search(r"\bcategory\s*=\s*([a-zA-Z0-9_]+)", blk)
        gcat = re.search(r"\bgui_category\s*=\s*([a-zA-Z0-9_]+)", blk)
        parent = re.search(r"\bparent\s*=\s*([a-zA-Z0-9_]+)", blk)
        add_stats = re.search(r"add_stats\s*=\s*\{([^}]*)\}", blk)
        stats_str = " ".join(add_stats.group(1).split()) if add_stats else ""
        ammo_info[mid] = {
            "category": cat.group(1) if cat else "",
            "gui_category": gcat.group(1) if gcat else "",
            "parent": parent.group(1) if parent else "",
            "add_stats": stats_str[:120],
        }

    by_gcat: dict[str, list[str]] = {}
    for mid, info in ammo_info.items():
        by_gcat.setdefault(info["gui_category"], []).append(mid)
    print(f"Total trm_ammo_* modules: {len(ammo_info)}, gui_categories: {len(by_gcat)}")
    for gc in sorted(by_gcat):
        print(f"  {gc}: {len(by_gcat[gc])} -> e.g. {by_gcat[gc][0]}")

    fra_guns = re.findall(r"^\t([a-zA-Z0-9_]*fra[a-zA-Z0-9_]*)\s*=\s*\{", tm, flags=re.M)
    print(f"\nFRA modules ({len(fra_guns)}): {fra_guns[:30]}")

    med_txt = read_text_safe(bice / "common/units/equipment/trm_tank_chassis_medium.txt")
    med_blk = extract_block(med_txt, "trm_medium_tank_chassis")
    for slot in [
        "fixed_trm_tank_turret_slot",
        "fixed_trm_tank_main_gun_slot",
        "fixed_trm_tank_ammunition_slot",
        "fixed_trm_tank_armor_thickness_slot",
        "fixed_trm_tank_radio_slot",
        "fixed_trm_tank_engine_slot",
        "fixed_trm_tank_transmission_slot",
        "fixed_trm_tank_suspension_slot",
    ]:
        sb = extract_block(med_blk, slot, indent="\t\t\t")
        cats = re.findall(r"^\t{5}([a-zA-Z0-9_]+)", sb, flags=re.M)
        print(f"  {slot}: {cats[:12]} (total {len(cats)})")

    sm = read_text_safe(bice / "common/units/equipment/modules/00_ship_modules.txt")
    s_cats = sorted(set(re.findall(r"^\t\tcategory\s*=\s*([a-zA-Z0-9_]+)", sm, flags=re.M)))
    print(f"\n=== SHIP MODULE CATEGORIES ({len(s_cats)}) ===")
    print(" ", s_cats[:35])

    out = {
        "ammo_modules": ammo_info,
        "ammo_gui_categories": sorted(by_gcat.keys()),
        "ship_module_categories": s_cats,
    }
    write_txt_lf(
        repo / "adaptation/bice_12_10_1_ammo_refs.json",
        json.dumps(out, indent=2, ensure_ascii=False) + "\n",
    )
    print("\nSaved adaptation/bice_12_10_1_ammo_refs.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
