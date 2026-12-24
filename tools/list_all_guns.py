# -*- coding: utf-8 -*-
"""List all TRM tank gun modules in BICE 12.10.1 (or offline snapshot) with ammo-slot & attack stats."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from env_paths import load_offline_snapshot, read_text_safe, resolve_bice_dir


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bice", type=Path, default=None, help="Path to BICE 12.10.1 (Steam Workshop 1851181613)")
    args = parser.parse_args()

    bice = resolve_bice_dir(args.bice)
    if bice is None:
        snap = load_offline_snapshot()
        guns = snap.get("guns", [])
        print(f"[OFFLINE SNAPSHOT] Total guns: {len(guns)}")
        for idx, g in enumerate(guns, 1):
            print(f"{idx:3d} | {'S' if g.get('has_slot') else '-'} | {g['wid']:42s} | {g.get('gcat', ''):18s}")
        return 0

    tm = read_text_safe(bice / "common/units/equipment/modules/00_tank_modules.txt")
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
                depth += 1
                started = True
            elif tm[j] == "}":
                depth -= 1
                if started and depth == 0:
                    end = j + 1
                    break
        blk = tm[i:end]
        gcat = re.search(r"\bgui_category\s*=\s*([a-zA-Z0-9_]+)", blk)
        has_slot = "fixed_trm_tank_ammunition_slot" in blk
        ap = re.search(r"ap_attack\s*=\s*([0-9.]+)", blk)
        sa = re.search(r"soft_attack\s*=\s*([0-9.]+)", blk)
        ha = re.search(r"hard_attack\s*=\s*([0-9.]+)", blk)
        count += 1
        print(
            f"{count:3d} | {'S' if has_slot else '-'} | {wid:42s} "
            f"| {gcat.group(1) if gcat else '':18s} "
            f"| ap={ap.group(1) if ap else '0':>6s} ha={ha.group(1) if ha else '0':>6s} sa={sa.group(1) if sa else '0':>6s} "
            f"| {comment}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
