import re
from pathlib import Path

BICE = Path(r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613")
tm = (BICE / "common/units/equipment/modules/00_tank_modules.txt").read_text(encoding="utf-8-sig", errors="replace")

count = 0
for m in re.finditer(r"^\t(trm_weapon_(?:aa_)?(?:ac|c)_[a-zA-Z0-9_]+)\s*=\s*\{([^\n]*)", tm, flags=re.M):
    wid = m.group(1)
    comment = m.group(2).strip()
    i = m.start()
    depth = 0
    started = False
    end = len(tm)
    for j in range(i, len(tm)):
        if tm[j] == "{":
            depth += 1; started = True
        elif tm[j] == "}":
            depth -= 1
            if started and depth == 0:
                end = j + 1; break
    blk = tm[i:end]
    gcat = re.search(r"\bgui_category\s*=\s*([a-zA-Z0-9_]+)", blk)
    has_slot = "fixed_trm_tank_ammunition_slot" in blk
    ap = re.search(r"ap_attack\s*=\s*([0-9.]+)", blk)
    sa = re.search(r"soft_attack\s*=\s*([0-9.]+)", blk)
    ha = re.search(r"hard_attack\s*=\s*([0-9.]+)", blk)
    count += 1
    print(f"{count:3d} | {'S' if has_slot else '-'} | {wid:42s} | {gcat.group(1) if gcat else '':18s} | ap={ap.group(1) if ap else '0':>6s} ha={ha.group(1) if ha else '0':>6s} sa={sa.group(1) if sa else '0':>6s} | {comment}")
