# -*- coding: utf-8 -*-
"""
BICE-KR Cross-Platform Multiplayer (MP) Release Packager & Checksum Verifier

Builds a deterministic, bit-identical multiplayer mod archive (`BICE-KR_v<ver>_MP.zip`) from the
verified built mod folder so Windows (host) and macOS/Linux (collaborator) share the EXACT same
gameplay files and HOI4 multiplayer checksum:
  - Fixed ZIP timestamps & sorted entry order (deterministic archive)
  - Strict exclusion of OS junk (.DS_Store, ._*, Thumbs.db)
  - Generates `MP_CHECKSUM_MANIFEST.sha256` with per-file hashes + Master Gameplay Fingerprint
  - Generates `verify_mp_checksum.py` so either player can verify 100% bit-exact parity in <1s
  - Generates `LAUNCH_AND_MP_GUIDE.md` with step-by-step Windows & macOS instructions
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import zipfile
from pathlib import Path

from env_paths import get_repo_root, is_ignored_os_artifact, read_text_safe, write_txt_lf

CHECKSUM_DIRS = ("common/", "events/", "history/", "map/")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_mod_version(mod_dir: Path) -> str:
    dm = mod_dir / "descriptor.mod"
    if dm.is_file():
        m = re.search(r'version\s*=\s*"([^"]+)"', read_text_safe(dm))
        if m:
            return m.group(1)
    return "0.4.1"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--src",
        type=Path,
        default=Path(os.environ.get("BICEKR_STANDALONE_OUT", str(get_repo_root().parent / "BICE-KR_Standalone"))),
        help="Built BICE-KR mod directory (standalone or overlay).",
    )
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=Path(os.environ.get("BICEKR_MP_OUT", str(get_repo_root().parent / "BICE-KR_MP_Release"))),
        help="Destination folder for MP ZIP, SHA-256 manifest, verifier, and guide.",
    )
    ap.add_argument(
        "--standalone",
        action="store_true",
        help="Package as Route A Standalone Single-Mod (zero Workshop KR/BICE dependencies).",
    )
    ap.add_argument(
        "--skip-zip",
        action="store_true",
        help="Only emit SHA-256 manifest, verifier, and guide (skip writing large ZIP).",
    )
    args = ap.parse_args()

    src = args.src.expanduser().resolve()
    out_dir = args.out_dir.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    ver = read_mod_version(src)
    is_standalone = args.standalone or "standalone" in src.name.lower()
    folder_inside = "BICE-KR_Standalone" if is_standalone else "BICE-KR_MP"
    zip_name = f"BICE-KR_Standalone_v{ver}_MP.zip" if is_standalone else f"BICE-KR_v{ver}_MP.zip"
    zip_path = out_dir / zip_name

    files: list[tuple[str, Path]] = []
    for p in sorted(src.rglob("*")):
        if not p.is_file() or is_ignored_os_artifact(p):
            continue
        rel = p.relative_to(src).as_posix()
        files.append((rel, p))

    # Compute per-file SHA-256 and Master Gameplay Checksum Fingerprint
    manifest_lines: list[str] = []
    gameplay_hasher = hashlib.sha256()
    gameplay_count = 0
    total_bytes = 0

    zf = None if args.skip_zip else zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=3)
    try:
        for rel, p in files:
            digest = sha256_file(p)
            total_bytes += p.stat().st_size
            manifest_lines.append(f"{digest}  {rel}")
            if rel.startswith(CHECKSUM_DIRS):
                gameplay_hasher.update(f"{rel}:{digest}\n".encode("utf-8"))
                gameplay_count += 1
            if zf is not None:
                zi = zipfile.ZipInfo(filename=f"{folder_inside}/{rel}", date_time=(2026, 12, 26, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                zf.writestr(zi, p.read_bytes())
    finally:
        if zf is not None:
            zf.close()

    master_fp = gameplay_hasher.hexdigest()
    manifest_txt = (
        f"# BICE-KR v{ver} Multiplayer Checksum Manifest\n"
        f"# Total files: {len(files)} ({total_bytes / (1024*1024):.2f} MiB)\n"
        f"# Gameplay checksum-affecting files (common/events/history/map): {gameplay_count}\n"
        f"# MASTER_GAMEPLAY_SHA256={master_fp}\n"
        + "\n".join(manifest_lines)
        + "\n"
    )
    write_txt_lf(out_dir / "MP_CHECKSUM_MANIFEST.sha256", manifest_txt)

    verifier_py = f'''# -*- coding: utf-8 -*-
"""Quick Windows/macOS/Linux Multiplayer Parity Verifier for BICE-KR v{ver}."""
import hashlib, sys
from pathlib import Path

EXPECTED_MASTER = "{master_fp}"
CHECKSUM_DIRS = ("common/", "events/", "history/", "map/")

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 verify_mp_checksum.py <path_to_extracted_BICE-KR_MP_folder>")
        return 2
    root = Path(sys.argv[1]).expanduser().resolve()
    manifest = Path(__file__).parent / "MP_CHECKSUM_MANIFEST.sha256"
    expected = {{}}
    for ln in manifest.read_text(encoding="utf-8").splitlines():
        if not ln or ln.startswith("#"):
            continue
        h, rel = ln.split("  ", 1)
        expected[rel] = h

    mismatches = []
    missing = []
    extra = []
    gameplay_hasher = hashlib.sha256()
    seen = set()
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.name in (".DS_Store", "Thumbs.db", "Desktop.ini") or p.name.startswith("._"):
            continue
        rel = p.relative_to(root).as_posix()
        seen.add(rel)
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        if rel not in expected:
            extra.append(rel)
        elif expected[rel] != h:
            mismatches.append(rel)
        if rel.startswith(CHECKSUM_DIRS):
            gameplay_hasher.update(f"{{rel}}:{{h}}\\n".encode("utf-8"))

    for rel in sorted(expected):
        if rel not in seen:
            missing.append(rel)

    got_master = gameplay_hasher.hexdigest()
    print(f"Expected MASTER_GAMEPLAY_SHA256: {{EXPECTED_MASTER}}")
    print(f"Actual   MASTER_GAMEPLAY_SHA256: {{got_master}}")
    print(f"Missing: {{len(missing)}}, Mismatched: {{len(mismatches)}}, Extra: {{len(extra)}}")
    if got_master == EXPECTED_MASTER and not missing and not mismatches and not extra:
        print("MP PARITY VERIFIED: 100% BIT-EXACT MATCH! Ready for HOI4 Multiplayer.")
        return 0
    for lbl, arr in (("MISSING", missing), ("MISMATCH", mismatches), ("EXTRA", extra)):
        for x in arr[:10]:
            print(f"  {{lbl}}: {{x}}")
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
'''
    write_txt_lf(out_dir / "verify_mp_checksum.py", verifier_py)

    zip_size_mib = zip_path.stat().st_size / (1024 * 1024) if zip_path.is_file() else 0.0
    if is_standalone:
        replace_block = "\n".join(
            l.strip()
            for l in read_text_safe(src / "descriptor.mod").splitlines()
            if l.strip().startswith("replace_path=")
        )
        guide_md = f"""# BICE-KR Standalone `v{ver}` 独立单包启动与跨平台联机说明（路线 A）

## 包内校验指纹
- **形态**：**完全独立单 Mod 包**（内置 KR 1936 地图/事件/国策 + BICE 建筑/科技/TRM装甲/NRM海军 + `BICE-KR` 十国装备/零钨弹药/奥地利扩展/全图非通用图标/CPU-GPU 优化），**零工坊依赖**！
- **归档文件**：`{zip_name}`（`{zip_size_mib:.2f} MiB`，共 `{len(files)}` 个清洁文件，解压后约 `{total_bytes / (1024*1024*1024):.2f} GiB`）
- **联机核心校验指纹（`MASTER_GAMEPLAY_SHA256`）**：`{master_fp}`

---

## 一、Windows 房主（本机已自动配置为默认激活播放集）
1. 本地独立目录：`E:/SteamLibrary/mod_projects/BICE-KR_Standalone`
2. 启动器描述文件：`C:/Users/admin/Documents/Paradox Interactive/Hearts of Iron IV/mod/bice_kr_standalone.mod`
3. 播放集已自动切换并激活为：**`BICE-KR 独立单包 (v{ver})`**（**仅含这 1 个 Mod**，不要勾选工坊 `Kaiserreich`、不要勾选工坊 `Blackice HOI IV TEST`、也不要勾选 `KR - 黑冰建筑数值`）。
4. 打开 Paradox Launcher → 确认顶部显示播放集为 **`BICE-KR 独立单包 (v{ver})`** → 直接点 **开始游戏** 即可进入 1936 KR 世界地图。

---

## 二、macOS 合作者安装步骤（单包零冲突、100% 同校验码）
1. 将 `{zip_name}` 解压至 HOI4 本地模组目录：
   ```bash
   unzip {zip_name} -d "$HOME/Documents/Paradox Interactive/Hearts of Iron IV/mod/"
   ```
   解压后目录为：`$HOME/Documents/Paradox Interactive/Hearts of Iron IV/mod/BICE-KR_Standalone/`
2. 在 `$HOME/Documents/Paradox Interactive/Hearts of Iron IV/mod/` 下创建 `bice_kr_standalone.mod`（把 `<你的用户名>` 改为 macOS 实际用户名，直接复用包内 `descriptor.mod` 全部内容并追加 `path="..."`）：
   ```bash
   cp "$HOME/Documents/Paradox Interactive/Hearts of Iron IV/mod/BICE-KR_Standalone/descriptor.mod" \\
      "$HOME/Documents/Paradox Interactive/Hearts of Iron IV/mod/bice_kr_standalone.mod"
   printf 'path="%s/Documents/Paradox Interactive/Hearts of Iron IV/mod/BICE-KR_Standalone"\\n' "$HOME" \\
      >> "$HOME/Documents/Paradox Interactive/Hearts of Iron IV/mod/bice_kr_standalone.mod"
   ```
3. 在 Paradox Launcher 新建一个播放集，**只勾选 `BICE-KR Standalone (v{ver})`**（不挂工坊 KR、不挂工坊 BICE、不挂任何其他改校验码的 Mod）。
4. （可选）运行校验脚本核对 100% 比特一致：
   ```bash
   python3 verify_mp_checksum.py "$HOME/Documents/Paradox Interactive/Hearts of Iron IV/mod/BICE-KR_Standalone"
   ```
   看到 `MP PARITY VERIFIED: 100% BIT-EXACT MATCH!` 且双方游戏主菜单右下角 4 位校验码一致即可直接开房联机！
"""
    else:
        guide_md = f"""# BICE-KR `v{ver}` 启动与跨平台联机（Windows ↔ macOS）使用说明

## 包内校验指纹
- **归档文件**：`{zip_name}`（`{zip_size_mib:.2f} MiB`，共 `{len(files)}` 个清洁文件）
- **联机核心校验指纹（`MASTER_GAMEPLAY_SHA256`）**：`{master_fp}`
"""
    write_txt_lf(out_dir / "LAUNCH_AND_MP_GUIDE.md", guide_md)

    print(
        f"MP Release Package ready in {out_dir.as_posix()}:\n"
        f"  ZIP: {zip_path.name} ({zip_size_mib:.2f} MiB, {len(files)} files)\n"
        f"  MASTER_GAMEPLAY_SHA256: {master_fp}"
    )


if __name__ == "__main__":
    main()
