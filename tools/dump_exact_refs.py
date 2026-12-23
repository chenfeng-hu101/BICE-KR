import json, os, re

BICE = r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613"

def read_text(rel):
    with open(os.path.join(BICE, rel), "r", encoding="utf-8-sig", errors="replace") as f:
        return f.read()

def extract_block(text, name, indent="\t"):
    m = re.search(rf"^{indent}{re.escape(name)}\s*=\s*\{{", text, flags=re.M)
    if not m:
        return ""
    i = m.start()
    depth = 0
    started = False
    for j in range(i, len(text)):
        if text[j] == "{":
            depth += 1; started = True
        elif text[j] == "}":
            depth -= 1
            if started and depth == 0:
                return text[i:j+1]
    return ""

tm = read_text(r"common\units\equipment\modules\00_tank_modules.txt")
print("=== SAMPLE trm_ammo_c_ger_75_kwk40 ===")
print(extract_block(tm, "trm_ammo_c_ger_75_kwk40")[:1500])

print("\n=== ALL trm_ammo_* MODULES WITH category/gui_category/parent ===")
ammo_info = {}
for m in re.finditer(r"^\t(trm_ammo_[a-zA-Z0-9_]+)\s*=\s*\{", tm, flags=re.M):
    mid = m.group(1)
    blk = extract_block(tm, mid)
    cat = re.search(r"\bcategory\s*=\s*([a-zA-Z0-9_]+)", blk)
    gcat = re.search(r"\bgui_category\s*=\s*([a-zA-Z0-9_]+)", blk)
    parent = re.search(r"\bparent\s*=\s*([a-zA-Z0-9_]+)", blk)
    add_stats = re.search(r"add_stats\s*=\s*\{([^}]*)\}", blk)
    stats_str = " ".join(add_stats.group(1).split()) if add_stats else ""
    ammo_info[mid] = {
        "category": cat.group(1) if cat else "",
        "gui_category": gcat.group(1) if gcat else "",
        "parent": parent.group(1) if parent else "",
        "add_stats": stats_str[:120],
    }

by_gcat = {}
for mid, info in ammo_info.items():
    by_gcat.setdefault(info["gui_category"], []).append(mid)
print(f"Total trm_ammo_* modules: {len(ammo_info)}, gui_categories: {len(by_gcat)}")
for gc in sorted(by_gcat):
    print(f"  {gc}: {len(by_gcat[gc])} -> e.g. {by_gcat[gc][0]}")

print("\n=== SAMPLE FRA GUNS IN 00_tank_modules.txt ===")
fra_guns = re.findall(r"^\t([a-zA-Z0-9_]*fra[a-zA-Z0-9_]*)\s*=\s*\{", tm, flags=re.M)
print(f"FRA modules ({len(fra_guns)}): {fra_guns[:30]}")

print("\n=== CHECK tank_ammunition_slot allowed_module_categories in trm_tank_chassis_medium.txt ===")
med_txt = read_text(r"common\units\equipment\trm_tank_chassis_medium.txt")
med_blk = extract_block(med_txt, "trm_medium_tank_chassis")
for slot in ["fixed_trm_tank_turret_slot", "fixed_trm_tank_main_gun_slot", "fixed_trm_tank_ammunition_slot", "fixed_trm_tank_armor_thickness_slot", "fixed_trm_tank_radio_slot", "fixed_trm_tank_engine_slot", "fixed_trm_tank_transmission_slot", "fixed_trm_tank_suspension_slot"]:
    sb = extract_block(med_blk, slot, indent="\t\t\t")
    cats = re.findall(r"^\t{5}([a-zA-Z0-9_]+)", sb, flags=re.M)
    print(f"  {slot}: {cats[:12]} (total {len(cats)})")

print("\n=== CHECK ALL MODULE CATEGORIES IN 00_tank_modules.txt ===")
all_cats = sorted(set(re.findall(r"^\t\tcategory\s*=\s*([a-zA-Z0-9_]+)", tm, flags=re.M)))
print("  ammo cats:", [c for c in all_cats if "ammo" in c or "amm" in c])
print("  armor cats:", [c for c in all_cats if "armor" in c or "armour" in c])
print("  other sample:", [c for c in all_cats if not ("ammo" in c or "gun" in c or "engine" in c)][:25])

print("\n=== CHECK TRM_tank_module_categories / sample fixed modules ===")
for pref in ["trm_armour_design", "trm_armour_dist", "trm_armour_const", "trm_ergonomics", "trm_gearbox", "trm_turret", "trm_const"]:
    ms = re.findall(rf"^\t({pref}[a-zA-Z0-9_]*)\s*=\s*\{{", tm, flags=re.M)
    if ms:
        print(f"  {pref} ({len(ms)}): {ms[:6]}")

# Ship modules categories
sm = read_text(r"common\units\equipment\modules\00_ship_modules.txt")
s_cats = sorted(set(re.findall(r"^\t\tcategory\s*=\s*([a-zA-Z0-9_]+)", sm, flags=re.M)))
print(f"\n=== SHIP MODULE CATEGORIES ({len(s_cats)}) ===")
print(" ", s_cats[:35])

# Check nrm_ship_hull_capital_2 slots
cap_txt = read_text(r"common\units\equipment\nrm_ship_hull_capital.txt")
cap_blk = extract_block(cap_txt, "nrm_ship_hull_capital")
c_slots = re.findall(r"^\t{3}([a-zA-Z0-9_]+slot[a-zA-Z0-9_]*)\s*=\s*\{", cap_blk, flags=re.M)
print(f"\nCapital hull slots: {c_slots[:20]}")

# Check all unique gun gui_categories in 00_tank_modules.txt (by ammo_type / allowed_module_categories)
mod_cat_defs = {}
for m in re.finditer(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", tm, flags=re.M):
    mid = m.group(1)
    blk = extract_block(tm, mid)
    if "fixed_trm_tank_ammunition_slot" in blk or "trm_ammo" in blk:
        am_m = re.search(r"category\s*=\s*([a-zA-Z0-9_]+)", blk)
        if am_m:
            mod_cat_defs.setdefault(am_m.group(1), []).append(mid)
print("\n=== MODULES REFERENCING trm_ammo ===")
for k in sorted(mod_cat_defs)[:15]:
    print(f"  {k}: {len(mod_cat_defs[k])} -> {mod_cat_defs[k][:3]}")

# Save ammo_info to json for build_bicekr_content.py
out = {
    "ammo_modules": ammo_info,
    "ammo_gui_categories": sorted(by_gcat.keys()),
    "ship_module_categories": s_cats,
}
with open(r"E:\SteamLibrary\mod_projects\BICE-KR\adaptation\bice_12_10_1_ammo_refs.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
print("\nSaved bice_12_10_1_ammo_refs.json")
