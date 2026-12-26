# -*- coding: utf-8 -*-
"""
BICE-KR Bespoke Focus & National Spirit Icon Generator (macOS / Windows / Linux)

Slices the 3 curated 4x4 sprite sheets in `docs/art/`:
  - bicekr_aus_goals_sheet.jpg    -> 16 Austria focus icons (88x88 32-bit A8R8G8B8 .dds)
  - bicekr_aus_ideas_sheet.jpg    -> 16 Austria national spirit icons (64x64 32-bit A8R8G8B8 .dds)
  - bicekr_majors_icons_sheet.jpg -> 16 Major-nation thematic icons (88x88 .dds, bound as BOTH goals + ideas to minimize VRAM)

Removes the uniform dark charcoal-navy background via border flood-fill with soft anti-aliased edge
feathering so every icon blends natively into HOI4 focus trees and national spirit trays.
Emits `interface/bicekr_focus_and_idea_icons.gfx` (including full `_shine` animations for all focus sprites).
"""

from __future__ import annotations

import argparse
from collections import deque
from pathlib import Path

from env_paths import get_repo_root, write_txt_lf
from generate_art import HAS_PILLOW, build_dds_bytes, detect_gpu_device

if HAS_PILLOW:
    from PIL import Image, ImageFilter

AUS_GOAL_NAMES = [
    # Row 1
    "bicekr_goal_aus_federal_crown",
    "bicekr_goal_aus_danube_customs",
    "bicekr_goal_aus_alpine_hydro",
    "bicekr_goal_aus_federal_rail",
    # Row 2
    "bicekr_goal_aus_polytechnic",
    "bicekr_goal_aus_civil_service",
    "bicekr_goal_aus_crownland_fund",
    "bicekr_goal_aus_skoda_tank",
    # Row 3
    "bicekr_goal_aus_bohler_at",
    "bicekr_goal_aus_general_staff",
    "bicekr_goal_aus_alpine_jager",
    "bicekr_goal_aus_danube_blitz",
    # Row 4
    "bicekr_goal_aus_air_arsenal",
    "bicekr_goal_aus_alpine_radar",
    "bicekr_goal_aus_ersatz_monarch",
    "bicekr_goal_aus_adriatic_fleet",
]

AUS_IDEA_NAMES = [
    # Row 1
    "bicekr_idea_aus_black_monday",
    "bicekr_idea_aus_danube_charter",
    "bicekr_idea_aus_separatism",
    "bicekr_idea_aus_federal_unity",
    # Row 2
    "bicekr_idea_aus_academic_circle",
    "bicekr_idea_aus_industrial_std",
    "bicekr_idea_aus_skoda_ordnance",
    "bicekr_idea_aus_alpine_corps",
    # Row 3
    "bicekr_idea_aus_service_reform",
    "bicekr_idea_aus_foreign_office",
    "bicekr_idea_aus_mit_presidency",
    "bicekr_idea_aus_adriatic_navy",
    # Row 4
    "bicekr_idea_aus_air_wing",
    "bicekr_idea_aus_bohemia_industry",
    "bicekr_idea_aus_hungary_aviation",
    "bicekr_idea_aus_galicia_granary",
]

MAJ_ICON_NAMES = [
    # Row 1
    "bicekr_maj_tank_assembly",
    "bicekr_maj_steel_foundry",
    "bicekr_maj_aluminium_smelter",
    "bicekr_maj_artillery_ordnance",
    # Row 2
    "bicekr_maj_aircraft_engine",
    "bicekr_maj_fuel_refinery",
    "bicekr_maj_armor_doctrine",
    "bicekr_maj_combined_arms",
    # Row 3
    "bicekr_maj_war_mobilization",
    "bicekr_maj_science_bureau",
    "bicekr_maj_signals_intel",
    "bicekr_maj_naval_aviation",
    # Row 4
    "bicekr_maj_winter_warfare",
    "bicekr_maj_amphibious_assault",
    "bicekr_maj_diplomatic_summit",
    "bicekr_maj_rail_logistics",
]


def remove_dark_bg_floodfill(cell: "Image.Image", tol_hard: int = 24, tol_soft: int = 44) -> "Image.Image":
    """Flood-fill remove uniform charcoal-navy background from cell edges with soft feathering."""
    rgba = cell.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()

    # Sample background RGB from the 4 corners
    corners = [px[2, 2], px[w - 3, 2], px[2, h - 3], px[w - 3, h - 3]]
    bg_r = sum(c[0] for c in corners) // 4
    bg_g = sum(c[1] for c in corners) // 4
    bg_b = sum(c[2] for c in corners) // 4

    def dist(x: int, y: int) -> float:
        r, g, b, _ = px[x, y]
        return ((r - bg_r) ** 2 + (g - bg_g) ** 2 + (b - bg_b) ** 2) ** 0.5

    visited = [[False] * w for _ in range(h)]
    bg_mask = [[False] * w for _ in range(h)]
    q: deque[tuple[int, int]] = deque()

    for x in range(w):
        for y in (0, h - 1):
            if dist(x, y) <= tol_soft:
                visited[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not visited[y][x] and dist(x, y) <= tol_soft:
                visited[y][x] = True
                q.append((x, y))

    while q:
        cx, cy = q.popleft()
        bg_mask[cy][cx] = True
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx]:
                if dist(nx, ny) <= tol_soft:
                    visited[ny][nx] = True
                    q.append((nx, ny))

    # Build alpha channel
    alpha_img = Image.new("L", (w, h), 255)
    apx = alpha_img.load()
    for y in range(h):
        for x in range(w):
            if bg_mask[y][x]:
                d = dist(x, y)
                if d <= tol_hard:
                    apx[x, y] = 0
                else:
                    apx[x, y] = int(255 * min(1.0, (d - tol_hard) / max(1, tol_soft - tol_hard)))
    # Slight smooth on alpha for clean edges
    alpha_img = alpha_img.filter(ImageFilter.GaussianBlur(radius=0.6))
    rgba.putalpha(alpha_img)

    # Trim transparent margins and center on square canvas with 6% breathing room
    bbox = rgba.getbbox()
    if bbox:
        cropped = rgba.crop(bbox)
        cw, ch = cropped.size
        side = int(max(cw, ch) * 1.08)
        canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        canvas.paste(cropped, ((side - cw) // 2, (side - ch) // 2), cropped)
        return canvas
    return rgba


def slice_sheet(
    sheet_path: Path,
    names: list[str],
    out_dir: Path,
    target_size: int,
    *,
    use_dxt5: bool = True,
    gpu_device: str | None = None,
) -> list[tuple[str, str]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    img = Image.open(sheet_path).convert("RGBA")
    sw, sh = img.size
    cw, ch = sw // 4, sh // 4
    margin_x = int(cw * 0.03)
    margin_y = int(ch * 0.03)
    emitted: list[tuple[str, str]] = []
    for idx, name in enumerate(names):
        r, c = divmod(idx, 4)
        box = (c * cw + margin_x, r * ch + margin_y, (c + 1) * cw - margin_x, (r + 1) * ch - margin_y)
        cell = img.crop(box)
        clean = remove_dark_bg_floodfill(cell)
        resized = clean.resize((target_size, target_size), Image.Resampling.LANCZOS)
        dds_path = out_dir / f"{name}.dds"
        dds_path.write_bytes(build_dds_bytes(resized, use_dxt5=use_dxt5, gpu_device=gpu_device))
        rel = dds_path.relative_to(get_repo_root()).as_posix()
        emitted.append((name, rel))
    return emitted


def emit_goal_sprite_block(gfx_name: str, tex: str) -> str:
    return (
        f'\tSpriteType = {{\n'
        f'\t\tname = "{gfx_name}"\n'
        f'\t\ttexturefile = "{tex}"\n'
        f'\t}}\n'
        f'\tSpriteType = {{\n'
        f'\t\tname = "{gfx_name}_shine"\n'
        f'\t\ttexturefile = "{tex}"\n'
        f'\t\teffectFile = "gfx/FX/buttonstate.lua"\n'
        f'\t\tanimation = {{\n'
        f'\t\t\tanimationmaskfile = "{tex}"\n'
        f'\t\t\tanimationtexturefile = "gfx/interface/goals/shine_overlay.dds"\n'
        f'\t\t\tanimationrotation = -90.0\n'
        f'\t\t\tanimationlooping = no\n'
        f'\t\t\tanimationtime = 0.75\n'
        f'\t\t\tanimationdelay = 0\n'
        f'\t\t\tanimationblendmode = "add"\n'
        f'\t\t\tanimationtype = "scrolling"\n'
        f'\t\t\tanimationrotationoffset = {{ x = 0.0 y = 0.0 }}\n'
        f'\t\t\tanimationtexturescale = {{ x = 1.0 y = 1.0 }}\n'
        f'\t\t}}\n'
        f'\t\tanimation = {{\n'
        f'\t\t\tanimationmaskfile = "{tex}"\n'
        f'\t\t\tanimationtexturefile = "gfx/interface/goals/shine_overlay.dds"\n'
        f'\t\t\tanimationrotation = 90.0\n'
        f'\t\t\tanimationlooping = no\n'
        f'\t\t\tanimationtime = 0.75\n'
        f'\t\t\tanimationdelay = 0\n'
        f'\t\t\tanimationblendmode = "add"\n'
        f'\t\t\tanimationtype = "scrolling"\n'
        f'\t\t\tanimationrotationoffset = {{ x = 0.0 y = 0.0 }}\n'
        f'\t\t\tanimationtexturescale = {{ x = 1.0 y = 1.0 }}\n'
        f'\t\t}}\n'
        f'\t\tlegacy_lazy_load = no\n'
        f'\t}}\n'
    )


def emit_idea_sprite_block(gfx_name: str, tex: str) -> str:
    return (
        f'\tSpriteType = {{\n'
        f'\t\tname = "{gfx_name}"\n'
        f'\t\ttexturefile = "{tex}"\n'
        f'\t}}\n'
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate bespoke DXT5 DDS focus & idea icons for BICE-KR.")
    ap.add_argument("--gfx-only", action="store_true", help="Only regenerate interface/bicekr_focus_and_idea_icons.gfx.")
    ap.add_argument("--no-dxt5", action="store_true", help="Emit uncompressed 32-bit A8R8G8B8 instead of GPU DXT5.")
    ap.add_argument("--preview", type=Path, default=None, help="Optional path to save a visual preview PNG.")
    args = ap.parse_args()

    root = get_repo_root()
    art_dir = root / "docs/art"
    goals_dir = root / "gfx/interface/goals"
    ideas_dir = root / "gfx/interface/ideas"

    aus_goals: list[tuple[str, str]] = []
    aus_ideas: list[tuple[str, str]] = []
    maj_icons: list[tuple[str, str]] = []

    use_dxt5 = not args.no_dxt5
    gpu_device = detect_gpu_device() if use_dxt5 else None

    if not args.gfx_only and HAS_PILLOW:
        aus_goals = slice_sheet(art_dir / "bicekr_aus_goals_sheet.jpg", AUS_GOAL_NAMES, goals_dir, 88, use_dxt5=use_dxt5, gpu_device=gpu_device)
        aus_ideas = slice_sheet(art_dir / "bicekr_aus_ideas_sheet.jpg", AUS_IDEA_NAMES, ideas_dir, 64, use_dxt5=use_dxt5, gpu_device=gpu_device)
        maj_icons = slice_sheet(art_dir / "bicekr_majors_icons_sheet.jpg", MAJ_ICON_NAMES, goals_dir, 88, use_dxt5=use_dxt5, gpu_device=gpu_device)
    else:
        aus_goals = [(n, f"gfx/interface/goals/{n}.dds") for n in AUS_GOAL_NAMES]
        aus_ideas = [(n, f"gfx/interface/ideas/{n}.dds") for n in AUS_IDEA_NAMES]
        maj_icons = [(n, f"gfx/interface/goals/{n}.dds") for n in MAJ_ICON_NAMES]

    lines = ["spriteTypes = {\n"]
    # 16 Austria focus icons (+ _shine)
    for name, rel in aus_goals:
        lines.append(emit_goal_sprite_block(f"GFX_{name}", rel))
    # 16 Austria idea icons (GFX_idea_<name>)
    for name, rel in aus_ideas:
        lines.append(emit_idea_sprite_block(f"GFX_idea_{name}", rel))
    # 16 Major-nation thematic icons bound as BOTH focus (+ _shine) AND national spirit (zero extra VRAM!)
    for name, rel in maj_icons:
        lines.append(emit_goal_sprite_block(f"GFX_{name}", rel))
        lines.append(emit_idea_sprite_block(f"GFX_idea_{name}", rel))
    lines.append("}\n")

    gfx_out = root / "interface/bicekr_focus_and_idea_icons.gfx"
    write_txt_lf(gfx_out, "".join(lines))

    if args.preview and HAS_PILLOW:
        # Compose visual preview grid (12x4 = 48 icons on HOI4 dark slate background)
        all_paths = [root / r for _, r in aus_goals + aus_ideas + maj_icons]
        cols, rows = 8, 6
        tile = 96
        canvas = Image.new("RGBA", (cols * tile, rows * tile), (28, 34, 42, 255))
        for i, p in enumerate(all_paths):
            im = Image.open(p).convert("RGBA")
            r, c = divmod(i, cols)
            ox = c * tile + (tile - im.width) // 2
            oy = r * tile + (tile - im.height) // 2
            canvas.paste(im, (ox, oy), im)
        args.preview.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(args.preview)

    print(
        f"Generated {len(aus_goals)} AUS goal DDS + {len(aus_ideas)} AUS idea DDS + "
        f"{len(maj_icons)} major thematic DDS (96 sprite bindings in {gfx_out.relative_to(root).as_posix()})."
    )


if __name__ == "__main__":
    main()
