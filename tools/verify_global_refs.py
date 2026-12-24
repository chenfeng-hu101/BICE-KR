import re
from pathlib import Path

BICE = Path(r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613")

# 1. All trm_* unit names in common/units/
units = set()
for p in (BICE / "common/units").glob("*.txt"):
    txt = p.read_text(encoding="utf-8-sig", errors="replace")
    units.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", txt, re.M))
print("trm_* units:", sorted(u for u in units if u.startswith("trm_")))
print("key support/mot units:", sorted(u for u in units if u in (
    "motorized", "motorized_assault", "mechanized", "artillery_brigade_mot", "artillery_brigade_mot_med",
    "DIV_HQ", "DIV_HQ_car", "engineer_mot", "recon_mot", "recon_ac", "logistics_company_mot",
    "logistics_company_car", "maintenance_company", "signal_company_mot", "field_hospital", "anti_air_heavy_mot"
)))

# 2. Check submarine & carrier required modules in 00_ship_modules.txt
sm = (BICE / "common/units/equipment/modules/00_ship_modules.txt").read_text(encoding="utf-8-sig", errors="replace")
sids = set(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", sm, re.M))
for pref in ("nrm_submarine_hull_", "nrm_submarine_TRP_", "nrm_submarine_sonar_", "nrm_submarine_noise_", "nrm_carrier_flightdeck_", "nrm_ship_hullform_carrier_", "nrm_ship_hullform_destroyer_escort_", "nrm_ship_hullform_cruiser_", "nrm_ship_hullform_capital_"):
    print(f"  {pref}:", sorted(x for x in sids if x.startswith(pref))[:6])

# 3. Check exact AI equipment roles in BICE 12.10.1
roles = set()
for p in (BICE / "common/ai_equipment").glob("*.txt"):
    txt = p.read_text(encoding="utf-8-sig", errors="replace")
    for m in re.finditer(r"roles\s*=\s*\{([^}]*)\}", txt):
        roles.update(m.group(1).split())
print("Valid BICE 12.10.1 ai_equipment naval roles:", sorted(roles))

# 4. Check real child tank chassis IDs per archetype in BICE 12.10.1 (for valid `parent = ...`)
for fn in sorted((BICE / "common/units/equipment").glob("trm_tank_*.txt")):
    txt = fn.read_text(encoding="utf-8-sig", errors="replace")
    ids = re.findall(r"^\t(trm_[a-zA-Z0-9_]+)\s*=\s*\{", txt, re.M)
    print(f"  {fn.name}: {ids[:5]}")
