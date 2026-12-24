# -*- coding: utf-8 -*-
"""
Check exact trigger/unit/equipment/tech dependency closure for porting
legacy KR AI templates, AI equipment, and AI strategies from current_mod.
"""

import re
from pathlib import Path

KR = Path(r"E:\SteamLibrary\mod_projects\kr_blackice\runtime_lab\current_mod")
BICE = Path(r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613")

def rd(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig", errors="replace")

PORT_TEMPLATES = [
    "common/ai_templates/KR_AUS_armor_412.txt",
    "common/ai_templates/KR_AUS_formations_380.txt",
    "common/ai_templates/KR_major_formations_342.txt",
    "common/ai_templates/KR_RUS_armor_365.txt",
    "common/ai_templates/KR_RUS_formations_330.txt",
    "common/ai_templates/KR_standards_684.txt",
    "common/ai_templates/KR_tracked_ai_356.txt",
]
PORT_EQUIP = [
    "common/ai_equipment/KR_GER_naval_118.txt",
]
PORT_STRATS = [
    "common/ai_strategy/KR_AUS_armor_412.txt",
    "common/ai_strategy/KR_AUS_arms_355.txt",
    "common/ai_strategy/KR_ENG_continental_armour_444.txt",
    "common/ai_strategy/KR_GER_armor_116.txt",
    "common/ai_strategy/KR_SRI_armour_676.txt",
    "common/ai_strategy/KR_RUS_production_330.txt",
    "common/ai_strategy/KR_RUS_procurement_432.txt",
    "common/ai_strategy/KR_major_production_342.txt",
    "common/ai_strategy/KR_major_air_armour_350.txt",
    "common/ai_strategy/KR_tank_continuity_558.txt",
    "common/ai_strategy/KR_tracked_ai_356.txt",
    "common/ai_strategy/KR_ai_shipyard_policy_396.txt",
]
PORT_UNITS = [
    "common/units/KR_RUS_support_330.txt",
    "common/units/KR_major_tracked_support_342.txt",
]

# Index all scripted triggers defined in current_mod
trig_defs = {}
for p in (KR / "common/scripted_triggers").glob("*.txt"):
    txt = rd(p)
    for m in re.finditer(r"^([a-zA-Z0-9_]+)\s*=\s*\{", txt, re.M):
        trig_defs[m.group(1)] = p.name

# Find all `foo = yes/no` custom triggers referenced in our target files
ref_trigs = set()
ref_flags = set()
ref_techs = set()
for rel in PORT_TEMPLATES + PORT_EQUIP + PORT_STRATS:
    txt = rd(KR / rel)
    for m in re.finditer(r"\b((?:kr|kbi)\d+_[a-zA-Z0-9_]+)\s*=\s*(?:yes|no)", txt):
        ref_trigs.add(m.group(1))
    for m in re.finditer(r"has_country_flag\s*=\s*((?:kr|kbi)\d+_[a-zA-Z0-9_]+)", txt):
        ref_flags.add(m.group(1))
    for m in re.finditer(r"(?:has_tech|id)\s*=\s*((?:kr|kbi)\d+_[a-zA-Z0-9_]+)", txt):
        ref_techs.add(m.group(1))

# Expand transitive trigger dependencies
needed_trig_files = set()
unresolved_trigs = set()
queue = list(ref_trigs)
seen = set()
while queue:
    t = queue.pop()
    if t in seen:
        continue
    seen.add(t)
    if t in trig_defs:
        fn = trig_defs[t]
        needed_trig_files.add(fn)
        txt = rd(KR / "common/scripted_triggers" / fn)
        for m in re.finditer(r"\b((?:kr|kbi)\d+_[a-zA-Z0-9_]+)\s*=\s*(?:yes|no)", txt):
            if m.group(1) not in seen:
                queue.append(m.group(1))
    else:
        unresolved_trigs.add(t)

print(f"Direct custom triggers referenced: {len(ref_trigs)}")
print(f"Transitive trigger files needed ({len(needed_trig_files)}): {sorted(needed_trig_files)}")
print(f"Unresolved triggers ({len(unresolved_trigs)}): {sorted(unresolved_trigs)[:20]}")
print(f"Custom kr/kbi tech/id refs ({len(ref_techs)}): {sorted(ref_techs)[:25]}")
print(f"Custom kr092/kbi flags ({len([f for f in ref_flags if '092' in f or '093' in f or '101' in f or '206' in f])}): {sorted(f for f in ref_flags if '092' in f or '093' in f or '101' in f or '206' in f)[:25]}")

# Check all equipment IDs in BICE 12.10.1 (including indented) to verify infantry_uniforms, garrison_equipment, etc.
b_eqs_all = set()
for p in (BICE / "common/units/equipment").glob("*.txt"):
    txt = rd(p)
    b_eqs_all.update(re.findall(r"^\t+([a-zA-Z0-9_]+)\s*=\s*\{", txt, re.M))
for test_eq in ("infantry_uniforms", "garrison_equipment", "infantrygun_equipment", "artyhorse_equipment", "artytruck_equipment", "Hvartillery_equipment", "medartillery_equipment", "horse_equipment"):
    print(f"  BICE 12.10.1 has equipment `{test_eq}`: {test_eq in b_eqs_all}")
