# -*- coding: utf-8 -*-
"""
Diagnostic: inspect trigger/unit/equipment/tech dependency closure of a legacy
kr_blackice mod directory against BICE 12.10.1.

Note: BICE-KR v0.3+ uses stateless native-trigger AI (`tools/build_stateless_ai.py`)
and no longer imports stateful legacy `KR_*.txt` triggers/flags. This tool is kept
for cross-platform auditing of legacy archives when `--legacy-kr` is supplied.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from env_paths import read_text_safe, resolve_bice_dir

PORT_TEMPLATES = [
    "common/ai_templates/KR_AUS_armor_412.txt",
    "common/ai_templates/KR_AUS_formations_380.txt",
    "common/ai_templates/KR_major_formations_342.txt",
    "common/ai_templates/KR_RUS_armor_365.txt",
    "common/ai_templates/KR_RUS_formations_330.txt",
    "common/ai_templates/KR_standards_684.txt",
    "common/ai_templates/KR_tracked_ai_356.txt",
]
PORT_EQUIP = [
    "common/ai_equipment/KR_GER_naval_118.txt",
]
PORT_STRATS = [
    "common/ai_strategy/KR_AUS_armor_412.txt",
    "common/ai_strategy/KR_AUS_arms_355.txt",
    "common/ai_strategy/KR_ENG_continental_armour_444.txt",
    "common/ai_strategy/KR_GER_armor_116.txt",
    "common/ai_strategy/KR_SRI_armour_676.txt",
    "common/ai_strategy/KR_RUS_production_330.txt",
    "common/ai_strategy/KR_RUS_procurement_432.txt",
    "common/ai_strategy/KR_major_production_342.txt",
    "common/ai_strategy/KR_major_air_armour_350.txt",
    "common/ai_strategy/KR_tank_continuity_558.txt",
    "common/ai_strategy/KR_tracked_ai_356.txt",
    "common/ai_strategy/KR_ai_shipyard_policy_396.txt",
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

    trig_defs: dict[str, str] = {}
    trig_dir = kr / "common/scripted_triggers"
    if trig_dir.is_dir():
        for p in sorted(trig_dir.glob("*.txt")):
            txt = read_text_safe(p)
            for m in re.finditer(r"^([a-zA-Z0-9_]+)\s*=\s*\{", txt, re.M):
                trig_defs[m.group(1)] = p.name

    ref_trigs: set[str] = set()
    ref_flags: set[str] = set()
    ref_techs: set[str] = set()
    for rel in PORT_TEMPLATES + PORT_EQUIP + PORT_STRATS:
        fp = kr / rel
        if not fp.is_file():
            continue
        txt = read_text_safe(fp)
        for m in re.finditer(r"\b((?:kr|kbi)\d+_[a-zA-Z0-9_]+)\s*=\s*(?:yes|no)", txt):
            ref_trigs.add(m.group(1))
        for m in re.finditer(r"has_country_flag\s*=\s*((?:kr|kbi)\d+_[a-zA-Z0-9_]+)", txt):
            ref_flags.add(m.group(1))
        for m in re.finditer(r"(?:has_tech|id)\s*=\s*((?:kr|kbi)\d+_[a-zA-Z0-9_]+)", txt):
            ref_techs.add(m.group(1))

    needed_trig_files: set[str] = set()
    unresolved_trigs: set[str] = set()
    queue = list(ref_trigs)
    seen: set[str] = set()
    while queue:
        t = queue.pop()
        if t in seen:
            continue
        seen.add(t)
        if t in trig_defs:
            fn = trig_defs[t]
            needed_trig_files.add(fn)
            txt = read_text_safe(trig_dir / fn)
            for m in re.finditer(r"\b((?:kr|kbi)\d+_[a-zA-Z0-9_]+)\s*=\s*(?:yes|no)", txt):
                if m.group(1) not in seen:
                    queue.append(m.group(1))
        else:
            unresolved_trigs.add(t)

    print(f"Direct custom triggers referenced: {len(ref_trigs)}")
    print(f"Transitive trigger files needed ({len(needed_trig_files)}): {sorted(needed_trig_files)}")
    print(f"Unresolved triggers ({len(unresolved_trigs)}): {sorted(unresolved_trigs)[:20]}")
    print(f"Custom kr/kbi tech/id refs ({len(ref_techs)}): {sorted(ref_techs)[:25]}")
    legacy_flags = sorted(f for f in ref_flags if any(k in f for k in ("092", "093", "101", "206")))
    print(f"Custom kr092/kbi flags ({len(legacy_flags)}): {legacy_flags[:25]}")

    b_eqs_all: set[str] = set()
    for p in sorted((bice / "common/units/equipment").glob("*.txt")):
        b_eqs_all.update(re.findall(r"^\t+([a-zA-Z0-9_]+)\s*=\s*\{", read_text_safe(p), re.M))
    for test_eq in (
        "infantry_uniforms",
        "garrison_equipment",
        "infantrygun_equipment",
        "artyhorse_equipment",
        "artytruck_equipment",
        "Hvartillery_equipment",
        "medartillery_equipment",
        "horse_equipment",
    ):
        print(f"  BICE 12.10.1 has equipment `{test_eq}`: {test_eq in b_eqs_all}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
