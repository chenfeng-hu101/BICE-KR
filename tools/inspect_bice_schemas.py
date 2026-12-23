import json
import os
import re

BICE = r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613"
BOUNDS = r"E:\SteamLibrary\mod_projects\BICE-KR\adaptation\bice_12_10_1_folder_bounds.json"

with open(BOUNDS, "r", encoding="utf-8") as f:
    bounds = json.load(f)

print("=== FOLDER BOUNDS ===")
for k in sorted(bounds.keys()):
    if "armour" in k or "tank" in k or "naval" in k or "mtg" in k:
        v = bounds[k]
        print(f"  {k}: x=[{v['min_x']}..{v['max_x']}] y=[{v['min_y']}..{v['max_y']}] n={v['n']} files={v['files']}")

tm_path = os.path.join(BICE, "common", "units", "equipment", "modules", "00_tank_modules.txt")
with open(tm_path, "r", encoding="utf-8-sig", errors="replace") as f:
    tm = f.read()

print("\n=== TANK MODULE SAMPLE IDS BY PREFIX ===")
mod_ids = re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", tm, flags=re.M)
print(f"Total top-level tank modules: {len(mod_ids)}")

# Collect gui_category values for guns/ammo
gun_cats = sorted(set(re.findall(r"gui_category\s*=\s*(trm_gun_[a-zA-Z0-9_]+|trm_ammo_[a-zA-Z0-9_]+)", tm)))
ammo_cats = [c for c in gun_cats if c.startswith("trm_ammo_")]
gun_only = [c for c in gun_cats if c.startswith("trm_gun_")]
print(f"trm_ammo_* gui_categories ({len(ammo_cats)}): {ammo_cats}")
print(f"trm_gun_* gui_categories ({len(gun_only)}): {gun_only[:30]}")

# Collect sample IDs for key slots
for label, pat in [
    ("armour", r"^trm_armour_\d+|^trm_armour_"),
    ("radio", r"^trm_radio_"),
    ("engine", r"^trm_engine_"),
    ("trans", r"^trm_trans"),
    ("susp", r"^trm_susp"),
    ("ammo", r"^trm_ammo_"),
]:
    matches = [m for m in mod_ids if re.match(pat, m)]
    print(f"  {label} ({len(matches)}): {matches[:12]}")

# Extract exact allowed_module_categories / category for one gun and one ammo module
def extract_block(text, name):
    m = re.search(rf"^\t{re.escape(name)}\s*=\s*\{{", text, flags=re.M)
    if not m:
        return None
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
                return text[i:j+1]
    return None

# Find real ammo modules (containing category = ...ammo... or trm_ammo_)
ammo_mods = [m for m in mod_ids if "ammo" in m.lower()]
print(f"\nAmmo module IDs ({len(ammo_mods)}): {ammo_mods[:20]}")
if ammo_mods:
    print("\n--- SAMPLE AMMO MODULE ---")
    print(extract_block(tm, ammo_mods[0])[:1200])

# Extract real gun modules (with category = trm_gun or allowed_module_categories)
gun_blocks = []
for m in mod_ids:
    if any(k in m for k in ("gun", "cannon", "howitzer", "flak", "pak", "qf_", "sa_", "kwk", "zis", "f34", "d25", "m3_", "m1_")):
        blk = extract_block(tm, m)
        if blk and ("category = trm_gun" in blk or "category = tank_" in blk or "soft_attack" in blk or "hard_attack" in blk):
            # extract caliber / nation from id
            if "ammunition" not in m and "ammo" not in m and "slot" not in m:
                cat_m = re.search(r"category\s*=\s*([a-zA-Z0-9_]+)", blk)
                gcat_m = re.search(r"gui_category\s*=\s*([a-zA-Z0-9_]+)", blk)
                gun_blocks.append((m, cat_m.group(1) if cat_m else "", gcat_m.group(1) if gcat_m else ""))
print(f"\nGun-like modules ({len(gun_blocks)}), sample 15:")
for gb in gun_blocks[:15]:
    print(" ", gb)

# Sample tank ammo tech from TRM_armour_GER.txt
ger_path = os.path.join(BICE, "common", "technologies", "TRM_armour_GER.txt")
with open(ger_path, "r", encoding="utf-8-sig", errors="replace") as f:
    ger = f.read()
ammo_techs = re.findall(r"^\t(tech_trm_ammo_[a-zA-Z0-9_]+)\s*=\s*\{", ger, flags=re.M)
print(f"\nTRM_armour_GER ammo techs ({len(ammo_techs)}): {ammo_techs[:10]}")
if ammo_techs:
    print("\n--- SAMPLE AMMO TECH (GER) ---")
    print(extract_block(ger, ammo_techs[0])[:1000])

# Check TRM tank chassis archetypes
eq_dir = os.path.join(BICE, "common", "units", "equipment")
chassis = []
for fn in sorted(os.listdir(eq_dir)):
    if fn.endswith(".txt") and ("tank" in fn.lower() or "trm" in fn.lower()):
        with open(os.path.join(eq_dir, fn), "r", encoding="utf-8-sig", errors="replace") as f:
            txt = f.read()
        ids = re.findall(r"^\t(trm_[a-zA-Z0-9_]+chassis[a-zA-Z0-9_]*)\s*=\s*\{", txt, flags=re.M)
        if ids:
            chassis.append((fn, len(ids), ids[:12]))
print("\n=== TANK CHASSIS FILES ===")
for fn, cnt, sample in chassis:
    print(f"  {fn} ({cnt}): {sample}")

# Check slot names inside trm_medium_tank_chassis
for fn in sorted(os.listdir(eq_dir)):
    if "trm" in fn.lower() and fn.endswith(".txt"):
        with open(os.path.join(eq_dir, fn), "r", encoding="utf-8-sig", errors="replace") as f:
            txt = f.read()
        if "\ttrm_medium_tank_chassis =" in txt:
            blk = extract_block(txt, "trm_medium_tank_chassis")
            slots = re.findall(r"^\t{3}([a-zA-Z0-9_]+slot[a-zA-Z0-9_]*)\s*=\s*\{", blk, flags=re.M)
            print(f"\nSlots in trm_medium_tank_chassis ({fn}): {slots}")
            break

# Check ship hulls and modules
sm_path = os.path.join(BICE, "common", "units", "equipment", "modules", "00_ship_modules.txt")
with open(sm_path, "r", encoding="utf-8-sig", errors="replace") as f:
    sm = f.read()
ship_mods = re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", sm, flags=re.M)
print(f"\nTotal ship modules: {len(ship_mods)}")
for pref in ["nrm_battery", "nrm_fc", "nrm_radar", "nrm_hull", "nrm_engine", "nrm_aa", "nrm_torpedo", "nrm_sonar", "nrm_dc", "nrm_deck", "nrm_armor"]:
    ms = [m for m in ship_mods if m.startswith(pref)]
    print(f"  {pref} ({len(ms)}): {ms[:5]}")

# Check nrm_ship_hull_* archetypes
hulls = []
for fn in sorted(os.listdir(eq_dir)):
    if fn.endswith(".txt") and ("ship" in fn.lower() or "hull" in fn.lower() or "nrm" in fn.lower() or "mtg" in fn.lower()):
        with open(os.path.join(eq_dir, fn), "r", encoding="utf-8-sig", errors="replace") as f:
            txt = f.read()
        ids = re.findall(r"^\t(nrm_ship_hull_[a-zA-Z0-9_]+)\s*=\s*\{", txt, flags=re.M)
        if ids:
            hulls.append((fn, len(ids), ids[:10]))
print("\n=== SHIP HULL FILES ===")
for fn, cnt, sample in hulls:
    print(f"  {fn} ({cnt}): {sample}")

# Sample ship tech from MTG_naval_techs.txt
nav_path = os.path.join(BICE, "common", "technologies", "MTG_naval_techs.txt")
with open(nav_path, "r", encoding="utf-8-sig", errors="replace") as f:
    nav = f.read()
nav_techs = re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", nav, flags=re.M)
print(f"\nMTG_naval_techs.txt sample ({len(nav_techs)}): {nav_techs[:10]}")
if nav_techs:
    print("\n--- SAMPLE NAVAL TECH ---")
    print(extract_block(nav, nav_techs[0])[:900])

# Check synchronized_dynamic_tokens
tok_dir = os.path.join(BICE, "common", "synchronized_dynamic_tokens")
if os.path.isdir(tok_dir):
    print("\n=== SYNC TOKENS DIR ===")
    for fn in sorted(os.listdir(tok_dir)):
        print(" ", fn)
        with open(os.path.join(tok_dir, fn), "r", encoding="utf-8-sig", errors="replace") as f:
            print("   ", f.read(300).replace("\n", " | "))
