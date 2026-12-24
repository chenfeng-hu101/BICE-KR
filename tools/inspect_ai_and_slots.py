# -*- coding: utf-8 -*-
"""Inspect BICE 12.10.1 armor battalion IDs, ship hull slots, AI equipment categories, and MIOs."""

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

    print("=== 1. BICE 12.10.1 ARMOR BATTALION NAMES ===")
    arm_units = []
    for p in sorted((bice / "common/units").glob("*.txt")):
        txt = read_text_safe(p)
        for m in re.finditer(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", txt, re.M):
            uname = m.group(1)
            if any(
                k in uname
                for k in (
                    "armor", "armour", "tank", "motorized", "mechanized",
                    "sp_art", "sp_anti", "destroyer", "assault_gun", "DIV_HQ",
                    "engineer", "recon", "logistics", "maintenance", "artillery_brigade",
                )
            ):
                arm_units.append((p.name, uname))
    print(f"Found {len(arm_units)} armor/support units, sample:")
    for x in arm_units[:40]:
        print(" ", x)

    print("\n=== 2. EXACT SHIP HULL SLOTS IN BICE 12.10.1 ===")
    for fn, hname in [
        ("nrm_ship_hull_capital.txt", "nrm_ship_hull_capital_3"),
        ("nrm_ship_hull_carrier.txt", "nrm_ship_hull_carrier_3"),
        ("nrm_ship_hull_carrier_light.txt", "nrm_ship_hull_carrier_light_2"),
        ("nrm_ship_hull_cruiser.txt", "nrm_ship_hull_cruiser_3"),
        ("nrm_ship_hull_destroyer.txt", "nrm_ship_hull_destroyer_3"),
        ("nrm_ship_hull_destroyer_escort.txt", "nrm_ship_hull_destroyer_escort_2"),
        ("nrm_ship_hull_submarine.txt", "nrm_ship_hull_submarine_3"),
    ]:
        txt = read_text_safe(bice / "common/units/equipment" / fn)
        m = re.search(rf"^\t{hname}\s*=\s*\{{", txt, re.M)
        if m:
            blk = txt[m.start() : m.start() + 1800]
            slots = re.findall(r"^\t{3}([a-zA-Z0-9_]+slot[a-zA-Z0-9_]*)\s*=", blk, re.M)
            defs = re.findall(r"^\t{3}([a-zA-Z0-9_]+slot[a-zA-Z0-9_]*)\s*=\s*([a-zA-Z0-9_]+)", blk, re.M)
            print(f"  {hname}: slots={slots}")
            print(f"    defaults={[(k, v) for k, v in defs if v != 'empty'][:8]}")

    print("\n=== 3. BICE 12.10.1 AI TANK DESIGN & PRODUCTION ===")
    for fn in sorted((bice / "common/ai_equipment").glob("*.txt")):
        txt = read_text_safe(fn)
        cats = set(re.findall(r"category\s*=\s*([a-zA-Z0-9_]+)", txt))
        print(f"  ai_equipment/{fn.name}: categories={sorted(cats)}")

    ai_strat = bice / "common/ai_strategy"
    tank_strats = []
    for fn in sorted(ai_strat.glob("*.txt")):
        txt = read_text_safe(fn)
        if "trm_" in txt or "medium_armor" in txt or "equipment_production" in txt:
            tank_strats.append(fn.name)
    print(f"  ai_strategy files mentioning armor/prod ({len(tank_strats)}): {tank_strats[:20]}")

    tg_path = bice / "common/ai_templates/templates_GER.txt"
    if tg_path.is_file():
        tg = read_text_safe(tg_path)
        roles = re.findall(r"^\s*role\s*=\s*([a-zA-Z0-9_]+)", tg, re.M)
        print("  templates_GER roles:", roles)

    mio_dir = bice / "common/military_industrial_organization/organizations"
    if mio_dir.is_dir():
        mios = sorted(f.name for f in mio_dir.glob("*.txt"))
        print(f"\n=== 4. BICE MIOs ({len(mios)}): {mios[:15]} ===")
    else:
        print("\n=== 4. BICE MIOs: NONE (uses classic ideas/manufacturers) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
