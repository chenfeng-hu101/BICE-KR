# -*- coding: utf-8 -*-
"""Inspect BICE 12.10.1 folder bounds, tank/ship module schemas, and synchronized dynamic tokens."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from env_paths import get_repo_root, read_text_safe, resolve_bice_dir


def extract_block(text: str, name: str) -> str | None:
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
                return text[i : j + 1]
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bice", type=Path, default=None, help="Path to BICE 12.10.1 (Steam Workshop 1851181613)")
    args = parser.parse_args()

    repo = get_repo_root()
    bounds_path = repo / "adaptation/bice_12_10_1_folder_bounds.json"
    bounds = json.loads(bounds_path.read_text(encoding="utf-8"))

    print("=== FOLDER BOUNDS ===")
    for k in sorted(bounds.keys()):
        if any(w in k for w in ("armour", "tank", "naval", "mtg")):
            v = bounds[k]
            print(f"  {k}: x=[{v['min_x']}..{v['max_x']}] y=[{v['min_y']}..{v['max_y']}] n={v['n']} files={v.get('files', [])}")

    bice = resolve_bice_dir(args.bice)
    if bice is None:
        print("\n[INFO] Live BICE 12.10.1 not found; pass --bice <path> or set BICE_DIR to inspect live module schemas.")
        return 0

    tm = read_text_safe(bice / "common/units/equipment/modules/00_tank_modules.txt")
    print("\n=== TANK MODULE SAMPLE IDS BY PREFIX ===")
    mod_ids = re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", tm, flags=re.M)
    print(f"Total top-level tank modules: {len(mod_ids)}")

    gun_cats = sorted(set(re.findall(r"gui_category\s*=\s*(trm_gun_[a-zA-Z0-9_]+|trm_ammo_[a-zA-Z0-9_]+)", tm)))
    ammo_cats = [c for c in gun_cats if c.startswith("trm_ammo_")]
    gun_only = [c for c in gun_cats if c.startswith("trm_gun_")]
    print(f"trm_ammo_* gui_categories ({len(ammo_cats)}): {ammo_cats}")
    print(f"trm_gun_* gui_categories ({len(gun_only)}): {gun_only[:30]}")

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

    sm = read_text_safe(bice / "common/units/equipment/modules/00_ship_modules.txt")
    ship_mods = re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", sm, flags=re.M)
    print(f"\nTotal ship modules: {len(ship_mods)}")
    for pref in [
        "nrm_battery", "nrm_fc", "nrm_radar", "nrm_hull", "nrm_engine",
        "nrm_aa", "nrm_torpedo", "nrm_sonar", "nrm_dc", "nrm_deck", "nrm_armor",
    ]:
        ms = [m for m in ship_mods if m.startswith(pref)]
        print(f"  {pref} ({len(ms)}): {ms[:5]}")

    tok_dir = bice / "common/synchronized_dynamic_tokens"
    if tok_dir.is_dir():
        print("\n=== SYNC TOKENS DIR ===")
        for fp in sorted(tok_dir.glob("*")):
            if fp.is_file():
                print(" ", fp.name)
                print("   ", read_text_safe(fp)[:300].replace("\n", " | "))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
