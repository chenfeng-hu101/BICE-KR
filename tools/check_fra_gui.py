# -*- coding: utf-8 -*-
"""Inspect FRA tank weapons, ammo slot coverage, and tech-tree GUI card dimensions in BICE 12.10.1."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from env_paths import read_text_safe, resolve_bice_dir


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bice", type=Path, default=None, help="Path to BICE 12.10.1 (Steam Workshop 1851181613)")
    args = parser.parse_args()

    bice = resolve_bice_dir(args.bice)
    if bice is None:
        print("[ERROR] Could not locate BICE 12.10.1. Set BICE_DIR or pass --bice <path>.", file=sys.stderr)
        return 1

    tm = read_text_safe(bice / "common/units/equipment/modules/00_tank_modules.txt")
    i = tm.find("\ttrm_weapon_c_fra_47_sa35 =")
    if i != -1:
        print("=== FRA GUN ===")
        print(tm[i : i + 700])

    weapons = re.findall(r"^\t(trm_weapon_(?:aa_)?(?:ac|c)_[a-zA-Z0-9_]+)\s*=\s*\{", tm, re.M)
    has_ammo_slot = 0
    missing_fra = []
    for w in weapons:
        idx = tm.find(f"\t{w} = {{")
        blk = tm[idx : idx + 1200]
        next_mod = blk.find("\n\ttrm_", 5)
        if next_mod != -1:
            blk = blk[:next_mod]
        if "fixed_trm_tank_ammunition_slot" in blk:
            has_ammo_slot += 1
        elif "_fra_" in w:
            missing_fra.append(w)
    print(f"\nWeapons with fixed_trm_tank_ammunition_slot: {has_ammo_slot}/{len(weapons)}")
    print(f"FRA weapons WITHOUT ammo slot ({len(missing_fra)}): {missing_fra}")

    gui = read_text_safe(bice / "interface/countrytechtreeview.gui")
    for name in [
        "techtree_trm_armour_ger_folder_item",
        "techtree_trm_armour_eng_folder_item",
        "techtree_mtg_navaltechs_folder_item",
        "techtree_land_item",
        "techtree_armor_item",
        "techtree_navy_item",
        "small_item",
    ]:
        idx = gui.find(name)
        if idx != -1:
            print(f"\n=== GUI {name} ===")
            print(gui[idx : idx + 300])

    for m in re.finditer(r'name\s*=\s*"([^"]*(?:trm|tank|armor|naval|mtg)[^"]*item[^"]*)"', gui, re.I):
        seg = gui[m.start() : m.start() + 260]
        sz = re.search(r"size\s*=\s*\{\s*width\s*=\s*(\d+)\s*height\s*=\s*(\d+)\s*\}", seg)
        if sz:
            print(f"  ITEM {m.group(1)}: {sz.group(1)}x{sz.group(2)}")

    for fn in [
        "trm_armour_ger_folder",
        "trm_armour_eng_folder",
        "trm_armour_fra_folder",
        "trm_armour_minor_cze_folder",
        "mtg_navaltechs_folder",
    ]:
        idx = gui.find(f'name = "{fn}"')
        if idx != -1:
            seg = gui[idx : idx + 700]
            ss = re.search(r"slotsize\s*=\s*\{\s*width\s*=\s*(\d+)\s*height\s*=\s*(\d+)\s*\}", seg)
            print(f"  FOLDER {fn}: slotsize={ss.groups() if ss else 'N/A'}")
            grid_n = re.search(r'name\s*=\s*"([^"]*tree)"', seg)
            if grid_n:
                print(f"    grid={grid_n.group(1)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
