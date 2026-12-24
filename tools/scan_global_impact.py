# -*- coding: utf-8 -*-
"""
Global Ripple-Effect Scanner across BICE 12.10.1, optional Kaiserreich Workshop mod, and BICE-KR.
Uses modern Kaiserreich 1.5+ tags (WCA/APG/ACC/IMP/GBP) and cross-platform path resolution.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

from env_paths import read_text_safe, resolve_bice_dir, resolve_kr_dir

KR_MODERN_TAGS = (
    "ENG", "GBP", "FRA", "GER", "AUS", "RUS",
    "ITA", "SRI", "SIC", "VNC", "PAP", "SRD",
    "USA", "WCA", "APG", "ACC", "NEE",
    "IMP", "CAN", "JAP", "NFA",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bice", type=Path, default=None, help="Path to BICE 12.10.1 (Steam Workshop 1851181613)")
    parser.add_argument("--kr", type=Path, default=None, help="Optional path to Kaiserreich Workshop mod (1521695605)")
    args = parser.parse_args()

    bice = resolve_bice_dir(args.bice)
    if bice is None:
        print("[ERROR] Could not locate BICE 12.10.1. Set BICE_DIR or pass --bice <path>.", file=sys.stderr)
        return 1
    krmod = resolve_kr_dir(args.kr)

    print("=== 1. BICE 12.10.1 CHILD CHASSIS & SHIP HULL SCHEMA ===")
    med = read_text_safe(bice / "common/units/equipment/trm_tank_chassis_medium.txt")
    m = re.search(r"^\ttrm_medium_tank_chassis_ger_panzer4_1\s*=\s*\{", med, re.M)
    if m:
        print("--- Sample child tank chassis (panzer4_1) ---")
        print(med[m.start() : m.start() + 1400])

    cap = read_text_safe(bice / "common/units/equipment/nrm_ship_hull_capital.txt")
    m2 = re.search(r"^\tnrm_ship_hull_capital_3\s*=\s*\{", cap, re.M)
    if m2:
        print("\n--- Sample child ship hull (capital_3) ---")
        print(cap[m2.start() : m2.start() + 1400])

    print("\n=== 2. BICE 12.10.1 UNIT BATTALION EQUIPMENT REFS ===")
    unit_eqs: Counter[str] = Counter()
    for p in (bice / "common/units").glob("*.txt"):
        txt = read_text_safe(p)
        for m in re.finditer(r"need\s*=\s*\{([^}]*)\}", txt):
            for eq in re.findall(r"([a-zA-Z0-9_]+)\s*=", m.group(1)):
                if any(k in eq for k in ("tank", "chassis", "ship", "hull")):
                    unit_eqs[eq] += 1
    print("Top armor/naval unit `need` keys (25):", unit_eqs.most_common(25))

    print("\n=== 3. BICE 12.10.1 AI DIRECTORIES & TAG COVERAGE ===")
    for sub in ("common/ai_equipment", "common/ai_templates", "common/ai_strategy", "common/military_industrial_organization"):
        d = bice / sub
        if d.is_dir():
            files = sorted(f.name for f in d.glob("*.txt"))
            print(f"  BICE {sub} ({len(files)}): {files[:15]}")
        if krmod is not None and (krmod / sub).is_dir():
            files = sorted(f.name for f in (krmod / sub).glob("*.txt"))
            print(f"  KR   {sub} ({len(files)}): {files[:15]}")

    print("\n=== 4. BICE 12.10.1 TECH CATEGORIES (00_technology.txt) ===")
    tech_tags_file = bice / "common/technology_tags/00_technology.txt"
    if tech_tags_file.is_file():
        tt = read_text_safe(tech_tags_file)
        cats = re.findall(r"^\t([a-zA-Z0-9_]+)\s*$", tt, re.M)
        armor_cats = [c for c in cats if any(k in c for k in ("armor", "tank", "cat_"))]
        naval_cats = [c for c in cats if any(k in c for k in ("nav", "ship", "bb_", "bc_", "cv_", "ca_", "cl_", "dd_", "ss_", "tp_", "mio"))]
        print(f"  Armor-related tech categories ({len(armor_cats)}): {armor_cats}")
        print(f"  Naval-related tech categories ({len(naval_cats)}): {naval_cats}")

    if krmod is not None and (krmod / "common/national_focus").is_dir():
        print("\n=== 5. KR NATIONAL FOCUS add_tech_bonus CATEGORIES (MODERN KR TAGS) ===")
        bonus_cats: Counter[str] = Counter()
        set_techs: Counter[str] = Counter()
        nf_files = list((krmod / "common/national_focus").glob("*.txt"))
        print(f"  Total KR national_focus files: {len(nf_files)}")
        for p in nf_files:
            if any(t in p.name.upper() for t in KR_MODERN_TAGS):
                txt = read_text_safe(p)
                for m in re.finditer(r"add_tech_bonus\s*=\s*\{([^}]*)\}", txt):
                    for c in re.findall(r"category\s*=\s*([a-zA-Z0-9_]+)", m.group(1)):
                        if any(k in c for k in ("armor", "tank", "nav", "bb_", "bc_", "cv_", "ca_", "cl_", "dd_", "ss_", "ship", "cat_", "artillery", "motor")):
                            bonus_cats[c] += 1
                for st in re.findall(r"set_technology\s*=\s*\{([^}]*)\}", txt):
                    for t in re.findall(r"([a-zA-Z0-9_]+)\s*=\s*1", st):
                        if any(k in t for k in ("tank", "armor", "trm_", "ship", "nrm_", "hull")):
                            set_techs[t] += 1
        print("  Top armor/naval focus add_tech_bonus categories (35):")
        for k, v in bonus_cats.most_common(35):
            print(f"    {k}: {v}")
        print("  Top armor/naval focus set_technology (20):")
        for k, v in set_techs.most_common(20):
            print(f"    {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
