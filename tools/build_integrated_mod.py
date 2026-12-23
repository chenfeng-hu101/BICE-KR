# -*- coding: utf-8 -*-
"""
BICE-KR Local Integrated Mod Builder
Overlays BICE-KR onto Blackice HOI IV TEST 12.10.1 (1851181613) and idempotently
patches fixed_trm_tank_ammunition_slot into all tank gun modules listed in
adaptation/gun_ammo_slot_patches.json (so FRA/AUS/etc. can equip APCBC/APHE in-game).

Usage:
  python tools/build_integrated_mod.py --out "E:\\SteamLibrary\\mod_projects\\BICE-KR_local_test"
"""

import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(r"E:\SteamLibrary\mod_projects\BICE-KR")
DEFAULT_BICE = Path(r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613")


def patch_gun_ammo_slots(tank_modules_path: Path, patches_path: Path) -> int:
    patches = json.loads(patches_path.read_text(encoding="utf-8"))
    txt = tank_modules_path.read_text(encoding="utf-8-sig", errors="replace")
    patched = 0
    for item in patches:
        wid = item["weapon_id"]
        acat = item["ammo_category"]
        m = re.search(rf"^\t{re.escape(wid)}\s*=\s*\{{", txt, flags=re.M)
        if not m:
            continue
        # Find closing brace of this module block
        i = m.start()
        depth = 0
        started = False
        end = len(txt)
        for j in range(i, len(txt)):
            if txt[j] == "{":
                depth += 1
                started = True
            elif txt[j] == "}":
                depth -= 1
                if started and depth == 0:
                    end = j + 1
                    break
        blk = txt[i:end]
        if "fixed_trm_tank_ammunition_slot" in blk:
            continue
        insert = (
            f"\n\t\tallowed_module_categories = {{\n"
            f"\t\t\tfixed_trm_tank_ammunition_slot = {{\n"
            f"\t\t\t\t{acat}\n"
            f"\t\t\t}}\n"
            f"\t\t}}\n"
        )
        # Insert right after opening brace line
        nl = blk.find("\n")
        if nl != -1:
            new_blk = blk[:nl + 1] + insert + blk[nl + 1:]
            txt = txt[:i] + new_blk + txt[end:]
            patched += 1
    tank_modules_path.write_text(txt, encoding="utf-8")
    return patched


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bice", type=Path, default=DEFAULT_BICE)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--patch-only", action="store_true", help="Only apply gun ammo-slot patch to --out/common/units/equipment/modules/00_tank_modules.txt")
    args = ap.parse_args()

    out = args.out
    tm_dst = out / "common" / "units" / "equipment" / "modules" / "00_tank_modules.txt"
    patches_path = ROOT / "adaptation" / "gun_ammo_slot_patches.json"

    if not args.patch_only:
        out.mkdir(parents=True, exist_ok=True)
        for sub in ("common", "interface", "gfx", "localisation"):
            src = ROOT / sub
            if src.exists():
                shutil.copytree(src, out / sub, dirs_exist_ok=True)
        shutil.copy2(ROOT / "descriptor.mod", out / "descriptor.mod")
        tm_src = args.bice / "common" / "units" / "equipment" / "modules" / "00_tank_modules.txt"
        tm_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tm_src, tm_dst)

    patched = patch_gun_ammo_slots(tm_dst, patches_path)
    print(f"Integrated overlay ready at {out}; patched {patched} gun ammo slots.")


if __name__ == "__main__":
    main()
