# -*- coding: utf-8 -*-
"""
BICE-KR Cross-Platform Local Mod Builder & Launcher Installer (macOS / Windows / Linux)

Builds a clean, playable / Steam-ready BICE-KR overlay directory:
  1. Safely cleans stale `common/`, `events/`, `interface/`, `gfx/`, `localisation/` subtrees inside
     `--out` before copying (preventing renamed files like `bicekr_tank_chassis.txt` vs
     `zz_bicekr_tank_chassis.txt` from coexisting and causing HOI4 duplicate-ID errors!).
  2. Copies `common/`, `events/`, `interface/`, `gfx/`, `localisation/`, `descriptor.mod`,
     and `thumbnail.png` while excluding macOS/Windows OS junk (`.DS_Store`, `._*`, `Thumbs.db`).
  3. When BICE 12.10.1 (`1851181613`) is available (auto-detected or via `--bice`), copies
     `00_tank_modules.txt` and idempotently patches `fixed_trm_tank_ammunition_slot` into all
     59 tank main guns listed in `adaptation/gun_ammo_slot_patches.json`.
  4. When Kaiserreich 1.5+ (`1521695605`) is available (auto-detected or via `--kr`):
     a) Copies `events/AUS events (Austrian Ausgleich).txt` and guards `ausgleich_events.100`
        with `NOT = { has_country_flag = kr377_opening_ready }` so legacy KR Ausgleich never
        double-fires alongside BICE-KR's ported & expanded Austria Ausgleich chain.
     b) Copies the 15 major-nation focus trees and 14 major-nation idea files and applies
        `adaptation/major_icon_replacements.json` by exact focus/idea ID, replacing all 1,033
        generic focus icons and 547 generic national spirit icons across all major nations.
  5. With `--install-launcher-mod`, emits a POSIX forward-slash `.mod` launcher descriptor.

Usage:
  python3 tools/build_integrated_mod.py --install-launcher-mod
  python3 tools/build_integrated_mod.py --out "./dist/BICE-KR_local_test" --overlay-only
  python3 tools/build_integrated_mod.py --bice "/path/to/1851181613" --kr "/path/to/1521695605" --out "/path/to/out"
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
import shutil
from pathlib import Path

from env_paths import (
    get_repo_root,
    is_ignored_os_artifact,
    read_text_safe,
    resolve_bice_dir,
    resolve_hoi4_dir,
    resolve_hoi4_mod_dir,
    resolve_kr_dir,
    to_posix_str,
    write_txt_lf,
)


def _find_balanced_end(txt: str, open_idx: int) -> int:
    depth = 0
    for j in range(open_idx, len(txt)):
        if txt[j] == "{":
            depth += 1
        elif txt[j] == "}":
            depth -= 1
            if depth == 0:
                return j + 1
    return len(txt)


def patch_gun_ammo_slots(tank_modules_path: Path, patches_path: Path) -> int:
    patches = json.loads(patches_path.read_text(encoding="utf-8"))
    txt = read_text_safe(tank_modules_path)
    patched = 0
    for item in patches:
        wid = item["weapon_id"]
        acat = item["ammo_category"]
        m = re.search(rf"^\t{re.escape(wid)}\s*=\s*\{{", txt, flags=re.M)
        if not m:
            continue
        i = m.start()
        open_idx = txt.index("{", i)
        end = _find_balanced_end(txt, open_idx)
        blk = txt[i:end]
        if "fixed_trm_tank_ammunition_slot" in blk:
            continue

        amc = re.search(r"allowed_module_categories\s*=\s*\{", blk)
        if amc:
            amc_open = blk.index("{", amc.start())
            slot_entry = f"\n\t\t\tfixed_trm_tank_ammunition_slot = {{\n\t\t\t\t{acat}\n\t\t\t}}\n"
            new_blk = blk[: amc_open + 1] + slot_entry + blk[amc_open + 1 :]
        else:
            insert = (
                f"\n\t\tallowed_module_categories = {{\n"
                f"\t\t\tfixed_trm_tank_ammunition_slot = {{\n"
                f"\t\t\t\t{acat}\n"
                f"\t\t\t}}\n"
                f"\t\t}}\n"
            )
            nl = blk.find("\n")
            if nl == -1:
                continue
            new_blk = blk[: nl + 1] + insert + blk[nl + 1 :]

        txt = txt[:i] + new_blk + txt[end:]
        patched += 1

    write_txt_lf(tank_modules_path, txt)
    return patched


def patch_kr_ausgleich_guard(kr_dir: Path, out: Path) -> bool:
    """Guard KR 1.5+ ausgleich_events.100 so it never double-fires alongside bicekr_aus_federation."""
    src = kr_dir / "events/AUS events (Austrian Ausgleich).txt"
    if not src.is_file():
        return False
    txt = read_text_safe(src)
    m = re.search(r"(id\s*=\s*ausgleich_events\.100\b.*?trigger\s*=\s*\{)", txt, flags=re.S)
    if not m:
        return False
    if "kr377_opening_ready" in txt[m.start() : m.end() + 200]:
        return True
    patched = txt[: m.end()] + "\n\t\tNOT = { has_country_flag = kr377_opening_ready }" + txt[m.end() :]
    dst = out / "events/AUS events (Austrian Ausgleich).txt"
    dst.parent.mkdir(parents=True, exist_ok=True)
    write_txt_lf(dst, patched)
    return True


def patch_kr_major_icons(kr_dir: Path, out: Path, manifest_path: Path) -> tuple[int, int, int]:
    """Apply ID-keyed major-nation generic focus & national spirit icon replacements onto KR 1.5+ files."""
    if not manifest_path.is_file():
        return (0, 0, 0)
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    files_written = 0
    focus_replaced = 0
    idea_replaced = 0

    # 1. Focus files
    for fname, id_map in data.get("focus_patches", {}).items():
        src = kr_dir / "common/national_focus" / fname
        if not src.is_file():
            continue
        txt = read_text_safe(src)
        pieces = []
        pos = 0
        pat = re.compile(r"(?m)^\s*(?:focus|shared_focus|joint_focus)\s*=\s*\{")
        file_hits = 0
        while True:
            m = pat.search(txt, pos)
            if not m:
                pieces.append(txt[pos:])
                break
            open_idx = txt.index("{", m.start())
            end_idx = _find_balanced_end(txt, open_idx)
            blk = txt[m.start() : end_idx]
            fid_m = re.search(r"\bid\s*=\s*([A-Za-z0-9_]+)", blk)
            if fid_m and fid_m.group(1) in id_map:
                new_ic = id_map[fid_m.group(1)]
                new_blk, n = re.subn(r"(?m)^(\s*icon\s*=\s*)[A-Za-z0-9_]+", rf"\1{new_ic}", blk, count=1)
                if n:
                    blk = new_blk
                    file_hits += 1
            pieces.append(txt[pos : m.start()])
            pieces.append(blk)
            pos = end_idx
        if file_hits:
            dst = out / "common/national_focus" / fname
            dst.parent.mkdir(parents=True, exist_ok=True)
            write_txt_lf(dst, "".join(pieces))
            files_written += 1
            focus_replaced += file_hits

    # 2. Idea files (country = { ... } national spirits)
    for fname, id_map in data.get("idea_patches", {}).items():
        src = kr_dir / "common/ideas" / fname
        if not src.is_file():
            continue
        txt = read_text_safe(src)
        cm_m = re.search(r"\bcountry\s*=\s*\{", txt)
        if not cm_m:
            continue
        c_open = txt.index("{", cm_m.start())
        c_end = _find_balanced_end(txt, c_open)
        inner = txt[c_open + 1 : c_end - 1]
        pieces = []
        pos = 0
        id_pat = re.compile(r"\b([A-Za-z0-9_]+)\s*=\s*\{")
        file_hits = 0
        while True:
            m = id_pat.search(inner, pos)
            if not m:
                pieces.append(inner[pos:])
                break
            iid = m.group(1)
            b_open = inner.index("{", m.start())
            b_end = _find_balanced_end(inner, b_open)
            blk = inner[m.start() : b_end]
            if iid in id_map:
                new_pic = id_map[iid]
                new_blk, n = re.subn(r"(\bpicture\s*=\s*)[A-Za-z0-9_]+", rf"\1{new_pic}", blk, count=1)
                if n:
                    blk = new_blk
                    file_hits += 1
            pieces.append(inner[pos : m.start()])
            pieces.append(blk)
            pos = b_end
        if file_hits:
            new_txt = txt[: c_open + 1] + "".join(pieces) + txt[c_end - 1 :]
            dst = out / "common/ideas" / fname
            dst.parent.mkdir(parents=True, exist_ok=True)
            write_txt_lf(dst, new_txt)
            files_written += 1
            idea_replaced += file_hits

    return (files_written, focus_replaced, idea_replaced)


def copy_clean_tree(src: Path, dst: Path) -> int:
    """Copy directory tree excluding OS junk, parallelized across CPU threads for fast APFS/NTFS installs."""
    files_to_copy: list[tuple[Path, Path]] = []
    for p in sorted(src.rglob("*")):
        if is_ignored_os_artifact(p):
            continue
        rel = p.relative_to(src)
        target = dst / rel
        if p.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif p.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            files_to_copy.append((p, target))
    if not files_to_copy:
        return 0
    workers = max(1, min(8, os.cpu_count() or 1))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(lambda pair: shutil.copy2(pair[0], pair[1]), files_to_copy))
    return len(files_to_copy)


def patch_script_enums(bice_dir: Path | None, root: Path, out: Path) -> int:
    """Append all BICE-KR chassis/ship equipment IDs to script_enum_equipment_bonus_type."""
    src: Path | None = None
    if bice_dir is not None and (bice_dir / "common/script_enums.txt").is_file():
        src = bice_dir / "common/script_enums.txt"
    else:
        hoi4_dir = resolve_hoi4_dir()
        if hoi4_dir is not None and (hoi4_dir / "common/script_enums.txt").is_file():
            src = hoi4_dir / "common/script_enums.txt"
    if src is None:
        return 0
    tokens_p = root / "common/synchronized_dynamic_tokens/bicekr_tokens.txt"
    if not tokens_p.is_file():
        return 0
    ids = set(re.findall(r"^bicekr_(?:chassis|ship)_\w+$", read_text_safe(tokens_p), re.M))
    if not ids:
        return 0
    txt = read_text_safe(src)
    marker = "script_enum_equipment_bonus_type ="
    if marker not in txt:
        return 0
    start = txt.index("{", txt.index(marker))
    end = _find_balanced_end(txt, start) - 1
    missing = sorted(ids.difference(txt[start:end].split()))
    if not missing:
        return 0
    dst = out / "common/script_enums.txt"
    dst.parent.mkdir(parents=True, exist_ok=True)
    write_txt_lf(dst, txt[:end] + "".join(f"\t{k}\n" for k in missing) + txt[end:])
    return len(missing)


def emit_launcher_mod_file(descriptor_src: Path, mod_folder: Path, mod_dir: Path, slug: str) -> Path:
    desc_txt = read_text_safe(descriptor_src).strip()
    posix_path = to_posix_str(mod_folder.resolve())
    desc_txt = re.sub(r'^path\s*=\s*"[^"]*"\s*$', "", desc_txt, flags=re.M).strip()
    launcher_txt = f'{desc_txt}\npath="{posix_path}"\n'
    out_mod = mod_dir / f"{slug}.mod"
    write_txt_lf(out_mod, launcher_txt)
    return out_mod


def main():
    ap = argparse.ArgumentParser(description="Build & optionally install BICE-KR overlay for macOS / Windows / Linux.")
    ap.add_argument("--bice", type=Path, default=None, help="Path to BICE 12.10.1 workshop folder (1851181613).")
    ap.add_argument("--kr", type=Path, default=None, help="Path to Kaiserreich 1.5+ workshop folder (1521695605).")
    ap.add_argument("--out", type=Path, default=None, help="Target build directory for the overlay mod.")
    ap.add_argument("--mod-dir", type=Path, default=None, help="Override Paradox HOI4 mod/ directory.")
    ap.add_argument("--slug", type=str, default="bice_kr_local", help="Launcher .mod folder/file slug.")
    ap.add_argument("--install-launcher-mod", action="store_true", help="Install directly into HOI4 mod/ dir and generate .mod descriptor.")
    ap.add_argument("--overlay-only", action="store_true", help="Package BICE-KR overlay without requiring live BICE/KR upstream files.")
    ap.add_argument("--patch-only", action="store_true", help="Only apply gun ammo-slot patch to --out/common/units/equipment/modules/00_tank_modules.txt.")
    args = ap.parse_args()

    root = get_repo_root()
    bice_dir = resolve_bice_dir(args.bice)
    kr_dir = resolve_kr_dir(args.kr)
    mod_dir = resolve_hoi4_mod_dir(args.mod_dir)

    if args.out is not None:
        out = args.out.expanduser().resolve()
    elif args.install_launcher_mod:
        out = (mod_dir / args.slug).resolve()
    else:
        out = (root / "dist" / args.slug).resolve()

    tm_dst = out / "common/units/equipment/modules/00_tank_modules.txt"
    patches_path = root / "adaptation/gun_ammo_slot_patches.json"
    icon_manifest_path = root / "adaptation/major_icon_replacements.json"

    if not args.patch_only:
        out.mkdir(parents=True, exist_ok=True)
        # Clean stale mod subtrees so renamed files never coexist with obsolete predecessors!
        for sub in ("common", "events", "interface", "gfx", "localisation"):
            stale = out / sub
            if stale.is_dir():
                shutil.rmtree(stale)

        total_files = 0
        for sub in ("common", "events", "interface", "gfx", "localisation"):
            src = root / sub
            if src.is_dir():
                total_files += copy_clean_tree(src, out / sub)
        shutil.copy2(root / "descriptor.mod", out / "descriptor.mod")
        thumb = root / "thumbnail.png"
        if thumb.is_file():
            shutil.copy2(thumb, out / "thumbnail.png")
        print(f"Copied {total_files} clean overlay files into {to_posix_str(out)} (cleaned stale files & OS junk).")

        if not args.overlay_only:
            if bice_dir is not None and (bice_dir / "common/units/equipment/modules/00_tank_modules.txt").is_file():
                tm_src = bice_dir / "common/units/equipment/modules/00_tank_modules.txt"
                tm_dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(tm_src, tm_dst)
            else:
                print(
                    "Note: BICE 12.10.1 workshop folder (1851181613) was not found on this machine; "
                    "built pure overlay without 00_tank_modules.txt patch. Pass --bice <path> when BICE is installed."
                )

            enum_added = patch_script_enums(bice_dir, root, out)
            if enum_added:
                print(f"Patched {enum_added} BICE-KR equipment types into common/script_enums.txt.")

            if kr_dir is not None and (kr_dir / "common/national_focus").is_dir():
                guarded = patch_kr_ausgleich_guard(kr_dir, out)
                fw, fr, ir = patch_kr_major_icons(kr_dir, out, icon_manifest_path)
                print(
                    f"Applied KR 1.5+ integration patches: ausgleich_guard={guarded}, "
                    f"major_icon_files={fw} ({fr} focus icons + {ir} national spirit icons replaced)."
                )
            else:
                print(
                    "Note: Kaiserreich 1.5+ workshop folder (1521695605) was not found; "
                    "skipped KR Ausgleich guard & major-nation icon overlay patches."
                )

    patched = 0
    if tm_dst.is_file():
        patched = patch_gun_ammo_slots(tm_dst, patches_path)
        print(f"Patched {patched} gun ammo slots in {to_posix_str(tm_dst)}.")
    elif args.patch_only:
        raise FileNotFoundError(f"--patch-only specified, but {tm_dst} does not exist.")

    if args.install_launcher_mod:
        launcher_mod = emit_launcher_mod_file(root / "descriptor.mod", out, mod_dir, args.slug)
        print(f"Installed HOI4 Launcher descriptor: {to_posix_str(launcher_mod)}")


if __name__ == "__main__":
    main()
