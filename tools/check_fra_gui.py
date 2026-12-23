import os, re
BICE = r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613"
tm = open(os.path.join(BICE, "common", "units", "equipment", "modules", "00_tank_modules.txt"), encoding="utf-8-sig", errors="replace").read()
i = tm.find("\ttrm_weapon_c_fra_47_sa35 =")
print("=== FRA GUN ===")
print(tm[i:i+700])

# Count how many weapons have allowed_module_categories fixed_trm_tank_ammunition_slot
weapons = re.findall(r"^\t(trm_weapon_(?:aa_)?(?:ac|c)_[a-zA-Z0-9_]+)\s*=\s*\{", tm, re.M)
has_ammo_slot = 0
missing_fra = []
for w in weapons:
    idx = tm.find(f"\t{w} = {{")
    blk = tm[idx:idx+1200]
    next_mod = blk.find("\n\ttrm_", 5)
    if next_mod != -1:
        blk = blk[:next_mod]
    if "fixed_trm_tank_ammunition_slot" in blk:
        has_ammo_slot += 1
    elif "_fra_" in w:
        missing_fra.append(w)
print(f"\nWeapons with fixed_trm_tank_ammunition_slot: {has_ammo_slot}/{len(weapons)}")
print(f"FRA weapons WITHOUT ammo slot ({len(missing_fra)}): {missing_fra}")

# Check exact GUI tech card sizes
gui = open(os.path.join(BICE, "interface", "countrytechtreeview.gui"), encoding="utf-8-sig", errors="replace").read()
for name in ["techtree_trm_armour_ger_folder_item", "techtree_trm_armour_eng_folder_item", "techtree_mtg_navaltechs_folder_item", "techtree_land_item", "techtree_armor_item", "techtree_navy_item", "small_item"]:
    idx = gui.find(name)
    if idx != -1:
        print(f"\n=== GUI {name} ===")
        print(gui[idx:idx+300])

# Check real card sizes in countrytechtreeview.gui for all techtree_*_item windows
for m in re.finditer(r'name\s*=\s*"([^"]*(?:trm|tank|armor|naval|mtg)[^"]*item[^"]*)"', gui, re.I):
    seg = gui[m.start():m.start()+260]
    sz = re.search(r"size\s*=\s*\{\s*width\s*=\s*(\d+)\s*height\s*=\s*(\d+)\s*\}", seg)
    if sz:
        print(f"  ITEM {m.group(1)}: {sz.group(1)}x{sz.group(2)}")

# Also check if gridboxtype uses trm_armour_*_item or generic
for fn in ["trm_armour_ger_folder", "trm_armour_eng_folder", "trm_armour_fra_folder", "trm_armour_minor_cze_folder", "mtg_navaltechs_folder"]:
    idx = gui.find(f'name = "{fn}"')
    if idx != -1:
        seg = gui[idx:idx+700]
        ss = re.search(r"slotsize\s*=\s*\{\s*width\s*=\s*(\d+)\s*height\s*=\s*(\d+)\s*\}", seg)
        print(f"  FOLDER {fn}: slotsize={ss.groups() if ss else 'N/A'}")
        grid_n = re.search(r"name\s*=\s*\"([^\"]*tree)\"", seg)
        if grid_n:
            print(f"    grid={grid_n.group(1)}")
