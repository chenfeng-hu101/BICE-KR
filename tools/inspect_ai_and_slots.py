import os, re
from pathlib import Path

BICE = Path(r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613")

def rd(rel):
    return (BICE / rel).read_text(encoding="utf-8-sig", errors="replace")

# 1. Exact armor battalion names in BICE 12.10.1 common/units/
print("=== 1. BICE 12.10.1 ARMOR BATTALION NAMES ===")
arm_units = []
for p in sorted((BICE / "common/units").glob("*.txt")):
    txt = rd(f"common/units/{p.name}")
    for m in re.finditer(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", txt, re.M):
        uname = m.group(1)
        if any(k in uname for k in ("armor", "armour", "tank", "motorized", "mechanized", "sp_art", "sp_anti", "destroyer", "assault_gun", "DIV_HQ", "engineer", "recon", "logistics", "maintenance", "artillery_brigade")):
            arm_units.append((p.name, uname))
print(f"Found {len(arm_units)} armor/support units, sample:")
for x in arm_units[:40]:
    print(" ", x)

# 2. Check exact submarine / carrier / destroyer / cruiser / capital slots in BICE 12.10.1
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
    txt = rd(f"common/units/equipment/{fn}")
    m = re.search(rf"^\t{hname}\s*=\s*\{{", txt, re.M)
    if m:
        blk = txt[m.start():m.start()+1800]
        slots = re.findall(r"^\t{3}([a-zA-Z0-9_]+slot[a-zA-Z0-9_]*)\s*=", blk, re.M)
        defs = re.findall(r"^\t{3}([a-zA-Z0-9_]+slot[a-zA-Z0-9_]*)\s*=\s*([a-zA-Z0-9_]+)", blk, re.M)
        print(f"  {hname}: slots={slots}")
        print(f"    defaults={[(k,v) for k,v in defs if v!='empty'][:8]}")

# 3. Check how BICE 12.10.1 AI handles tanks (search ai_equipment + ai_strategy + _BI_AI_scripted_effects)
print("\n=== 3. BICE 12.10.1 AI TANK DESIGN & PRODUCTION ===")
for fn in sorted((BICE / "common/ai_equipment").glob("*.txt")):
    txt = rd(f"common/ai_equipment/{fn.name}")
    cats = set(re.findall(r"category\s*=\s*([a-zA-Z0-9_]+)", txt))
    print(f"  ai_equipment/{fn.name}: categories={sorted(cats)}")

ai_strat = BICE / "common/ai_strategy"
tank_strats = []
for fn in sorted(ai_strat.glob("*.txt")):
    txt = rd(f"common/ai_strategy/{fn.name}")
    if "trm_" in txt or "medium_armor" in txt or "equipment_production" in txt:
        tank_strats.append(fn.name)
print(f"  ai_strategy files mentioning armor/prod ({len(tank_strats)}): {tank_strats[:20]}")

# Check templates_GER.txt for armor role names
tg = rd("common/ai_templates/templates_GER.txt")
roles = re.findall(r"^\s*role\s*=\s*([a-zA-Z0-9_]+)", tg, re.M)
print("  templates_GER roles:", roles)
# Print first medium_armor template block
m = re.search(r"role\s*=\s*medium_armor", tg)
if m:
    print("  --- GER medium_armor snippet ---")
    print(tg[m.start()-60:m.start()+900])

# 4. Check MIOs in BICE 12.10.1
mio_dir = BICE / "common/military_industrial_organization/organizations"
if mio_dir.exists():
    mios = sorted(f.name for f in mio_dir.glob("*.txt"))
    print(f"\n=== 4. BICE MIOs ({len(mios)}): {mios[:15]} ===")
else:
    print("\n=== 4. BICE MIOs: NONE (uses classic ideas/manufacturers) ===")
