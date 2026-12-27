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


def patch_rus_army_and_armor(out: Path) -> dict[str, int]:
    """
    Fix Russia's failure to finish spawning up to its EXISTING division/armor cap (300 / 36)
    by war outbreak (1940.12) — WITHOUT modifying Russia's upper division or armor caps:
      1. Exempt `RUS` from the premature Western-WW2 spawn freeze in `kr744_post_war_cutoff_reached`
         (`KR_sparse_reserves_381.txt`) while `RUS` is NOT yet at war with `GER` (in live `game.log`,
         FRA declaring war on GER on 1940.08.01 froze RUS spawning 4 months before RUS entered war!).
      2. Accelerate RUS sparse-reserve schedule (`kr381_deadline_month`: 34 [1940.11] -> 27 [1940.04])
         in `KR_sparse_reserves_380.txt` so RUS fills its existing 300 cap (264 inf + 36 armor) well
         ahead of 1940.12 and has time to reinforce equipment & deploy to the front.
      3. Unblock `kr771_rus_hold_expansion` freeze (`KR_partners_659.txt`), which zeroed
         `kr381_armor_credit` on 1940.01.01 and froze RUS armor at 22/36, and allow RUS medium
         armor conversion from 1938.6.1 (`KR_formations_658.txt`).
      4. Keep RUS infantry/artillery production active during tank refit (`KR_RUS_production_330.txt`),
         boost medium tank production priority (36 -> 85) so armor spawns don't fail, and remove the
         `kr330_war_formed` training halt in `KR_recruitment_340.txt`.
      5. Fix broken negative `assembly_production@tank_production > N` triggers in
         `KR_major_air_armour_350.txt` and `KR_tracked_ai_356.txt` -> real positive `tank_assembly > M`.
    """
    stats = {
        "kr744_cutoff_fixed": 0,
        "partners_fixed": 0,
        "reserves_deadline_fixed": 0,
        "formations_date_fixed": 0,
        "rus_prod_fixed": 0,
        "neg_tasm_fixed": 0,
        "recruit_fixed": 0,
    }

    # 1. KR_sparse_reserves_381.txt: don't cut off RUS pre-war spawning when FRA attacks GER before RUS enters war
    p_381 = out / "common/scripted_triggers/KR_sparse_reserves_381.txt"
    if p_381.is_file():
        txt = read_text_safe(p_381)
        old_cut = (
            "kr744_post_war_cutoff_reached = {\n"
            " OR = {\n"
            "  has_global_flag = kr744_ww2_started\n"
            "  has_global_flag = second_weltkrieg_has_started\n"
            "  FRA = { has_war_with = GER }\n"
            "  GER = { has_war_with = ENG }\n"
            "  GER = { has_war_with = RUS }"
        )
        new_cut = (
            "kr744_post_war_cutoff_reached = {\n"
            " OR = {\n"
            "  AND = {\n"
            "   NOT = { tag = RUS }\n"
            "   OR = {\n"
            "    has_global_flag = kr744_ww2_started\n"
            "    has_global_flag = second_weltkrieg_has_started\n"
            "    FRA = { has_war_with = GER }\n"
            "    GER = { has_war_with = ENG }\n"
            "   }\n"
            "  }\n"
            "  GER = { has_war_with = RUS }"
        )
        if old_cut in txt:
            write_txt_lf(p_381, txt.replace(old_cut, new_cut, 1))
            stats["kr744_cutoff_fixed"] = 1

    # 2. KR_partners_659.txt: unblock kr771_rus_hold_expansion armor freeze
    p_part = out / "common/scripted_triggers/KR_partners_659.txt"
    if p_part.is_file():
        txt = read_text_safe(p_part)
        new_hold = (
            "kr771_rus_hold_expansion = {\n"
            " tag = RUS is_ai = yes has_capitulated = no\n"
            " NOT = { has_country_flag = ui_ai_army_production_lock }\n"
            " check_variable = { num_equipment@trm_medium_tank_chassis < 40 }\n"
            " check_variable = { num_equipment@trm_cavalry_tank_chassis < 40 }\n"
            "}"
        )
        new_txt, n = re.subn(r"kr771_rus_hold_expansion\s*=\s*\{.*?^\}", new_hold, txt, count=1, flags=re.S | re.M)
        if n:
            write_txt_lf(p_part, new_txt)
            stats["partners_fixed"] = n

    # 3. KR_sparse_reserves_380.txt: deadline_month 34 (1940.11) -> 27 (1940.04); KEEP 300/36 caps untouched!
    p_sr = out / "common/scripted_effects/KR_sparse_reserves_380.txt"
    if p_sr.is_file():
        txt = read_text_safe(p_sr)
        old_dl = "else_if = { limit = { tag = RUS } set_temp_variable = { kr381_deadline_month = 34 } }"
        new_dl = "else_if = { limit = { tag = RUS } set_temp_variable = { kr381_deadline_month = 27 } }"
        if old_dl in txt:
            write_txt_lf(p_sr, txt.replace(old_dl, new_dl, 1))
            stats["reserves_deadline_fixed"] = 1

    # 4. KR_formations_658.txt: allow RUS medium armor conversion from 1938.6.1; KEEP 0.12/36 cap untouched!
    p_fm = out / "common/scripted_effects/KR_formations_658.txt"
    if p_fm.is_file():
        txt = read_text_safe(p_fm)
        old_dt = "OR = { NOT = { tag = RUS } date > 1939.12.31 }"
        new_dt = "OR = { NOT = { tag = RUS } date > 1938.6.1 }"
        if old_dt in txt:
            write_txt_lf(p_fm, txt.replace(old_dt, new_dt, 1))
            stats["formations_date_fixed"] = 1

    # 5a. KR_RUS_production_330.txt: don't halt rifle/arty prod during tank refit, boost medium tank weight
    p_rp = out / "common/ai_strategy/KR_RUS_production_330.txt"
    if p_rp.is_file():
        txt = read_text_safe(p_rp)
        txt = txt.replace("kr771_rus_refitting = no ", "")
        txt = txt.replace("id = trm_medium_tank_chassis value = 36", "id = trm_medium_tank_chassis value = 85")
        write_txt_lf(p_rp, txt)
        stats["rus_prod_fixed"] = 1

    # 5b. KR_recruitment_340.txt: don't cut off RUS infantry demand after kr330_war_formed
    p_rc = out / "common/scripted_effects/KR_recruitment_340.txt"
    if p_rc.is_file():
        txt = read_text_safe(p_rc)
        old_line = "NOT = { AND = { tag = RUS has_country_flag = kr330_war_formed } }"
        if old_line in txt:
            write_txt_lf(p_rc, txt.replace(old_line, ""))
            stats["recruit_fixed"] = 1

    # 6. Fix negative `assembly_production@tank_production > N` bugs in KR_major_air_armour_350 & KR_tracked_ai_356
    tasm_map = {
        "check_variable = { assembly_production@tank_production > 11 }": "tank_assembly > 1",
        "check_variable = { assembly_production@tank_production > 15 }": "tank_assembly > 2",
        "check_variable = { assembly_production@tank_production > 23 }": "tank_assembly > 3",
        "check_variable = { assembly_production@tank_production > 31 }": "tank_assembly > 5",
        "check_variable = { assembly_production@tank_production > 35 }": "tank_assembly > 5",
        "check_variable = { assembly_production@tank_production > 47 }": "tank_assembly > 7",
        "check_variable = { assembly_production@tank_production > 71 }": "tank_assembly > 10",
    }
    for rel in ("common/ai_strategy/KR_major_air_armour_350.txt", "common/ai_strategy/KR_tracked_ai_356.txt"):
        fp = out / rel
        if fp.is_file():
            txt = read_text_safe(fp)
            hits = 0
            for old_s, new_s in tasm_map.items():
                if old_s in txt:
                    hits += txt.count(old_s)
                    txt = txt.replace(old_s, new_s)
            if hits:
                write_txt_lf(fp, txt)
                stats["neg_tasm_fixed"] += hits

    return stats


def patch_jap_ally_and_china_ai(out: Path) -> dict[str, int]:
    """
    Fix Japan's low willingness to fight on allied territory (FNG/MAN/SIA/etc.) and low willingness
    to launch naval invasions against China:
      1. In `KR_eastasia_703_JAP.txt`, remove Chinese tags, global `state_trigger = { always = yes }`
         (-100), and `naval_invasion_focus = -25` from `JAP_no_naval_invasion`, and relax
         `JAP_do_not_naval_invade_these_state` (-100 -> -10) so China landings are no longer hard-blocked.
      2. Emit `common/ai_strategy/zz_bicekr_jap_eastasia_ai.txt`:
         - Counter-overrides `_ai_DEFAULT_strategies.txt`'s global `dont_defend_ally_borders = 2000`
           with `dont_defend_ally_borders = -2000` + `force_defend_ally_borders = 500` for all
           Co-Prosperity / Asian allies whenever allied with JAP.
         - Drives active Japanese amphibious landings against Chinese coastal enemies (`invade = 300`,
           `invasion_unit_request = 45`, `naval_invasion_focus = 60`, coastal landing hubs).
    """
    stats = {
        "jap_blockers_cleaned": 0,
        "jap_strategy_written": 0,
        "jap_landing_script_written": 0,
    }

    jap_path = out / "common/ai_strategy/KR_eastasia_703_JAP.txt"
    if jap_path.is_file():
        txt = read_text_safe(jap_path)
        m = re.search(r"(?m)^JAP_no_naval_invasion\s*=\s*\{", txt)
        if m:
            o = txt.index("{", m.start())
            d = 0
            end = len(txt)
            for j in range(o, len(txt)):
                if txt[j] == "{":
                    d += 1
                elif txt[j] == "}":
                    d -= 1
                    if d == 0:
                        end = j + 1
                        break
            cleaned_blk = """JAP_no_naval_invasion = {
	allowed = { original_tag = JAP }
	enable = {
		NOT = { has_war_with = GEA }
		NOT = { has_war_with = DEI }
		NOT = { has_war_with = INS }
		NOT = { has_war_with = GER }
		NOT = { has_completed_focus = JAP_claim_colonies }
	}
	abort_when_not_enabled = yes

	ai_strategy = { type = invade id = USA value = -1000 }
	ai_strategy = { type = invade id = AST value = -1000 }
	ai_strategy = { type = invade id = HAW value = -1000 }
	ai_strategy = { type = invade id = RAJ value = -1000 }
}"""
            txt = txt[: m.start()] + cleaned_blk + txt[end:]
            stats["jap_blockers_cleaned"] += 1

        # Relax JAP_do_not_naval_invade_these_state (-100 -> -10) so coastal landings remain viable
        m2 = re.search(r"(?m)^JAP_do_not_naval_invade_these_state\s*=\s*\{", txt)
        if m2:
            o = txt.index("{", m2.start())
            d = 0
            end = len(txt)
            for j in range(o, len(txt)):
                if txt[j] == "{":
                    d += 1
                elif txt[j] == "}":
                    d -= 1
                    if d == 0:
                        end = j + 1
                        break
            blk2 = txt[m2.start() : end].replace("value = -100", "value = -10")
            txt = txt[: m2.start()] + blk2 + txt[end:]
            stats["jap_blockers_cleaned"] += 1

        # Remove hard -1000 invade bans on GEA/GER/DEI inside JAP_only_naval_invade_these_states
        m3 = re.search(r"(?m)^JAP_only_naval_invade_these_states\s*=\s*\{", txt)
        if m3:
            o = txt.index("{", m3.start())
            d = 0
            end = len(txt)
            for j in range(o, len(txt)):
                if txt[j] == "{":
                    d += 1
                elif txt[j] == "}":
                    d -= 1
                    if d == 0:
                        end = j + 1
                        break
            blk3 = txt[m3.start() : end]
            blk3_new = re.sub(
                r"\s*ai_strategy\s*=\s*\{\s*type\s*=\s*invade\s*id\s*=\s*(?:GEA|GER|DEI)\s*value\s*=\s*-1000\s*\}",
                "",
                blk3,
            )
            if blk3_new != blk3:
                txt = txt[: m3.start()] + blk3_new + txt[end:]
                stats["jap_blockers_cleaned"] += 1

        # Prevent JAP_only_naval_invade_china_once from blocking GEA/DEI/INS/GER landings once Nanjing falls
        m4 = re.search(r"(?m)^JAP_only_naval_invade_china_once\s*=\s*\{", txt)
        if m4:
            o = txt.index("{", m4.start())
            d = 0
            end = len(txt)
            for j in range(o, len(txt)):
                if txt[j] == "{":
                    d += 1
                elif txt[j] == "}":
                    d -= 1
                    if d == 0:
                        end = j + 1
                        break
            blk4 = txt[m4.start() : end]
            old_en = "\tenable = {\n\t\thas_tech = mtg_landing_craft"
            new_en = (
                "\tenable = {\n"
                "\t\tNOT = { has_war_with = GEA }\n"
                "\t\tNOT = { has_war_with = DEI }\n"
                "\t\tNOT = { has_war_with = INS }\n"
                "\t\tNOT = { has_war_with = GER }\n"
                "\t\thas_tech = mtg_landing_craft"
            )
            if old_en in blk4:
                txt = txt[: m4.start()] + blk4.replace(old_en, new_en, 1) + txt[end:]
                stats["jap_blockers_cleaned"] += 1

        write_txt_lf(jap_path, txt)

    # Emit zz_bicekr_jap_eastasia_ai.txt (uses verified KR tags & states)
    ally_tags = ["FNG", "MAN", "SIA", "KOR", "ANQ", "SHD", "LEP", "GXC", "YUN", "SZC", "SHX", "QIE", "CHI", "MON", "INC", "PHI", "INS"]
    china_enemies = ["CHI", "QIE", "LEP", "ANQ", "GXC", "YUN", "SHD", "SHX", "SZC", "HNN", "FNG", "LEC"]

    lines = [
        "# BICE-KR Standalone: Japan Ally-Territory Combat & China Naval Invasion AI",
    ]
    # 1. Per-ally force_defend_ally_borders + counter-override for _ai_DEFAULT_strategies dont_defend_ally_borders
    for atag in ally_tags:
        lines.append(
            f"bicekr_jap_defend_ally_{atag.lower()} = {{\n"
            f"\tallowed = {{ original_tag = JAP }}\n"
            f"\tenable = {{\n"
            f"\t\tis_ai = yes\n"
            f"\t\thas_capitulated = no\n"
            f"\t\t{atag} = {{ exists = yes is_ally_with = JAP }}\n"
            f"\t\tOR = {{ has_war = yes {atag} = {{ has_war = yes }} }}\n"
            f"\t}}\n"
            f"\tabort_when_not_enabled = yes\n"
            f"\tai_strategy = {{ type = dont_defend_ally_borders id = \"{atag}\" value = -2000 }}\n"
            f"\tai_strategy = {{ type = force_defend_ally_borders id = \"{atag}\" value = 500 }}\n"
            f"\tai_strategy = {{ type = support id = \"{atag}\" value = 200 }}\n"
            f"}}\n"
        )

    # 2. Global China amphibious focus + coastal landing hubs when at war with any Chinese tag
    lines.append(
        "bicekr_jap_china_amphibious_focus = {\n"
        "\tallowed = { original_tag = JAP }\n"
        "\tenable = {\n"
        "\t\tis_ai = yes\n"
        "\t\thas_capitulated = no\n"
        "\t\tany_enemy_country = { OR = { is_chinese_tag = yes original_tag = LEC } }\n"
        "\t}\n"
        "\tabort_when_not_enabled = yes\n"
        "\tai_strategy = { type = naval_invasion_focus value = 60 }\n"
        "\tai_strategy = { type = area_priority id = asia value = 250 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 613 value = 40 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 743 value = 40 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 597 value = 35 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 596 value = 30 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 595 value = 30 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 592 value = 35 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 608 value = 35 }\n"
        "}\n"
    )

    # 3. Per-Chinese-enemy invade + invasion_unit_request + front_unit_request
    for ctag in china_enemies:
        lines.append(
            f"bicekr_jap_invade_{ctag.lower()} = {{\n"
            f"\tallowed = {{ original_tag = JAP }}\n"
            f"\tenable = {{\n"
            f"\t\tis_ai = yes\n"
            f"\t\thas_capitulated = no\n"
            f"\t\thas_war_with = {ctag}\n"
            f"\t\t{ctag} = {{ exists = yes has_capitulated = no }}\n"
            f"\t}}\n"
            f"\tabort_when_not_enabled = yes\n"
            f"\tai_strategy = {{ type = invade id = \"{ctag}\" value = 300 }}\n"
            f"\tai_strategy = {{ type = invasion_unit_request tag = {ctag} value = 45 }}\n"
            f"\tai_strategy = {{ type = front_unit_request tag = {ctag} value = 120 }}\n"
            f"}}\n"
        )

    # 4. German-Japanese War: Southern Operation naval dominance & invasions against GEA (German East Asia)
    lines.append(
        "bicekr_jap_southern_operation_gea = {\n"
        "\tallowed = { original_tag = JAP }\n"
        "\tenable = {\n"
        "\t\tis_ai = yes\n"
        "\t\thas_capitulated = no\n"
        "\t\thas_war_with = GEA\n"
        "\t\tGEA = { exists = yes has_capitulated = no }\n"
        "\t}\n"
        "\tabort_when_not_enabled = yes\n"
        "\tai_strategy = { type = invade id = \"GEA\" value = 1200 }\n"
        "\tai_strategy = { type = invasion_unit_request tag = GEA value = 80 }\n"
        "\tai_strategy = { type = front_unit_request tag = GEA value = 160 }\n"
        "\tai_strategy = { type = naval_invasion_focus value = 180 }\n"
        "\tai_strategy = { type = naval_invasion_dominance_weight value = 100 }\n"
        "\tai_strategy = { type = area_priority id = south_east_asia value = 350 }\n"
        "\tai_strategy = { type = area_priority id = indochina value = 300 }\n"
        "\tai_strategy = { type = area_priority id = malay value = 350 }\n"
        "\tai_strategy = { type = area_priority id = navy_borneo value = 200 }\n"
        "\tai_strategy = { type = naval_dominance id = 75 value = 450 }\n"
        "\tai_strategy = { type = naval_invasion_support_priority id = 75 value = 450 }\n"
        "\tai_strategy = { type = naval_dominance id = 73 value = 350 }\n"
        "\tai_strategy = { type = naval_invasion_support_priority id = 73 value = 350 }\n"
        "\tai_strategy = { type = naval_dominance id = 72 value = 500 }\n"
        "\tai_strategy = { type = naval_invasion_support_priority id = 72 value = 500 }\n"
        "\tai_strategy = { type = naval_dominance id = 78 value = 250 }\n"
        "\tai_strategy = { type = naval_invasion_support_priority id = 78 value = 250 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 963 value = 65 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 846 value = 55 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 336 value = 70 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 286 value = 55 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 827 value = 45 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 671 value = 45 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 333 value = 45 }\n"
        "\tai_strategy = { type = invasion_unit_request state = 744 value = 40 }\n"
        "}\n"
    )

    # 5. German-Japanese War: Southern Operation naval dominance & invasions against DEI & hostile INS
    for itag in ("DEI", "INS"):
        lines.append(
            f"bicekr_jap_southern_operation_{itag.lower()} = {{\n"
            f"\tallowed = {{ original_tag = JAP }}\n"
            f"\tenable = {{\n"
            f"\t\tis_ai = yes\n"
            f"\t\thas_capitulated = no\n"
            f"\t\thas_war_with = {itag}\n"
            f"\t\t{itag} = {{ exists = yes has_capitulated = no }}\n"
            f"\t}}\n"
            f"\tabort_when_not_enabled = yes\n"
            f"\tai_strategy = {{ type = invade id = \"{itag}\" value = 1200 }}\n"
            f"\tai_strategy = {{ type = invasion_unit_request tag = {itag} value = 80 }}\n"
            f"\tai_strategy = {{ type = front_unit_request tag = {itag} value = 150 }}\n"
            f"\tai_strategy = {{ type = naval_invasion_focus value = 180 }}\n"
            f"\tai_strategy = {{ type = naval_invasion_dominance_weight value = 100 }}\n"
            f"\tai_strategy = {{ type = area_priority id = south_west_indonesia value = 350 }}\n"
            f"\tai_strategy = {{ type = area_priority id = central_indonesia value = 300 }}\n"
            f"\tai_strategy = {{ type = area_priority id = navy_borneo value = 250 }}\n"
            f"\tai_strategy = {{ type = naval_dominance id = 72 value = 500 }}\n"
            f"\tai_strategy = {{ type = naval_invasion_support_priority id = 72 value = 500 }}\n"
            f"\tai_strategy = {{ type = naval_dominance id = 80 value = 400 }}\n"
            f"\tai_strategy = {{ type = naval_invasion_support_priority id = 80 value = 400 }}\n"
            f"\tai_strategy = {{ type = naval_dominance id = 93 value = 500 }}\n"
            f"\tai_strategy = {{ type = naval_invasion_support_priority id = 93 value = 500 }}\n"
            f"\tai_strategy = {{ type = invasion_unit_request state = 1020 value = 70 }}\n"
            f"\tai_strategy = {{ type = invasion_unit_request state = 1019 value = 65 }}\n"
            f"\tai_strategy = {{ type = invasion_unit_request state = 335 value = 55 }}\n"
            f"\tai_strategy = {{ type = invasion_unit_request state = 672 value = 55 }}\n"
            f"\tai_strategy = {{ type = invasion_unit_request state = 1021 value = 55 }}\n"
            f"\tai_strategy = {{ type = invasion_unit_request state = 1016 value = 50 }}\n"
            f"\tai_strategy = {{ type = invasion_unit_request state = 673 value = 45 }}\n"
            f"}}\n"
        )

    write_txt_lf(out / "common/ai_strategy/zz_bicekr_jap_eastasia_ai.txt", "\n".join(lines))
    stats["jap_strategy_written"] = 1

    # 6. Direct Amphibious Landing Failsafe Script for AI JAP vs GEA & DEI/INS
    # Fires once per war ONLY if AI JAP still has a real fleet/convoys/manpower and has failed
    # to establish ANY mainland beachhead via native HOI4 naval invasion after ~3-4 months.
    # Never teleports directly onto Singapore (336) or Batavia (1020) so major fortresses are fought for.
    landing_effect = """# BICE-KR Standalone: AI Japan Southern Operation Amphibious Landing Failsafe
# Ensures AI Japan reliably opens Malaya/Indochina (GEA) and Borneo/Sumatra/Java (DEI/INS)
# beachheads during the German-Japanese War even if HOI4's native naval planner stalls.

bicekr_jap_ensure_snlf_template = {
\tif = {
\t\tlimit = { NOT = { has_template = "BICEKR_JAP_SNLF" } }
\t\tif = {
\t\t\tlimit = { has_tech = marines }
\t\t\tdivision_template = {
\t\t\t\tname = "BICEKR_JAP_SNLF"
\t\t\t\tpriority = 2
\t\t\t\tregiments = {
\t\t\t\t\tmarine = { x = 0 y = 0 }
\t\t\t\t\tmarine = { x = 0 y = 1 }
\t\t\t\t\tmarine = { x = 0 y = 2 }
\t\t\t\t\tmarine = { x = 1 y = 0 }
\t\t\t\t\tmarine = { x = 1 y = 1 }
\t\t\t\t\tmarine = { x = 1 y = 2 }
\t\t\t\t\tartillery_brigade = { x = 2 y = 0 }
\t\t\t\t\tartillery_brigade = { x = 2 y = 1 }
\t\t\t\t}
\t\t\t\tsupport = {
\t\t\t\t\tDIV_HQ = { x = 0 y = 0 }
\t\t\t\t}
\t\t\t}
\t\t}
\t\telse = {
\t\t\tdivision_template = {
\t\t\t\tname = "BICEKR_JAP_SNLF"
\t\t\t\tpriority = 2
\t\t\t\tregiments = {
\t\t\t\t\tinfantry = { x = 0 y = 0 }
\t\t\t\t\tinfantry = { x = 0 y = 1 }
\t\t\t\t\tinfantry = { x = 0 y = 2 }
\t\t\t\t\tinfantry = { x = 1 y = 0 }
\t\t\t\t\tinfantry = { x = 1 y = 1 }
\t\t\t\t\tinfantry = { x = 1 y = 2 }
\t\t\t\t\tartillery_brigade = { x = 2 y = 0 }
\t\t\t\t\tartillery_brigade = { x = 2 y = 1 }
\t\t\t\t}
\t\t\t\tsupport = {
\t\t\t\t\tDIV_HQ = { x = 0 y = 0 }
\t\t\t\t}
\t\t\t}
\t\t}
\t}
}

bicekr_jap_check_southern_landings = {
\tif = {
\t\tlimit = { tag = JAP }
\t\t# Reset per-war timers & one-shot flags when no longer at war with GEA / DEI-INS
\t\tif = {
\t\t\tlimit = { NOT = { has_war_with = GEA } }
\t\t\tclr_country_flag = bicekr_jap_gea_war_timer
\t\t\tclr_country_flag = bicekr_jap_gea_landing_done
\t\t}
\t\tif = {
\t\t\tlimit = { NOT = { has_war_with = DEI } NOT = { has_war_with = INS } }
\t\t\tclr_country_flag = bicekr_jap_dei_war_timer
\t\t\tclr_country_flag = bicekr_jap_dei_landing_done
\t\t}

\t\tif = {
\t\t\tlimit = {
\t\t\t\tis_ai = yes
\t\t\t\thas_capitulated = no
\t\t\t\tsurrender_progress < 0.15
\t\t\t\thas_navy_size = { size > 25 }
\t\t\t\thas_equipment = { convoy > 50 }
\t\t\t\thas_manpower > 30000
\t\t\t}
\t\t\t# --- Phase 1: GEA (Malaya / Indochina / North Borneo) ---
\t\t\tif = {
\t\t\t\tlimit = { has_war_with = GEA GEA = { exists = yes has_capitulated = no } }
\t\t\t\tif = {
\t\t\t\t\tlimit = { NOT = { has_country_flag = bicekr_jap_gea_war_timer } }
\t\t\t\t\tset_country_flag = bicekr_jap_gea_war_timer
\t\t\t\t}
\t\t\t\telse_if = {
\t\t\t\t\tlimit = {
\t\t\t\t\t\thas_country_flag = { flag = bicekr_jap_gea_war_timer days > 85 }
\t\t\t\t\t\tNOT = { has_country_flag = bicekr_jap_gea_landing_done }
\t\t\t\t\t\tNOT = { 963 = { is_controlled_by_ROOT_or_ally = yes } }
\t\t\t\t\t\tNOT = { 846 = { is_controlled_by_ROOT_or_ally = yes } }
\t\t\t\t\t\tNOT = { 336 = { is_controlled_by_ROOT_or_ally = yes } }
\t\t\t\t\t\tNOT = { 286 = { is_controlled_by_ROOT_or_ally = yes } }
\t\t\t\t\t\tNOT = { 827 = { is_controlled_by_ROOT_or_ally = yes } }
\t\t\t\t\t\tNOT = { 671 = { is_controlled_by_ROOT_or_ally = yes } }
\t\t\t\t\t\tNOT = { 333 = { is_controlled_by_ROOT_or_ally = yes } }
\t\t\t\t\t}
\t\t\t\t\tbicekr_jap_ensure_snlf_template = yes
\t\t\t\t\tif = {
\t\t\t\t\t\tlimit = { 963 = { controller = { has_war_with = JAP } } }
\t\t\t\t\t\tset_province_controller = 10297
\t\t\t\t\t\t963 = {
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"1st SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 10297 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"2nd SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 10297 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"3rd SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 10297 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"4th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 10297 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t}
\t\t\t\t\t\tadd_equipment_to_stockpile = { type = convoy amount = -30 }
\t\t\t\t\t\tadd_manpower = -20000
\t\t\t\t\t\tset_country_flag = bicekr_jap_gea_landing_done
\t\t\t\t\t\tlog = "BICEKR JAP Southern Operation failsafe landed at Perak-Selangor (963/10297)"
\t\t\t\t\t}
\t\t\t\t\telse_if = {
\t\t\t\t\t\tlimit = { 827 = { controller = { has_war_with = JAP } } }
\t\t\t\t\t\tset_province_controller = 10162
\t\t\t\t\t\t827 = {
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"1st SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 10162 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"2nd SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 10162 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"3rd SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 10162 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"4th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 10162 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t}
\t\t\t\t\t\tadd_equipment_to_stockpile = { type = convoy amount = -30 }
\t\t\t\t\t\tadd_manpower = -20000
\t\t\t\t\t\tset_country_flag = bicekr_jap_gea_landing_done
\t\t\t\t\t\tlog = "BICEKR JAP Southern Operation failsafe landed at Annam (827/10162)"
\t\t\t\t\t}
\t\t\t\t\telse_if = {
\t\t\t\t\t\tlimit = { 333 = { controller = { has_war_with = JAP } } }
\t\t\t\t\t\tset_province_controller = 7371
\t\t\t\t\t\t333 = {
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"1st SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 7371 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"2nd SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 7371 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"3rd SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 7371 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"4th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 7371 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t}
\t\t\t\t\t\tadd_equipment_to_stockpile = { type = convoy amount = -30 }
\t\t\t\t\t\tadd_manpower = -20000
\t\t\t\t\t\tset_country_flag = bicekr_jap_gea_landing_done
\t\t\t\t\t\tlog = "BICEKR JAP Southern Operation failsafe landed at North Borneo (333/7371)"
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}

\t\t\t# --- Phase 2: DEI / hostile INS (South Borneo / Sumatra / East Java) ---
\t\t\tif = {
\t\t\t\tlimit = {
\t\t\t\t\tOR = {
\t\t\t\t\t\tAND = { has_war_with = DEI DEI = { exists = yes has_capitulated = no } }
\t\t\t\t\t\tAND = { has_war_with = INS INS = { exists = yes has_capitulated = no } }
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\tif = {
\t\t\t\t\tlimit = { NOT = { has_country_flag = bicekr_jap_dei_war_timer } }
\t\t\t\t\tset_country_flag = bicekr_jap_dei_war_timer
\t\t\t\t}
\t\t\t\telse_if = {
\t\t\t\t\tlimit = {
\t\t\t\t\t\thas_country_flag = { flag = bicekr_jap_dei_war_timer days > 115 }
\t\t\t\t\t\tNOT = { has_country_flag = bicekr_jap_dei_landing_done }
\t\t\t\t\t\tNOT = { 1020 = { is_controlled_by_ROOT_or_ally = yes } }
\t\t\t\t\t\tNOT = { 1019 = { is_controlled_by_ROOT_or_ally = yes } }
\t\t\t\t\t\tNOT = { 335 = { is_controlled_by_ROOT_or_ally = yes } }
\t\t\t\t\t\tNOT = { 672 = { is_controlled_by_ROOT_or_ally = yes } }
\t\t\t\t\t\tNOT = { 1021 = { is_controlled_by_ROOT_or_ally = yes } }
\t\t\t\t\t\tNOT = { 1016 = { is_controlled_by_ROOT_or_ally = yes } }
\t\t\t\t\t\tNOT = { 673 = { is_controlled_by_ROOT_or_ally = yes } }
\t\t\t\t\t}
\t\t\t\t\tbicekr_jap_ensure_snlf_template = yes
\t\t\t\t\tif = {
\t\t\t\t\t\tlimit = { 1016 = { controller = { has_war_with = JAP } } }
\t\t\t\t\t\tset_province_controller = 10237
\t\t\t\t\t\t1016 = {
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"5th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 10237 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"6th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 10237 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"7th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 10237 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"8th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 10237 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t}
\t\t\t\t\t\tadd_equipment_to_stockpile = { type = convoy amount = -30 }
\t\t\t\t\t\tadd_manpower = -20000
\t\t\t\t\t\tset_country_flag = bicekr_jap_dei_landing_done
\t\t\t\t\t\tlog = "BICEKR JAP Southern Operation failsafe landed at South Borneo (1016/10237)"
\t\t\t\t\t}
\t\t\t\t\telse_if = {
\t\t\t\t\t\tlimit = { 672 = { controller = { has_war_with = JAP } } }
\t\t\t\t\t\tset_province_controller = 4652
\t\t\t\t\t\t672 = {
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"5th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 4652 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"6th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 4652 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"7th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 4652 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"8th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 4652 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t}
\t\t\t\t\t\tadd_equipment_to_stockpile = { type = convoy amount = -30 }
\t\t\t\t\t\tadd_manpower = -20000
\t\t\t\t\t\tset_country_flag = bicekr_jap_dei_landing_done
\t\t\t\t\t\tlog = "BICEKR JAP Southern Operation failsafe landed at Sumatra East Coast (672/4652)"
\t\t\t\t\t}
\t\t\t\t\telse_if = {
\t\t\t\t\t\tlimit = { 1019 = { controller = { has_war_with = JAP } } }
\t\t\t\t\t\tset_province_controller = 4608
\t\t\t\t\t\t1019 = {
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"5th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 4608 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"6th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 4608 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"7th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 4608 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t\tcreate_unit = { division = "name = \\"8th SNLF Landing Force\\" division_template = \\"BICEKR_JAP_SNLF\\" start_experience_factor = 0.35 start_equipment_factor = 0.85 start_manpower_factor = 0.85" owner = JAP prioritize_location = 4608 allow_spawning_on_enemy_provs = yes }
\t\t\t\t\t\t}
\t\t\t\t\t\tadd_equipment_to_stockpile = { type = convoy amount = -30 }
\t\t\t\t\t\tadd_manpower = -20000
\t\t\t\t\t\tset_country_flag = bicekr_jap_dei_landing_done
\t\t\t\t\t\tlog = "BICEKR JAP Southern Operation failsafe landed at East Java (1019/4608)"
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t}
\t}
}
"""
    landing_oa = """on_actions = {
\ton_monthly_JAP = {
\t\teffect = {
\t\t\tbicekr_jap_check_southern_landings = yes
\t\t}
\t}
}
"""
    write_txt_lf(out / "common/scripted_effects/zz_bicekr_jap_southern_landings.txt", landing_effect)
    write_txt_lf(out / "common/on_actions/zz_bicekr_jap_southern_landings.txt", landing_oa)
    stats["jap_landing_script_written"] = 1
    return stats


def patch_ai_offensive_discipline(out: Path) -> dict[str, int]:
    """
    Reins in suicidal AI `execution_type = rush` front_control orders (especially Entente
    Southern France beachheads, Western/Eastern European stalemates) and adds a universal
    two-tier equipment-preservation safety brake so AI stops grinding all equipment to 0%.
    """
    stats = {
        "entente_south_france_fixed": 0,
        "entente_strike_fixed": 0,
        "rus_rush_fixed": 0,
        "west_front_fixed": 0,
        "campaigns_fixed": 0,
        "ger_spearhead_fixed": 0,
        "equipment_brake_written": 0,
    }

    # 1. Entente Southern France beachhead (KR_geographic_priorities_675.txt)
    geo_path = out / "common/ai_strategy/KR_geographic_priorities_675.txt"
    if geo_path.is_file():
        txt = read_text_safe(geo_path)
        old_small = "ratio = 0.0 priority = 345 ordertype = front execution_type = rush execute_order = yes"
        new_small = "ratio = 0.70 priority = 345 ordertype = front execution_type = careful execute_order = yes"
        if old_small in txt:
            txt = txt.replace(old_small, new_small, 1)
            stats["entente_south_france_fixed"] += 1
        old_est = "ratio = 0.0 priority = 350 ordertype = front execution_type = rush execute_order = yes"
        new_est = "ratio = 0.55 priority = 350 ordertype = front execution_type = balanced execute_order = yes"
        if old_est in txt:
            txt = txt.replace(old_est, new_est, 1)
            stats["entente_south_france_fixed"] += 1
        if stats["entente_south_france_fixed"]:
            write_txt_lf(geo_path, txt)

    # 2. Entente general European strike (KR_entente_strike_765.txt)
    estrike_path = out / "common/ai_strategy/KR_entente_strike_765.txt"
    if estrike_path.is_file():
        txt = read_text_safe(estrike_path)
        if "execution_type = rush" in txt:
            txt = txt.replace("execution_type = rush", "execution_type = balanced", 1)
            write_txt_lf(estrike_path, txt)
            stats["entente_strike_fixed"] = 1

    # 3. Russia blind rush orders & over-aggressive consider_weak on GER (KR_RUS_aggressive_440.txt)
    rus_agg_path = out / "common/ai_strategy/KR_RUS_aggressive_440.txt"
    if rus_agg_path.is_file():
        txt = read_text_safe(rus_agg_path)
        for old_s, new_s in [
            (
                "ratio = 0.0 priority = 250 ordertype = front execution_type = rush execute_order = yes",
                "ratio = 0.45 priority = 250 ordertype = front execution_type = rush_weak execute_order = yes",
            ),
            (
                "ratio = 0.0 priority = 270 ordertype = front execution_type = rush execute_order = yes",
                "ratio = 0.45 priority = 270 ordertype = front execution_type = rush_weak execute_order = yes",
            ),
            (
                "ai_strategy = { type = consider_weak id = GER value = 100 }",
                "ai_strategy = { type = consider_weak id = GER value = 25 }",
            ),
        ]:
            if old_s in txt:
                txt = txt.replace(old_s, new_s, 1)
                stats["rus_rush_fixed"] += 1
        if stats["rus_rush_fixed"]:
            write_txt_lf(rus_agg_path, txt)

    # 4. Anglo-French opening Western offensive (KR_ai_fronts_406.txt)
    fronts_path = out / "common/ai_strategy/KR_ai_fronts_406.txt"
    if fronts_path.is_file():
        txt = read_text_safe(fronts_path)
        old_wf = "ratio = 0.0 priority = 100 ordertype = front execution_type = rush execute_order = yes"
        new_wf = "ratio = 0.50 priority = 100 ordertype = front execution_type = balanced execute_order = yes"
        if old_wf in txt:
            txt = txt.replace(old_wf, new_wf, 1)
            write_txt_lf(fronts_path, txt)
            stats["west_front_fixed"] = 1

    # 5. Wartime campaign scripts (KR_wartime_campaigns_608.txt): rush -> rush_weak
    camp_path = out / "common/ai_strategy/KR_wartime_campaigns_608.txt"
    if camp_path.is_file():
        txt = read_text_safe(camp_path)
        cnt = txt.count("execution_type = rush execute_order = yes")
        if cnt:
            txt = txt.replace(
                "execution_type = rush execute_order = yes",
                "execution_type = rush_weak execute_order = yes",
            )
            write_txt_lf(camp_path, txt)
            stats["campaigns_fixed"] = cnt

    # 6. German Western Spearhead (KR_german_fronts_682.txt): prevent blind grinding when France holds
    ger_f_path = out / "common/ai_strategy/KR_german_fronts_682.txt"
    if ger_f_path.is_file():
        txt = read_text_safe(ger_f_path)
        old_sp = (
            "  ratio = 0.0\n"
            "  priority = 355\n"
            "  ordertype = front\n"
            "  execution_type = rush\n"
            "  execute_order = yes\n"
            "  manual_attack = yes"
        )
        new_sp = (
            "  ratio = 0.35\n"
            "  priority = 355\n"
            "  ordertype = front\n"
            "  execution_type = rush_weak\n"
            "  execute_order = yes"
        )
        if old_sp in txt:
            txt = txt.replace(old_sp, new_sp, 1)
            write_txt_lf(ger_f_path, txt)
            stats["ger_spearhead_fixed"] = 1

    # 7. Universal Two-Tier AI Equipment-Preservation Safety Brake
    brake_txt = """# BICE-KR Standalone: Universal AI Equipment-Preservation Brake
# Overrides aggressive front_control strategies (300..360) whenever an AI nation
# is draining its army equipment without stockpile reserves, preventing suicide attacks.

# Tier 1 (Priority 365): Moderate equipment strain (< 88% rifles in field + < 1500 stockpile)
# -> Switch from rush/balanced to careful local exploitation only (ratio = 0.75).
bicekr_ai_moderate_equipment_caution = {
\tenable = {
\t\tis_ai = yes
\t\thas_war = yes
\t\thas_capitulated = no
\t\thas_equipment = { infantry_equipment < 1500 }
\t\tcheck_variable = { num_target_equipment_in_armies@infantry_equipment > 500 }
\t\tset_temp_variable = { bicekr_inf_fill = num_equipment_in_armies@infantry_equipment }
\t\tdivide_temp_variable = { bicekr_inf_fill = num_target_equipment_in_armies@infantry_equipment }
\t\tcheck_variable = { bicekr_inf_fill < 0.88 }
\t}
\tabort_when_not_enabled = yes
\tai_strategy = {
\t\ttype = front_control
\t\tcountry_trigger = { has_war_with = FROM }
\t\tratio = 0.75
\t\tpriority = 365
\t\tordertype = front
\t\texecution_type = careful
\t\texecute_order = yes
\t}
}

# Tier 2 (Priority 420): Severe equipment shortage (< 500 stockpile AND either < 80% rifles
# in field, or < 88% rifles + < 65% artillery) -> Halt offensive battleplans & dig in to refit!
bicekr_ai_low_equipment_hold = {
\tenable = {
\t\tis_ai = yes
\t\thas_war = yes
\t\thas_capitulated = no
\t\thas_equipment = { infantry_equipment < 500 }
\t\tcheck_variable = { num_target_equipment_in_armies@infantry_equipment > 500 }
\t\tset_temp_variable = { bicekr_inf_fill = num_equipment_in_armies@infantry_equipment }
\t\tdivide_temp_variable = { bicekr_inf_fill = num_target_equipment_in_armies@infantry_equipment }
\t\tOR = {
\t\t\tcheck_variable = { bicekr_inf_fill < 0.80 }
\t\t\tAND = {
\t\t\t\tcheck_variable = { bicekr_inf_fill < 0.88 }
\t\t\t\tcheck_variable = { num_target_equipment_in_armies@artillery_equipment > 100 }
\t\t\t\tset_temp_variable = { bicekr_art_fill = num_equipment_in_armies@artillery_equipment }
\t\t\t\tdivide_temp_variable = { bicekr_art_fill = num_target_equipment_in_armies@artillery_equipment }
\t\t\t\tcheck_variable = { bicekr_art_fill < 0.65 }
\t\t\t}
\t\t}
\t}
\tabort_when_not_enabled = yes
\tai_strategy = {
\t\ttype = front_control
\t\tcountry_trigger = { has_war_with = FROM }
\t\tratio = 0.0
\t\tpriority = 420
\t\tordertype = front
\t\texecution_type = careful
\t\texecute_order = no
\t\tmanual_attack = no
\t}
}
"""
    write_txt_lf(out / "common/ai_strategy/zz_bicekr_ai_equipment_brake.txt", brake_txt)
    stats["equipment_brake_written"] = 1

    # 8. Block AI Non-Aggression Pacts between Austria and Belgrade Pact nations (SER/ROM/GRE)
    aus_bpl_no_nap = """# BICE-KR Standalone: Prevent Non-Aggression Pacts between Austria and Belgrade Pact (SER/ROM/GRE)
bicekr_aus_no_belgrade_nap = {
\tallowed = { original_tag = AUS }
\tenable = {
\t\tis_ai = yes
\t\tNOT = { is_in_faction_with = SER }
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = diplo_action_desire id = SER target = non_aggression_pact value = -1000 }
\tai_strategy = { type = diplo_action_acceptance id = SER target = non_aggression_pact value = -1000 }
\tai_strategy = { type = diplo_action_desire id = ROM target = non_aggression_pact value = -1000 }
\tai_strategy = { type = diplo_action_acceptance id = ROM target = non_aggression_pact value = -1000 }
\tai_strategy = { type = diplo_action_desire id = GRE target = non_aggression_pact value = -1000 }
\tai_strategy = { type = diplo_action_acceptance id = GRE target = non_aggression_pact value = -1000 }
}

bicekr_belgrade_no_aus_nap = {
\tallowed = { OR = { original_tag = SER original_tag = ROM original_tag = GRE } }
\tenable = {
\t\tNOT = { is_in_faction_with = AUS }
\t\tNOT = { is_subject_of = AUS }
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = diplo_action_desire id = AUS target = non_aggression_pact value = -1000 }
\tai_strategy = { type = diplo_action_acceptance id = AUS target = non_aggression_pact value = -1000 }
\tai_strategy = { type = diplo_action_desire id = GER target = non_aggression_pact value = -1000 }
\tai_strategy = { type = diplo_action_acceptance id = GER target = non_aggression_pact value = -1000 }
}
"""
    write_txt_lf(out / "common/ai_strategy/zz_bicekr_aus_belgrade_no_nap.txt", aus_bpl_no_nap)
    stats["aus_belgrade_no_nap_written"] = 1
    return stats


def patch_eng_fra_air_quality(out: Path) -> dict[str, int]:
    """
    Fix ENG & FRA air quality lagging behind GER due to inverted early-model overproduction,
    mr_fighter floor lockout (Hurricane / D.520), fighter share asymmetry, and late research triggers:
      1. `KR_air_production_455.txt`:
         - Cap ENG & FRA air factory share at 0.12 BEFORE modern monoplanes (Spitfire I / MS.406 or D.520)
           so ENG stops mass-producing 1931 Armstrong Scimitar biplanes in 1938.
         - Once modern fighters unlock, scale ENG to 0.34 (matching GER, no 1939 cut to 0.25) and
           FRA from 0.18 -> 0.27.
         - Allow ENG Hurricane (pre-Spitfire) and FRA D.520 (mr_fighter_equipment) to receive the
           fighter role production floor instead of being blocked by `fighter_equipment`.
         - Raise ENG & FRA fighter/CAS/TAC split from 50/30/20 to 70/20/10 (matching GER/AUS).
      2. `KR_major_air_armour_350.txt`:
         - Gate `kr365_raf_prewar_air_balance` on `has_tech = tech_spitfire_equipment_1` and keep it
           active into 1939+ (+35 air balance instead of dumping +75 into 1938 biplanes).
         - Shift `kr351_raf_late_air` priority from tac_bomber (130) to fighter_equipment (160).
         - Boost `kr350_continental_air` (FRA) with +20 air_factory_balance, fighter 185, mr_fighter 165
           once MS.406 or D.520 is unlocked, and exempt FRA from `kr353_regular_air_factory_balance` (-10).
      3. `KR_ai_management_110.txt`:
         - Advance AI research dates for Spitfire I/II, MS.406/MS.410, and D.520 by ~6-8 months so
           ENG & FRA field modern monoplanes on par with GER Bf 109D/E at war outbreak.
    """
    stats = {
        "air_455_patched": 0,
        "air_350_patched": 0,
        "air_110_dates_patched": 0,
    }

    # 1. KR_air_production_455.txt
    p455 = out / "common/scripted_effects/KR_air_production_455.txt"
    if p455.is_file():
        txt = read_text_safe(p455)
        old_budget = (
            " else_if = { limit = { tag = ENG date < 1939.1.1 num_of_military_factories > 19 OR = { has_design_based_on = fighter_equipment has_design_based_on = fighter_alt_equipment } } multiply_temp_variable = { kr455_budget = 0.35 } }\n"
            " else_if = { limit = { tag = ENG date > 1938.12.31 } multiply_temp_variable = { kr455_budget = 0.25 } }\n"
            " else_if = { limit = { tag = ENG } multiply_temp_variable = { kr455_budget = 0.2 } }"
        )
        new_budget = (
            " else_if = { limit = { tag = ENG has_tech = tech_spitfire_equipment_1 } multiply_temp_variable = { kr455_budget = 0.34 } }\n"
            " else_if = { limit = { tag = ENG has_tech = tech_hawker_hurricane_equipment_1 } multiply_temp_variable = { kr455_budget = 0.22 } }\n"
            " else_if = { limit = { tag = ENG } multiply_temp_variable = { kr455_budget = 0.12 } }\n"
            " else_if = { limit = { tag = FRA OR = { has_tech = tech_ms_406_fighter_equipment_1 has_tech = tech_d_520_fighter_equipment_1 } } multiply_temp_variable = { kr455_budget = 0.27 } }\n"
            " else_if = { limit = { tag = FRA } multiply_temp_variable = { kr455_budget = 0.12 } }"
        )
        if old_budget in txt:
            txt = txt.replace(old_budget, new_budget, 1)
            stats["air_455_patched"] += 1

        # Prefer D.520 (FRA) & Hurricane (pre-Spitfire ENG) on mr_fighter_equipment floor over obsolete biplanes / MS.406
        old_sel = (
            "if = { limit = { OR = { has_country_flag = ai_production/fighter_equipment NOT = { has_global_flag = ai_country_defence } } has_design_based_on = fighter_equipment } set_variable = { kr455_selected@token:fighter_equipment = 1 } set_temp_variable = { kr455_has_fighter = 1 } add_to_temp_variable = { kr455_weight_total = 50 } }"
        )
        new_sel = (
            "if = { limit = { OR = { AND = { tag = FRA has_tech = tech_d_520_fighter_equipment_1 NOT = { has_tech = tech_ms_450_fighter_equipment_1 } } AND = { tag = ENG has_tech = tech_hawker_hurricane_equipment_1 NOT = { has_tech = tech_spitfire_equipment_1 } } } OR = { has_country_flag = ai_production/mr_fighter_equipment NOT = { has_global_flag = ai_country_defence } } has_design_based_on = mr_fighter_equipment } set_variable = { kr455_selected@token:mr_fighter_equipment = 1 } set_temp_variable = { kr455_has_fighter = 1 } add_to_temp_variable = { kr455_weight_total = 50 } }\n"
            "else_if = { limit = { OR = { has_country_flag = ai_production/fighter_equipment NOT = { has_global_flag = ai_country_defence } } has_design_based_on = fighter_equipment } set_variable = { kr455_selected@token:fighter_equipment = 1 } set_temp_variable = { kr455_has_fighter = 1 } add_to_temp_variable = { kr455_weight_total = 50 } }"
        )
        if old_sel in txt:
            txt = txt.replace(old_sel, new_sel, 1)
            stats["air_455_patched"] += 1

        # Give ENG & FRA the same 70/20/10 fighter/CAS/TAC split as GER & AUS
        old_split = "OR = { tag = GER tag = AUS }"
        new_split = "OR = { tag = GER tag = AUS tag = ENG tag = FRA }"
        if old_split in txt:
            txt = txt.replace(old_split, new_split)
            stats["air_455_patched"] += 1

        if stats["air_455_patched"]:
            write_txt_lf(p455, txt)

    # 2. KR_major_air_armour_350.txt
    p350 = out / "common/ai_strategy/KR_major_air_armour_350.txt"
    if p350.is_file():
        txt = read_text_safe(p350)
        replacements = [
            (
                """kr350_continental_air = {
    allowed = { tag = FRA }
    enable = { date > 1937.12.31  is_ai = yes has_capitulated = no check_variable = { ai_ignore_air_production = 0 } num_of_military_factories > 19 OR = { has_design_based_on = fighter_equipment has_design_based_on = fighter_alt_equipment } }
    abort_when_not_enabled = yes
    ai_strategy = { type = equipment_variant_production_factor id = fighter_equipment value = 120 }
    ai_strategy = { type = equipment_variant_production_factor id = fighter_alt_equipment value = 100 }
    ai_strategy = { type = build_airplane id = fighter value = 100 }
}""",
                """kr350_continental_air = {
    allowed = { tag = FRA }
    enable = { is_ai = yes has_capitulated = no check_variable = { ai_ignore_air_production = 0 } num_of_military_factories > 19 OR = { has_tech = tech_ms_406_fighter_equipment_1 has_tech = tech_d_520_fighter_equipment_1 } }
    abort_when_not_enabled = yes
    ai_strategy = { type = air_factory_balance value = 20 }
    ai_strategy = { type = equipment_variant_production_factor id = fighter_equipment value = 185 }
    ai_strategy = { type = equipment_variant_production_factor id = fighter_alt_equipment value = 140 }
    ai_strategy = { type = equipment_variant_production_factor id = mr_fighter_equipment value = 165 }
    ai_strategy = { type = build_airplane id = fighter value = 150 }
}""",
            ),
            (
                """kr351_raf_late_air = {
    allowed = { tag = ENG }
    enable = { is_ai = yes date > 1938.12.31 has_capitulated = no check_variable = { ai_ignore_air_production = 0 } }
    abort_when_not_enabled = yes
    ai_strategy = { type = air_factory_balance value = 25 }
    ai_strategy = { type = equipment_variant_production_factor id = tac_bomber_equipment value = 130 }
}""",
                """kr351_raf_late_air = {
    allowed = { tag = ENG }
    enable = { is_ai = yes has_tech = tech_spitfire_equipment_1 has_capitulated = no check_variable = { ai_ignore_air_production = 0 } }
    abort_when_not_enabled = yes
    ai_strategy = { type = air_factory_balance value = 25 }
    ai_strategy = { type = equipment_variant_production_factor id = fighter_equipment value = 160 }
    ai_strategy = { type = equipment_variant_production_factor id = tac_bomber_equipment value = 45 }
}""",
            ),
            (
                "enable = { is_ai = yes date > 1937.12.31 has_capitulated = no NOT = { tag = ENG } NOT = { tag = GER } }",
                "enable = { is_ai = yes date > 1937.12.31 has_capitulated = no NOT = { tag = ENG } NOT = { tag = GER } NOT = { tag = FRA } }",
            ),
            (
                """kr365_raf_prewar_air_balance = {
    allowed = { tag = ENG }
    enable = { is_ai = yes date > 1937.12.31 date < 1939.1.1 has_capitulated = no
        check_variable = { ai_ignore_air_production = 0 } num_of_military_factories > 19
        OR = { has_design_based_on = fighter_equipment has_design_based_on = fighter_alt_equipment } }
    abort_when_not_enabled = yes
    ai_strategy = { type = air_factory_balance value = 75 }
}""",
                """kr365_raf_prewar_air_balance = {
    allowed = { tag = ENG }
    enable = { is_ai = yes has_tech = tech_spitfire_equipment_1 has_capitulated = no
        check_variable = { ai_ignore_air_production = 0 } num_of_military_factories > 19
        OR = { has_design_based_on = fighter_equipment has_design_based_on = fighter_alt_equipment } }
    abort_when_not_enabled = yes
    ai_strategy = { type = air_factory_balance value = 35 }
    ai_strategy = { type = build_airplane id = fighter value = 140 }
}""",
            ),
        ]
        for old_s, new_s in replacements:
            if old_s in txt:
                txt = txt.replace(old_s, new_s, 1)
                stats["air_350_patched"] += 1
        if stats["air_350_patched"]:
            write_txt_lf(p350, txt)

    # 3. KR_ai_management_110.txt: advance ENG Spitfire I/II & FRA MS.406/MS.410/D.520 AI research dates
    p110 = out / "common/scripted_effects/KR_ai_management_110.txt"
    if p110.is_file():
        txt = read_text_safe(p110)
        date_shifts = [
            (
                "NOT = { has_country_flag = kr110_desired_eng_fighter } date > 1937.12.31 NOT = { OR = { has_tech = tech_spitfire_equipment_1",
                "NOT = { has_country_flag = kr110_desired_eng_fighter } date > 1937.5.31 NOT = { OR = { has_tech = tech_spitfire_equipment_1",
            ),
            (
                "NOT = { has_country_flag = kr110_desired_eng_fighter } date > 1939.12.31 NOT = { OR = { has_tech = tech_spitfire_equipment_2",
                "NOT = { has_country_flag = kr110_desired_eng_fighter } date > 1939.5.31 NOT = { OR = { has_tech = tech_spitfire_equipment_2",
            ),
            (
                "NOT = { has_country_flag = kr110_desired_fra_fighter } date > 1938.12.31 NOT = { OR = { has_tech = tech_ms_406_fighter_equipment_1",
                "NOT = { has_country_flag = kr110_desired_fra_fighter } date > 1938.3.31 NOT = { OR = { has_tech = tech_ms_406_fighter_equipment_1",
            ),
            (
                "NOT = { has_country_flag = kr110_desired_fra_fighter } date > 1939.12.31 NOT = { OR = { has_tech = tech_ms_410_fighter_equipment_1",
                "NOT = { has_country_flag = kr110_desired_fra_fighter } date > 1939.6.30 NOT = { OR = { has_tech = tech_ms_410_fighter_equipment_1",
            ),
            (
                "NOT = { has_country_flag = kr110_desired_fra_multirole } date > 1939.12.31 NOT = { OR = { has_tech = tech_d_520_fighter_equipment_1",
                "NOT = { has_country_flag = kr110_desired_fra_multirole } date > 1939.5.31 NOT = { OR = { has_tech = tech_d_520_fighter_equipment_1",
            ),
        ]
        for old_s, new_s in date_shifts:
            if old_s in txt:
                txt = txt.replace(old_s, new_s, 1)
                stats["air_110_dates_patched"] += 1
        if stats["air_110_dates_patched"]:
            write_txt_lf(p110, txt)

    return stats





