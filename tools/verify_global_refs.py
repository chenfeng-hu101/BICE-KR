# -*- coding: utf-8 -*-
"""Verify exact BICE 12.10.1 unit IDs, ship module prefixes, AI naval roles, and tank chassis parents."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from env_paths import load_offline_snapshot, read_text_safe, resolve_bice_dir


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bice", type=Path, default=None, help="Path to BICE 12.10.1 (Steam Workshop 1851181613)")
    args = parser.parse_args()

    bice = resolve_bice_dir(args.bice)
    if bice is None:
        snap = load_offline_snapshot()
        units = set(snap.get("units", []))
        sids = set(snap.get("ship_mods", []))
        print("[OFFLINE SNAPSHOT]")
        print("trm_* units:", sorted(u for u in units if u.startswith("trm_")))
        print("ship_mods count:", len(sids))
        return 0

    units = set()
    for p in (bice / "common/units").glob("*.txt"):
        units.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", read_text_safe(p), re.M))
    print("trm_* units:", sorted(u for u in units if u.startswith("trm_")))
    print(
        "key support/mot units:",
        sorted(
            u
            for u in units
            if u
            in (
                "motorized", "motorized_assault", "mechanized", "artillery_brigade_mot",
                "artillery_brigade_mot_med", "DIV_HQ", "DIV_HQ_car", "engineer_mot",
                "recon_mot", "recon_ac", "logistics_company_mot", "logistics_company_car",
                "maintenance_company", "signal_company_mot", "field_hospital", "anti_air_heavy_mot",
            )
        ),
    )

    sm = read_text_safe(bice / "common/units/equipment/modules/00_ship_modules.txt")
    sids = set(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", sm, re.M))
    for pref in (
        "nrm_submarine_hull_",
        "nrm_submarine_TRP_",
        "nrm_submarine_sonar_",
        "nrm_submarine_noise_",
        "nrm_carrier_flightdeck_",
        "nrm_ship_hullform_carrier_",
        "nrm_ship_hullform_destroyer_escort_",
        "nrm_ship_hullform_cruiser_",
        "nrm_ship_hullform_capital_",
    ):
        print(f"  {pref}:", sorted(x for x in sids if x.startswith(pref))[:6])

    roles = set()
    for p in (bice / "common/ai_equipment").glob("*.txt"):
        txt = read_text_safe(p)
        for m in re.finditer(r"roles\s*=\s*\{([^}]*)\}", txt):
            roles.update(m.group(1).split())
    print("Valid BICE 12.10.1 ai_equipment naval roles:", sorted(roles))

    for fn in sorted((bice / "common/units/equipment").glob("trm_tank_*.txt")):
        txt = read_text_safe(fn)
        ids = re.findall(r"^\t(trm_[a-zA-Z0-9_]+)\s*=\s*\{", txt, re.M)
        print(f"  {fn.name}: {ids[:5]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
