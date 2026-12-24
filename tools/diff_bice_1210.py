# -*- coding: utf-8 -*-
"""
Refresh BICE 12.10.1 tech-tree folder bounding boxes (`adaptation/bice_12_10_1_folder_bounds.json`)
and optionally compute the three-way manifest against a legacy BICE 12.4.0 / kr_blackice archive.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from env_paths import get_repo_root, read_text_safe, resolve_bice_dir, write_txt_lf


def sha_short(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bice", type=Path, default=None, help="Path to BICE 12.10.1 (Steam Workshop 1851181613)")
    parser.add_argument("--bice124", type=Path, default=None, help="Optional path to legacy BICE 12.4.0 base")
    parser.add_argument("--legacy-kr", type=Path, default=None, help="Optional path to legacy kr_blackice mod")
    args = parser.parse_args()

    out = get_repo_root()
    b1210 = resolve_bice_dir(args.bice)
    if b1210 is None:
        print("[ERROR] Could not locate BICE 12.10.1. Set BICE_DIR or pass --bice <path>.", file=sys.stderr)
        return 1

    # 1. Optional 12.4.0 -> 12.10.1 three-way adaptation manifest
    if args.bice124 and args.legacy_kr:
        s124 = args.bice124.expanduser().resolve()
        cm = args.legacy_kr.expanduser().resolve()
        dirs = [
            "common/technologies",
            "common/technology_tags",
            "common/units/equipment",
            "common/units/equipment/modules",
            "common/scripted_effects",
            "common/scripted_triggers",
            "common/on_actions",
            "common/dynamic_modifiers",
            "common/synchronized_dynamic_tokens",
            "interface",
        ]
        manifest = {
            "base_from": "Blackice HOI IV TEST 12.4.0",
            "target": "Blackice HOI IV TEST 12.10.1 (1851181613)",
            "supported_version": "1.20.2.0",
            "categories": {},
        }
        conflicts = []
        for d in dirs:
            p124, p1210, pcm = s124 / d, b1210 / d, cm / d
            exts = {".gui", ".gfx"} if d == "interface" else {".txt"}
            f124 = {p.name: p for p in p124.glob("*") if p.is_file() and p.suffix in exts} if p124.exists() else {}
            f1210 = {p.name: p for p in p1210.glob("*") if p.is_file() and p.suffix in exts} if p1210.exists() else {}
            fcm = {p.name: p for p in pcm.glob("*") if p.is_file() and p.suffix in exts} if pcm.exists() else {}

            added = sorted(set(f1210) - set(f124))
            removed = sorted(set(f124) - set(f1210))
            upstream_changed = []
            cm_modified = []
            three_way_conflicts = []
            for k in sorted(set(f124) & set(f1210)):
                h124, h1210 = sha_short(f124[k]), sha_short(f1210[k])
                if h124 != h1210:
                    upstream_changed.append(k)
                    if k in fcm:
                        hcm = sha_short(fcm[k])
                        if hcm != h124:
                            three_way_conflicts.append({"file": f"{d}/{k}", "h124": h124, "h1210": h1210, "hcm": hcm})
            for k in sorted(set(fcm) - set(f124)):
                cm_modified.append(k)

            manifest["categories"][d] = {
                "added_in_12_10_1": added,
                "removed_in_12_10_1": removed,
                "upstream_changed": upstream_changed,
                "kr_bice_custom_files": cm_modified,
                "three_way_conflicts": three_way_conflicts,
            }
            conflicts.extend(three_way_conflicts)

        write_txt_lf(
            out / "adaptation/bice_12_4_vs_12_10_1_manifest.json",
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Manifest saved. Three-way conflicts: {len(conflicts)}")
        for c in conflicts[:40]:
            print("  CONFLICT:", c["file"])

    # 2. Scan folder occupied bounding boxes in BICE 12.10.1 (using exact `xy` / `n` / `files` schema)
    folders_info: dict[str, dict] = {}
    for p in sorted((b1210 / "common/technologies").glob("*.txt")):
        txt = read_text_safe(p)
        for m in re.finditer(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", txt, re.M):
            start = m.start()
            end = min(len(txt), start + 6000)
            depth = 0
            pos = txt.find("{", start)
            for j in range(pos, len(txt)):
                c = txt[j]
                if c == "{":
                    depth += 1
                elif c == "}":
                    depth -= 1
                    if depth == 0:
                        end = j + 1
                        break
            blk = txt[start:end]
            for fm in re.finditer(
                r"folder\s*=\s*\{\s*name\s*=\s*(\w+)\s+position\s*=\s*\{\s*x\s*=\s*(-?\d+)\s+y\s*=\s*(-?\d+)\s*\}",
                blk,
            ):
                fn, fx, fy = fm.group(1), int(fm.group(2)), int(fm.group(3))
                info = folders_info.setdefault(
                    fn,
                    {"n": 0, "min_x": fx, "max_x": fx, "min_y": fy, "max_y": fy, "files": set(), "xy": []},
                )
                info["n"] += 1
                info["min_x"] = min(info["min_x"], fx)
                info["max_x"] = max(info["max_x"], fx)
                info["min_y"] = min(info["min_y"], fy)
                info["max_y"] = max(info["max_y"], fy)
                info["files"].add(p.name)
                info["xy"].append([fx, fy])

    serialized = {}
    for fn in sorted(folders_info):
        info = folders_info[fn]
        serialized[fn] = {
            "n": info["n"],
            "min_x": info["min_x"],
            "max_x": info["max_x"],
            "min_y": info["min_y"],
            "max_y": info["max_y"],
            "files": sorted(info["files"]),
            "xy": sorted(info["xy"]),
        }

    write_txt_lf(
        out / "adaptation/bice_12_10_1_folder_bounds.json",
        json.dumps(serialized, ensure_ascii=False, indent=2) + "\n",
    )
    print("\nFolder bounds saved (armour/naval):")
    for fn, info in serialized.items():
        if any(k in fn for k in ("armour", "armor", "tank", "naval")):
            print(f"  {fn}: n={info['n']} x=[{info['min_x']}..{info['max_x']}] y=[{info['min_y']}..{info['max_y']}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
