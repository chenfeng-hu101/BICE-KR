# -*- coding: utf-8 -*-
"""Dump BICE 12.10.1 tank gun groups, sample HTD/HSD effects, and ship module prefixes."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from env_paths import get_repo_root, read_text_safe, resolve_bice_dir, write_txt_lf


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
    m = re.search(r"^\ttrm_weapon_c_ger_75_kwk40\s*=\s*\{", tm, flags=re.M)
    if m:
        print("=== trm_weapon_c_ger_75_kwk40 ===")
        print(tm[m.start() : m.start() + 900])

    weapons = re.findall(r"^\t(trm_weapon_(?:aa_)?(?:ac|c)_[a-zA-Z0-9_]+)\s*=\s*\{", tm, flags=re.M)
    print(f"\nTotal main gun weapons: {len(weapons)}")
    by_nat: dict[str, list[str]] = {}
    for w in weapons:
        nat = "other"
        for p in w.split("_"):
            if p in ("eng", "fra", "ger", "ita", "jap", "sov", "usa", "hun", "cze", "pol", "swe", "gen", "can", "aus"):
                nat = p
                break
        by_nat.setdefault(nat, []).append(w)
    for nat in sorted(by_nat):
        print(f"  {nat} ({len(by_nat[nat])}): {by_nat[nat][:8]}")

    se_dir = bice / "common/scripted_effects"
    for fp in sorted(se_dir.glob("*.txt")):
        if "tank" in fp.name.lower() or "trm" in fp.name.lower():
            txt = read_text_safe(fp)
            if "create_equipment_variant" in txt:
                idx = txt.index("create_equipment_variant")
                print(f"\n=== SAMPLE TANK VARIANT ({fp.name}) ===")
                print(txt[max(0, idx - 30) : idx + 950])
                break

    for fp in sorted(se_dir.glob("*.txt")):
        if "naval" in fp.name.lower() and "ger" in fp.name.lower():
            txt = read_text_safe(fp)
            if "create_equipment_variant" in txt:
                idx = txt.index("create_equipment_variant")
                print(f"\n=== SAMPLE SHIP VARIANT ({fp.name}) ===")
                print(txt[max(0, idx - 30) : idx + 950])
                break

    cal_groups: dict[str, list[str]] = {}
    for w in weapons:
        m2 = re.match(r"trm_weapon_(aa_)?(ac|c)_([a-z]+)_(\d+)_(.+)", w)
        if m2:
            aa, kind, nat, cal, _rest = m2.groups()
            key = f"{aa or ''}{kind}_{nat}_{cal}"
            cal_groups.setdefault(key, []).append(w)
    print(f"\n=== ALL (kind, nation, caliber) GUN GROUPS: {len(cal_groups)} ===")
    for k in sorted(cal_groups):
        print(f"  trm_ammo_{k}: {len(cal_groups[k])} guns -> {cal_groups[k][:4]}")

    write_txt_lf(
        repo / "adaptation/bice_12_10_1_gun_groups.json",
        json.dumps(cal_groups, indent=2, ensure_ascii=False) + "\n",
    )

    sm = read_text_safe(bice / "common/units/equipment/modules/00_ship_modules.txt")
    all_sm = re.findall(r"^\t(nrm_[a-zA-Z0-9_]+)\s*=\s*\{", sm, flags=re.M)
    for pat in [
        r"^nrm_capital_hullform_",
        r"^nrm_cruiser_hullform_",
        r"^nrm_destroyer_hullform_",
        r"^nrm_carrier_hullform_",
        r"^nrm_submarine_hullform_",
        r"^nrm_capital_battery_15_",
        r"^nrm_capital_battery_16_",
        r"^nrm_cruiser_battery_8_",
        r"^nrm_cruiser_battery_6_",
        r"^nrm_destroyer_battery_5_",
        r"^nrm_capital_engine_S2_",
        r"^nrm_cruiser_engine_S2_",
        r"^nrm_destroyer_engine_S2_",
        r"^nrm_carrier_engine_S2_",
        r"^nrm_submarine_engine_D2_",
        r"^nrm_capital_armour_12",
        r"^nrm_cruiser_armour_04",
        r"^nrm_destroyer_armour_01",
        r"^nrm_armour_layout_",
        r"^nrm_subdivision_",
        r"^nrm_damagecontrol_",
        r"^nrm_range_",
        r"^nrm_fc_",
    ]:
        ms = [x for x in all_sm if re.match(pat, x)]
        if ms:
            print(f"  SM {pat}: {ms[:3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
