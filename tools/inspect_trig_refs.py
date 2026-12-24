# -*- coding: utf-8 -*-
"""Inspect non-BICE `has_tech` references inside legacy KR scripted triggers."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from env_paths import read_text_safe, resolve_bice_dir

TRIG_FILES = [
    "KR_AUS_main_412.txt", "KR_AUS_vienna_377.txt", "KR_Entente_war_462.txt",
    "KR_RUS_army_323.txt", "KR_RUS_formations_330.txt", "KR_SRI_templates_465.txt",
    "KR_Spain_settlement_542.txt", "KR_US_armour_499.txt", "KR_ai_feedback_396.txt",
    "KR_eastern_wall_237.txt", "KR_formation_availability_381.txt", "KR_formations_658.txt",
    "KR_major_342.txt", "KR_opening_factions_038.txt", "KR_partners_659.txt",
    "KR_recruitment_stop_676.txt", "KR_reserve_scope_468.txt", "KR_sparse_reserves_381.txt",
    "KR_standards_684.txt", "KR_support_411.txt", "KR_tracked_ai_356.txt",
    "KR_unit_limits_410.txt", "KR_weltkrieg_entry_567.txt",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy-kr", type=Path, required=True, help="Path to legacy kr_blackice mod directory")
    parser.add_argument("--bice", type=Path, default=None, help="Path to BICE 12.10.1 (Steam Workshop 1851181613)")
    args = parser.parse_args()

    kr = args.legacy_kr.expanduser().resolve()
    bice = resolve_bice_dir(args.bice)
    if not kr.is_dir():
        print(f"[ERROR] Legacy KR directory not found: {kr}", file=sys.stderr)
        return 1
    if bice is None:
        print("[ERROR] Could not locate BICE 12.10.1. Set BICE_DIR or pass --bice <path>.", file=sys.stderr)
        return 1

    b_techs = set()
    for p in (bice / "common/technologies").glob("*.txt"):
        b_techs.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", read_text_safe(p), re.M))

    bad_techs = set()
    for fn in TRIG_FILES:
        fp = kr / "common/scripted_triggers" / fn
        if not fp.is_file():
            continue
        txt = read_text_safe(fp)
        for m in re.finditer(r"has_tech\s*=\s*([a-zA-Z0-9_]+)", txt):
            t = m.group(1)
            if t not in b_techs:
                bad_techs.add((fn, t))
    print(f"Non-BICE-12.10.1 has_tech in legacy trigger files ({len(bad_techs)}):")
    for x in sorted(bad_techs):
        print(" ", x)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
