# -*- coding: utf-8 -*-
"""
Global Ripple-Effect Scanner across BICE 12.10.1, kr_blackice (current_mod), and BICE-KR.
Checks:
  1. How BICE 12.10.1 defines child tank chassis & ship hulls (module_slots, parent, resources, etc.)
  2. Unit battalion definitions (common/units/) -> archetype vs concrete equipment IDs
  3. AI templates, AI equipment, AI strategies in BICE 12.10.1 & current_mod (esp. tag coverage for 10 KR nations)
  4. National focus add_tech_bonus categories & set_technology references in current_mod for the 10 KR nations
  5. Technology categories in BICE 12.10.1 (00_technology.txt) & MIO / manufacturer definitions
"""

import json
import os
import re
from collections import Counter
from pathlib import Path

BICE = Path(r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613")
KRMOD = Path(r"E:\SteamLibrary\mod_projects\kr_blackice\runtime_lab\current_mod")
BKR = Path(r"E:\SteamLibrary\mod_projects\BICE-KR")

def rd(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig", errors="replace")

print("=== 1. BICE 12.10.1 CHILD CHASSIS & SHIP HULL SCHEMA ===")
med = rd(BICE / "common/units/equipment/trm_tank_chassis_medium.txt")
m = re.search(r"^\ttrm_medium_tank_chassis_ger_panzer4_1\s*=\s*\{", med, re.M)
if m:
    print("--- Sample child tank chassis (panzer4_1) ---")
    print(med[m.start():m.start()+1400])

cap = rd(BICE / "common/units/equipment/nrm_ship_hull_capital.txt")
m2 = re.search(r"^\tnrm_ship_hull_capital_3\s*=\s*\{", cap, re.M)
if m2:
    print("\n--- Sample child ship hull (capital_3) ---")
    print(cap[m2.start():m2.start()+1400])

print("\n=== 2. BICE 12.10.1 UNIT BATTALION EQUIPMENT REFS ===")
unit_eqs = Counter()
for p in (BICE / "common/units").glob("*.txt"):
    txt = rd(p)
    for m in re.finditer(r"need\s*=\s*\{([^}]*)\}", txt):
        for eq in re.findall(r"([a-zA-Z0-9_]+)\s*=", m.group(1)):
            if "tank" in eq or "chassis" in eq or "ship" in eq or "hull" in eq:
                unit_eqs[eq] += 1
print("Top armor/naval unit `need` keys (25):", unit_eqs.most_common(25))

print("\n=== 3. BICE 12.10.1 AI DIRECTORIES & TAG COVERAGE ===")
for sub in ("common/ai_equipment", "common/ai_templates", "common/ai_strategy", "common/military_industrial_organization"):
    d = BICE / sub
    if d.exists():
        files = sorted(f.name for f in d.glob("*.txt"))
        print(f"  BICE {sub} ({len(files)}): {files[:15]}")
    dk = KRMOD / sub
    if dk.exists():
        files = sorted(f.name for f in dk.glob("*.txt"))
        print(f"  KRMOD {sub} ({len(files)}): {files[:15]}")

# Check sample ai_equipment for tank & ship in BICE 12.10.1
ae_dir = BICE / "common/ai_equipment"
if ae_dir.exists():
    for fn in sorted(ae_dir.glob("*.txt")):
        if "tank" in fn.name.lower() or "ger" in fn.name.lower() or "armor" in fn.name.lower():
            print(f"\n--- Sample BICE ai_equipment ({fn.name}) ---")
            print(rd(fn)[:1000])
            break
    for fn in sorted(ae_dir.glob("*.txt")):
        if "ship" in fn.name.lower() or "naval" in fn.name.lower() or "capital" in fn.name.lower():
            print(f"\n--- Sample BICE ai_equipment naval ({fn.name}) ---")
            print(rd(fn)[:1000])
            break

print("\n=== 4. BICE 12.10.1 TECH CATEGORIES (00_technology.txt) ===")
tech_tags_file = BICE / "common/technology_tags/00_technology.txt"
if tech_tags_file.exists():
    tt = rd(tech_tags_file)
    cats = re.findall(r"^\t([a-zA-Z0-9_]+)\s*$", tt, re.M)
    armor_cats = [c for c in cats if any(k in c for k in ("armor", "tank", "cat_"))]
    naval_cats = [c for c in cats if any(k in c for k in ("nav", "ship", "bb_", "bc_", "cv_", "ca_", "cl_", "dd_", "ss_", "tp_", "mio"))]
    print(f"  Armor-related tech categories ({len(armor_cats)}): {armor_cats}")
    print(f"  Naval-related tech categories ({len(naval_cats)}): {naval_cats}")

print("\n=== 5. KRMOD NATIONAL FOCUS add_tech_bonus CATEGORIES (10 NATIONS) ===")
nf_dir = KRMOD / "common/national_focus"
bonus_cats = Counter()
set_techs = Counter()
kr_tags = ("ENG", "FRA", "GER", "AUS", "RUS", "ITA", "SRI", "SIC", "VNC", "USA", "CSA", "TEX", "PSA", "NEE", "CAN", "JAP", "NFA")
if nf_dir.exists():
    nf_files = list(nf_dir.glob("*.txt"))
    print(f"  Total KRMOD national_focus files: {len(nf_files)}")
    for p in nf_files:
        if any(t in p.name.upper() for t in kr_tags):
            txt = rd(p)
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

print("\n=== 6. BICE 12.10.1 TECH CATEGORIES ON NATIVE TRM & MTG TECHS ===")
trm_ger = rd(BICE / "common/technologies/TRM_armour_GER.txt")
trm_cats = Counter()
for m in re.finditer(r"categories\s*=\s*\{([^}]*)\}", trm_ger):
    for c in m.group(1).split():
        trm_cats[c] += 1
print("  Native TRM_armour_GER categories:", trm_cats.most_common(20))

mtg_nav = rd(BICE / "common/technologies/MTG_naval_techs.txt")
nav_cats = Counter()
for m in re.finditer(r"categories\s*=\s*\{([^}]*)\}", mtg_nav):
    for c in m.group(1).split():
        nav_cats[c] += 1
print("  Native MTG_naval_techs categories:", nav_cats.most_common(20))

print("\n=== 7. BICE 12.10.1 AI EQUIPMENT TAGS CHECK ===")
if ae_dir.exists():
    tag_hits = Counter()
    for p in ae_dir.glob("*.txt"):
        txt = rd(p)
        for t in re.findall(r"(?:original_)?tag\s*=\s*([A-Z]{3})", txt):
            tag_hits[t] += 1
    print("  Tags referenced in BICE 12.10.1 ai_equipment:", tag_hits.most_common(20))

at_dir = BICE / "common/ai_templates"
if at_dir.exists():
    tag_hits2 = Counter()
    for p in at_dir.glob("*.txt"):
        txt = rd(p)
        for t in re.findall(r"(?:original_)?tag\s*=\s*([A-Z]{3})", txt):
            tag_hits2[t] += 1
    print("  Tags referenced in BICE 12.10.1 ai_templates:", tag_hits2.most_common(20))
