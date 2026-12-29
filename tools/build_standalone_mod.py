# -*- coding: utf-8 -*-
"""
BICE-KR Standalone Single-Mod Builder (Route A — Zero Workshop KR / Zero Workshop BICE)

Assembles a completely self-contained, single-mod HOI4 1.20.x package (`BICE-KR_Standalone`)
from a READ-ONLY local standalone base (`kr_blackice/runtime_lab/current_mod`) plus the full
`BICE-KR` repository content:

  1. Mirrors the read-only standalone base cleanly into `--out` (never modifies the base!).
  2. Removes superseded Austria 377/373/374/397 files in `--out` that BICE-KR replaces with
     expanded versions (preserving MIOs, equipment groups, mountaineer strategy, and base hooks).
  3. Overlays all BICE-KR content (`common/`, `events/`, `interface/`, `gfx/`, `localisation/`,
     `thumbnail.png`) and applies clean standalone-mode adaptations ONLY inside `--out`:
       - Keeps base `FOCUS_POINT_DAYS = 1` (removes `FOCUS_POINT_DAYS = 7` override) and rescales
         Austria focus costs back to exact day-scale (7/14/21/28/35 days).
       - Restores `KR287_eastern_wall_conference`, `AUS608_command`, `AUS604_pending_alliance`
         shared_focus links present in the standalone base.
       - Strips standalone-redundant compatibility wrapper blocks from `bicekr_aus_effects.txt`,
         `bicekr_aus_triggers.txt`, and `bicekr_aus_dynamic_modifiers.txt` so the base's full
         implementations (`kr038`, `kr045`, `kr307`, `kr385`, `kr387`, `kr395`, `kr399`, `kr567`,
         `kr689`) execute with ZERO duplicate IDs.
       - Guards Balkan war checks for both `kr085_balkan_settled` and `balkan_war_ended`.
  4. Idempotently patches all 59 gun ammo slots (`adaptation/gun_ammo_slot_patches.json`) into
     `common/units/equipment/modules/00_tank_modules.txt`.
  5. Runs the v3 whole-token, shine-verified, cross-branch-guarded icon replacer across all
     major-nation focus & national spirit files in `--out` (0 generic icons remaining).
  6. Emits a clean standalone `descriptor.mod` (`supported_version="1.20.*"`, 0 dependencies,
     preserving the base's full `replace_path` list) and optionally installs the launcher `.mod`.
  7. Runs a full Standalone Integrity & Duplicate-ID Audit on `--out`.

Usage:
  python tools/build_standalone_mod.py --install-launcher-mod
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
import shutil
import sys
from pathlib import Path

from build_integrated_mod import patch_gun_ammo_slots
from build_major_icon_replacements import (
    FORBIDDEN_TOKENS,
    THEME_IDEAS,
    NAVY_EXCLUSIVE_WORDS,
    AIR_EXCLUSIVE_WORDS,
    NEGATIVE_WORDS,
    STRICT_TAG_PREFIXES,
    THEME_COMPAT_PREFIXES,
    THEME_GOALS,
    detect_theme,
    tokenize_words,
)
from env_paths import (
    get_repo_root,
    is_ignored_os_artifact,
    read_text_safe,
    resolve_hoi4_dir,
    resolve_hoi4_mod_dir,
    resolve_kr_dir,
    to_posix_str,
    write_txt_lf,
)
from patch_entente_sealion_homecoming import patch_post_france_homecoming_and_escort
from wire_bicekr_standalone_equipment import wire_bicekr_standalone_equipment
from patch_ger_tarnow_baade import (
    patch_ai_offensive_discipline,
    patch_eng_fra_air_quality,
    patch_fra_armor_quality,
    patch_gea_ostasiatische_navy,
    patch_ger_tarnow_baade,
    patch_jap_ally_and_china_ai,
    patch_nanjing_terrain,
    patch_prewar_civil_wars_and_eastasia_balance,
    patch_rus_army_and_armor,
)
from port_bice_research_queue import port_bice1211_research_queue
from patch_standalone_runtime import audit_runtime, patch_runtime
from port_country_references import audit_country_references, port_country_references

DEFAULT_BASE = Path(os.environ.get("KR_BLACKICE_CM", str(get_repo_root().parent / "kr_blackice/runtime_lab/current_mod")))
DEFAULT_OUT = Path(os.environ.get("BICEKR_STANDALONE_OUT", str(get_repo_root().parent / "BICE-KR_Standalone")))

# Exact Austria 377/373/374/397 files superseded by BICE-KR's expanded Austria suite.
# Explicitly PRESERVES:
#   - common/ai_strategy/KR_AUS_mountaineers_377.txt
#   - common/equipment_groups/KR_AUS_skoda_377.txt
#   - common/military_industrial_organization/organizations/KR_AUS_{industry,templates}_377.txt
#   - localisation/*/KR_AUS_{manufacturers,mio_source,presentation,projects,loading}_*.yml
SUPERSEDED_BASE_FILES: tuple[str, ...] = (
    "common/ai_strategy_plans/KR_AUS_federation_377.txt",
    "common/decisions/KR_AUS_diplomacy_377.txt",
    "common/decisions/KR_AUS_foreign_office_ui_377.txt",
    "common/decisions/KR_AUS_mit_presidency_377.txt",
    "common/decisions/KR_AUS_vienna_377.txt",
    "common/decisions/categories/KR_AUS_diplomacy_377.txt",
    "common/decisions/categories/KR_AUS_mit_presidency_377.txt",
    "common/decisions/categories/KR_AUS_vienna_377.txt",
    "common/dynamic_modifiers/KR_AUS_diplomacy_377.txt",
    "common/dynamic_modifiers/KR_AUS_federation_377.txt",
    "common/dynamic_modifiers/KR_AUS_service_377.txt",
    "common/ideas/KR_AUS_diplomacy_377.txt",
    "common/ideas/KR_AUS_federation_377.txt",
    "common/ideas/KR_AUS_imperial_joint_377.txt",
    "common/ideas/KR_AUS_mit_presidency_377.txt",
    "common/ideas/KR_AUS_opening_373.txt",
    "common/ideas/KR_AUS_service_377.txt",
    "common/ideas/KR_AUS_spirits_374.txt",
    "common/ideas/KR_AUS_vienna_377.txt",
    "common/national_focus/KR_AUS_federation_377.txt",
    "common/national_focus/KR_AUS_imperial_joint_377.txt",
    "common/on_actions/KR_AUS_diplomacy_377.txt",
    "common/on_actions/KR_AUS_federation_377.txt",
    "common/on_actions/KR_AUS_mit_presidency_377.txt",
    "common/on_actions/KR_AUS_opening_373.txt",
    "common/on_actions/KR_AUS_vienna_377.txt",
    "common/opinion_modifiers/KR_AUS_diplomacy_377.txt",
    "common/opinion_modifiers/KR_AUS_vienna_377.txt",
    "common/scripted_effects/KR_AUS_diplomacy_377.txt",
    "common/scripted_effects/KR_AUS_federation_377.txt",
    "common/scripted_effects/KR_AUS_foreign_office_377.txt",
    "common/scripted_effects/KR_AUS_imperial_joint_377.txt",
    "common/scripted_effects/KR_AUS_mit_presidency_377.txt",
    "common/scripted_effects/KR_AUS_opening_373.txt",
    "common/scripted_effects/KR_AUS_service_377.txt",
    "common/scripted_effects/KR_AUS_vienna_377.txt",
    "common/scripted_guis/KR_AUS_foreign_office_377.txt",
    "common/scripted_localisation/KR_AUS_federation_377.txt",
    "common/scripted_localisation/KR_AUS_foreign_office_377.txt",
    "common/scripted_triggers/KR_AUS_diplomacy_377.txt",
    "common/scripted_triggers/KR_AUS_federation_377.txt",
    "common/scripted_triggers/KR_AUS_imperial_joint_377.txt",
    "common/scripted_triggers/KR_AUS_mit_presidency_377.txt",
    "common/scripted_triggers/KR_AUS_vienna_377.txt",
    "common/technologies/KR_AUS_service_bonuses_377.txt",
    "common/unit_leader/KR_AUS_vienna_377.txt",
    "events/KR_AUS_diplomacy_377.txt",
    "events/KR_AUS_federation_377.txt",
    "events/KR_AUS_mit_presidency_377.txt",
    "events/KR_AUS_vienna_377.txt",
    "events/KR_crownland_settlement_397.txt",
    "interface/KR_AUS_assets_377.gfx",
    "interface/KR_AUS_foreign_office_377.gui",
    "localisation/english/KR_AUS_diplomacy_377_l_english.yml",
    "localisation/english/KR_AUS_federation_377_l_english.yml",
    "localisation/english/KR_AUS_focus_tree_377_l_english.yml",
    "localisation/english/KR_AUS_foreign_office_ui_377_l_english.yml",
    "localisation/english/KR_AUS_imperial_joint_377_l_english.yml",
    "localisation/english/KR_AUS_mit_presidency_377_l_english.yml",
    "localisation/english/KR_AUS_opening_373_l_english.yml",
    "localisation/english/KR_AUS_service_377_l_english.yml",
    "localisation/english/KR_AUS_spirits_374_l_english.yml",
    "localisation/english/KR_AUS_vienna_377_l_english.yml",
    "localisation/simp_chinese/KR_AUS_diplomacy_377_l_simp_chinese.yml",
    "localisation/simp_chinese/KR_AUS_federation_377_l_simp_chinese.yml",
    "localisation/simp_chinese/KR_AUS_focus_tree_377_l_simp_chinese.yml",
    "localisation/simp_chinese/KR_AUS_foreign_office_ui_377_l_simp_chinese.yml",
    "localisation/simp_chinese/KR_AUS_imperial_joint_377_l_simp_chinese.yml",
    "localisation/simp_chinese/KR_AUS_mit_presidency_377_l_simp_chinese.yml",
    "localisation/simp_chinese/KR_AUS_opening_373_l_simp_chinese.yml",
    "localisation/simp_chinese/KR_AUS_service_377_l_simp_chinese.yml",
    "localisation/simp_chinese/KR_AUS_spirits_374_l_simp_chinese.yml",
    "localisation/simp_chinese/KR_AUS_vienna_377_l_simp_chinese.yml",
)

# Standalone base already implements these natively — strip compatibility stubs from standalone copies!
BASE_NATIVE_EFFECTS = {
    "kr038_country_bootstrap",
    "kr045_refresh_crownland_industry",
    "kr377_native_GER_add_to_mitteleuropa",
    "kr377_native_GER_remove_from_mitteleuropa_effect",
    "kr377_native_MIT_set_new_chairman",
    "kr385_add_dedicated_centre",
    "kr395_grant_air_research_slot",
    "kr395_grant_army_research_slot",
    "kr387_call_crownlands_against_hungary",
    "kr399_repair_austrian_deadlines",
    "kr689_recheck_hungarian_settlement",
    "kr689_restore_hungarian_regions",
}
BASE_NATIVE_TRIGGERS = {
    "kr689_state_owned_by_realm",
    "kr689_state_controlled_by_realm",
    "kr689_unsettled_hungarian_crownlands",
}
BASE_NATIVE_DYNMODS = {
    "kr567_hungarian_war_fatigue",
}

# Major-nation focus & idea file hints for tag-aware icon replacement in standalone base
FILE_TAG_HINTS: list[tuple[str, str]] = [
    ("KR_GER_", "GER"), ("germany", "GER"),
    ("KR_ENG_", "ENG"), ("britain", "ENG"), ("KR_Entente_579_Britain", "ENG"),
    ("KR_FRA_", "FRA"), ("france", "FRA"), ("KR_french_war_", "FRA"), ("KR601_internationale", "FRA"),
    ("KR_RUS_", "RUS"), ("KR_turkestan_", "RUS"),
    ("KR_SRI_", "SRI"), ("KR_ITA_", "ITA"), ("KR_Italy_", "ITA"), ("italy", "ITA"),
    ("KR_SIC_", "SIC"), ("KR_Sicily_", "SIC"),
    ("KR_US_", "USA"), ("usa", "USA"),
    ("KR_Entente_573_CAN", "CAN"), ("KR573_CAN", "CAN"), ("canada", "CAN"),
    ("KR_Entente_573_NFA", "NFA"), ("KR573_NFA", "NFA"), ("vichy_france", "NFA"),
    ("KR_asia_trees_621_JAP", "JAP"), ("japan", "JAP"),
]


def _find_balanced_end(txt: str, open_idx: int) -> int:
    depth = 0
    for j in range(open_idx, len(txt)):
        c = txt[j]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return j + 1
    return len(txt)


def strip_top_level_blocks(txt: str, names_to_strip: set[str]) -> tuple[str, int]:
    """Remove top-level `name = { ... }` blocks while preserving all other blocks verbatim."""
    out: list[str] = []
    pos = 0
    removed = 0
    pat = re.compile(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{")
    while True:
        m = pat.search(txt, pos)
        if not m:
            out.append(txt[pos:])
            break
        key = m.group(1)
        open_idx = txt.index("{", m.start())
        end_idx = _find_balanced_end(txt, open_idx)
        if key in names_to_strip:
            out.append(txt[pos : m.start()])
            pos = end_idx
            removed += 1
        else:
            out.append(txt[pos:end_idx])
            pos = end_idx
    return "".join(out), removed


def mirror_base_to_out(base: Path, out: Path) -> tuple[int, int]:
    """Fast incremental mirror of read-only base -> out (copies only missing or size/mtime-changed files)."""
    out.mkdir(parents=True, exist_ok=True)
    jobs: list[tuple[Path, Path]] = []
    skipped = 0
    superseded_norm = {s.replace("\\", "/").lower() for s in SUPERSEDED_BASE_FILES}

    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
        rel_dir = Path(dirpath).relative_to(base)
        dst_dir = out / rel_dir
        dst_dir.mkdir(parents=True, exist_ok=True)
        for fn in filenames:
            if is_ignored_os_artifact(Path(fn)):
                continue
            src = Path(dirpath) / fn
            rel_posix = (rel_dir / fn).as_posix()
            if rel_posix.lower() in superseded_norm:
                continue
            dst = dst_dir / fn
            if dst.exists():
                st_s = src.stat()
                st_d = dst.stat()
                if st_s.st_size == st_d.st_size and int(st_s.st_mtime) == int(st_d.st_mtime):
                    skipped += 1
                    continue
            jobs.append((src, dst))

    # Remove any superseded Austria files if present from a prior run
    for rel in SUPERSEDED_BASE_FILES:
        p = out / rel
        if p.is_file():
            p.unlink()

    if jobs:
        workers = min(12, max(4, (os.cpu_count() or 4)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            list(pool.map(lambda pair: shutil.copy2(pair[0], pair[1]), jobs))

    return len(jobs), skipped


def overlay_bicekr(repo: Path, out: Path) -> int:
    """Copy all BICE-KR runtime folders & thumbnail onto out."""
    copied = 0
    for sub in ("common", "events", "interface", "gfx", "localisation"):
        src_root = repo / sub
        if not src_root.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(src_root):
            dirnames[:] = [d for d in dirnames if not is_ignored_os_artifact(Path(d))]
            rel_dir = Path(dirpath).relative_to(repo)
            dst_dir = out / rel_dir
            dst_dir.mkdir(parents=True, exist_ok=True)
            for fn in filenames:
                if is_ignored_os_artifact(Path(fn)):
                    continue
                shutil.copy2(Path(dirpath) / fn, dst_dir / fn)
                copied += 1
    thumb = repo / "thumbnail.png"
    if thumb.is_file():
        shutil.copy2(thumb, out / "thumbnail.png")
        copied += 1
    return copied


def adapt_standalone_austria_and_defines(out: Path) -> dict[str, int]:
    stats: dict[str, int] = {}

    # 1. Remove FOCUS_POINT_DAYS = 7 from standalone defines so base FOCUS_POINT_DAYS = 1 stays intact
    def_lua = out / "common/defines/zz_bicekr_production_stability.lua"
    if def_lua.is_file():
        txt = read_text_safe(def_lua)
        txt = re.sub(
            r"(?m)^NDefines\.NFocus\.FOCUS_POINT_DAYS\s*=\s*7\b.*$",
            "-- Standalone Route A uses base FOCUS_POINT_DAYS = 1 (day-scale for all nations)",
            txt,
        )
        write_txt_lf(def_lua, txt)

    # 2. Rescale Austria focus costs back to exact day-scale (x7) and restore base shared_focus hooks
    def _scale_to_days(m: re.Match[str]) -> str:
        val = float(m.group(2))
        if val <= 6.0:
            days = int(round(val * 7.0))
            return f"{m.group(1)}{days}"
        return m.group(0)

    for fn in ("bicekr_aus_federation.txt", "bicekr_aus_imperial_joint.txt"):
        fp = out / "common/national_focus" / fn
        txt = read_text_safe(fp)
        txt = re.sub(r"(\bcost\s*=\s*)([0-9.]+)", _scale_to_days, txt)
        if fn == "bicekr_aus_federation.txt" and "shared_focus = AUS_IMP_J26" in txt:
            if "shared_focus = KR287_eastern_wall_conference" not in txt:
                txt = txt.replace(
                    "shared_focus = AUS_IMP_J26",
                    "shared_focus = AUS_IMP_J26\n"
                    "shared_focus = KR287_eastern_wall_conference\n"
                    "shared_focus = AUS608_command\n"
                    "shared_focus = AUS604_pending_alliance",
                )
        write_txt_lf(fp, txt)

    # 3. Strip standalone-redundant base wrappers from bicekr_aus_effects/triggers/dynamic_modifiers
    eff_p = out / "common/scripted_effects/bicekr_aus_effects.txt"
    eff_txt, n_eff = strip_top_level_blocks(read_text_safe(eff_p), BASE_NATIVE_EFFECTS)
    eff_txt = eff_txt.replace("has_global_flag = balkan_war_ended", "OR = { has_global_flag = kr085_balkan_settled has_global_flag = balkan_war_ended }")
    write_txt_lf(eff_p, eff_txt)
    stats["stripped_effects"] = n_eff

    trig_p = out / "common/scripted_triggers/bicekr_aus_triggers.txt"
    trig_txt, n_trig = strip_top_level_blocks(read_text_safe(trig_p), BASE_NATIVE_TRIGGERS)
    trig_txt = trig_txt.replace("has_global_flag = balkan_war_ended", "OR = { has_global_flag = kr085_balkan_settled has_global_flag = balkan_war_ended }")
    write_txt_lf(trig_p, trig_txt)
    stats["stripped_triggers"] = n_trig

    dm_p = out / "common/dynamic_modifiers/bicekr_aus_dynamic_modifiers.txt"
    dm_txt, n_dm = strip_top_level_blocks(read_text_safe(dm_p), BASE_NATIVE_DYNMODS)
    write_txt_lf(dm_p, dm_txt)
    stats["stripped_dynmods"] = n_dm

    oa_p = out / "common/on_actions/bicekr_aus_on_actions.txt"
    oa_txt = read_text_safe(oa_p)
    oa_txt = oa_txt.replace("has_global_flag = balkan_war_ended", "OR = { has_global_flag = kr085_balkan_settled has_global_flag = balkan_war_ended }")
    write_txt_lf(oa_p, oa_txt)

    return stats


def collect_standalone_sprites(out: Path) -> tuple[set[str], set[str]]:
    """Collect all shine-verified non-generic focus icons & non-generic idea icons whose texturefile EXISTS on disk."""
    hoi4_dir = resolve_hoi4_dir()
    sprite_tex: dict[str, str] = {}
    all_names: set[str] = set()
    for root in [p for p in (hoi4_dir, out) if p is not None]:
        if not (root / "interface").is_dir():
            continue
        for p in (root / "interface").rglob("*.gfx"):
            txt = read_text_safe(p)
            for m in re.finditer(r"(?:spriteType|SpriteType)\s*=\s*\{([^}]*)\}", txt, re.S):
                blk = m.group(1)
                nm = re.search(r'name\s*=\s*"([^"]+)"', blk)
                if not nm:
                    continue
                name = nm.group(1)
                all_names.add(name)
                tm = re.search(r'texturefile\s*=\s*"([^"]+)"', blk, re.I)
                if tm:
                    sprite_tex[name] = tm.group(1)

    def _has_real_tex(name: str) -> bool:
        tex = sprite_tex.get(name, "")
        if not tex:
            return False
        return (out / tex).is_file() or (hoi4_dir is not None and (hoi4_dir / tex).is_file())

    shine_goals = {
        n for n in all_names
        if (n.startswith("GFX_goal_") or n.startswith("GFX_focus_") or n.startswith("GFX_bicekr_goal_") or n.startswith("GFX_bicekr_maj_"))
        and not n.endswith("_shine")
        and f"{n}_shine" in all_names
        and _has_real_tex(n)
        and "generic" not in n.lower()
        and n != "GFX_goal_unknown"
        and "bicekr_tank_" not in n
        and "bicekr_ship_" not in n
        and "bicekr_ammo_" not in n
    }
    ideas = {
        n[len("GFX_idea_") :]
        for n in all_names
        if n.startswith("GFX_idea_")
        and _has_real_tex(n)
        and "generic" not in n.lower()
        and "unknown" not in n.lower()
    }
    return shine_goals, ideas


def bundle_missing_kr_sprites(out: Path) -> tuple[int, int]:
    """
    Scan all focus/idea/dynamic_modifier sprites referenced in `out`; for any sprite missing from
    (out + Vanilla HOI4) that exists in local Workshop KR (1521695605), copy its texturefile into
    `out` and register both base `spriteType` and `_shine` `SpriteType` in
    `interface/bicekr_standalone_kr_icons.gfx` so zero `?` icons appear anywhere in standalone mode!
    """
    hoi4_dir = resolve_hoi4_dir()
    kr_ws = resolve_kr_dir()
    if kr_ws is None or not kr_ws.is_dir():
        return 0, 0

    stale_gfx = out / "interface/bicekr_standalone_kr_icons.gfx"
    if stale_gfx.is_file():
        stale_gfx.unlink()

    def _index_sprites(roots: tuple[Path | None, ...]) -> dict[str, tuple[str, Path]]:
        idx: dict[str, tuple[str, Path]] = {}
        for r in roots:
            if r is None or not (r / "interface").is_dir():
                continue
            for p in (r / "interface").rglob("*.gfx"):
                txt = read_text_safe(p)
                for m in re.finditer(r"(?:spriteType|SpriteType)\s*=\s*\{([^}]*)\}", txt, re.S):
                    blk = m.group(1)
                    nm = re.search(r'name\s*=\s*"([^"]+)"', blk)
                    tm = re.search(r'texturefile\s*=\s*"([^"]+)"', blk, re.I)
                    if nm and tm:
                        idx[nm.group(1)] = (tm.group(1), r)
        return idx

    live_idx = _index_sprites((hoi4_dir, out))
    needed_goals: set[str] = set()
    needed_ideas: set[str] = set()

    def _tex_present(tex: str) -> bool:
        return bool(tex) and ((out / tex).is_file() or (hoi4_dir is not None and (hoi4_dir / tex).is_file()))

    for fp in (out / "common/national_focus").glob("*.txt"):
        if fp.name == "00_titlebar_styles.txt":
            continue
        clean = re.sub(r"#.*", "", read_text_safe(fp))
        for ic in re.findall(r"\bicon\s*=\s*([A-Za-z0-9_]+)", clean):
            tex, _ = live_idx.get(ic, ("", out))
            if not _tex_present(tex):
                needed_goals.add(ic)

    for ip in (out / "common/ideas").glob("*.txt"):
        clean = re.sub(r"#.*", "", read_text_safe(ip))
        for pic in re.findall(r"\bpicture\s*=\s*([A-Za-z0-9_]+)", clean):
            sp = f"GFX_idea_{pic}"
            tex, _ = live_idx.get(sp, ("", out))
            if not _tex_present(tex):
                needed_ideas.add(sp)

    for dp in (out / "common/dynamic_modifiers").glob("*.txt"):
        clean = re.sub(r"#.*", "", read_text_safe(dp))
        for ic in re.findall(r"\bicon\s*=\s*([A-Za-z0-9_]+)", clean):
            tex, _ = live_idx.get(ic, ("", out))
            if not _tex_present(tex):
                needed_ideas.add(ic)

    needed_all = needed_goals | needed_ideas
    if not needed_all:
        return 0, 0

    kr_idx = _index_sprites((kr_ws,))
    gfx_entries: list[str] = ["spriteTypes = {"]
    bundled_goals = 0
    bundled_ideas = 0

    for name in sorted(needed_all):
        hit = kr_idx.get(name)
        if not hit:
            continue
        tex, _ = hit
        src_tex = kr_ws / tex
        if not src_tex.is_file():
            continue
        dst_tex = out / tex
        dst_tex.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_tex, dst_tex)
        tex_posix = tex.replace("\\", "/")
        gfx_entries.append(f'\tspriteType = {{ name = "{name}" texturefile = "{tex_posix}" }}')
        if name in needed_goals:
            bundled_goals += 1
            gfx_entries.append(
                f'\tSpriteType = {{\n'
                f'\t\tname = "{name}_shine"\n'
                f'\t\ttexturefile = "{tex_posix}"\n'
                f'\t\teffectFile = "gfx/FX/buttonstate.lua"\n'
                f'\t\tanimation = {{\n'
                f'\t\t\tanimationmaskfile = "{tex_posix}"\n'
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
                f'\t\tlegacy_lazy_load = no\n'
                f'\t}}'
            )
        else:
            bundled_ideas += 1

    gfx_entries.append("}\n")
    write_txt_lf(out / "interface/bicekr_standalone_kr_icons.gfx", "\n".join(gfx_entries))
    return bundled_goals, bundled_ideas


def _infer_tag(filename: str) -> str:
    for prefix, tag in FILE_TAG_HINTS:
        if prefix.lower() in filename.lower():
            return tag
    m = re.search(r"_([A-Z]{3})(?:_|\.)", filename)
    if m:
        return m.group(1)
    return "GENERIC"


def _pick_icon(
    tag: str,
    item_id: str,
    theme: str,
    pool: set[str],
    fallback_map: dict[str, list[str]],
    is_focus: bool,
    idx: int,
) -> str:
    item_toks = set(tokenize_words(item_id))
    forbid = set(FORBIDDEN_TOKENS.get(tag, ()))
    compat = THEME_COMPAT_PREFIXES.get(theme, ())
    prefixes = STRICT_TAG_PREFIXES.get(tag, (f"{tag.lower()}_",))

    # Try tag-specific thematic sprite first
    scored: list[tuple[int, str]] = []
    for sp in pool:
        sl = sp.lower()
        # Strip GFX_focus_ / GFX_goal_ prefix for prefix check
        core = re.sub(r"^gfx_(?:focus|goal|bicekr_goal|bicekr_maj)_", "", sl)
        if not any(core.startswith(pref) for pref in prefixes):
            continue
        sp_toks = set(tokenize_words(core))
        if sp_toks & forbid or sp_toks & NEGATIVE_WORDS:
            continue
        if theme != "navy" and (sp_toks & NAVY_EXCLUSIVE_WORDS):
            continue
        if theme != "air" and (sp_toks & AIR_EXCLUSIVE_WORDS):
            continue
        overlap = len(sp_toks & item_toks)
        compat_hit = sum(1 for t in sp_toks if any(t.startswith(cp) for cp in compat))
        if overlap == 0 and compat_hit == 0:
            continue
        scored.append((overlap * 4 + compat_hit * 2, sp))

    if scored:
        scored.sort(key=lambda x: (-x[0], x[1]))
        return scored[idx % min(3, len(scored))][1]

    # Curated theme pool (always shine-verified & non-generic)
    cands = [c for c in fallback_map.get(theme, []) if c in pool]
    if cands:
        return cands[idx % len(cands)]
    # Guaranteed safe fallback from our bespoke icons
    return "GFX_bicekr_maj_diplomatic_summit" if is_focus else "bicekr_maj_diplomatic_summit"


def replace_generic_icons_in_standalone(out: Path) -> tuple[int, int, int, int]:
    """Replace all generic focus icons & national spirit icons across the standalone mod."""
    shine_goals, idea_pool = collect_standalone_sprites(out)
    focus_files_touched = 0
    focus_replaced = 0
    idea_files_touched = 0
    idea_replaced = 0

    gen_focus_re = re.compile(r"\bicon\s*=\s*(GFX_goal_generic_[A-Za-z0-9_]+|GFX_focus_generic_[A-Za-z0-9_]+|GFX_goal_unknown)\b")
    for fp in sorted((out / "common/national_focus").glob("*.txt")):
        if fp.name.startswith("bicekr_") or fp.name == "00_titlebar_styles.txt":
            continue
        txt = read_text_safe(fp)
        if not gen_focus_re.search(txt):
            continue
        tag = _infer_tag(fp.name)
        pieces: list[str] = []
        pos = 0
        hits = 0
        pat = re.compile(r"(?m)^\s*(?:focus|shared_focus|joint_focus)\s*=\s*\{")
        while True:
            m = pat.search(txt, pos)
            if not m:
                pieces.append(txt[pos:])
                break
            open_idx = txt.index("{", m.start())
            end_idx = _find_balanced_end(txt, open_idx)
            blk = txt[m.start() : end_idx]
            im = gen_focus_re.search(blk)
            if im:
                fid_m = re.search(r"\bid\s*=\s*([A-Za-z0-9_]+)", blk)
                fid = fid_m.group(1) if fid_m else f"focus_{hits}"
                theme = detect_theme(fid, im.group(1), blk[:500])
                new_ic = _pick_icon(tag, fid, theme, shine_goals, THEME_GOALS, is_focus=True, idx=hits)
                blk = blk[: im.start(1)] + new_ic + blk[im.end(1) :]
                hits += 1
            pieces.append(txt[pos : m.start()])
            pieces.append(blk)
            pos = end_idx
        if hits:
            write_txt_lf(fp, "".join(pieces))
            focus_files_touched += 1
            focus_replaced += hits

    # Comprehensive national spirit icon pass: covers ALL `country = { ... }` blocks in ALL common/ideas/*.txt
    # Fixes: (a) picture = generic_* / unknown, (b) missing `picture = ...` with no GFX_idea_<id> on disk,
    #        (c) `picture = X` whose GFX_idea_X texture is missing on disk!
    hoi4_dir = resolve_hoi4_dir()
    live_idea_tex: dict[str, str] = {}
    for root_dir in [p for p in (hoi4_dir, out) if p is not None]:
        if not (root_dir / "interface").is_dir():
            continue
        for gp in (root_dir / "interface").rglob("*.gfx"):
            gtxt = read_text_safe(gp)
            for gm in re.finditer(r"(?:spriteType|SpriteType)\s*=\s*\{([^}]*)\}", gtxt, re.S):
                blk_g = gm.group(1)
                nm = re.search(r'name\s*=\s*"(GFX_idea_[^"]+)"', blk_g)
                tm = re.search(r'texturefile\s*=\s*"([^"]+)"', blk_g, re.I)
                if nm and tm:
                    live_idea_tex[nm.group(1)] = tm.group(1)

    def _idea_tex_exists(pic_name: str) -> bool:
        tx = live_idea_tex.get(f"GFX_idea_{pic_name}", "")
        return bool(tx) and ((out / tx).is_file() or (hoi4_dir is not None and (hoi4_dir / tx).is_file()))

    for ip in sorted((out / "common/ideas").glob("*.txt")):
        if ip.name.startswith("bicekr_"):
            continue
        txt = read_text_safe(ip)
        if not re.search(r"\bcountry\s*=\s*\{", txt):
            continue
        tag = _infer_tag(ip.name)
        file_pieces: list[str] = []
        fpos = 0
        file_hits = 0
        for cm in re.finditer(r"\bcountry\s*=\s*\{", txt):
            if cm.start() < fpos:
                continue
            c_open = txt.index("{", cm.start())
            c_end = _find_balanced_end(txt, c_open)
            inner = txt[c_open + 1 : c_end - 1]
            id_pat = re.compile(r"(?m)^\s*([A-Za-z0-9_.\-]+)\s*=\s*\{")
            skip_idea_subblocks = {
                "modifier", "research_bonus", "equipment_bonus", "targeted_modifier",
                "allowed", "allowed_civil_war", "available", "cancel", "on_add", "on_remove",
                "rule", "ai_will_do", "removal_cost", "traits",
            }
            pieces = []
            pos = 0
            file_hits_sec = 0
            while True:
                m = id_pat.search(inner, pos)
                if not m:
                    pieces.append(inner[pos:])
                    break
                iid = m.group(1)
                b_open = inner.index("{", m.start())
                b_end = _find_balanced_end(inner, b_open)
                blk = inner[m.start() : b_end]
                if iid in skip_idea_subblocks:
                    pieces.append(inner[pos : b_end])
                    pos = b_end
                    continue
                clean_blk = re.sub(r"#.*", "", blk)
                pm = re.search(r"\bpicture\s*=\s*([A-Za-z0-9_]+)", clean_blk)
                if pm:
                    old_pic = pm.group(1)
                    if ("generic" in old_pic.lower()) or ("unknown" in old_pic.lower()) or (not _idea_tex_exists(old_pic)):
                        theme = detect_theme(iid, old_pic, clean_blk[:500])
                        new_pic = _pick_icon(tag, iid, theme, idea_pool, THEME_IDEAS, is_focus=False, idx=file_hits_sec)
                        blk = re.sub(rf"(\bpicture\s*=\s*){re.escape(old_pic)}\b", rf"\g<1>{new_pic}", blk, count=1)
                        file_hits_sec += 1
                else:
                    if not _idea_tex_exists(iid):
                        theme = detect_theme(iid, "", clean_blk[:500])
                        new_pic = _pick_icon(tag, iid, theme, idea_pool, THEME_IDEAS, is_focus=False, idx=file_hits_sec)
                        blk = blk.replace("{", f"{{ picture = {new_pic} ", 1)
                        file_hits_sec += 1
                pieces.append(inner[pos : m.start()])
                pieces.append(blk)
                pos = b_end
            file_pieces.append(txt[fpos : c_open + 1])
            file_pieces.append("".join(pieces))
            file_pieces.append(txt[c_end - 1 : c_end])
            fpos = c_end
            file_hits += file_hits_sec
        if file_hits:
            file_pieces.append(txt[fpos:])
            write_txt_lf(ip, "".join(file_pieces))
            idea_files_touched += 1
            idea_replaced += file_hits

    # Also fix generic/missing GFX_idea_* icons on country dynamic_modifiers!
    for dp in sorted((out / "common/dynamic_modifiers").glob("*.txt")):
        if dp.name.startswith("bicekr_"):
            continue
        txt = read_text_safe(dp)
        tag = _infer_tag(dp.name)
        pieces = []
        pos = 0
        hits = 0
        pat_dm = re.compile(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{")
        while True:
            m = pat_dm.search(txt, pos)
            if not m:
                pieces.append(txt[pos:])
                break
            did = m.group(1)
            bo = txt.index("{", m.start())
            be = _find_balanced_end(txt, bo)
            blk = txt[m.start() : be]
            im = re.search(r"\bicon\s*=\s*(GFX_idea_[A-Za-z0-9_]+)", re.sub(r"#.*", "", blk))
            if im:
                old_sp = im.group(1)
                old_pic = old_sp[len("GFX_idea_") :]
                if ("generic" in old_pic.lower()) or ("unknown" in old_pic.lower()) or (not _idea_tex_exists(old_pic)):
                    theme = detect_theme(did, old_pic, blk[:500])
                    new_pic = _pick_icon(tag, did, theme, idea_pool, THEME_IDEAS, is_focus=False, idx=hits)
                    blk = re.sub(rf"(\bicon\s*=\s*){re.escape(old_sp)}\b", rf"\g<1>GFX_idea_{new_pic}", blk, count=1)
                    hits += 1
            pieces.append(txt[pos : m.start()])
            pieces.append(blk)
            pos = be
        if hits:
            write_txt_lf(dp, "".join(pieces))
            idea_files_touched += 1
            idea_replaced += hits

    return focus_files_touched, focus_replaced, idea_files_touched, idea_replaced


def emit_standalone_descriptor(base: Path, out: Path, version: str, name: str, install_launcher: bool) -> Path | None:
    base_desc = read_text_safe(base / "descriptor.mod")
    replace_lines = [
        l.strip()
        for l in base_desc.splitlines()
        if l.strip().startswith("replace_path=") and l.strip() != 'replace_path="map/terrain"'
    ]
    desc = (
        f'version="{version}"\n'
        f'tags={{\n\t"Alternative History"\n\t"Historical"\n\t"Gameplay"\n\t"Military"\n\t"Technologies"\n\t"Graphics"\n}}\n'
        f'name="{name}"\n'
        f'picture="thumbnail.png"\n'
        f'supported_version="1.20.*"\n'
        + "\n".join(replace_lines)
        + "\n"
    )
    write_txt_lf(out / "descriptor.mod", desc)

    if install_launcher:
        mod_dir = resolve_hoi4_mod_dir()
        mod_dir.mkdir(parents=True, exist_ok=True)
        launcher_mod = mod_dir / "bice_kr_standalone.mod"
        write_txt_lf(launcher_mod, desc + f'path="{to_posix_str(out)}"\n')
        return launcher_mod
    return None


def audit_standalone(out: Path) -> list[str]:
    errors = audit_runtime(out) + audit_country_references(out)

    def _top_keys(p: Path) -> list[str]:
        txt = read_text_safe(p)
        lines = [re.sub(r"#.*", "", l) for l in txt.splitlines()]
        depth = 0
        keys = []
        for l in lines:
            if depth == 0:
                m = re.match(r"^\s*([A-Za-z0-9_:\.-]+)\s*=\s*\{", l)
                if m:
                    keys.append(m.group(1))
            depth += l.count("{") - l.count("}")
        return keys

    # 1. Verify ZERO duplicate IDs between bicekr_* files and any other file in standalone mod
    for folder in ("common/scripted_effects", "common/scripted_triggers", "common/dynamic_modifiers", "common/decisions/categories"):
        bicekr_keys: dict[str, str] = {}
        other_keys: dict[str, str] = {}
        for fp in sorted((out / folder).glob("*.txt")):
            ks = _top_keys(fp)
            target = bicekr_keys if fp.name.startswith("bicekr_") else other_keys
            for k in ks:
                target[k] = fp.name
        for dup in sorted(set(bicekr_keys) & set(other_keys)):
            errors.append(f"STANDALONE_DUP_{folder}: {dup} in {bicekr_keys[dup]} AND {other_keys[dup]}")

    # 2. Verify ZERO duplicate focus IDs for Austria
    seen_focus: dict[str, str] = {}
    for fp in sorted((out / "common/national_focus").glob("*.txt")):
        txt = re.sub(r"#.*", "", read_text_safe(fp))
        for m in re.finditer(r"(?m)^\s*(?:focus|shared_focus|joint_focus)\s*=\s*\{", txt):
            blk = txt[m.start() : _find_balanced_end(txt, txt.index("{", m.start()))]
            fm = re.search(r"\bid\s*=\s*([A-Za-z0-9_]+)", blk)
            if fm:
                fid = fm.group(1)
                if fid in seen_focus and (fp.name.startswith("bicekr_") or seen_focus[fid].startswith("bicekr_")):
                    errors.append(f"STANDALONE_DUP_FOCUS: {fid} in {seen_focus[fid]} AND {fp.name}")
                seen_focus[fid] = fp.name

    # 3. Verify ZERO duplicate event IDs involving bicekr_*
    seen_ev: dict[str, str] = {}
    for fp in sorted((out / "events").glob("*.txt")):
        txt = re.sub(r"#.*", "", read_text_safe(fp))
        for eid in re.findall(r"(?m)^\s*id\s*=\s*([A-Za-z0-9_]+\.\d+)\b", txt):
            if eid in seen_ev and (fp.name.startswith("bicekr_") or seen_ev[eid].startswith("bicekr_")):
                errors.append(f"STANDALONE_DUP_EVENT: {eid} in {seen_ev[eid]} AND {fp.name}")
            seen_ev[eid] = fp.name

    # 4. Verify 0 FOCUS_POINT_DAYS = 7, naval performance defines present, & day-scale Austria focus costs (>= 7)
    def_lua = read_text_safe(out / "common/defines/zz_bicekr_production_stability.lua")
    if re.search(r"(?m)^[^-]*FOCUS_POINT_DAYS\s*=\s*7\b", def_lua):
        errors.append("STANDALONE_FOCUS_SCALE: FOCUS_POINT_DAYS = 7 must not be set in standalone mode")
    nav_perf_lua = out / "common/defines/zz_bicekr_naval_performance.lua"
    if not nav_perf_lua.is_file() or "SUB_TASKFORCE_MAX_SHIP_COUNT = 12" not in read_text_safe(nav_perf_lua):
        errors.append("STANDALONE_MISSING_NAVAL_PERF_DEFINES")
    str_bal_lua = out / "common/defines/zz_z_bicekr_combat_strength_balance.lua"
    if not str_bal_lua.is_file() or "LAND_COMBAT_STR_DAMAGE_MODIFIER = 0.06" not in read_text_safe(str_bal_lua):
        errors.append("STANDALONE_MISSING_COMBAT_STR_BALANCE_DEFINES")
    for fn in ("bicekr_aus_federation.txt", "bicekr_aus_imperial_joint.txt"):
        txt = re.sub(r"#.*", "", read_text_safe(out / "common/national_focus" / fn))
        for cm in re.finditer(r"\bcost\s*=\s*([0-9.]+)", txt):
            if float(cm.group(1)) < 7.0:
                errors.append(f"STANDALONE_AUS_COST_TOO_LOW: {fn} cost={cm.group(1)} (expected day-scale >= 7)")

    # 5. Verify 0 live error.log regressions in bicekr_* files
    for p in list((out / "common").rglob("bicekr_*.txt")) + list((out / "common").rglob("zz_bicekr_*.txt")):
        txt = re.sub(r"#.*", "", read_text_safe(p))
        if re.search(r"\bnum_(?:of_)?owned_states\b", txt):
            errors.append(f"STANDALONE_INVALID_TRIGGER: {p.name} uses num_owned_states / num_of_owned_states")
        if p.name == "bicekr_aus_ideas.txt" and re.search(r"\bkr(?:355|357|214|329)_", txt):
            errors.append("STANDALONE_LEGACY_EQ_IN_AUS_IDEAS: bicekr_aus_ideas.txt still references legacy equipment")

    # 6. Verify 0 remaining generic focus icons across entire standalone mod (ignoring comments)
    gen_f = 0
    for fp in (out / "common/national_focus").glob("*.txt"):
        if fp.name == "00_titlebar_styles.txt":
            continue
        clean_txt = re.sub(r"#.*", "", read_text_safe(fp))
        gen_f += len(re.findall(r"\bicon\s*=\s*(?:GFX_goal_generic_[A-Za-z0-9_]+|GFX_focus_generic_[A-Za-z0-9_]+|GFX_goal_unknown)\b", clean_txt))
    if gen_f > 0:
        errors.append(f"STANDALONE_GENERIC_FOCUS_ICONS_LEFT: {gen_f}")

    # 7. Verify all 59 gun ammo slots exist in 00_tank_modules.txt
    tm = read_text_safe(out / "common/units/equipment/modules/00_tank_modules.txt")
    patches = json.loads((get_repo_root() / "adaptation/gun_ammo_slot_patches.json").read_text(encoding="utf-8"))
    missing_slots = [p["ammo_category"] for p in patches if p["ammo_category"] not in tm]
    if missing_slots:
        errors.append(f"STANDALONE_MISSING_AMMO_SLOTS: {len(missing_slots)} missing ({missing_slots[:5]})")

    # 8. Verify 0 missing textures on ALL BICE-KR Austria focus & idea icons!
    hoi4_dir = resolve_hoi4_dir()
    live_tex: dict[str, str] = {}
    for root in [p for p in (hoi4_dir, out) if p is not None]:
        if not (root / "interface").is_dir():
            continue
        for gp in (root / "interface").rglob("*.gfx"):
            gtxt = read_text_safe(gp)
            for gm in re.finditer(r"(?:spriteType|SpriteType)\s*=\s*\{([^}]*)\}", gtxt, re.S):
                blk = gm.group(1)
                nm = re.search(r'name\s*=\s*"([^"]+)"', blk)
                tm_m = re.search(r'texturefile\s*=\s*"([^"]+)"', blk, re.I)
                if nm and tm_m:
                    live_tex[nm.group(1)] = tm_m.group(1)
    for rel in ("common/national_focus/bicekr_aus_federation.txt", "common/national_focus/bicekr_aus_imperial_joint.txt"):
        clean = re.sub(r"#.*", "", read_text_safe(out / rel))
        for ic in sorted(set(re.findall(r"\bicon\s*=\s*([A-Za-z0-9_]+)", clean))):
            tx = live_tex.get(ic, "")
            if not tx or (not (out / tx).is_file() and (hoi4_dir is None or not (hoi4_dir / tx).is_file())):
                errors.append(f"STANDALONE_MISSING_AUS_ICON: {rel} -> {ic} (tex={tx!r})")
    clean_ideas = re.sub(r"#.*", "", read_text_safe(out / "common/ideas/bicekr_aus_ideas.txt"))
    for pic in sorted(set(re.findall(r"\bpicture\s*=\s*([A-Za-z0-9_]+)", clean_ideas))):
        sp = f"GFX_idea_{pic}"
        tx = live_tex.get(sp, "")
        if not tx or (not (out / tx).is_file() and (hoi4_dir is None or not (hoi4_dir / tx).is_file())):
            errors.append(f"STANDALONE_MISSING_AUS_IDEA_ICON: {sp} (tex={tx!r})")

    # 9. Verify Germany Tarnow-Baade nerf + disable during recovery, AI construction deadlock fix, Nanjing urban terrain, & BICE 12.11 research queue
    ger_dm = read_text_safe(out / "common/dynamic_modifiers/KR_GER_crisis_115.txt")
    if "consumer_goods_factor = -0.12" not in ger_dm or "has_country_flag = kr115_construction_complete" not in ger_dm:
        errors.append("STANDALONE_GER_TARNOW_BAADE_NOT_PATCHED")
    ger_419 = read_text_safe(out / "common/scripted_triggers/KR_construction_419.txt")
    if "NOT = { has_country_flag = kr115_construction_complete }" not in ger_419 or "check_variable = { kr115_capped_civ < kr353_crisis_civilian_goal }" not in ger_419:
        errors.append("STANDALONE_GER_419_CIV_PRIORITY_DEADLOCK_NOT_FIXED")
    ger_353 = read_text_safe(out / "common/scripted_effects/KR_GER_infrastructure_353.txt")
    if "kr353_crisis_power_order" not in ger_353 or "type = power_plant" not in ger_353 or "bicekr_ger_infra_work" not in ger_353:
        errors.append("STANDALONE_GER_353_POWER_PLANT_QUEUE_MISSING")
    ger_115_ai = read_text_safe(out / "common/ai_strategy/KR_GER_crisis_115.txt")
    if "bicekr_ger_tb_finish_power_and_infra_first" not in ger_115_ai or "kr115_build_infra_64" not in ger_115_ai or "bicekr_ger_energy_deficit_power_plant" not in ger_115_ai:
        errors.append("STANDALONE_GER_115_AI_STRATEGY_NOT_PATCHED")
    ger_351_ai = read_text_safe(out / "common/ai_strategy/KR_major_construction_351.txt")
    if "energy_cost > max_energy_production" not in ger_351_ai or "kr115_capped_infra < kr419_crisis_infrastructure_goal" not in ger_351_ai:
        errors.append("STANDALONE_GER_351_MAJOR_CONSTR_EXEMPT_MISSING")
    ger_loc_zh = read_text_safe(out / "localisation/simp_chinese/KR_GER_115_l_simp_chinese.yml")
    if "[?kr115_capped_infra|0]/26" in ger_loc_zh or "[?kr115_capped_infra|0]/[?kr419_crisis_infrastructure_goal|0]" not in ger_loc_zh:
        errors.append("STANDALONE_GER_115_LOC_INFRA_GOAL_MISMATCH")
    ger_arm_682 = read_text_safe(out / "common/scripted_effects/KR_GER_armour_goal_682.txt")
    if "kr682_armour_ratio = 0.125" not in ger_arm_682 or "kr682_armour_cap = 22" not in ger_arm_682:
        errors.append("STANDALONE_GER_ARMOR_GOAL_18_22_NOT_PATCHED")
    defn_csv = read_text_safe(out / "map/definition.csv")
    if not re.search(r"(?m)^11913;[^;]+;[^;]+;[^;]+;land;[^;]+;urban;", defn_csv):
        errors.append("STANDALONE_NANJING_NOT_URBAN")
    rag_txt = read_text_safe(out / "history/units/_BI_research_array_generation.txt")
    for req_rel in (
        "common/scripted_guis/BI_research_scripted_gui.txt",
        "common/scripted_effects/generated_initialize_idea_research_modifiers.txt",
        "common/scripted_effects/generated_initialize_research_mios.txt",
        "common/on_actions/zz_bice1211_research_on_actions.txt",
        "common/synchronized_dynamic_tokens/research_bonus.txt",
    ):
        if not (out / req_rel).is_file():
            errors.append(f"STANDALONE_MISSING_BICE1211_RESEARCH_FILE: {req_rel}")
    # Verify ALL BICE-KR researchable technologies are compiled into _BI_research_array_generation.txt
    for tf in sorted((get_repo_root() / "common/technologies").glob("*.txt")):
        ttxt = re.sub(r"#.*", "", read_text_safe(tf))
        for tm_m in re.finditer(r"(?m)^\t([A-Za-z0-9_]+)\s*=\s*\{", ttxt):
            tid = tm_m.group(1)
            blk_t = ttxt[tm_m.start() : _find_balanced_end(ttxt, ttxt.index("{", tm_m.start()))]
            if re.search(r"\ballow\s*=\s*\{\s*always\s*=\s*no\s*\}", blk_t):
                continue
            if f"global.tech_cost@{tid} =" not in rag_txt:
                errors.append(f"STANDALONE_UNCOMPILED_BICEKR_TECH: {tid}")

    # 9b. Verify BICE 12.11 research UI layout, sprites, loc, and production HTD/HSD buttons
    ctv_gui = read_text_safe(out / "interface/countrytechtreeview.gui")
    if "@TECH_X_OFFSET = 500" not in ctv_gui:
        errors.append("STANDALONE_RESEARCH_GUI_MISSING_TECH_X_OFFSET")
    if "_overlay_folder_tab" in ctv_gui:
        errors.append("STANDALONE_RESEARCH_GUI_LEGACY_OVERLAY_TABS_REMAIN")
    tt_txt = read_text_safe(out / "common/technology_tags/00_technology.txt")
    if "_overlay_folder =" in tt_txt:
        errors.append("STANDALONE_TECH_TAGS_LEGACY_OVERLAY_FOLDERS_REMAIN")
    res_gfx = read_text_safe(out / "interface/zz_bice1211_research.gfx")
    for req_sp in ("GFX_research_line_active_bg", "GFX_research_line_inactive_bg", "GFX_research_aot_texticon", "GFX_research_old_texticon"):
        if req_sp not in res_gfx:
            errors.append(f"STANDALONE_RESEARCH_GFX_MISSING_SPRITE: {req_sp}")
    res_loc = read_text_safe(out / "localisation/simp_chinese/zz_bice1211_research_l_simp_chinese.yml")
    for req_lk in ("TECH_RESEARCH_SPEED:", "TECH_AHEAD_OF_TIME_SPEED:", "TECH_RESEARCH_SPEED_PER_YEAR:"):
        if req_lk not in res_loc:
            errors.append(f"STANDALONE_RESEARCH_LOC_MISSING_KEY: {req_lk}")
    btv_txt = read_text_safe(out / "common/scripted_guis/BI_tab_view.txt")
    if "kr096_htd_open = yes" not in btv_txt or "kr760_naval_open = yes" not in btv_txt or "HTD_open_window = yes" in btv_txt:
        errors.append("STANDALONE_PRODUCTION_HTD_HSD_BUTTONS_BROKEN")
    tb_gui_txt = read_text_safe(out / "interface/_BI_dynamic_topbar_scripted_gui.gui")
    if "research_alert_entry_container" not in tb_gui_txt or "y = 122" not in tb_gui_txt or "overlay_research" in tb_gui_txt:
        errors.append("STANDALONE_TOPBAR_ALERT_LAYOUT_BROKEN")
    ag_gui_txt = read_text_safe(out / "interface/alerts.gui")
    if "x = 315 y = 0" not in ag_gui_txt or "x = 45 y = 42" not in ag_gui_txt:
        errors.append("STANDALONE_ALERTS_GUI_OFFSET_BROKEN")
    gea_oob_p = out / "history/units/bicekr_GEA_naval.txt"
    if not gea_oob_p.is_file():
        errors.append("STANDALONE_GEA_NAVAL_OOB_MISSING")
    else:
        gea_oob_txt = read_text_safe(gea_oob_p)
        for req_ship in ("Ostasienflotte", "SMS Elsaß", "SMS Rhein", "SMS Weser", "SMS Admiral Scheer", "SMS Graf Zeppelin"):
            if req_ship not in gea_oob_txt:
                errors.append(f"STANDALONE_GEA_NAVAL_OOB_MISSING_SHIP: {req_ship}")
        if re.search(r"\bdefinition\s*=\s*submarine\b", gea_oob_txt) or "coastal_submarine" not in gea_oob_txt or "patrol_submarine" not in gea_oob_txt:
            errors.append("STANDALONE_GEA_NAVAL_OOB_NON_NRM_SUBMARINE_DEF")
        clean_gea = re.sub(r'"[^"]*"', '""', "\n".join(re.sub(r"#.*", "", l) for l in gea_oob_txt.splitlines()))
        if clean_gea.count("{") != clean_gea.count("}"):
            errors.append("STANDALONE_GEA_NAVAL_OOB_BRACE_MISMATCH")
    gea_hist_txt = read_text_safe(out / "history/countries/GEA - German East Asia.txt")
    if 'set_naval_oob = "bicekr_GEA_naval"' not in gea_hist_txt or "kr118_naval_opening = yes" not in gea_hist_txt:
        errors.append("STANDALONE_GEA_HISTORY_NAVY_NOT_WIRED")
    for req_pw in (
        "common/ideas/zz_bicekr_prewar_balance.txt",
        "common/ai_strategy/zz_bicekr_prewar_civil_wars.txt",
        "common/on_actions/zz_bicekr_prewar_balance_on_actions.txt",
        "localisation/simp_chinese/zz_bicekr_prewar_balance_l_simp_chinese.yml",
        "localisation/english/zz_bicekr_prewar_balance_l_english.yml",
    ):
        if not (out / req_pw).is_file():
            errors.append(f"STANDALONE_MISSING_PREWAR_BALANCE_FILE: {req_pw}")
    pw_ideas = read_text_safe(out / "common/ideas/zz_bicekr_prewar_balance.txt")
    if "bicekr_ita_milan_fallen" not in pw_ideas or "bicekr_fng_clique_inefficiency" not in pw_ideas or "bicekr_jap_china_quagmire" not in pw_ideas:
        errors.append("STANDALONE_PREWAR_BALANCE_IDEAS_INCOMPLETE")
    for bad_pic in ("bicekr_maj_infantry_tactics", "bicekr_maj_command_staff", "bicekr_maj_industry_mobilization"):
        if bad_pic in pw_ideas:
            errors.append(f"STANDALONE_PREWAR_BALANCE_MISSING_SPRITE: {bad_pic}")
    eq_brake_txt = read_text_safe(out / "common/ai_strategy/zz_bicekr_ai_equipment_brake.txt")
    if eq_brake_txt and eq_brake_txt.count("allowed = { always = yes }") < 2:
        errors.append("STANDALONE_AI_EQUIPMENT_BRAKE_MISSING_ALLOWED")
    m_hsd_v = re.search(r"open_HSD_menu_visible\s*=\s*\{", btv_txt)
    if m_hsd_v and "major_country = yes" in btv_txt[m_hsd_v.start() : _find_balanced_end(btv_txt, btv_txt.index("{", m_hsd_v.start()))]:
        errors.append("STANDALONE_HSD_BUTTON_EXPOSED_TO_UNSUPPORTED_MAJORS")
    m_htd_v = re.search(r"open_HTD_menu_visible\s*=\s*\{", btv_txt)
    if m_htd_v and "major_country = yes" in btv_txt[m_htd_v.start() : _find_balanced_end(btv_txt, btv_txt.index("{", m_htd_v.start()))]:
        errors.append("STANDALONE_HTD_BUTTON_EXPOSED_TO_UNSUPPORTED_MAJORS")
    htd_gui_p = out / "common/scripted_guis/HTD_GUI.txt"
    if htd_gui_p.is_file():
        htd_gui_txt = read_text_safe(htd_gui_p)
        if "HTD_open_window" in htd_gui_txt:
            errors.append("STANDALONE_HTD_GUI_STILL_CALLS_HTD_OPEN_WINDOW")
        m_stv = re.search(r"\bship_tab_visible\s*=\s*\{", htd_gui_txt)
        if m_stv and "major_country = yes" in htd_gui_txt[m_stv.start() : _find_balanced_end(htd_gui_txt, htd_gui_txt.index("{", m_stv.start()))]:
            errors.append("STANDALONE_HTD_GUI_SHIP_TAB_USES_MAJOR_COUNTRY")
    # Ensure zz_bice1211_research_loc.txt does NOT duplicate any defined_text from other scripted_localisation files
    zz_sl = out / "common/scripted_localisation/zz_bice1211_research_loc.txt"
    if zz_sl.is_file():
        zz_dt_names = set(re.findall(r"(?m)^[ \t]*defined_text\s*=\s*\{[^}]*\bname\s*=\s*([A-Za-z0-9_]+)", read_text_safe(zz_sl), re.S))
        other_dt_names: set[str] = set()
        for sp in (out / "common/scripted_localisation").glob("*.txt"):
            if sp.name == "zz_bice1211_research_loc.txt":
                continue
            other_dt_names.update(re.findall(r"(?m)^[ \t]*defined_text\s*=\s*\{[^}]*\bname\s*=\s*([A-Za-z0-9_]+)", read_text_safe(sp), re.S))
        dup_dt = sorted(zz_dt_names & other_dt_names)
        if dup_dt:
            errors.append(f"STANDALONE_DUP_SCRIPTED_LOC_IN_ZZ_RESEARCH: {dup_dt[:8]}")
    # 9c. Verify ENG/FRA armor upgrades, gun breakthrough fix, RUS 340 cap/front/air, & 21-frame diplo icons
    fra_oob = read_text_safe(out / "history/units/kr342_fra_armor.txt")
    if "trm_medium_armor" not in fra_oob or "trm_cavalry_armor" in fra_oob:
        errors.append("STANDALONE_FRA_ARMOR_NOT_UPGRADED_TO_MEDIUM")
    eng_oob_l = read_text_safe(out / "history/units/kr342_eng_armor_late.txt")
    if "mechanized = {" not in eng_oob_l or "trm_cavalry_armor" not in eng_oob_l:
        errors.append("STANDALONE_ENG_LATE_ARMOR_NOT_UPGRADED")
    mod92 = read_text_safe(out / "common/units/equipment/modules/KR_tank_modules_092.txt")
    if "breakthrough = 3.22" not in mod92 or "breakthrough = 3.25" not in mod92:
        errors.append("STANDALONE_ENG_FRA_GUN_BREAKTHROUGH_NOT_FIXED")
    rus_ul = read_text_safe(out / "common/scripted_effects/KR_unit_limits_410.txt")
    if "kr410_max_divisions = 340" not in rus_ul:
        errors.append("STANDALONE_RUS_DIV_CAP_NOT_340")
    if "clamp_variable = { var = kr410_max_divisions max = 50 }" not in rus_ul or "clamp_variable = { var = kr410_max_divisions max = 35 }" not in rus_ul:
        errors.append("STANDALONE_ENTENTE_DIV_CAPS_NOT_PATCHED")
    if not (out / "common/ai_strategy/zz_bicekr_rus_front_priority.txt").is_file():
        errors.append("STANDALONE_MISSING_RUS_FRONT_PRIORITY")
    r330_txt = read_text_safe(out / "common/scripted_effects/KR_RUS_formations_330.txt")
    if "bicekr_rus_topup_cooldown" not in r330_txt or "multiply_temp_variable = { kr330_gap = 0.12 }" not in r330_txt:
        errors.append("STANDALONE_RUS_WARTIME_TOPUP_PLAN_B_NOT_APPLIED")
    air455_txt = read_text_safe(out / "common/scripted_effects/KR_air_production_455.txt")
    if "tag = GER has_equipment = { infantry_equipment < 0 }" not in air455_txt:
        errors.append("STANDALONE_GER_ARMY_REFIT_AIR_CAP_MISSING")
    diplo_dds = out / "gfx/interface/alerts/global_diplorequest_icons.dds"
    if not diplo_dds.is_file() or diplo_dds.stat().st_size < 160000:
        errors.append("STANDALONE_STALE_DIPLOREQUEST_ICONS_DDS")
    for req_hc in (
        "common/ai_strategy/zz_bicekr_post_france_britain_invasion.txt",
        "common/ideas/zz_bicekr_entente_homecoming.txt",
        "common/decisions/zz_bicekr_entente_homecoming.txt",
        "common/scripted_effects/zz_bicekr_entente_homecoming.txt",
        "events/zz_bicekr_entente_homecoming.txt",
        "common/on_actions/zz_bicekr_entente_homecoming.txt",
        "common/scripted_effects/zz_bicekr_sync_htd_hsd.txt",
        "common/on_actions/zz_bicekr_sync_htd_hsd.txt",
    ):
        if not (out / req_hc).is_file():
            errors.append(f"STANDALONE_MISSING_HOMECOMING_FILE: {req_hc}")

    # 9d. Verify 4-nation custom folder remapping (0 overlaps!), cloned ammo icons/arrays, heavy-tank support-only rule, & all 84 HTD/HSD auto-unlocks
    sync_htd = read_text_safe(out / "common/scripted_effects/zz_bicekr_sync_htd_hsd.txt")
    if sync_htd.count("bicekr_variant_") < 168:  # 2 occurrences per variant * 84 variants
        errors.append(f"STANDALONE_HTD_HSD_SYNC_INCOMPLETE: {sync_htd.count('bicekr_variant_') // 2}/84")
    if not (out / "common/synchronized_dynamic_tokens/zz_bicekr_research_tokens.txt").is_file():
        errors.append("STANDALONE_MISSING_RESEARCH_SYNC_TOKENS")
    for cloned_tid in (
        "tech_bicekr_ammo_kr096_eng_basic_apcbc",
        "tech_bicekr_ammo_kr096_eng_basic_aphe",
        "tech_bicekr_ammo_kr096_fra_basic_apcbc",
        "tech_bicekr_ammo_kr096_fra_basic_aphe",
    ):
        if f"global.tech_cost@{cloned_tid} =" not in rag_txt:
            errors.append(f"STANDALONE_UNCOMPILED_CLONED_AMMO_TECH: {cloned_tid}")
    ammo_gfx = read_text_safe(out / "interface/zz_bicekr_standalone_ammo.gfx")
    for tm_tex in re.findall(r'texturefile\s*=\s*"([^"]+)"', ammo_gfx, re.I):
        if not (out / tm_tex).is_file():
            errors.append(f"STANDALONE_MISSING_AMMO_TEXTURE: {tm_tex}")
    # Verify standardized naming (0 "武器总成" / "武器套件" remaining)
    p093_zh = out / "localisation/simp_chinese/KR_military_projects_093_l_simp_chinese.yml"
    if p093_zh.is_file():
        p093_txt = read_text_safe(p093_zh)
        if "武器总成" in p093_txt or "武器套件" in p093_txt:
            errors.append("STANDALONE_UNSTANDARDIZED_WEAPON_SUFFIX_REMAINS")
    # Verify heavy & superheavy tank battalions are support-only (active = no in line regiments, 0 regiment placements)
    trm_hv = read_text_safe(out / "common/units/trm_heavy_armor.txt")
    hv_m = re.search(r"(?m)^\ttrm_heavy_armor\s*=\s*\{", trm_hv)
    if not hv_m or "active = no" not in trm_hv[hv_m.start() : _find_balanced_end(trm_hv, trm_hv.index("{", hv_m.start()))]:
        errors.append("STANDALONE_LINE_HEAVY_ARMOR_STILL_ACTIVE")
    r42_txt = read_text_safe(out / "common/units/KR_regimental_support_042.txt")
    if "kr042_attached_heavy_armor =" not in r42_txt or "kr042_attached_superheavy_armor =" not in r42_txt:
        errors.append("STANDALONE_MISSING_ATTACHED_HEAVY_SUPPORT_UNITS")
    line_hv_pat = re.compile(r"\btrm_(?:guards_|ss_)?(?:super)?heavy(?:_cs|_amphibious)?_armor\b")
    for sub in ("common/scripted_effects", "common/ai_templates", "history/units"):
        d = out / sub
        if not d.is_dir():
            continue
        for fp in sorted(d.glob("*.txt")):
            ftxt = read_text_safe(fp)
            if not line_hv_pat.search(ftxt):
                continue
            for rm in re.finditer(r"\bregiments\s*=\s*\{", ftxt):
                rblk = ftxt[rm.start() : _find_balanced_end(ftxt, ftxt.index("{", rm.start()))]
                if line_hv_pat.search(rblk):
                    errors.append(f"STANDALONE_HEAVY_ARMOR_IN_REGIMENTS: {sub}/{fp.name}")
                    break
    checked_flds = {
        "kr096_armour_eng_folder",
        "kr096_armour_fra_folder",
        "kr096_tank_parts_folder",
        "kr355_austrian_armour_folder",
        "kr383_ita_armor_folder",
        "kr383_sri_armor_folder",
        "kr383_sic_armor_folder",
    }
    fld_pts: dict[str, list[tuple[str, float, float, bool]]] = {f: [] for f in checked_flds}
    bk_roots_check: dict[str, set[str]] = {}
    bk_targets_check: dict[str, set[str]] = {}
    for tf in sorted((out / "common/technologies").glob("*.txt")):
        raw = "\n".join(re.sub(r"#.*", "", l) for l in read_text_safe(tf).splitlines())
        at_v = {m.group(1): float(m.group(2)) for m in re.finditer(r"^\s*(@[A-Za-z0-9_]+)\s*=\s*(-?[0-9.]+)", raw, re.M)}
        is_bk = tf.name.startswith("bicekr_")
        for tm_m in re.finditer(r"(?m)^\t([A-Za-z0-9_]+)\s*=\s*\{", raw):
            tid = tm_m.group(1)
            blk = raw[tm_m.start() : _find_balanced_end(raw, raw.index("{", tm_m.start()))]
            if re.search(r"\ballow\s*=\s*\{\s*always\s*=\s*no\s*\}", blk):
                continue
            leads = re.findall(r"\bleads_to_tech\s*=\s*([A-Za-z0-9_]+)", blk) if is_bk else []
            for fm in re.finditer(
                r"folder\s*=\s*\{\s*name\s*=\s*([A-Za-z0-9_]+)\s+position\s*=\s*\{\s*x\s*=\s*(@?[A-Za-z0-9_.-]+)\s+y\s*=\s*(@?[A-Za-z0-9_.-]+)",
                blk,
                re.S,
            ):
                fld, xs, ys = fm.group(1), fm.group(2), fm.group(3)
                if is_bk:
                    bk_roots_check.setdefault(fld, set()).add(tid)
                    bk_targets_check.setdefault(fld, set()).update(leads)
                if fld in fld_pts:
                    xv = at_v.get(xs) if xs.startswith("@") else float(xs)
                    yv = at_v.get(ys) if ys.startswith("@") else float(ys)
                    if xv is not None and yv is not None:
                        fld_pts[fld].append((tid, xv, yv, is_bk))
    for fld, pts in fld_pts.items():
        b_pts = [p for p in pts if p[3]]
        o_pts = [p for p in pts if not p[3]]
        if not b_pts:
            errors.append(f"STANDALONE_NO_BICEKR_TECHS_IN_FOLDER: {fld}")
        for bt, bx, by, _ in b_pts:
            for ot, ox, oy, _ in o_pts:
                if abs(bx - ox) < 2.0 and abs(by - oy) < 2.0:
                    errors.append(f"STANDALONE_TECH_OVERLAP: {fld} {bt}({bx},{by}) vs {ot}({ox},{oy})")
    # Verify 100% of BICE-KR root techs have matching `<root>_tree` gridboxtype in countrytechtreeview.gui!
    for fld, tids in bk_roots_check.items():
        for rtid in sorted(tids - bk_targets_check.get(fld, set())):
            if f'"{rtid}_tree"' not in ctv_gui:
                errors.append(f"STANDALONE_MISSING_TECH_GRIDBOX: {fld}/{rtid}_tree")

    # 9e. Verify GER active Hochseeflotte, major shipbuilding/carrier revival, and 7-role air production mix
    inv_txt = read_text_safe(out / "common/ai_strategy/zz_bicekr_post_france_britain_invasion.txt")
    if "bicekr_ger_hochseeflotte_active_war" not in inv_txt or "bicekr_eng_preemptive_invade_ireland" not in inv_txt:
        errors.append("STANDALONE_MISSING_HOCHSEEFLOTTE_OR_IRE_INVASION_AI")
    for req_na in (
        "common/ai_areas/zz_bicekr_naval_areas.txt",
        "common/ai_strategy/zz_bicekr_major_shipbuilding.txt",
        "common/ai_equipment/zz_bicekr_major_naval_blueprints.txt",
        "common/ai_strategy/zz_bicekr_air_mix.txt",
    ):
        if not (out / req_na).is_file():
            errors.append(f"STANDALONE_MISSING_NAVAL_AIR_FILE: {req_na}")
    p396_txt = read_text_safe(out / "common/ai_strategy/KR_ai_shipyard_policy_396.txt")
    if "type = build_ship id = carrier value = -30" in p396_txt:
        errors.append("STANDALONE_GER_CARRIER_PENALTY_REMAINS")
    a455_v2 = read_text_safe(out / "common/scripted_effects/KR_air_production_455.txt")
    for tok_req in ("kr455_quota_mr", "nav_bomber_equipment", "cv_fighter_equipment", "cv_nav_bomber_equipment"):
        if tok_req not in a455_v2:
            errors.append(f"STANDALONE_AIR_455_MISSING_ROLE: {tok_req}")

    # 9f. Verify MP-safe Off-Player Theater Dice-Roll Fast-Simulation files are present
    for req_sim in (
        "common/game_rules/bicekr_offplayer_sim_rules.txt",
        "common/dynamic_modifiers/bicekr_offplayer_sim_modifiers.txt",
        "common/scripted_triggers/bicekr_offplayer_sim_triggers.txt",
        "common/scripted_effects/bicekr_offplayer_sim_effects.txt",
        "common/ai_strategy/bicekr_offplayer_sim_ai.txt",
        "common/on_actions/bicekr_offplayer_sim_on_actions.txt",
        "localisation/english/bicekr_offplayer_sim_l_english.yml",
        "localisation/simp_chinese/bicekr_offplayer_sim_l_simp_chinese.yml",
    ):
        if not (out / req_sim).is_file():
            errors.append(f"STANDALONE_MISSING_OFFPLAYER_SIM_FILE: {req_sim}")

    # 10. Brace balance gate on all key script folders (including game_rules, technologies, units, scripted_localisation, ai_areas, ai_equipment, wrapped add_tech_bonus & ai_strategy files!)
    for sub in ("common/game_rules", "common/national_focus", "common/ideas", "common/scripted_effects", "common/scripted_triggers", "common/scripted_guis", "common/scripted_localisation", "common/on_actions", "common/dynamic_modifiers", "common/ai_strategy", "common/ai_templates", "common/ai_equipment", "common/ai_areas", "common/technologies", "common/units", "events"):
        d = out / sub
        if not d.is_dir():
            continue
        for fp in d.glob("*.txt"):
            if fp.name == "_ai_scripted_gui.txt":
                continue
            clean = "\n".join(re.sub(r"#.*", "", l) for l in read_text_safe(fp).splitlines())
            clean = re.sub(r'"[^"]*"', '""', clean)
            if clean.count("{") != clean.count("}"):
                errors.append(f"STANDALONE_BRACE_MISMATCH: {sub}/{fp.name} ({clean.count('{')} vs {clean.count('}')})")

    return errors


def main() -> None:
    ap = argparse.ArgumentParser(description="Build BICE-KR Standalone Single-Mod Package (Route A).")
    ap.add_argument("--base", type=Path, default=DEFAULT_BASE, help="Read-only kr_blackice current_mod base.")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output directory for standalone mod.")
    ap.add_argument("--version", type=str, default="0.5.0", help="Standalone release version.")
    ap.add_argument("--name", type=str, default="BICE-KR Standalone (v0.5.0)", help="Mod display name.")
    ap.add_argument("--install-launcher-mod", action="store_true", help="Write bice_kr_standalone.mod to HOI4 mod dir.")
    args = ap.parse_args()

    repo = get_repo_root()
    if not args.base.is_dir():
        raise FileNotFoundError(f"Standalone base not found: {args.base}")

    print(f"[1/6] Mirroring read-only base -> {args.out} ...")
    copied_base, skipped_base = mirror_base_to_out(args.base, args.out)
    print(f"      base files copied={copied_base}, unchanged_skipped={skipped_base}")

    print("[2/6] Overlaying BICE-KR content ...")
    copied_ov = overlay_bicekr(repo, args.out)
    print(f"      BICE-KR files overlaid={copied_ov}")

    print("[3/6] Applying standalone Route A adaptations (day-scale focus, zero duplicate helpers) ...")
    st = adapt_standalone_austria_and_defines(args.out)
    print(f"      {st}")

    print("[4/6] Patching 59 tank gun ammo slots into 00_tank_modules.txt ...")
    n_ammo = patch_gun_ammo_slots(
        args.out / "common/units/equipment/modules/00_tank_modules.txt",
        repo / "adaptation/gun_ammo_slot_patches.json",
    )
    print(f"      newly patched gun ammo slots={n_ammo}")

    print("[5/8] Bundling missing KR textures & replacing ALL generic/missing focus & national spirit icons ...")
    bg, bi = bundle_missing_kr_sprites(args.out)
    ff, fr, inf, ir = replace_generic_icons_in_standalone(args.out)
    print(f"      bundled missing KR textures: goals={bg}, ideas={bi}")
    print(f"      focus icons replaced: {fr} across {ff} files; spirit/dm icons fixed: {ir} across {inf} files")

    print("[6/8] Applying gameplay balance patches (GER Tarnow-Baade, Nanjing -> urban, RUS/JAP/Front/Air/FRA-Armor AI) ...")
    tb_stats = patch_ger_tarnow_baade(args.out)
    nj_ok = patch_nanjing_terrain(args.out)
    rus_stats = patch_rus_army_and_armor(args.out)
    jap_stats = patch_jap_ally_and_china_ai(args.out)
    disc_stats = patch_ai_offensive_discipline(args.out)
    air_stats = patch_eng_fra_air_quality(args.out)
    fra_arm_stats = patch_fra_armor_quality(args.out)
    hc_stats = patch_post_france_homecoming_and_escort(args.out)
    gea_nav_stats = patch_gea_ostasiatische_navy(args.out)
    pw_stats = patch_prewar_civil_wars_and_eastasia_balance(args.out)
    print(f"      Tarnow-Baade: {tb_stats}; Nanjing 11913 -> urban: {nj_ok}")
    print(f"      GEA Ostasienflotte navy: {gea_nav_stats}")
    print(f"      Pre-war civil wars (ITA/SPA/ACW+CAN) & East Asia (FNG+JAP) balance: {pw_stats}")
    print(f"      RUS army & armor buildup: {rus_stats}")
    print(f"      JAP ally-front, China & GEA/DEI landings: {jap_stats}")
    print(f"      AI offensive discipline & equipment brake: {disc_stats}")
    print(f"      ENG/FRA air quality rebalance: {air_stats}")
    print(f"      FRA/ENG armor division & gun breakthrough upgrade: {fra_arm_stats}")
    print(f"      Sealion surge, CAN escort & KR Homecoming/Entente-vs-GER: {hc_stats}")

    print("[6.5/8] Wiring 4-nation KR armor/ammo folders & all 84 BICE-KR HTD/HSD auto-unlocks ...")
    wire_stats = wire_bicekr_standalone_equipment(args.out)
    print(f"      BICE-KR Standalone Equipment Wiring: {wire_stats}")

    print("[7/8] Porting & compiling BICE TEST (12.11.0) Scripted Research Queue & Research Centres ...")
    port_country_references(args.out)
    rq_stats = port_bice1211_research_queue(args.out)
    patch_runtime(args.out, _find_balanced_end)
    print(f"      BICE 12.11 Research Queue compiled: {rq_stats}")

    print("[8/8] Emitting descriptor.mod & running Standalone Integrity Audit ...")
    lmod = emit_standalone_descriptor(args.base, args.out, args.version, args.name, args.install_launcher_mod)
    if lmod:
        print(f"      launcher descriptor written: {lmod}")

    errors = audit_standalone(args.out)
    print(f"=== STANDALONE AUDIT: error_count = {len(errors)} ===")
    for e in errors[:30]:
        print("  ERROR:", e)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
