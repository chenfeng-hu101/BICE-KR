# -*- coding: utf-8 -*-
"""
BICE-KR Art & Icon Generator
- Copies the 3 generated hero showcase illustrations into docs/art/ (.jpg + .png)
- Crops/composites per-nation tinted HOI4 icons with PIL 11.1.0
- Encodes pure-Python uncompressed 32-bit A8R8G8B8 .dds files (128-byte DDS header)
- Emits interface/bicekr_tech_icons.gfx & interface/bicekr_equipment_icons.gfx
  (including automatic GFX_<tech_id>_medium aliases so every tech card displays properly)
- Writes docs/06_ART_GENERATION_MANIFEST.md
"""

import json
import re
import shutil
import struct
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageOps

OUT = Path(r"E:\SteamLibrary\mod_projects\BICE-KR")
ART_DIR = OUT / "docs" / "art"
MANIFEST_PATH = OUT / "adaptation" / "bicekr_art_manifest.json"

HERO_SRCS = {
    "ammo_cutaway": Path(r"C:\Users\admin\.gemini\antigravity\brain\186c56bb-8b92-4309-9a17-2c9d81a6a4f2\wwii_tank_ammo_cutaway_1798055176441.jpg"),
    "tank_banner": Path(r"C:\Users\admin\.gemini\antigravity\brain\186c56bb-8b92-4309-9a17-2c9d81a6a4f2\hoi4_kr_tank_tech_banner_1798055183393.jpg"),
    "naval_banner": Path(r"C:\Users\admin\.gemini\antigravity\brain\186c56bb-8b92-4309-9a17-2c9d81a6a4f2\hoi4_naval_tech_banner_1798055180109.jpg"),
}

NATION_COLORS = {
    "ENG": (195, 58, 52),
    "FRA": (56, 98, 178),
    "GER": (126, 134, 144),
    "AUS": (212, 184, 118),
    "RUS": (66, 134, 88),
    "ITA": (92, 162, 108),
    "USA": (72, 118, 172),
    "CAN": (184, 72, 64),
    "JAP": (198, 134, 62),
    "NFA": (122, 146, 186),
    "GEN": (140, 140, 140),
    "HUN": (132, 162, 112),
    "POL": (186, 82, 82),
    "SWE": (82, 136, 188),
}


def save_dds_a8r8g8b8(img: Image.Image, path: Path):
    """Write a standard uncompressed 32-bit A8R8G8B8 DDS texture (128-byte header)."""
    rgba = img.convert("RGBA")
    w, h = rgba.size
    # Convert RGBA -> BGRA bytes for A8R8G8B8 little-endian memory order
    r, g, b, a = rgba.split()
    bgra = Image.merge("RGBA", (b, g, r, a)).tobytes()

    # DDS_HEADER (124 bytes) preceded by magic b'DDS ' (4 bytes)
    dwSize = 124
    # DDSD_CAPS | DDSD_HEIGHT | DDSD_WIDTH | DDSD_PITCH | DDSD_PIXELFORMAT
    dwFlags = 0x1 | 0x2 | 0x4 | 0x8 | 0x1000
    dwPitchOrLinearSize = w * 4
    dwDepth = 0
    dwMipMapCount = 0
    reserved1 = (0,) * 11

    # DDS_PIXELFORMAT (32 bytes)
    pf_size = 32
    pf_flags = 0x41  # DDPF_ALPHAPIXELS | DDPF_RGB
    pf_fourcc = b"\x00\x00\x00\x00"
    pf_rgb_bits = 32
    pf_r_mask = 0x00FF0000
    pf_g_mask = 0x0000FF00
    pf_b_mask = 0x000000FF
    pf_a_mask = 0xFF000000

    dwCaps = 0x1000  # DDSCAPS_TEXTURE
    dwCaps2 = dwCaps3 = dwCaps4 = dwReserved2 = 0

    header = struct.pack(
        "<4sIIIIIII11III4sIIIIIIIIII",
        b"DDS ",
        dwSize,
        dwFlags,
        h,
        w,
        dwPitchOrLinearSize,
        dwDepth,
        dwMipMapCount,
        *reserved1,
        pf_size,
        pf_flags,
        pf_fourcc,
        pf_rgb_bits,
        pf_r_mask,
        pf_g_mask,
        pf_b_mask,
        pf_a_mask,
        dwCaps,
        dwCaps2,
        dwCaps3,
        dwCaps4,
        dwReserved2,
    )
    assert len(header) == 128, f"Bad DDS header length: {len(header)}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(header + bgra)


def norm_crop(img: Image.Image, fx0, fy0, fx1, fy1) -> Image.Image:
    w, h = img.size
    return img.crop((int(w * fx0), int(h * fy0), int(w * fx1), int(h * fy1)))


def tint_and_frame(base: Image.Image, size: tuple, accent: tuple, tag: str, label: str = "", pad_bg=None) -> Image.Image:
    tw, th = size
    bar_h = 13 if label else 0
    inner_h = th - bar_h
    if pad_bg is not None:
        im = Image.new("RGB", (tw, th), pad_bg)
        fitted = ImageOps.contain(base.convert("RGB"), (tw - 6, max(16, inner_h - 4)), method=Image.Resampling.LANCZOS)
        im.paste(fitted, ((tw - fitted.size[0]) // 2, (inner_h - fitted.size[1]) // 2))
    else:
        im = Image.new("RGB", (tw, th), (30, 48, 72))
        fitted = ImageOps.fit(base.convert("RGB"), (tw, max(16, inner_h)), method=Image.Resampling.LANCZOS)
        im.paste(fitted, (0, 0))
    im = ImageEnhance.Contrast(im).enhance(1.10)
    overlay = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    if bar_h:
        d.rectangle([0, th - bar_h, tw, th], fill=(accent[0] // 2, accent[1] // 2, accent[2] // 2, 225))
        d.text((5, th - bar_h + 1), label[:8], fill=(246, 246, 242, 255))
    d.rectangle([0, 0, tw - 1, th - 1], outline=(*accent, 235), width=1)
    # Corner pip for quick nation readability
    d.rectangle([1, 1, 22, 12], fill=(accent[0], accent[1], accent[2], 225))
    d.text((3, 1), tag[:3], fill=(248, 248, 248, 255))
    return Image.alpha_composite(im.convert("RGBA"), overlay)


def draw_subsystem_icon(size: tuple, kind: str, accent: tuple, tag: str) -> Image.Image:
    tw, th = size
    im = Image.new("RGBA", (tw, th), (24, 30, 38, 255))
    d = ImageDraw.Draw(im)
    # Blueprint grid
    for x in range(0, tw, 12):
        d.line([(x, 0), (x, th)], fill=(38, 52, 68, 255), width=1)
    for y in range(0, th, 12):
        d.line([(0, y), (tw, y)], fill=(38, 52, 68, 255), width=1)

    cx, cy = tw // 2, th // 2 - 2
    col = (210, 224, 240, 255)
    acc = (*accent, 255)

    if "radio" in kind:
        d.rectangle([cx - 18, cy - 10, cx + 18, cy + 12], outline=col, width=2, fill=(38, 48, 60, 255))
        d.ellipse([cx - 12, cy - 4, cx - 2, cy + 6], outline=acc, width=2)
        d.rectangle([cx + 3, cy - 4, cx + 13, cy + 6], outline=col, width=1)
        d.line([(cx + 12, cy - 10), (cx + 20, cy - 26)], fill=col, width=2)
        d.arc([cx + 8, cy - 28, cx + 32, cy - 4], 220, 340, fill=acc, width=2)
    elif "diesel" in kind or "petrol" in kind:
        d.rectangle([cx - 20, cy - 10, cx + 20, cy + 12], outline=col, width=2, fill=(44, 52, 62, 255))
        for dx in (-12, 0, 12):
            d.rectangle([cx + dx - 4, cy - 16, cx + dx + 4, cy - 10], outline=acc, width=2)
            d.ellipse([cx + dx - 3, cy - 2, cx + dx + 3, cy + 4], outline=col, width=1)
    elif "gyro" in kind or "optics" in kind:
        d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], outline=col, width=2)
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], outline=acc, width=2)
        d.line([(cx - 24, cy), (cx + 24, cy)], fill=acc, width=1)
        d.line([(cx, cy - 22), (cx, cy + 22)], fill=acc, width=1)
    elif "autoloader" in kind:
        d.rectangle([cx - 22, cy - 8, cx + 6, cy + 8], outline=col, width=2, fill=(44, 50, 58, 255))
        d.rectangle([cx + 6, cy - 3, cx + 28, cy + 3], outline=col, width=2, fill=acc)
        for dy in (-4, 0, 4):
            d.line([(cx - 16, cy + dy), (cx + 2, cy + dy)], fill=acc, width=2)
    elif "torsion" in kind or "coil" in kind or "diff" in kind or "epicyclic" in kind:
        for dx in (-18, 0, 18):
            d.ellipse([cx + dx - 7, cy - 2, cx + dx + 7, cy + 12], outline=col, width=2)
        d.line([(cx - 22, cy + 5), (cx + 22, cy + 5)], fill=acc, width=3)
        d.line([(cx - 18, cy - 10), (cx + 18, cy - 10)], fill=col, width=2)
    elif "submarine" in kind:
        # Crisp submarine blueprint silhouette
        d.rectangle([0, 0, tw, th], fill=(22, 46, 74, 255))
        for x in range(0, tw, 12):
            d.line([(x, 0), (x, th)], fill=(34, 66, 102, 255), width=1)
        for y in range(0, th, 12):
            d.line([(0, y), (tw, y)], fill=(34, 66, 102, 255), width=1)
        hull = [(cx - 44, cy + 4), (cx - 32, cy - 3), (cx + 34, cy - 3), (cx + 48, cy + 2), (cx + 34, cy + 7), (cx - 32, cy + 7)]
        d.polygon(hull, fill=(142, 158, 174, 255), outline=col)
        d.polygon([(cx - 8, cy - 3), (cx - 4, cy - 13), (cx + 10, cy - 13), (cx + 14, cy - 3)], fill=(154, 170, 186, 255), outline=col)
        d.line([(cx + 2, cy - 13), (cx + 2, cy - 20)], fill=col, width=1)
        d.rectangle([cx - 48, cy + 1, cx - 44, cy + 5], fill=acc)
    elif "naval" in kind:
        d.polygon([(cx - 26, cy + 2), (cx + 20, cy + 2), (cx + 28, cy - 4), (cx - 22, cy - 4)], outline=col, fill=(46, 58, 72, 255))
        d.rectangle([cx - 8, cy - 14, cx + 6, cy - 4], outline=col, width=2)
        d.line([(cx + 6, cy - 8), (cx + 20, cy - 12)], fill=acc, width=2)
        d.line([(cx - 2, cy - 14), (cx - 2, cy - 24)], fill=col, width=1)
    else:
        # Sloped armor / universal MBT / metallurgy
        d.polygon([(cx - 20, cy + 12), (cx + 22, cy + 12), (cx + 10, cy - 12), (cx - 10, cy - 12)], outline=col, fill=(48, 56, 66, 255))
        d.line([(cx - 10, cy - 12), (cx + 22, cy + 12)], fill=acc, width=2)
        d.line([(cx - 24, cy + 12), (cx + 24, cy + 12)], fill=col, width=2)

    bar_h = 12
    d.rectangle([0, th - bar_h, tw, th], fill=(accent[0] // 2, accent[1] // 2, accent[2] // 2, 210))
    d.rectangle([0, 0, tw - 1, th - 1], outline=acc, width=2)
    d.rectangle([2, 2, 24, 12], fill=(accent[0], accent[1], accent[2], 220))
    d.text((4, 1), tag[:3], fill=(248, 248, 248, 255))
    return im


def main():
    ART_DIR.mkdir(parents=True, exist_ok=True)
    heroes = {}
    for key, src in HERO_SRCS.items():
        if not src.exists():
            raise FileNotFoundError(f"Missing hero artwork: {src}")
        dst_jpg = ART_DIR / f"{key}.jpg"
        dst_png = ART_DIR / f"{key}.png"
        shutil.copy2(src, dst_jpg)
        im = Image.open(src).convert("RGB")
        im.save(dst_png, format="PNG")
        heroes[key] = im
        print(f"Copied hero art: {key} ({im.size[0]}x{im.size[1]})")

    # Prepared crop regions from the 3 verified hero illustrations (visually aligned!)
    ammo_crops = {
        "ammo_apcbc": norm_crop(heroes["ammo_cutaway"], 0.06, 0.05, 0.34, 0.94),
        "ammo_aphe": norm_crop(heroes["ammo_cutaway"], 0.36, 0.07, 0.64, 0.94),
        "ammo_apit": norm_crop(heroes["ammo_cutaway"], 0.67, 0.21, 0.92, 0.94),
    }
    tank_crops = {
        "tank_ger_heavy": norm_crop(heroes["tank_banner"], 0.02, 0.39, 0.26, 0.63),
        "tank_cast_med": norm_crop(heroes["tank_banner"], 0.22, 0.39, 0.42, 0.63),
        "tank_cruiser_inf": norm_crop(heroes["tank_banner"], 0.41, 0.39, 0.61, 0.63),
        "tank_rus_sloped": norm_crop(heroes["tank_banner"], 0.60, 0.39, 0.82, 0.63),
        "tank_aus_mtn": norm_crop(heroes["tank_banner"], 0.80, 0.39, 0.98, 0.63),
        "tank_ita_std": norm_crop(heroes["tank_banner"], 0.23, 0.39, 0.42, 0.63),
        "tank_usa_mass": norm_crop(heroes["tank_banner"], 0.41, 0.39, 0.60, 0.63),
        "tank_can_entente": norm_crop(heroes["tank_banner"], 0.41, 0.39, 0.61, 0.63),
        "tank_jap_island": norm_crop(heroes["tank_banner"], 0.79, 0.39, 0.97, 0.63),
        "tank_nfa_sahara": norm_crop(heroes["tank_banner"], 0.22, 0.39, 0.41, 0.63),
    }
    ship_crops = {
        "ship_DD": norm_crop(heroes["naval_banner"], 0.25, 0.09, 0.50, 0.24),
        "ship_DE": norm_crop(heroes["naval_banner"], 0.03, 0.09, 0.25, 0.24),
        "ship_BB": norm_crop(heroes["naval_banner"], 0.03, 0.72, 0.50, 0.92),
        "ship_BB_alt": norm_crop(heroes["naval_banner"], 0.50, 0.72, 0.97, 0.92),
        "ship_CV": norm_crop(heroes["naval_banner"], 0.02, 0.49, 0.47, 0.69),
        "ship_CVL": norm_crop(heroes["naval_banner"], 0.02, 0.49, 0.47, 0.69),
        "ship_CA": norm_crop(heroes["naval_banner"], 0.55, 0.26, 0.93, 0.47),
        "ship_CL": norm_crop(heroes["naval_banner"], 0.47, 0.49, 0.72, 0.69),
    }

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    tech_gfx = ["spriteTypes = {"]
    eq_gfx = ["spriteTypes = {"]
    seen_tech_sprites = set()
    seen_eq_sprites = set()
    dds_count = 0

    for item in manifest:
        sprite = item["sprite"]
        rel = item["file"]
        kind = item["kind"]
        nat = item["nation"]
        accent = NATION_COLORS.get(nat, (130, 140, 150))
        dst = OUT / rel
        is_eq = rel.startswith("gfx/interface/equipment/")
        sz = (160, 64) if is_eq else (96, 64)

        if kind in ammo_crops:
            lbl = "APCBC" if kind == "ammo_apcbc" else "APHE"
            img = tint_and_frame(ammo_crops[kind], sz, accent, nat, lbl, pad_bg=(34, 38, 34))
        elif kind in tank_crops:
            img = tint_and_frame(tank_crops[kind], sz, accent, nat)
        elif kind == "ship_SS":
            img = draw_subsystem_icon(sz, "submarine", accent, nat)
            d = ImageDraw.Draw(img)
            d.rectangle([0, sz[1] - 13, sz[0], sz[1]], fill=(accent[0] // 2, accent[1] // 2, accent[2] // 2, 225))
            d.text((5, sz[1] - 12), "SS", fill=(246, 246, 242, 255))
        elif kind in ship_crops:
            lbl = kind.replace("ship_", "")
            src_crop = ship_crops["ship_BB_alt"] if (kind == "ship_BB" and nat in ("GER", "FRA", "ENG", "USA")) else ship_crops[kind]
            img = tint_and_frame(src_crop, sz, accent, nat, lbl)
        else:
            img = draw_subsystem_icon(sz, kind, accent, nat)

        save_dds_a8r8g8b8(img, dst)
        dds_count += 1

        if is_eq:
            if sprite not in seen_eq_sprites:
                eq_gfx.append(f'\tSpriteType = {{\n\t\tname = "{sprite}"\n\t\ttexturefile = "{rel}"\n\t}}')
                seen_eq_sprites.add(sprite)
        else:
            if sprite not in seen_tech_sprites:
                tech_gfx.append(f'\tSpriteType = {{\n\t\tname = "{sprite}"\n\t\ttexturefile = "{rel}"\n\t}}')
                seen_tech_sprites.add(sprite)

    # Auto-register GFX_<tech_id>_medium for EVERY tech in common/technologies/bicekr_*.txt
    # pointing to its matching generated .dds texture
    alias_count = 0
    for tp in sorted((OUT / "common" / "technologies").glob("bicekr_*.txt")):
        txt = tp.read_text(encoding="utf-8")
        for m in re.finditer(r"^\t(tech_bicekr_[a-zA-Z0-9_]+)\s*=\s*\{", txt, flags=re.M):
            tid = m.group(1)
            medium = f"GFX_{tid}_medium"
            if medium in seen_tech_sprites:
                continue
            # Match file path
            if tid.startswith("tech_bicekr_ammo_"):
                rest = tid.replace("tech_bicekr_ammo_", "")
                nat = rest.split("_")[0]
                sh = "apcbc" if rest.endswith("apcbc") else "aphe"
                rel = f"gfx/interface/technologies/bicekr_ammo_{nat}_{sh}.dds"
            elif tid.startswith("tech_bicekr_sub_"):
                sid = tid.replace("tech_bicekr_sub_", "")
                rel = f"gfx/interface/technologies/bicekr_sub_{sid}.dds"
            elif tid.startswith("tech_bicekr_chs_"):
                cid = tid.replace("tech_bicekr_chs_", "")
                rel = f"gfx/interface/technologies/bicekr_tank_{cid}.dds"
            elif tid.startswith("tech_bicekr_nav_"):
                nid = tid.replace("tech_bicekr_nav_", "")
                rel = f"gfx/interface/technologies/bicekr_nav_{nid}.dds"
            else:
                continue
            if not (OUT / rel).exists():
                raise FileNotFoundError(f"Expected texture missing for {tid}: {rel}")
            tech_gfx.append(f'\tSpriteType = {{\n\t\tname = "{medium}"\n\t\ttexturefile = "{rel}"\n\t}}')
            seen_tech_sprites.add(medium)
            alias_count += 1

    tech_gfx.append("}\n")
    eq_gfx.append("}\n")
    (OUT / "interface").mkdir(parents=True, exist_ok=True)
    (OUT / "interface" / "bicekr_tech_icons.gfx").write_text("\n".join(tech_gfx), encoding="utf-8")
    (OUT / "interface" / "bicekr_equipment_icons.gfx").write_text("\n".join(eq_gfx), encoding="utf-8")

    # Manifest doc
    doc = f"""# BICE-KR 美术与图标生成清单

## 主视觉原画（已保存至 `docs/art/`）
- [ammo_cutaway.jpg](art/ammo_cutaway.jpg) / [ammo_cutaway.png](art/ammo_cutaway.png) — APCBC / APHE / API-T 炮弹剖面
- [tank_banner.jpg](art/tank_banner.jpg) / [tank_banner.png](art/tank_banner.png) — 五系坦克侧视蓝图横幅
- [naval_banner.jpg](art/naval_banner.jpg) / [naval_banner.png](art/naval_banner.png) — 海军主力舰与驱逐/潜艇蓝图横幅

## 生成统计
- 生成 `.dds` 贴图文件：**{dds_count}** 个（全部为 32-bit 非压缩 `A8R8G8B8` 标准 DDS 头 `128 + W×H×4` 字节）
- 科技图标定义（`interface/bicekr_tech_icons.gfx`）：**{len(seen_tech_sprites)}** 条（含 **{alias_count}** 条 `GFX_<tech_id>_medium` 自动绑定）
- 装备图标定义（`interface/bicekr_equipment_icons.gfx`）：**{len(seen_eq_sprites)}** 条
"""
    (OUT / "docs" / "06_ART_GENERATION_MANIFEST.md").write_text(doc, encoding="utf-8")
    print(f"Generated {dds_count} DDS textures, {len(seen_tech_sprites)} tech sprites ({alias_count} medium aliases), {len(seen_eq_sprites)} equipment sprites.")


if __name__ == "__main__":
    main()
