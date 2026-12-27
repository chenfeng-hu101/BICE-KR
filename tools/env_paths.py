# -*- coding: utf-8 -*-
"""
Cross-platform path resolution, Steam/HOI4 discovery, offline snapshot support,
and macOS/Windows/Linux file hygiene helpers for BICE-KR.

Environment variable overrides (work identically on macOS, Linux, Windows):
  BICEKR_ROOT   - Path to this BICE-KR repository (defaults to repo root)
  BICE_DIR      - Path to Blackice HOI IV TEST 12.10.1 (Steam Workshop 1851181613)
  KR_MOD_DIR    - Optional path to Kaiserreich Workshop mod (1521695605) or base mod
  HOI4_MOD_DIR  - Path to Paradox Interactive/Hearts of Iron IV/mod directory
"""

from __future__ import annotations

import json
import os
import platform
import re
from pathlib import Path
from typing import Iterable, Optional

BICE_WORKSHOP_ID = "1851181613"
KR_WORKSHOP_ID = "1521695605"
HOI4_APP_ID = "394360"

IGNORED_OS_FILES = {".DS_Store", "Thumbs.db", "Desktop.ini"}


def get_repo_root() -> Path:
    env = os.environ.get("BICEKR_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    return Path(__file__).resolve().parents[1]


def _candidate_steam_roots() -> list[Path]:
    home = Path.home()
    sys_name = platform.system()
    roots: list[Path] = []
    if sys_name == "Darwin":
        roots.extend([
            home / "Library/Application Support/Steam",
            Path("/Applications/Steam.app/Contents/MacOS"),
        ])
    elif sys_name == "Windows":
        for drive in ("C:", "D:", "E:", "F:", "G:"):
            roots.extend([
                Path(f"{drive}/Program Files (x86)/Steam"),
                Path(f"{drive}/Steam"),
                Path(f"{drive}/SteamLibrary"),
                Path(f"{drive}/Games/SteamLibrary"),
            ])
    else:  # Linux / SteamOS
        roots.extend([
            home / ".local/share/Steam",
            home / ".steam/steam",
            home / ".var/app/com.valvesoftware.Steam/.local/share/Steam",
        ])

    # Parse libraryfolders.vdf if present to discover custom Steam library drives
    discovered: list[Path] = []
    for r in roots:
        if r.exists():
            discovered.append(r)
            vdf = r / "steamapps" / "libraryfolders.vdf"
            if vdf.is_file():
                try:
                    txt = vdf.read_text(encoding="utf-8", errors="ignore")
                    for m in re.finditer(r'"path"\s+"([^"]+)"', txt):
                        p = Path(m.group(1).replace("\\\\", "/"))
                        if p.exists():
                            discovered.append(p)
                except OSError:
                    pass
    # Deduplicate while preserving order
    seen = set()
    out: list[Path] = []
    for p in discovered:
        rp = p.resolve()
        if rp not in seen:
            seen.add(rp)
            out.append(rp)
    return out


def resolve_workshop_mod(workshop_id: str, env_var: str, explicit: Optional[Path] = None) -> Optional[Path]:
    if explicit is not None:
        p = Path(explicit).expanduser()
        return p.resolve() if p.exists() else None
    env_val = os.environ.get(env_var)
    if env_val:
        p = Path(env_val).expanduser()
        if p.exists():
            return p.resolve()
    for steam_root in _candidate_steam_roots():
        cand = steam_root / "steamapps" / "workshop" / "content" / HOI4_APP_ID / workshop_id
        if cand.is_dir():
            return cand.resolve()
    return None


def resolve_bice_dir(explicit: Optional[Path] = None) -> Optional[Path]:
    return resolve_workshop_mod(BICE_WORKSHOP_ID, "BICE_DIR", explicit)


def resolve_kr_dir(explicit: Optional[Path] = None) -> Optional[Path]:
    return resolve_workshop_mod(KR_WORKSHOP_ID, "KR_MOD_DIR", explicit)


def resolve_hoi4_dir(explicit: Optional[Path] = None) -> Optional[Path]:
    if explicit is not None:
        p = Path(explicit).expanduser()
        return p.resolve() if p.exists() else None
    env_val = os.environ.get("HOI4_DIR")
    if env_val:
        p = Path(env_val).expanduser()
        if p.exists():
            return p.resolve()
    for steam_root in _candidate_steam_roots():
        cand = steam_root / "steamapps" / "common" / "Hearts of Iron IV"
        if cand.is_dir():
            return cand.resolve()
    return None


def resolve_hoi4_mod_dir(explicit: Optional[Path] = None) -> Path:
    if explicit is not None:
        return Path(explicit).expanduser().resolve()
    env_val = os.environ.get("HOI4_MOD_DIR")
    if env_val:
        return Path(env_val).expanduser().resolve()
    home = Path.home()
    sys_name = platform.system()
    if sys_name == "Linux":
        return home / ".local/share/Paradox Interactive/Hearts of Iron IV/mod"
    # Both macOS and Windows use ~/Documents/Paradox Interactive/Hearts of Iron IV/mod
    return home / "Documents/Paradox Interactive/Hearts of Iron IV/mod"


def is_ignored_os_artifact(path: Path) -> bool:
    name = path.name
    return name in IGNORED_OS_FILES or name.startswith("._")


def write_txt_lf(path: Path, text: str) -> None:
    """Write UTF-8 (no BOM) with LF newlines (macOS/Windows/Linux HOI4 script standard)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    path.write_bytes(normalized.encode("utf-8"))


def write_yml_bom_lf(path: Path, text: str) -> None:
    """Write UTF-8 WITH BOM and LF newlines (required by HOI4 localisation parser on all OSes)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    path.write_bytes(b"\xef\xbb\xbf" + normalized.encode("utf-8"))


def read_text_safe(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def path_exists_exact_case(
    root: Path,
    rel_posix: str,
    dir_cache: Optional[dict[Path, set[str]]] = None,
) -> bool:
    """
    Strictly verify that `rel_posix` exists beneath `root` with EXACT filename casing.
    Catches macOS case-sensitive APFS / Linux ext4 failures even when auditing on
    case-insensitive Windows NTFS or default macOS APFS!
    Pass `dir_cache` when checking many paths to avoid repeated `os.listdir()` syscalls.
    """
    if "\\" in rel_posix:
        return False
    cur = root
    for part in Path(rel_posix).parts:
        if part in ("", "."):
            continue
        entries = dir_cache.get(cur) if dir_cache is not None else None
        if entries is None:
            if not cur.is_dir():
                return False
            try:
                entries = set(os.listdir(cur))
            except OSError:
                return False
            if dir_cache is not None:
                dir_cache[cur] = entries
        if part not in entries:
            return False
        cur = cur / part
    return cur.exists()


def iter_clean_files(root: Path, patterns: Iterable[str]) -> list[Path]:
    out: list[Path] = []
    for pat in patterns:
        for p in sorted(root.rglob(pat)):
            if any(seg in (".git", "__pycache__", ".venv", "venv") for seg in p.parts):
                continue
            if is_ignored_os_artifact(p):
                continue
            if p.is_file():
                out.append(p)
    return out


def load_offline_snapshot(repo_root: Optional[Path] = None) -> dict:
    root = repo_root or get_repo_root()
    snap = root / "adaptation" / "bice_12_10_1_offline_snapshot.json"
    if not snap.is_file():
        raise FileNotFoundError(
            f"Missing offline snapshot {snap}. Pass --bice <path-to-1851181613> or restore adaptation/bice_12_10_1_offline_snapshot.json."
        )
    return json.loads(snap.read_text(encoding="utf-8"))


def to_posix_str(path: Path) -> str:
    """Always use forward slashes for HOI4 .mod / .gfx / Paradox paths on macOS & Windows."""
    return path.as_posix()
