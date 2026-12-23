import os, re, json

BICE = r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613"
def rd(rel):
    with open(os.path.join(BICE, rel), "r", encoding="utf-8-sig", errors="replace") as f:
        return f.read()

# 1. Check all ammo_cats in BICE 12.10.1 TRM weapon definitions (how gun -> ammo slot works)
tm = rd(r"common\units\equipment\modules\00_tank_modules.txt")
m = re.search(r"^\ttrm_weapon_c_ger_75_kwk40\s*=\s*\{", tm, flags=re.M)
if m:
    print("=== trm_weapon_c_ger_75_kwk40 ===")
    print(tm[m.start():m.start()+900])

# 2. Check all tank weapons by nation
weapons = re.findall(r"^\t(trm_weapon_(?:aa_)?(?:ac|c)_[a-zA-Z0-9_]+)\s*=\s*\{", tm, flags=re.M)
print(f"\nTotal main gun weapons: {len(weapons)}")
by_nat = {}
for w in weapons:
    parts = w.split("_")
    # find nation token
    nat = "other"
    for p in parts:
        if p in ("eng","fra","ger","ita","jap","sov","usa","hun","cze","pol","swe","gen","can","aus"):
            nat = p; break
    by_nat.setdefault(nat, []).append(w)
for nat in sorted(by_nat):
    print(f"  {nat} ({len(by_nat[nat])}): {by_nat[nat][:8]}")

# 3. Check a sample HTD in scripted_effects
se_dir = os.path.join(BICE, "common", "scripted_effects")
for fn in sorted(os.listdir(se_dir)):
    if "tank" in fn.lower() or "trm" in fn.lower():
        txt = rd(os.path.join("common", "scripted_effects", fn))
        if "create_equipment_variant" in txt:
            idx = txt.index("create_equipment_variant")
            print(f"\n=== SAMPLE TANK VARIANT ({fn}) ===")
            print(txt[idx-30:idx+950])
            break

# 4. Check a sample HSD in scripted_effects
for fn in sorted(os.listdir(se_dir)):
    if "naval" in fn.lower() and "ger" in fn.lower():
        txt = rd(os.path.join("common", "scripted_effects", fn))
        if "create_equipment_variant" in txt:
            idx = txt.index("create_equipment_variant")
            print(f"\n=== SAMPLE SHIP VARIANT ({fn}) ===")
            print(txt[idx-30:idx+950])
            break

# 5. Check real tank ammo gui_category + parent weapon mapping from existing trm_ammo_* and also check ALL trm_weapon_c_* caliber groups
cal_groups = {}
for w in weapons:
    m2 = re.match(r"trm_weapon_(aa_)?(ac|c)_([a-z]+)_(\d+)_(.+)", w)
    if m2:
        aa, kind, nat, cal, rest = m2.groups()
        key = f"{aa or ''}{kind}_{nat}_{cal}"
        cal_groups.setdefault(key, []).append(w)
print(f"\n=== ALL (kind, nation, caliber) GUN GROUPS: {len(cal_groups)} ===")
for k in sorted(cal_groups):
    print(f"  trm_ammo_{k}: {len(cal_groups[k])} guns -> {cal_groups[k][:4]}")

with open(r"E:\SteamLibrary\mod_projects\BICE-KR\adaptation\bice_12_10_1_gun_groups.json", "w", encoding="utf-8") as f:
    json.dump(cal_groups, f, indent=2, ensure_ascii=False)

# 6. Check TRM_armour_FRA.txt folder & allow_branch
fra_t = rd(r"common\technologies\TRM_armour_FRA.txt")
print("\n=== TRM_armour_FRA allow_branch snippet ===")
ab = re.search(r"allow_branch\s*=\s*\{[^}]*\}", fra_t)
if ab:
    print(ab.group(0))
print("FRA sample tech:", re.findall(r"^\t(trm_[a-zA-Z0-9_]+)\s*=\s*\{", fra_t, flags=re.M)[:10])

# 7. Check sample TRM_armour_ENG.txt allow_branch & tech id
eng_t = rd(r"common\technologies\TRM_armour_ENG.txt")
ab2 = re.search(r"allow_branch\s*=\s*\{[^}]*\}", eng_t)
if ab2:
    print("\n=== TRM_armour_ENG allow_branch snippet ===")
    print(ab2.group(0))

# 8. Check exact TRM folder names in technologies/ folder or gui
gui_t = rd(r"interface\countrytechtreeview.gui")
for k in ["trm_armour_eng_folder", "trm_armour_ger_folder", "mtg_navaltechs_folder"]:
    idx = gui_t.find(k)
    print(f"\nGUI {k} present:", idx != -1)
    if idx != -1:
        print(gui_t[max(0,idx-120):idx+220].replace("\n"," "))

# 9. Check real ship module IDs for BB/CV/CA/CL/DD/SS from 00_ship_modules.txt
sm = rd(r"common\units\equipment\modules\00_ship_modules.txt")
all_sm = re.findall(r"^\t(nrm_[a-zA-Z0-9_]+)\s*=\s*\{", sm, flags=re.M)
for pat in [r"^nrm_capital_hullform_", r"^nrm_cruiser_hullform_", r"^nrm_destroyer_hullform_", r"^nrm_carrier_hullform_", r"^nrm_submarine_hullform_", r"^nrm_capital_battery_15_", r"^nrm_capital_battery_16_", r"^nrm_cruiser_battery_8_", r"^nrm_cruiser_battery_6_", r"^nrm_destroyer_battery_5_", r"^nrm_capital_engine_S2_", r"^nrm_cruiser_engine_S2_", r"^nrm_destroyer_engine_S2_", r"^nrm_carrier_engine_S2_", r"^nrm_submarine_engine_D2_", r"^nrm_capital_armour_12", r"^nrm_cruiser_armour_04", r"^nrm_destroyer_armour_01", r"^nrm_armour_layout_BB", r"^nrm_subdivision_", r"^nrm_damagecontrol_", r"^nrm_range_", r"^nrm_fc_"]:
    ms = [x for x in all_sm if re.match(pat, x)]
    if ms:
        print(f"  SM {pat}: {ms[:3]}")
