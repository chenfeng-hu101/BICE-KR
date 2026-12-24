# -*- coding: utf-8 -*-
"""
BICE-KR Cross-Platform Local Mod Builder & Launcher Installer (macOS / Windows / Linux)

Overlays BICE-KR cleanly for local testing on macOS, Windows, or Linux:
  1. Copies `common/`, `interface/`, `gfx/`, `localisation/`, `descriptor.mod` while
     excluding macOS/Windows OS junk (`.DS_Store`, `._*`, `Thumbs.db`).
  2. When BICE 12.10.1 (`1851181613`) is available (auto-detected or via `--bice`),
     copies `00_tank_modules.txt` and idempotently patches `fixed_trm_tank_ammunition_slot`
     into all 59 tank main guns listed in `adaptation/gun_ammo_slot_patches.json` —
     safely merging into any existing `allowed_module_categories = { ... }` block instead
     of creating duplicate blocks!
  3. With `--install-launcher-mod`, installs directly into the platform's Paradox HOI4 `mod/`
     directory (`~/Documents/Paradox Interactive/Hearts of Iron IV/mod` on macOS/Windows,
     `~/.local/share/Paradox Interactive/Hearts of Iron IV/mod` on Linux) and emits a
     POSIX forward-slash `.mod` launcher descriptor.

Usage:
  python3 tools/build_integrated_mod.py --install-launcher-mod
  python3 tools/build_integrated_mod.py --out "./dist/BICE-KR_local_test" --overlay-only
  python3 tools/build_integrated_mod.py --bice "/path/to/1851181613" --out "/path/to/out"
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

from env_paths import (
    get_repo_root,
    is_ignored_os_artifact,
    read_text_safe,
    resolve_bice_dir,
    resolve_hoi4_mod_dir,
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

        # Safe merge: if weapon block already has `allowed_module_categories = { ... }`,
        # inject inside it rather than creating a duplicate `allowed_module_categories` key!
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


def copy_clean_tree(src: Path, dst: Path) -> int:
    copied = 0
    for p in sorted(src.rglob("*")):
        if is_ignored_os_artifact(p):
            continue
        rel = p.relative_to(src)
        target = dst / rel
        if p.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif p.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)
            copied += 1
    return copied


def emit_launcher_mod_file(descriptor_src: Path, mod_folder: Path, mod_dir: Path, slug: str) -> Path:
    desc_txt = read_text_safe(descriptor_src).strip()
    # Replace or append `path="..."` using forward slashes (works on macOS, Windows, and Linux HOI4 Launcher)
    posix_path = to_posix_str(mod_folder.resolve())
    desc_txt = re.sub(r'^path\s*=\s*"[^"]*"\s*$', "", desc_txt, flags=re.M).strip()
    launcher_txt = f'{desc_txt}\npath="{posix_path}"\n'
    out_mod = mod_dir / f"{slug}.mod"
    write_txt_lf(out_mod, launcher_txt)
    return out_mod


def main():
    ap = argparse.ArgumentParser(description="Build & optionally install BICE-KR overlay for macOS / Windows / Linux.")
    ap.add_argument("--bice", type=Path, default=None, help="Path to BICE 12.10.1 workshop folder (1851181613).")
    ap.add_argument("--out", type=Path, default=None, help="Target build directory for the overlay mod.")
    ap.add_argument("--mod-dir", type=Path, default=None, help="Override Paradox HOI4 mod/ directory.")
    ap.add_argument("--slug", type=str, default="bice_kr_local", help="Launcher .mod folder/file slug.")
    ap.add_argument("--install-launcher-mod", action="store_true", help="Install directly into HOI4 mod/ dir and generate .mod descriptor.")
    ap.add_argument("--overlay-only", action="store_true", help="Package BICE-KR overlay without requiring live BICE 00_tank_modules.txt.")
    ap.add_argument("--patch-only", action="store_true", help="Only apply gun ammo-slot patch to --out/common/units/equipment/modules/00_tank_modules.txt.")
    args = ap.parse_args()

    root = get_repo_root()
    bice_dir = resolve_bice_dir(args.bice)
    mod_dir = resolve_hoi4_mod_dir(args.mod_dir)

    if args.out is not None:
        out = args.out.expanduser().resolve()
    elif args.install_launcher_mod:
        out = (mod_dir / args.slug).resolve()
    else:
        out = (root / "dist" / args.slug).resolve()

    tm_dst = out / "common/units/equipment/modules/00_tank_modules.txt"
    patches_path = root / "adaptation/gun_ammo_slot_patches.json"

    if not args.patch_only:
        out.mkdir(parents=True, exist_ok=True)
        total_files = 0
        for sub in ("common", "interface", "gfx", "localisation"):
            src = root / sub
            if src.is_dir():
                total_files += copy_clean_tree(src, out / sub)
        shutil.copy2(root / "descriptor.mod", out / "descriptor.mod")
        thumb = root / "thumbnail.png"
        if thumb.is_file():
            shutil.copy2(thumb, out / "thumbnail.png")
        print(f"Copied {total_files} clean overlay files into {to_posix_str(out)} (stripped OS junk).")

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
