# -*- coding: utf-8 -*-
"""
Germany Tarnow-Baade Plan Balance Patcher (for BICE-KR Standalone)

Addresses two gameplay balance issues:
  1. Tarnow-Baade Plan was too strong (-25% consumer goods, +30% civ/power/infra/rail build speed),
     allowing Germany to finish Black Monday by late 1937.
     -> Nerfed to -12% consumer goods and +15% civ/power/infra/rail build speed (keeping the
        military factory efficiency tradeoffs intact).
  2. After meeting Black Monday construction targets (`kr115_construction_complete`), Germany enters
     a 180-day (6-month) output retooling/recovery period (`kr115_tail: 0..180`). Previously,
     `kr115_tarnow_baade` stayed active for the entire 6-month retooling period even though the
     Black Monday consumer goods penalty had already dropped to 0%, effectively granting a free
     extra consumer goods reduction!
     -> Now `kr115_tarnow_baade` is immediately deactivated and removed as soon as
        `kr115_construction_complete` is reached (via both dynamic_modifier `remove_trigger` and
        explicit `remove_dynamic_modifier` in `kr115_refresh_crisis` / `kr115_daily`), and
        Chinese/English tooltips are updated to match.
"""

from __future__ import annotations

import re
from pathlib import Path

from env_paths import read_text_safe, write_txt_lf


NEW_TARNOW_BAADE_DM = """kr115_tarnow_baade = {
icon = GFX_idea_great_depression_recovery_2
enable = { NOT = { has_country_flag = kr115_construction_complete } NOT = { has_country_flag = kr115_full_recovery } }
remove_trigger = { OR = { has_country_flag = kr115_construction_complete has_country_flag = kr115_full_recovery } }
consumer_goods_factor = -0.12
production_speed_industrial_complex_factor = 0.15
production_speed_power_plant_factor = 0.15
production_speed_infrastructure_factor = 0.15
production_speed_rail_way_factor = 0.15
production_factory_max_efficiency_factor = -0.30
production_factory_efficiency_gain_factor = -0.45
line_change_production_efficiency_factor = -0.30
}"""


def patch_ger_tarnow_baade(out: Path) -> dict[str, int]:
    stats = {"dm_patched": 0, "effect_patched": 0, "loc_patched": 0}

    # 1. Patch common/dynamic_modifiers/KR_GER_crisis_115.txt
    dm_path = out / "common/dynamic_modifiers/KR_GER_crisis_115.txt"
    if dm_path.is_file():
        txt = read_text_safe(dm_path)
        new_txt, n = re.subn(
            r"kr115_tarnow_baade\s*=\s*\{[^}]*\}",
            NEW_TARNOW_BAADE_DM,
            txt,
            count=1,
            flags=re.S,
        )
        if n:
            write_txt_lf(dm_path, new_txt)
            stats["dm_patched"] = n

    # 2. Patch common/scripted_effects/KR_GER_crisis_115.txt:
    #    - Immediately remove kr115_tarnow_baade when kr115_construction_complete is set (entering 6-month retooling period)
    #    - Also guard in kr115_refresh_crisis & kr115_daily so existing saves immediately drop it on kr115_construction_complete
    eff_path = out / "common/scripted_effects/KR_GER_crisis_115.txt"
    if eff_path.is_file():
        txt = read_text_safe(eff_path)
        patched = 0

        old_complete = "if = { limit = { NOT = { has_country_flag = kr115_construction_complete } } set_country_flag = kr115_construction_complete country_event = { id = kr115_germany.2 } }"
        new_complete = (
            "if = { limit = { NOT = { has_country_flag = kr115_construction_complete } } "
            "set_country_flag = kr115_construction_complete "
            "if = { limit = { has_dynamic_modifier = { modifier = kr115_tarnow_baade } } remove_dynamic_modifier = { modifier = kr115_tarnow_baade } } "
            "country_event = { id = kr115_germany.2 } }"
        )
        if old_complete in txt:
            txt = txt.replace(old_complete, new_complete, 1)
            patched += 1

        old_keep = "if = { limit = { has_country_flag = kr115_construction_complete } set_variable = { kr115_fraction = 1 } }"
        new_keep = (
            "if = { limit = { has_country_flag = kr115_construction_complete } "
            "set_variable = { kr115_fraction = 1 } "
            "if = { limit = { has_dynamic_modifier = { modifier = kr115_tarnow_baade } } remove_dynamic_modifier = { modifier = kr115_tarnow_baade } } }"
        )
        if old_keep in txt:
            txt = txt.replace(old_keep, new_keep, 1)
            patched += 1

        if patched:
            write_txt_lf(eff_path, txt)
            stats["effect_patched"] = patched

    # 3. Update Chinese & English tooltip descriptions for kr115_tarnow_baade_preview_tt
    loc_updates = [
        (
            out / "localisation/simp_chinese/KR_GER_115_l_simp_chinese.yml",
            'kr115_tarnow_baade_preview_tt:0 "获得§Y塔尔诺—巴德规划局§!修正，直至黑色星期一完全消除。"',
            'kr115_tarnow_baade_preview_tt:0 "获得§Y塔尔诺—巴德规划局§!修正（生活消费品-12%、民用/电站/基建/铁路建造+15%），在完成黑一建设目标进入半年重整期后即自动失效。"',
        ),
        (
            out / "localisation/english/KR_GER_115_l_english.yml",
            'kr115_tarnow_baade_preview_tt:0 "Gains the §YTarnow–Baade Planning Office§! modifier until Black Monday fully ends."',
            'kr115_tarnow_baade_preview_tt:0 "Gains the §YTarnow–Baade Planning Office§! modifier (-12% Consumer Goods, +15% Civ/Power/Infra/Rail speed) until construction targets are met and the 6-month retooling period begins."',
        ),
    ]
    for lp, old_s, new_s in loc_updates:
        if lp.is_file():
            raw = lp.read_bytes()
            has_bom = raw.startswith(b"\xef\xbb\xbf")
            t = raw.decode("utf-8-sig", errors="replace")
            if old_s in t:
                t = t.replace(old_s, new_s, 1)
                data = (b"\xef\xbb\xbf" if has_bom else b"") + t.replace("\r\n", "\n").encode("utf-8")
                lp.write_bytes(data)
                stats["loc_patched"] += 1

    return stats


def patch_nanjing_terrain(out: Path) -> bool:
    """Downgrade Nanjing (province 11913) terrain from `capital` (大都会) to `urban` (城镇) in map/definition.csv."""
    def_path = out / "map/definition.csv"
    if not def_path.is_file():
        return False
    txt = read_text_safe(def_path)
    new_txt, n = re.subn(
        r"(?m)^(11913;[^;]+;[^;]+;[^;]+;land;[^;]+;)capital(;.*)$",
        r"\1urban\2",
        txt,
        count=1,
    )
    if n:
        write_txt_lf(def_path, new_txt)
        return True
    return False

