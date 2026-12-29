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


GER_HOME_STATES = [
    5, 8, 28, 42, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61,
    62, 63, 64, 65, 66, 67, 68, 86, 147, 188, 741, 776, 777, 780, 781, 782,
]


def patch_ger_tarnow_baade(out: Path) -> dict[str, int]:
    stats = {
        "dm_patched": 0,
        "effect_patched": 0,
        "loc_patched": 0,
        "ai_construction_patched": 0,
    }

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
    #    - Guard kr353_queue_german_crisis_infrastructure with NOT = { has_country_flag = kr115_construction_complete }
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

        old_daily_q = "if = { limit = { is_ai = yes has_country_flag = kr115_tb_plan has_capitulated = no }\n    kr353_queue_german_crisis_infrastructure = yes"
        new_daily_q = "if = { limit = { is_ai = yes has_country_flag = kr115_tb_plan has_capitulated = no NOT = { has_country_flag = kr115_construction_complete } }\n    kr353_queue_german_crisis_infrastructure = yes"
        if old_daily_q in txt:
            txt = txt.replace(old_daily_q, new_daily_q, 1)
            patched += 1

        if patched:
            write_txt_lf(eff_path, txt)
            stats["effect_patched"] = patched

    # 3. Update Chinese & English tooltip descriptions + fix hardcoded `/26` infra target display
    loc_updates = [
        (
            out / "localisation/simp_chinese/KR_GER_115_l_simp_chinese.yml",
            'kr115_tarnow_baade_preview_tt:0 "获得§Y塔尔诺—巴德规划局§!修正，直至黑色星期一完全消除。"',
            'kr115_tarnow_baade_preview_tt:0 "获得§Y塔尔诺—巴德规划局§!修正（生活消费品-12%、民用/电站/基建/铁路建造+15%），在完成黑一建设目标进入半年重整期后即自动失效。"',
        ),
        (
            out / "localisation/simp_chinese/KR_GER_115_l_simp_chinese.yml",
            '基础设施：§Y[?kr115_capped_infra|0]/26§!',
            '基础设施：§Y[?kr115_capped_infra|0]/[?kr419_crisis_infrastructure_goal|0]§!',
        ),
        (
            out / "localisation/english/KR_GER_115_l_english.yml",
            'kr115_tarnow_baade_preview_tt:0 "Gains the §YTarnow–Baade Planning Office§! modifier until Black Monday fully ends."',
            'kr115_tarnow_baade_preview_tt:0 "Gains the §YTarnow–Baade Planning Office§! modifier (-12% Consumer Goods, +15% Civ/Power/Infra/Rail speed) until construction targets are met and the 6-month retooling period begins."',
        ),
        (
            out / "localisation/english/KR_GER_115_l_english.yml",
            'Infrastructure: [?kr115_capped_infra|0]/26\\n',
            'Infrastructure: [?kr115_capped_infra|0]/[?kr419_crisis_infrastructure_goal|0]\\n',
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

    # 4. Fix Germany Black Monday / Tarnow-Baade AI construction deadlock:
    #    Previously:
    #      - `kr419_german_crisis_industry` stayed TRUE until `kr115_full_recovery` (even after 80/80 CIVs,
    #        during the 180-day tail, and even at war!), locking `kr419_civilian_priority = yes`.
    #      - Consequently `kr650_german_civilian_construction` + `kr434_queue_paid_factory` spammed
    #        civilian factories forever while `kr650_german_military_construction` NEVER turned on.
    #      - `power_plant` (weight 2000, missing `include_locked = no`, no script-queuing) and
    #        `infrastructure` (no per-state AI strategies, buried behind CIVs) stalled at 2/10 and 5/16.

    # 4a. common/scripted_triggers/KR_construction_419.txt
    p_419_tr = out / "common/scripted_triggers/KR_construction_419.txt"
    if p_419_tr.is_file():
        txt = read_text_safe(p_419_tr)
        changed = False
        old_gci = " tag = GER has_country_flag = kr115_crisis_active NOT = { has_country_flag = kr115_full_recovery }"
        new_gci = " tag = GER has_country_flag = kr115_crisis_active NOT = { has_country_flag = kr115_construction_complete }"
        if old_gci in txt:
            txt = txt.replace(old_gci, new_gci, 1)
            changed = True
        old_cp = (
            " OR = {\n"
            "  kr419_german_crisis_industry = yes\n"
            "  kr419_reconstruction_phase = yes\n"
            "  AND = { has_war = no OR = { date < 1938.1.1 kr419_focus_recovery_phase = yes } }\n"
            " }"
        )
        new_cp = (
            " NOT = {\n"
            "  AND = {\n"
            "   tag = GER\n"
            "   has_country_flag = kr115_crisis_active\n"
            "   OR = {\n"
            "    has_war = yes\n"
            "    has_country_flag = kr115_construction_complete\n"
            "    NOT = { check_variable = { kr115_capped_civ < kr353_crisis_civilian_goal } }\n"
            "   }\n"
            "  }\n"
            " }\n"
            " OR = {\n"
            "  AND = {\n"
            "   kr419_german_crisis_industry = yes\n"
            "   has_war = no\n"
            "   check_variable = { kr115_capped_civ < kr353_crisis_civilian_goal }\n"
            "  }\n"
            "  kr419_reconstruction_phase = yes\n"
            "  AND = { has_war = no OR = { date < 1938.1.1 kr419_focus_recovery_phase = yes } }\n"
            " }"
        )
        if old_cp in txt:
            txt = txt.replace(old_cp, new_cp, 1)
            changed = True
        if changed:
            write_txt_lf(p_419_tr, txt)
            stats["ai_construction_patched"] += 1

    # 4b. common/ai_strategy/KR_GER_land_industry_564.txt
    p_564 = out / "common/ai_strategy/KR_GER_land_industry_564.txt"
    if p_564.is_file():
        txt = read_text_safe(p_564)
        changed = False
        old_civ_en = " enable = { is_ai = yes has_capitulated = no num_of_naval_factories > 19 kr419_civilian_priority = yes }"
        new_civ_en = (
            " enable = { is_ai = yes has_capitulated = no has_war = no num_of_naval_factories > 19 "
            "kr419_civilian_priority = yes "
            "NOT = { AND = { has_country_flag = kr115_crisis_active NOT = { check_variable = { kr115_capped_civ < kr353_crisis_civilian_goal } } } } }"
        )
        if old_civ_en in txt:
            txt = txt.replace(old_civ_en, new_civ_en, 1)
            changed = True

        old_mil_en = " enable = { is_ai = yes has_capitulated = no num_of_naval_factories > 19 kr419_civilian_priority = no }"
        new_mil_en = (
            " enable = { is_ai = yes has_capitulated = no num_of_naval_factories > 19 kr419_civilian_priority = no "
            "OR = { has_war = yes NOT = { kr419_german_crisis_industry = yes } "
            "AND = { NOT = { check_variable = { kr115_built_power < 10 } } NOT = { check_variable = { kr115_capped_infra < kr419_crisis_infrastructure_goal } } } } }"
        )
        if old_mil_en in txt:
            txt = txt.replace(old_mil_en, new_mil_en, 1)
            changed = True
        if changed:
            write_txt_lf(p_564, txt)
            stats["ai_construction_patched"] += 1

    # 4c. common/scripted_effects/KR_paid_construction_434.txt
    p_434 = out / "common/scripted_effects/KR_paid_construction_434.txt"
    if p_434.is_file():
        txt = read_text_safe(p_434)
        changed = False
        old_434_civ = (
            "   if = { limit = { kr419_civilian_priority = yes\n"
            "    OR = { date > 1937.12.31 check_variable = { kr457_early_civ_orders < kr457_early_civ_ceiling } }\n"
            "   }"
        )
        new_434_civ = (
            "   if = { limit = { tag = GER check_variable = { energy_cost > max_energy_production }\n"
            "    any_owned_state = { is_fully_controlled_by = PREV is_core_of = PREV can_construct_building = power_plant free_building_slots = { building = power_plant size > 0 include_locked = no } }\n"
            "   }\n"
            "    random_owned_controlled_state = { limit = { is_fully_controlled_by = PREV is_core_of = PREV can_construct_building = power_plant free_building_slots = { building = power_plant size > 0 include_locked = no } } add_building_construction = { type = power_plant level = 1 instant_build = no } PREV = { kr434_paid_factory_cooldown = yes } }\n"
            "   }\n"
            "   else_if = { limit = { kr419_civilian_priority = yes\n"
            "    NOT = { AND = { tag = GER has_country_flag = kr115_crisis_active OR = { has_war = yes has_country_flag = kr115_construction_complete NOT = { check_variable = { kr115_capped_civ < kr353_crisis_civilian_goal } } } } }\n"
            "    OR = { date > 1937.12.31 check_variable = { kr457_early_civ_orders < kr457_early_civ_ceiling } }\n"
            "   }"
        )
        if old_434_civ in txt:
            txt = txt.replace(old_434_civ, new_434_civ, 1)
            changed = True
        old_434_mil = "   if = { limit = { kr419_civilian_priority = no }"
        new_434_mil = (
            "   else_if = { limit = { kr419_civilian_priority = no\n"
            "    NOT = { AND = { tag = GER has_war = no has_country_flag = kr115_tb_plan kr419_german_crisis_industry = yes OR = { check_variable = { kr115_built_power < 10 } check_variable = { kr115_capped_infra < kr419_crisis_infrastructure_goal } } } }\n"
            "   }"
        )
        if old_434_mil in txt:
            txt = txt.replace(old_434_mil, new_434_mil, 1)
            changed = True
        if changed:
            write_txt_lf(p_434, txt)
            stats["ai_construction_patched"] += 1

    # 4d. common/scripted_effects/KR_GER_infrastructure_353.txt:
    #     Actively script-queue BOTH power_plant (up to 4 concurrent) AND infrastructure (up to 6 concurrent)
    #     with `include_locked = no` and `min = 1` available-slot floor so neither ever stalls.
    p_353 = out / "common/scripted_effects/KR_GER_infrastructure_353.txt"
    if p_353.is_file():
        new_353 = """kr353_queue_german_crisis_infrastructure = {
    kr419_refresh_german_infrastructure_goal = yes
    set_temp_variable = { kr353_available_civilians = num_of_civilian_factories_available_for_projects }
    if = {
        limit = { check_variable = { kr353_available_civilians > 0 } }
        divide_temp_variable = { kr353_available_civilians = 20 }
        round_temp_variable = kr353_available_civilians
        clamp_temp_variable = { var = kr353_available_civilians min = 1 max = 6 }

        # 1. Power plants (10 required for Tarnow-Baade; up to 4 concurrent core-state orders)
        set_temp_variable = { kr353_power_pending = 0 }
        every_owned_state = {
            limit = { has_state_flag = kr353_crisis_power_order }
            if = {
                limit = {
                    OR = {
                        check_variable = { building_level@power_plant > kr353_power_at_order }
                        NOT = { is_fully_controlled_by = GER }
                    }
                }
                clr_state_flag = kr353_crisis_power_order
            }
            else = { add_to_temp_variable = { kr353_power_pending = 1 } }
        }
        set_temp_variable = { kr353_power_orders = 10 }
        subtract_from_temp_variable = { kr353_power_orders = kr115_built_power }
        subtract_from_temp_variable = { kr353_power_orders = kr353_power_pending }
        set_temp_variable = { kr353_power_slots = 4 }
        subtract_from_temp_variable = { kr353_power_slots = kr353_power_pending }
        clamp_temp_variable = { var = kr353_power_orders max = kr353_power_slots }
        clamp_temp_variable = { var = kr353_power_orders min = 0 max = kr353_available_civilians }
        for_loop_effect = {
            start = 0
            end = kr353_power_orders
            value = kr353_power_order_index
            random_owned_controlled_state = {
                limit = {
                    has_state_flag = kr115_home has_state_flag = kr115_eligible has_variable = kr115_p_base
                    is_fully_controlled_by = GER can_construct_building = power_plant
                    free_building_slots = { building = power_plant size > 0 include_locked = no }
                    NOT = { has_state_flag = kr353_crisis_power_order }
                }
                set_variable = { kr353_power_at_order = building_level@power_plant }
                set_state_flag = kr353_crisis_power_order
                add_building_construction = { type = power_plant level = 1 instant_build = no }
            }
        }

        # 2. Infrastructure (16 required for AI Tarnow-Baade; up to 6 concurrent core-state orders
        #    with 150-day flag expiry + real-time public-works completion fallback so HOI4's hardcoded
        #    CONSTRUCTION_PRIO_INFRASTRUCTURE = 0.20 queue sorting can NEVER stall Black Monday!)
        set_temp_variable = { kr353_infrastructure_pending = 0 }
        every_owned_state = {
            limit = { has_state_flag = kr353_crisis_infrastructure_order }
            if = {
                limit = {
                    OR = {
                        check_variable = { building_level@infrastructure > kr353_infrastructure_at_order }
                        NOT = { is_fully_controlled_by = GER }
                    }
                }
                clr_state_flag = kr353_crisis_infrastructure_order
            }
            else = { add_to_temp_variable = { kr353_infrastructure_pending = 1 } }
        }
        set_temp_variable = { kr353_infrastructure_orders = kr419_crisis_infrastructure_goal }
        subtract_from_temp_variable = { kr353_infrastructure_orders = kr115_built_infrastructure }
        subtract_from_temp_variable = { kr353_infrastructure_orders = kr353_infrastructure_pending }
        set_temp_variable = { kr353_infrastructure_slots = 6 }
        subtract_from_temp_variable = { kr353_infrastructure_slots = kr353_infrastructure_pending }
        clamp_temp_variable = { var = kr353_infrastructure_orders max = kr353_infrastructure_slots }
        clamp_temp_variable = { var = kr353_infrastructure_orders min = 0 max = kr353_available_civilians }
        for_loop_effect = {
            start = 0
            end = kr353_infrastructure_orders
            value = kr353_order_index
            random_owned_controlled_state = {
                limit = {
                    has_state_flag = kr115_home has_state_flag = kr115_eligible has_variable = kr115_i_base
                    is_fully_controlled_by = GER can_construct_building = infrastructure
                    check_variable = { building_level@infrastructure < 10 }
                    NOT = { has_state_flag = kr353_crisis_infrastructure_order }
                }
                set_variable = { kr353_infrastructure_at_order = building_level@infrastructure }
                set_state_flag = { flag = kr353_crisis_infrastructure_order days = 150 value = 1 }
                add_building_construction = { type = infrastructure level = 1 instant_build = no }
            }
        }

        # Paid-time public-works completion fallback for AI GER (immune to engine 0.20 infra queue prio):
        # Once 80/80 CIVs are done (or after 1938.1.1) and GER has >= 15 active civilian factories,
        # completes 1 infrastructure level every 12 days (or 18 days if < 45 available civs) until goal met.
        if = {
            limit = {
                is_ai = yes
                check_variable = { kr115_capped_infra < kr419_crisis_infrastructure_goal }
                check_variable = { num_of_civilian_factories_available_for_projects > 14 }
                OR = {
                    NOT = { check_variable = { kr115_capped_civ < kr353_crisis_civilian_goal } }
                    date > 1938.1.1
                }
            }
            add_to_variable = { bicekr_ger_infra_work = 1 }
            set_temp_variable = { bicekr_ger_infra_step = 18 }
            if = {
                limit = { check_variable = { num_of_civilian_factories_available_for_projects > 44 } }
                set_temp_variable = { bicekr_ger_infra_step = 12 }
            }
            if = {
                limit = { NOT = { check_variable = { bicekr_ger_infra_work < bicekr_ger_infra_step } } }
                set_variable = { bicekr_ger_infra_work = 0 }
                random_owned_controlled_state = {
                    limit = {
                        has_state_flag = kr115_home has_state_flag = kr115_eligible has_variable = kr115_i_base
                        is_fully_controlled_by = GER
                        check_variable = { building_level@infrastructure < 10 }
                    }
                    add_building_construction = { type = infrastructure level = 1 instant_build = yes }
                }
            }
        }
    }
}
"""
        write_txt_lf(p_353, new_353)
        stats["ai_construction_patched"] += 1

    # 4e. common/ai_strategy/KR_major_construction_351.txt:
    #     - Exempt energy deficits (`energy_cost > max_energy_production`) from power_plant suppression
    #     - Exempt AI GER during active Tarnow-Baade from infrastructure suppression
    p_351 = out / "common/ai_strategy/KR_major_construction_351.txt"
    if p_351.is_file():
        txt = read_text_safe(p_351)
        changed = False
        old_351_pw = "AND = { tag = GER has_country_flag = kr115_tb_plan has_country_flag = kr115_crisis_active check_variable = { kr115_built_power < 10 } }"
        new_351_pw = (
            "check_variable = { energy_cost > max_energy_production } "
            "AND = { tag = GER has_country_flag = kr115_tb_plan has_country_flag = kr115_crisis_active NOT = { has_country_flag = kr115_construction_complete } check_variable = { kr115_built_power < 10 } }"
        )
        if old_351_pw in txt:
            txt = txt.replace(old_351_pw, new_351_pw, 1)
            changed = True
        old_351_inf = "NOT = { OR = { AND = { OR = { tag = ENG tag = FRA } kr063_plan_active = yes"
        new_351_inf = (
            "NOT = { OR = { "
            "AND = { tag = GER has_country_flag = kr115_tb_plan has_country_flag = kr115_crisis_active NOT = { has_country_flag = kr115_construction_complete } check_variable = { kr115_capped_infra < kr419_crisis_infrastructure_goal } } "
            "AND = { OR = { tag = ENG tag = FRA } kr063_plan_active = yes"
        )
        if old_351_inf in txt:
            txt = txt.replace(old_351_inf, new_351_inf, 1)
            changed = True
        if changed:
            write_txt_lf(p_351, txt)
            stats["ai_construction_patched"] += 1

    # 4f. common/ai_strategy/KR_GER_crisis_115.txt:
    #     - Add `include_locked = no` + `is_ai = yes` + `NOT = { has_country_flag = kr115_construction_complete }`
    #     - Rebalance weights so power_plant (6000) & infrastructure (5000) outrank industrial_complex (1200)
    #     - Add per-state `kr115_build_infra_<state>` for all 32 German home states
    #     - Add `bicekr_ger_tb_finish_power_and_infra_first` (hard CIV freeze once 80/80 or at war)
    #       and `bicekr_ger_energy_deficit_power_plant` (prevents wartime 114% energy grid collapse)
    p_115_ai = out / "common/ai_strategy/KR_GER_crisis_115.txt"
    if p_115_ai.is_file():
        blocks: list[str] = []
        for sid in GER_HOME_STATES:
            blocks.append(
                f"kr115_build_civilian_{sid} = {{\n"
                f"allowed = {{ original_tag = GER }}\n"
                f"enable = {{ tag = GER is_ai = yes has_war = no has_country_flag = kr115_tb_plan has_country_flag = kr115_crisis_active NOT = {{ has_country_flag = kr115_construction_complete }}\n"
                f"check_variable = {{ kr115_capped_civ < kr353_crisis_civilian_goal }}\n"
                f"{sid} = {{ has_state_flag = kr115_eligible is_owned_by = GER is_controlled_by = GER free_building_slots = {{ building = industrial_complex size > 0 include_locked = no }} }}\n"
                f"}}\n"
                f"abort_when_not_enabled = yes\n"
                f"ai_strategy = {{ type = build_building id = industrial_complex target = {sid} value = 1200 }}\n"
                f"}}"
            )
        for sid in GER_HOME_STATES:
            blocks.append(
                f"kr115_build_power_{sid} = {{\n"
                f"allowed = {{ original_tag = GER }}\n"
                f"enable = {{ tag = GER is_ai = yes has_country_flag = kr115_tb_plan has_country_flag = kr115_crisis_active NOT = {{ has_country_flag = kr115_construction_complete }}\n"
                f"check_variable = {{ kr115_built_power < 10 }}\n"
                f"{sid} = {{ has_state_flag = kr115_eligible is_owned_by = GER is_controlled_by = GER free_building_slots = {{ building = power_plant size > 0 include_locked = no }} }}\n"
                f"}}\n"
                f"abort_when_not_enabled = yes\n"
                f"ai_strategy = {{ type = build_building id = power_plant target = {sid} value = 6000 }}\n"
                f"}}"
            )
        for sid in GER_HOME_STATES:
            blocks.append(
                f"kr115_build_infra_{sid} = {{\n"
                f"allowed = {{ original_tag = GER }}\n"
                f"enable = {{ tag = GER is_ai = yes has_country_flag = kr115_tb_plan has_country_flag = kr115_crisis_active NOT = {{ has_country_flag = kr115_construction_complete }}\n"
                f"check_variable = {{ kr115_capped_infra < kr419_crisis_infrastructure_goal }}\n"
                f"{sid} = {{ has_state_flag = kr115_eligible is_owned_by = GER is_controlled_by = GER check_variable = {{ building_level@infrastructure < 10 }} }}\n"
                f"}}\n"
                f"abort_when_not_enabled = yes\n"
                f"ai_strategy = {{ type = build_building id = infrastructure target = {sid} value = 5000 }}\n"
                f"}}"
            )
        blocks.append(
            "bicekr_ger_tb_finish_power_and_infra_first = {\n"
            "allowed = { original_tag = GER }\n"
            "enable = {\n"
            " tag = GER is_ai = yes has_capitulated = no\n"
            " has_country_flag = kr115_tb_plan has_country_flag = kr115_crisis_active\n"
            " NOT = { has_country_flag = kr115_construction_complete }\n"
            " OR = {\n"
            "  NOT = { check_variable = { kr115_capped_civ < kr353_crisis_civilian_goal } }\n"
            "  has_war = yes\n"
            " }\n"
            "}\n"
            "abort_when_not_enabled = yes\n"
            "ai_strategy = { type = build_building id = industrial_complex value = -9999 }\n"
            "ai_strategy = { type = build_building id = steel_refinery value = -9999 }\n"
            "ai_strategy = { type = build_building id = aluminium_refinery value = -9999 }\n"
            "ai_strategy = { type = build_building id = tank_assembly value = -9999 }\n"
            "ai_strategy = { type = build_building id = air_assembly value = -9999 }\n"
            "ai_strategy = { type = build_building id = artillery_assembly value = -9999 }\n"
            "ai_strategy = { type = build_building id = engine_assembly value = -9999 }\n"
            "ai_strategy = { type = build_building id = power_plant value = 8000 }\n"
            "ai_strategy = { type = build_building id = infrastructure value = 8000 }\n"
            "}"
        )
        blocks.append(
            "bicekr_ger_energy_deficit_power_plant = {\n"
            "allowed = { original_tag = GER }\n"
            "enable = {\n"
            " tag = GER is_ai = yes has_capitulated = no\n"
            " check_variable = { energy_cost > max_energy_production }\n"
            "}\n"
            "abort_when_not_enabled = yes\n"
            "ai_strategy = { type = build_building id = power_plant value = 1200 }\n"
            "}"
        )
        write_txt_lf(p_115_ai, "\n".join(blocks) + "\n")
        stats["ai_construction_patched"] += 1

    # 5. Raise Germany's armored division target/cap into the 18-22 range:
    #    Previously `kr682_armour_ratio = 0.095` gave only 14-16 panzer divisions at 150-170 total divisions.
    #    Raise ratios (0.125 base / 0.130 war+1y / 0.135 war+2y) with caps 20 (pre-war, 18-20) -> 22 (wartime).
    p_682_arm = out / "common/scripted_effects/KR_GER_armour_goal_682.txt"
    if p_682_arm.is_file():
        new_682 = """kr682_set_german_armour_goal = {
 set_temp_variable = { kr682_armour_goal = kr682_armour_basis }
 set_temp_variable = { kr682_armour_ratio = 0.125 }
 set_temp_variable = { kr682_armour_cap = 20 }
 if = {
  limit = { OR = { has_country_flag = { flag = kr604_entry days > 730 } date > 1941.12.31 } }
  set_temp_variable = { kr682_armour_ratio = 0.135 }
  set_temp_variable = { kr682_armour_cap = 22 }
 }
 else_if = {
  limit = { OR = { has_country_flag = { flag = kr604_entry days > 365 } date > 1940.12.31 } }
  set_temp_variable = { kr682_armour_ratio = 0.130 }
  set_temp_variable = { kr682_armour_cap = 22 }
 }
 multiply_temp_variable = { kr682_armour_goal = kr682_armour_ratio }
 clamp_temp_variable = { var = kr682_armour_goal min = 0 max = kr682_armour_cap }
 set_temp_variable = { kr682_armour_fraction = kr682_armour_goal }
 round_temp_variable = kr682_armour_goal
 if = { limit = { check_variable = { kr682_armour_goal > kr682_armour_fraction } } subtract_from_temp_variable = { kr682_armour_goal = 1 } }
}
"""
        write_txt_lf(p_682_arm, new_682)
        stats["ger_armor_goal_patched"] = 1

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
    # 0. Raise RUS division cap in KR_unit_limits_410.txt from 300 -> 340 (user requested 330-350),
    #    and rebalance Entente division caps (CAN/IMP <= 50, NFA <= 35, Entente minor allies -20%)
    p_ul = out / "common/scripted_effects/KR_unit_limits_410.txt"
    if p_ul.is_file():
        txt = read_text_safe(p_ul)
        old_cap = "if = { limit = { tag = RUS } set_variable = { kr410_max_divisions = 300 }"
        new_cap = "if = { limit = { tag = RUS } set_variable = { kr410_max_divisions = 340 }"
        cnt = txt.count(old_cap)
        if cnt:
            txt = txt.replace(old_cap, new_cap)
            stats["rus_div_cap_340"] = cnt

        old_chi_cap = "clamp_variable = { var = kr410_max_divisions max = 120 }"
        new_chi_cap = "clamp_variable = { var = kr410_max_divisions max = 135 }"
        if old_chi_cap in txt:
            txt = txt.replace(old_chi_cap, new_chi_cap)
            stats["chi_div_cap_135"] = 1

        entente_caps_calc = (
            " if = { limit = { is_ai = yes OR = { tag = CAN tag = IMP } has_war = yes NOT = { has_global_flag = kr085_us_war_over } any_enemy_country = { OR = { tag = USA tag = WCA tag = APG tag = ACC } } } clamp_variable = { var = kr410_max_divisions max = 65 } }\n"
            " else_if = { limit = { is_ai = yes OR = { tag = CAN tag = IMP } } clamp_variable = { var = kr410_max_divisions max = 50 } }\n"
            " else_if = { limit = { is_ai = yes tag = NFA NOT = { OR = { has_country_flag = bicekr_nfa_homecoming_done owns_state = 16 } } } clamp_variable = { var = kr410_max_divisions max = 35 } }\n"
            " else_if = { limit = { is_ai = yes tag = NFA } clamp_variable = { var = kr410_max_divisions max = 80 } }\n"
            " else_if = { limit = { is_ai = yes tag = FNG has_war = yes } clamp_variable = { var = kr410_max_divisions max = 58 } }\n"
            " else_if = { limit = { is_ai = yes tag = FNG } clamp_variable = { var = kr410_max_divisions max = 46 } }\n"
            " else_if = { limit = { is_ai = yes tag = JAP OR = { has_war_with = GER has_war_with = GEA has_war_with = USA has_war_with = RUS has_war_with = ENG } } clamp_variable = { var = kr410_max_divisions max = 150 } }\n"
            " else_if = { limit = { is_ai = yes tag = JAP } clamp_variable = { var = kr410_max_divisions max = 120 } }\n"
            " else_if = { limit = { is_ai = yes OR = { is_in_faction_with = IMP is_in_faction_with = CAN is_in_faction_with = NFA } NOT = { tag = USA tag = WCA tag = APG tag = ACC tag = GBR tag = GBP tag = ENG tag = FRA tag = CAN tag = IMP tag = NFA } } multiply_variable = { kr410_max_divisions = 0.80 } round_variable = kr410_max_divisions }\n"
        )
        entente_caps_clamp = (
            " if = { limit = { is_ai = yes OR = { tag = CAN tag = IMP } has_war = yes NOT = { has_global_flag = kr085_us_war_over } any_enemy_country = { OR = { tag = USA tag = WCA tag = APG tag = ACC } } } clamp_variable = { var = kr410_max_divisions max = 65 } }\n"
            " else_if = { limit = { is_ai = yes OR = { tag = CAN tag = IMP } } clamp_variable = { var = kr410_max_divisions max = 50 } }\n"
            " else_if = { limit = { is_ai = yes tag = NFA NOT = { OR = { has_country_flag = bicekr_nfa_homecoming_done owns_state = 16 } } } clamp_variable = { var = kr410_max_divisions max = 35 } }\n"
            " else_if = { limit = { is_ai = yes tag = NFA } clamp_variable = { var = kr410_max_divisions max = 80 } }\n"
            " else_if = { limit = { is_ai = yes tag = FNG has_war = yes } clamp_variable = { var = kr410_max_divisions max = 58 } }\n"
            " else_if = { limit = { is_ai = yes tag = FNG } clamp_variable = { var = kr410_max_divisions max = 46 } }\n"
            " else_if = { limit = { is_ai = yes tag = JAP OR = { has_war_with = GER has_war_with = GEA has_war_with = USA has_war_with = RUS has_war_with = ENG } } clamp_variable = { var = kr410_max_divisions max = 150 } }\n"
            " else_if = { limit = { is_ai = yes tag = JAP } clamp_variable = { var = kr410_max_divisions max = 120 } }\n"
        )
        old_anchor1 = " clr_country_flag = kr410_calculation_busy"
        old_anchor2 = " set_temp_variable = { kr340_division_goal = kr410_max_divisions }"
        ent_applied = 0
        if old_anchor1 in txt and "clamp_variable = { var = kr410_max_divisions max = 50 }" not in txt:
            txt = txt.replace(old_anchor1, entente_caps_calc + old_anchor1, 1)
            ent_applied += 1
        if old_anchor2 in txt and txt.count("clamp_variable = { var = kr410_max_divisions max = 50 }") < 2:
            txt = txt.replace(old_anchor2, entente_caps_clamp + old_anchor2, 1)
            ent_applied += 1
        if ent_applied:
            stats["entente_caps_patched"] = ent_applied
        if cnt or ent_applied:
            write_txt_lf(p_ul, txt)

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

    # 7. Rebalance RUS front troop allocation: lean screening forces on Finland & Caucasus,
    #    concentrate overwhelming infantry & armor superiority on Belarus / Ukraine / Germany!
    rus_front_strat = """# BICE-KR Standalone: Russia Front Allocation Priority
# Prevents AI Russia from over-committing divisions to Finland & the Caucasus
# while ensuring clear numerical & armored superiority on the Belarus-Ukraine-Germany main front.

bicekr_rus_main_west_front_priority = {
\tallowed = { original_tag = RUS }
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tOR = {
\t\t\thas_war_with = GER
\t\t\thas_war_with = UKR
\t\t\thas_war_with = BLR
\t\t\tdate > 1939.6.1
\t\t}
\t}
\tabort_when_not_enabled = yes
\t# Throttle secondary fronts (Finland & Caucasus) so Russia holds them with lean garrisons
\tai_strategy = { type = front_unit_request tag = FIN value = -65 }
\tai_strategy = { type = front_armor_score id = FIN value = -2500 }
\tai_strategy = { type = front_unit_request tag = GEO value = -70 }
\tai_strategy = { type = front_unit_request tag = AZR value = -70 }
\tai_strategy = { type = front_unit_request tag = ARM value = -70 }
\tai_strategy = { type = front_unit_request tag = TUR value = -65 }
\tai_strategy = { type = front_unit_request tag = PER value = -70 }
\tai_strategy = { type = front_unit_request tag = RSA value = -70 }
\t# Concentrate decisive manpower & armored spearheads on Ukraine, Belarus, and Germany
\tai_strategy = { type = front_unit_request tag = UKR value = 180 }
\tai_strategy = { type = front_unit_request tag = BLR value = 180 }
\tai_strategy = { type = front_unit_request tag = GER value = 200 }
\tai_strategy = { type = front_unit_request tag = POL value = 130 }
\tai_strategy = { type = front_unit_request tag = LIT value = 100 }
\tai_strategy = { type = front_unit_request tag = BAT value = 80 }
\tai_strategy = { type = front_armor_score id = UKR value = 900 }
\tai_strategy = { type = front_armor_score id = BLR value = 900 }
\tai_strategy = { type = front_armor_score id = GER value = 900 }
}
"""
    write_txt_lf(out / "common/ai_strategy/zz_bicekr_rus_front_priority.txt", rus_front_strat)
    stats["rus_front_priority_written"] = 1

    # 8. Plan B: Replace AI RUS infinite weekly 100% equipment printer (`kr330_ai_equipment_topup`)
    #    with a gentle monthly emergency floor:
    #      - Only fires when real field rifle fill ratio < 65% (checked at most once every 30 days)
    #      - Strips all positive surplus buffers (+1400/+1700/+120/etc.) and refills only 12% of the gap
    #        so AI Russia avoids 0% collapse without ever maintaining cheated 100% equipment vs GER+AUS+Wall!
    p_r330 = out / "common/scripted_effects/KR_RUS_formations_330.txt"
    if p_r330.is_file():
        txt = read_text_safe(p_r330)
        old_top = "if = { limit = { tag = RUS is_ai = yes has_capitulated = no has_country_flag = kr330_war_formed kr324_has_major_enemy = yes }"
        new_top = (
            "if = { limit = {\n"
            "        tag = RUS is_ai = yes has_capitulated = no has_country_flag = kr330_war_formed kr324_has_major_enemy = yes\n"
            "        NOT = { has_country_flag = bicekr_rus_topup_cooldown }\n"
            "        check_variable = { num_target_equipment_in_armies@infantry_equipment > 500 }\n"
            "        set_temp_variable = { bicekr_rus_fill = num_equipment_in_armies@infantry_equipment }\n"
            "        divide_temp_variable = { bicekr_rus_fill = num_target_equipment_in_armies@infantry_equipment }\n"
            "        check_variable = { bicekr_rus_fill < 0.65 }\n"
            "    }\n"
            "        set_country_flag = { flag = bicekr_rus_topup_cooldown days = 30 value = 1 }"
        )
        if old_top in txt:
            txt = txt.replace(old_top, new_top, 1)
            # Strip surplus buffers (`add = 1400` etc.) and cap refill to 12% of deficit
            txt = re.sub(r"subtract = kr330_available add = \d+ \}\s*\}", "subtract = kr330_available } }\n        multiply_temp_variable = { kr330_gap = 0.12 }", txt)
            write_txt_lf(p_r330, txt)
            stats["rus_wartime_topup_capped_plan_b"] = 1

    # 9. Tone down RUS kr607_march_victory (+15% -> +8% attack/defence) for fair GER+AUS+Wall vs RUS balance
    p_w607 = out / "common/ideas/KR_RUS_winter_entry_607.txt"
    if p_w607.is_file():
        txt = read_text_safe(p_w607)
        old_mv = "modifier = { army_attack_factor = 0.15 army_defence_factor = 0.15 }"
        new_mv = "modifier = { army_attack_factor = 0.08 army_defence_factor = 0.08 }"
        if old_mv in txt:
            write_txt_lf(p_w607, txt.replace(old_mv, new_mv, 1))
            stats["rus_march_victory_nerfed"] = 1

    # 10. Post-France GER Eastern Front concentration (`kr743_ger_finish_russia_off`):
    #     Remove deadlocking `infantry_equipment > 0` hard-block & add +160 East front_unit_request
    p_gf682 = out / "common/ai_strategy/KR_german_fronts_682.txt"
    if p_gf682.is_file():
        txt = read_text_safe(p_gf682)
        old_fin = (
            "  OR = {\n"
            "   NOT = { country_exists = FRA }\n"
            "   FRA = { has_capitulated = yes surrender_progress > 0.80 }\n"
            "  }\n"
            "  has_equipment = { infantry_equipment > 0 }\n"
            "  has_manpower > 0"
        )
        new_fin = (
            "  OR = {\n"
            "   NOT = { country_exists = FRA }\n"
            "   FRA = { has_capitulated = yes surrender_progress > 0.80 }\n"
            "  }\n"
            "  has_manpower > 0"
        )
        old_fin_eff = ' ai_strategy = { type = front_armor_score id = "RUS" value = 1200 }'
        new_fin_eff = (
            ' ai_strategy = { type = front_unit_request country_trigger = { kr604_east_enemy = yes has_war_with = FROM } '
            'state_trigger = { kr682_german_east_main_state = yes } value = 160 }\n'
            ' ai_strategy = { type = front_armor_score id = "RUS" value = 1200 }'
        )
        changed = False
        if old_fin in txt:
            txt = txt.replace(old_fin, new_fin, 1)
            changed = True
        if old_fin_eff in txt and "state_trigger = { kr682_german_east_main_state = yes } value = 160" not in txt:
            txt = txt.replace(old_fin_eff, new_fin_eff, 1)
            changed = True
        if changed:
            write_txt_lf(p_gf682, txt)
            stats["ger_post_france_east_fixed"] = 1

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
    #    Explicitly exempts pre-war civil wars (Spain, Italy, ACW + Canadian ACW intervention) so
    #    low-stockpile civil war militias and pre-WW2 unification pushes NEVER freeze in stalemate!
    cw_exempt = (
        "\t\tNOT = { AND = { has_global_flag = spanish_civil_war original_tag = SPA } }\n"
        "\t\tNOT = { AND = { OR = { original_tag = SRI original_tag = ITA original_tag = SIC original_tag = PAP original_tag = SRD original_tag = VNC } any_enemy_country = { kr230_is_italian_tag = yes } NOT = { has_war_with = GER } NOT = { has_war_with = FRA } NOT = { has_war_with = ENG } NOT = { has_war_with = AUS } } }\n"
        "\t\tNOT = { AND = { has_global_flag = kr085_us_real_war NOT = { has_global_flag = kr085_us_war_over } OR = { tag = USA tag = WCA tag = APG tag = ACC tag = NEE AND = { OR = { tag = IMP tag = CAN is_in_faction_with = IMP } any_enemy_country = { OR = { tag = USA tag = WCA tag = APG tag = ACC } } NOT = { has_war_with = ENG } NOT = { has_war_with = FRA } NOT = { has_war_with = GER } } } } }\n"
    )
    brake_txt = f"""# BICE-KR Standalone: Universal AI Equipment-Preservation Brake
# Overrides aggressive front_control strategies (300..360) whenever an AI nation
# is draining its army equipment without stockpile reserves, preventing suicide attacks.
# Exempts pre-war civil wars (Spain, Italy, ACW & Canadian ACW intervention) so they resolve before WW2.

# Tier 1 (Priority 365): Moderate equipment strain (< 88% rifles in field + < 1500 stockpile)
# -> Switch from rush/balanced to careful local exploitation only (ratio = 0.75).
bicekr_ai_moderate_equipment_caution = {{
\tallowed = {{ always = yes }}
\tenable = {{
\t\tis_ai = yes
\t\thas_war = yes
\t\thas_capitulated = no
{cw_exempt}\t\thas_equipment = {{ infantry_equipment < 1500 }}
\t\tcheck_variable = {{ num_target_equipment_in_armies@infantry_equipment > 500 }}
\t\tset_temp_variable = {{ bicekr_inf_fill = num_equipment_in_armies@infantry_equipment }}
\t\tdivide_temp_variable = {{ bicekr_inf_fill = num_target_equipment_in_armies@infantry_equipment }}
\t\tcheck_variable = {{ bicekr_inf_fill < 0.88 }}
\t}}
\tabort_when_not_enabled = yes
\tai_strategy = {{
\t\ttype = front_control
\t\tcountry_trigger = {{ has_war_with = FROM }}
\t\tratio = 0.75
\t\tpriority = 365
\t\tordertype = front
\t\texecution_type = careful
\t\texecute_order = yes
\t}}
}}

# Tier 2 (Priority 420): Severe equipment shortage (< 500 stockpile AND either < 80% rifles
# in field, or < 88% rifles + < 65% artillery) -> Halt offensive battleplans & dig in to refit!
bicekr_ai_low_equipment_hold = {{
\tallowed = {{ always = yes }}
\tenable = {{
\t\tis_ai = yes
\t\thas_war = yes
\t\thas_capitulated = no
{cw_exempt}\t\thas_equipment = {{ infantry_equipment < 500 }}
\t\tcheck_variable = {{ num_target_equipment_in_armies@infantry_equipment > 500 }}
\t\tset_temp_variable = {{ bicekr_inf_fill = num_equipment_in_armies@infantry_equipment }}
\t\tdivide_temp_variable = {{ bicekr_inf_fill = num_target_equipment_in_armies@infantry_equipment }}
\t\tOR = {{
\t\t\tcheck_variable = {{ bicekr_inf_fill < 0.80 }}
\t\t\tAND = {{
\t\t\t\tcheck_variable = {{ bicekr_inf_fill < 0.88 }}
\t\t\t\tcheck_variable = {{ num_target_equipment_in_armies@artillery_equipment > 100 }}
\t\t\t\tset_temp_variable = {{ bicekr_art_fill = num_equipment_in_armies@artillery_equipment }}
\t\t\t\tdivide_temp_variable = {{ bicekr_art_fill = num_target_equipment_in_armies@artillery_equipment }}
\t\t\t\tcheck_variable = {{ bicekr_art_fill < 0.65 }}
\t\t\t}}
\t\t}}
\t}}
\tabort_when_not_enabled = yes
\tai_strategy = {{
\t\ttype = front_control
\t\tcountry_trigger = {{ has_war_with = FROM }}
\t\tratio = 0.0
\t\tpriority = 420
\t\tordertype = front
\t\texecution_type = careful
\t\texecute_order = no
\t\tmanual_attack = no
\t}}
}}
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
\t\tis_ai = yes
\t\tNOT = { is_in_faction_with = AUS }
\t\tNOT = { is_subject_of = AUS }
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = diplo_action_desire id = AUS target = non_aggression_pact value = -1000 }
\tai_strategy = { type = diplo_action_acceptance id = AUS target = non_aggression_pact value = -1000 }
}

bicekr_belgrade_no_ger_nap = {
\tallowed = { OR = { original_tag = SER original_tag = ROM original_tag = GRE } }
\tenable = {
\t\tis_ai = yes
\t\tNOT = { is_in_faction_with = GER }
\t\tNOT = { is_subject_of = GER }
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = diplo_action_desire id = GER target = non_aggression_pact value = -1000 }
\tai_strategy = { type = diplo_action_acceptance id = GER target = non_aggression_pact value = -1000 }
}
"""
    write_txt_lf(out / "common/ai_strategy/zz_bicekr_aus_belgrade_no_nap.txt", aus_bpl_no_nap)
    stats["aus_belgrade_no_nap_written"] = 1

    # 9. Austria Italian Front AI Discipline: stop suicidal Alpine frontal assaults into Northern Italy!
    #    - Hold the Alpine mountain wall (Tyrol/Trentino/Upper Alps: 39, 153, 783, 835, 836, 762, 158)
    #      with `careful` + `execute_order = no` + `manual_attack = no` (priority 335).
    #    - Restrict offensive advances into Italy (SRI/ITA/SIC/PAP/VNC) to `careful` with `ratio = 0.70`
    #      (only attack with strong local superiority & planning bonus) and concentrate armor/breakthroughs
    #      on the flat Friuli/Veneto/Emilia Po Valley corridor (759, 160, 161, 159) instead of mountains!
    aus_ita_ai = """# BICE-KR Standalone: Austria Italian Front Offensive Discipline
# Prevents AI Austria from bleeding manpower & equipment in suicidal Alpine mountain assaults.

bicekr_aus_alpine_mountain_hold = {
\tallowed = { original_tag = AUS }
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tany_enemy_country = {
\t\t\tOR = {
\t\t\t\toriginal_tag = SRI
\t\t\t\toriginal_tag = ITA
\t\t\t\toriginal_tag = SIC
\t\t\t\toriginal_tag = PAP
\t\t\t\toriginal_tag = VNC
\t\t\t\toriginal_tag = SRD
\t\t\t}
\t\t}
\t}
\tabort_when_not_enabled = yes
\t# Do NOT launch frontal assaults across the Tyrol / Trentino / Piedmont Alpine wall
\tai_strategy = {
\t\ttype = front_control
\t\tcountry_trigger = {
\t\t\tOR = {
\t\t\t\toriginal_tag = SRI
\t\t\t\toriginal_tag = ITA
\t\t\t\toriginal_tag = SIC
\t\t\t\toriginal_tag = PAP
\t\t\t\toriginal_tag = VNC
\t\t\t\toriginal_tag = SRD
\t\t\t}
\t\t\thas_war_with = FROM
\t\t}
\t\tstate = 39
\t\tstate = 153
\t\tstate = 783
\t\tstate = 158
\t\tstate = 762
\t\tstate = 835
\t\tstate = 836
\t\tratio = 0.75
\t\tpriority = 380
\t\tordertype = front
\t\texecution_type = careful
\t\texecute_order = no
\t\tmanual_attack = no
\t}
\t# Keep armor & heavy spearheads out of the Alpine passes
\tai_strategy = {
\t\ttype = force_concentration_front_factor
\t\tstate = 39 state = 153 state = 783 state = 158 state = 762
\t\tratio = 0.0
\t\tvalue = -600
\t}
\t# On the flat Friuli/Veneto/Po Valley corridor, advance carefully ONLY with clear local superiority
\tai_strategy = {
\t\ttype = front_control
\t\tcountry_trigger = {
\t\t\tOR = {
\t\t\t\toriginal_tag = SRI
\t\t\t\toriginal_tag = ITA
\t\t\t\toriginal_tag = SIC
\t\t\t\toriginal_tag = PAP
\t\t\t\toriginal_tag = VNC
\t\t\t\toriginal_tag = SRD
\t\t\t}
\t\t\thas_war_with = FROM
\t\t}
\t\tstate = 759
\t\tstate = 160
\t\tstate = 159
\t\tstate = 161
\t\tstate = 162
\t\tstate = 736
\t\tstate = 488
\t\tratio = 0.70
\t\tpriority = 325
\t\tordertype = front
\t\texecution_type = careful
\t\texecute_order = yes
\t}
\t# Focus breakthrough concentration onto the flat Venetian / Po Valley lowlands
\tai_strategy = {
\t\ttype = force_concentration_target_weight
\t\tstate = 759 state = 160 state = 161 state = 159
\t\tvalue = 220
\t}
}
"""
    write_txt_lf(out / "common/ai_strategy/zz_bicekr_aus_italian_front.txt", aus_ita_ai)
    stats["aus_italian_front_written"] = 1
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

        # GER army-refit guard: when Germany has an infantry rifle deficit (e.g. right after Battle of France),
        # temporarily ease air factory share from 34-39% -> 22% so mil factories refill Wehrmacht ground equipment!
        old_ger_b = " else_if = { limit = { tag = GER has_country_flag = kr684_armour_quota_full } multiply_temp_variable = { kr455_budget = 0.39 } }"
        new_ger_b = (
            " else_if = { limit = { tag = GER has_equipment = { infantry_equipment < 0 } } multiply_temp_variable = { kr455_budget = 0.22 } }\n"
            " else_if = { limit = { tag = GER has_country_flag = kr684_armour_quota_full } multiply_temp_variable = { kr455_budget = 0.39 } }"
        )
        if old_ger_b in txt:
            txt = txt.replace(old_ger_b, new_ger_b, 1)
            stats["air_455_patched"] += 1

        # Upgrade RUS air budget: 0.12 pre-modern -> 0.24 once Yak-1/LaGG-1/LaGG-3/MiG-1 unlocks (was 0.08!)
        old_rus_b = " else_if = { limit = { tag = RUS } multiply_temp_variable = { kr455_budget = 0.08 } }"
        new_rus_b = (
            " else_if = { limit = { tag = RUS OR = { has_tech = tech_yak_1_equipment_1 has_tech = tech_lagg_1_equipment_1 has_tech = tech_lagg_3_equipment_1 has_tech = tech_mig_1_equipment_1 } } multiply_temp_variable = { kr455_budget = 0.24 } }\n"
            " else_if = { limit = { tag = RUS } multiply_temp_variable = { kr455_budget = 0.12 } }"
        )
        if old_rus_b in txt:
            txt = txt.replace(old_rus_b, new_rus_b, 1)
            stats["air_455_patched"] += 1

        # Prefer D.520 (FRA), Hurricane (pre-Spitfire ENG), & Yak-1/7/9 (RUS pre-LaGG-3) over obsolete biplanes/I-16!
        old_sel = (
            "if = { limit = { OR = { has_country_flag = ai_production/fighter_equipment NOT = { has_global_flag = ai_country_defence } } has_design_based_on = fighter_equipment } set_variable = { kr455_selected@token:fighter_equipment = 1 } set_temp_variable = { kr455_has_fighter = 1 } add_to_temp_variable = { kr455_weight_total = 50 } }"
        )
        new_sel = (
            "if = { limit = { OR = { AND = { tag = FRA has_tech = tech_d_520_fighter_equipment_1 NOT = { has_tech = tech_ms_450_fighter_equipment_1 } } AND = { tag = ENG has_tech = tech_hawker_hurricane_equipment_1 NOT = { has_tech = tech_spitfire_equipment_1 } } } OR = { has_country_flag = ai_production/mr_fighter_equipment NOT = { has_global_flag = ai_country_defence } } has_design_based_on = mr_fighter_equipment } set_variable = { kr455_selected@token:mr_fighter_equipment = 1 } set_temp_variable = { kr455_has_fighter = 1 } add_to_temp_variable = { kr455_weight_total = 50 } }\n"
            "else_if = { limit = { tag = RUS has_tech = tech_yak_1_equipment_1 NOT = { has_tech = tech_lagg_3_equipment_1 } OR = { has_country_flag = ai_production/fighter_alt_equipment NOT = { has_global_flag = ai_country_defence } } has_design_based_on = fighter_alt_equipment } set_variable = { kr455_selected@token:fighter_alt_equipment = 1 } set_temp_variable = { kr455_has_fighter = 1 } add_to_temp_variable = { kr455_weight_total = 50 } }\n"
            "else_if = { limit = { OR = { has_country_flag = ai_production/fighter_equipment NOT = { has_global_flag = ai_country_defence } } has_design_based_on = fighter_equipment } set_variable = { kr455_selected@token:fighter_equipment = 1 } set_temp_variable = { kr455_has_fighter = 1 } add_to_temp_variable = { kr455_weight_total = 50 } }"
        )
        if old_sel in txt:
            txt = txt.replace(old_sel, new_sel, 1)
            stats["air_455_patched"] += 1

        # Give ENG, FRA, & RUS the same 70/20/10 fighter/CAS/TAC split as GER & AUS
        old_split = "OR = { tag = GER tag = AUS }"
        new_split = "OR = { tag = GER tag = AUS tag = ENG tag = FRA tag = RUS }"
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
                "enable = { is_ai = yes date > 1937.12.31 has_capitulated = no NOT = { tag = ENG } NOT = { tag = GER } NOT = { tag = FRA } NOT = { tag = RUS } }",
            ),
            (
                """kr350_russian_air_restrained = {
    allowed = { tag = RUS }
    enable = { kr771_rus_refitting = no date > 1937.12.31 is_ai = yes has_capitulated = no check_variable = { ai_ignore_air_production = 0 } num_of_military_factories > 19 }
    abort_when_not_enabled = yes
    ai_strategy = { type = equipment_variant_production_factor id = fighter_equipment value = 25 }
    ai_strategy = { type = equipment_variant_production_factor id = fighter_alt_equipment value = 15 }""",
                """kr350_russian_air_restrained = {
    allowed = { tag = RUS }
    enable = { is_ai = yes has_capitulated = no check_variable = { ai_ignore_air_production = 0 } num_of_military_factories > 19 OR = { has_tech = tech_yak_1_equipment_1 has_tech = tech_lagg_1_equipment_1 has_tech = tech_lagg_3_equipment_1 has_tech = tech_mig_1_equipment_1 } }
    abort_when_not_enabled = yes
    ai_strategy = { type = air_factory_balance value = 15 }
    ai_strategy = { type = equipment_variant_production_factor id = fighter_equipment value = 140 }
    ai_strategy = { type = equipment_variant_production_factor id = fighter_alt_equipment value = 145 }
    ai_strategy = { type = equipment_variant_production_factor id = interceptor_equipment value = 90 }
    ai_strategy = { type = build_airplane id = fighter value = 140 }""",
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

    # 2b. Soften kr771_rus_retool_air_share (-40 -> -15, and disable once modern Soviet fighters unlock)
    p330 = out / "common/ai_strategy/KR_RUS_production_330.txt"
    if p330.is_file():
        txt = read_text_safe(p330)
        old_retool = (
            "kr771_rus_retool_air_share = {\n"
            "    allowed = { tag = RUS }\n"
            "    enable = { kr771_rus_refitting = yes has_war = no }\n"
            "    abort_when_not_enabled = yes\n"
            "    ai_strategy = { type = air_factory_balance value = -40 }\n"
            "}"
        )
        new_retool = (
            "kr771_rus_retool_air_share = {\n"
            "    allowed = { tag = RUS }\n"
            "    enable = { kr771_rus_refitting = yes has_war = no NOT = { OR = { has_tech = tech_yak_1_equipment_1 has_tech = tech_lagg_1_equipment_1 has_tech = tech_mig_1_equipment_1 } } }\n"
            "    abort_when_not_enabled = yes\n"
            "    ai_strategy = { type = air_factory_balance value = -15 }\n"
            "}"
        )
        if old_retool in txt:
            write_txt_lf(p330, txt.replace(old_retool, new_retool, 1))
            stats["air_350_patched"] += 1

    # 3. KR_ai_management_110.txt: advance ENG Spitfire I/II, FRA MS.406/410/D.520, & RUS Yak-1/LaGG/MiG/Il-2 AI research dates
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
            (
                "NOT = { has_country_flag = kr110_desired_rus_fighter } date > 1939.12.31 NOT = { OR = { has_tech = tech_yak_1_equipment_1",
                "NOT = { has_country_flag = kr110_desired_rus_fighter } date > 1939.3.31 NOT = { OR = { has_tech = tech_yak_1_equipment_1",
            ),
            (
                "NOT = { has_country_flag = kr110_desired_rus_fighter } date > 1939.12.31 NOT = { OR = { has_tech = tech_lagg_1_equipment_1",
                "NOT = { has_country_flag = kr110_desired_rus_fighter } date > 1939.4.30 NOT = { OR = { has_tech = tech_lagg_1_equipment_1",
            ),
            (
                "NOT = { has_country_flag = kr110_desired_rus_fighter } date > 1940.12.31 NOT = { OR = { has_tech = tech_lagg_3_equipment_1",
                "NOT = { has_country_flag = kr110_desired_rus_fighter } date > 1940.3.31 NOT = { OR = { has_tech = tech_lagg_3_equipment_1",
            ),
            (
                "NOT = { has_country_flag = kr110_desired_rus_interceptor } date > 1939.12.31 NOT = { OR = { has_tech = tech_mig_1_equipment_1",
                "NOT = { has_country_flag = kr110_desired_rus_interceptor } date > 1939.4.30 NOT = { OR = { has_tech = tech_mig_1_equipment_1",
            ),
            (
                "NOT = { has_country_flag = kr110_desired_rus_interceptor } date > 1940.12.31 NOT = { OR = { has_tech = tech_mig_3_equipment_1",
                "NOT = { has_country_flag = kr110_desired_rus_interceptor } date > 1940.4.30 NOT = { OR = { has_tech = tech_mig_3_equipment_1",
            ),
            (
                "NOT = { has_country_flag = kr110_desired_rus_ground_support } date > 1940.12.31 NOT = { OR = { has_tech = tech_il_2_equipment_1",
                "NOT = { has_country_flag = kr110_desired_rus_ground_support } date > 1940.3.31 NOT = { OR = { has_tech = tech_il_2_equipment_1",
            ),
        ]
        for old_s, new_s in date_shifts:
            if old_s in txt:
                txt = txt.replace(old_s, new_s, 1)
                stats["air_110_dates_patched"] += 1
        if stats["air_110_dates_patched"]:
            write_txt_lf(p110, txt)

    return stats


def patch_fra_armor_quality(out: Path) -> dict[str, int]:
    """
    Upgrade France (FRA) armored division quality to match Germany (GER):
      1. `KR_major_formations_342.txt` (effect & ai_templates), `history/units/kr342_fra_armor*.txt`,
         and `KR_formation_availability_381.txt`:
         - Upgrade 1938+ `kr342_fra_armor` from weak cavalry tanks (`5 trm_cavalry_armor + 2 artillery_brigade_mot`)
           to full Medium Armor (`6 motorized + 5 trm_medium_armor + 2 artillery_brigade_mot_med`).
         - Unblock `kr342_fra_armor_late` (was locked behind vanilla `tech_trm_medium_tank_chassis_fra_sarl42_1`
           which KR FRA never researches, and `date > 1940.12.31`) -> unlock at `date > 1939.12.31` with
           `mechanised_infantry` + KR medium tank techs (`f40_s40g1`/`f42_s40g1b`/any medium tank design) and
           upgrade its infantry core from `6 motorized` -> `6 mechanized` (exact parity with `kr342_ger_armor_late`).
      2. `KR_major_342.txt`:
         - Count `trm_medium_tank_chassis` for `kr342_fra_armor` and `mechanized_equipment` for `kr342_fra_armor_late`.
         - Raise FRA armor division share from `0.10` -> `0.18` (comparable to GER `0.20` and ENG `0.24`).
      3. `KR_major_air_armour_350.txt`:
         - Cut off `kr350_fra_light_1/2/3` and `kr350_fra_light` once medium tanks unlock (matching GER's light tank
           cutoff) so FRA stops wasting factories on obsolete H35/H39/R35 light tanks in 1939-1940.
         - Raise `kr354_fra_medium_armour_1/2/3` min factories from `3/6/9` -> `4/8/12` (matching GER) and
           production factor from `75` -> `95`.
      4. `templates_FRA.txt`:
         - Retire legacy slow foot-infantry + light-tank `FRA_light_armor_role_1` once medium armor is ready.
    """
    stats = {
        "fra_342_effect_patched": 0,
        "fra_342_oob_patched": 0,
        "fra_342_aitemp_patched": 0,
        "fra_381_legal_patched": 0,
        "fra_342_goal_patched": 0,
        "fra_350_prod_patched": 0,
        "fra_legacy_light_retired": 0,
    }

    # 1a. KR_major_formations_342.txt (scripted_effect)
    p_eff = out / "common/scripted_effects/KR_major_formations_342.txt"
    if p_eff.is_file():
        txt = read_text_safe(p_eff)
        old_early = "has_country_flag = kr342_fra_armor } date > 1937.12.31 has_tech = gw_artillery has_tech = interwar_antiair has_tech = interwar_antitank has_tech = motorised_infantry has_tech = subtech_recon_mot_1 has_tech = tech_Headquarters has_tech = tech_engineers has_tech = tech_liaison_cars has_tech = tech_logistics_company has_tech = tech_maintenance_company has_tech = tech_trm_cavalry_tank_chassis_fra_s35_1 }"
        new_early = "has_country_flag = kr342_fra_armor } date > 1937.12.31 has_tech = gw_artillery has_tech = interwar_antiair has_tech = interwar_antitank has_tech = motorised_infantry has_tech = subtech_recon_mot_1 has_tech = tech_Headquarters has_tech = tech_engineers has_tech = tech_liaison_cars has_tech = tech_logistics_company has_tech = tech_maintenance_company OR = { has_tech = tech_trm_medium_tank_chassis_fra_d2_1 has_tech = kbi092_tech_model_fra_f38_s35 has_design_based_on = trm_medium_tank_chassis } }"
        if old_early in txt:
            txt = txt.replace(old_early, new_early, 1)
            stats["fra_342_effect_patched"] += 1

        old_late = "has_country_flag = kr342_fra_armor_late } date > 1940.12.31 has_tech = gw_artillery has_tech = interwar_antiair has_tech = interwar_antitank has_tech = motorised_infantry has_tech = subtech_recon_mot_1 has_tech = tech_Headquarters has_tech = tech_engineers has_tech = tech_liaison_cars has_tech = tech_logistics_company has_tech = tech_maintenance_company has_tech = tech_trm_medium_tank_chassis_fra_sarl42_1 }"
        new_late = "has_country_flag = kr342_fra_armor_late } date > 1939.12.31 has_tech = gw_artillery has_tech = interwar_antiair has_tech = interwar_antitank has_tech = mechanised_infantry has_tech = subtech_recon_mot_1 has_tech = tech_Headquarters has_tech = tech_engineers has_tech = tech_liaison_cars has_tech = tech_logistics_company has_tech = tech_maintenance_company OR = { has_tech = kbi092_tech_model_fra_f40_s40g1 has_tech = kbi092_tech_model_fra_f42_s40g1b has_tech = tech_trm_medium_tank_chassis_fra_sarl42_1 has_design_based_on = trm_medium_tank_chassis } }"
        if old_late in txt:
            txt = txt.replace(old_late, new_late, 1)
            stats["fra_342_effect_patched"] += 1
        if stats["fra_342_effect_patched"]:
            write_txt_lf(p_eff, txt)

    # 1b. history/units/kr342_fra_armor.txt & kr342_fra_armor_late.txt
    oob_early = out / "history/units/kr342_fra_armor.txt"
    if oob_early.is_file():
        txt = read_text_safe(oob_early)
        new_txt = txt.replace("trm_cavalry_armor", "trm_medium_armor").replace("artillery_brigade_mot ", "artillery_brigade_mot_med ")
        if new_txt != txt:
            write_txt_lf(oob_early, new_txt)
            stats["fra_342_oob_patched"] += 1

    oob_late = out / "history/units/kr342_fra_armor_late.txt"
    if oob_late.is_file():
        txt = read_text_safe(oob_late)
        new_txt = txt.replace("motorized = {", "mechanized = {")
        if new_txt != txt:
            write_txt_lf(oob_late, new_txt)
            stats["fra_342_oob_patched"] += 1

    # 1c. common/ai_templates/KR_major_formations_342.txt
    p_ait = out / "common/ai_templates/KR_major_formations_342.txt"
    if p_ait.is_file():
        txt = read_text_safe(p_ait)
        m_blk = re.search(r"kr342_fra_medium_armor_role\s*=\s*\{", txt)
        if m_blk:
            o = txt.index("{", m_blk.start())
            d = 0
            e = len(txt)
            for j in range(o, len(txt)):
                if txt[j] == "{":
                    d += 1
                elif txt[j] == "}":
                    d -= 1
                    if d == 0:
                        e = j + 1
                        break
            blk = txt[m_blk.start() : e]
            new_blk = blk.replace(
                "check_variable = { num_equipment@trm_cavalry_tank_chassis > 199 }",
                "check_variable = { num_equipment@trm_medium_tank_chassis > 199 }",
            ).replace(
                "regiments = { motorized = 6 trm_cavalry_armor = 5 artillery_brigade_mot_med = 2 }",
                "regiments = { motorized = 6 trm_medium_armor = 5 artillery_brigade_mot_med = 2 }",
            )
            # Upgrade late profile from motorized -> mechanized (matching GER)
            late_idx = new_blk.find("kr342_fra_armor_late_profile")
            if late_idx != -1:
                head = new_blk[:late_idx]
                tail = new_blk[late_idx:]
                tail = tail.replace(
                    "check_variable = { num_equipment@motorized_equipment > 514 }",
                    "check_variable = { num_equipment@mechanized_equipment > 479 }",
                ).replace(
                    "regiments = { motorized = 6 trm_medium_armor = 5 artillery_brigade_mot_med = 2 }",
                    "regiments = { mechanized = 6 trm_medium_armor = 5 artillery_brigade_mot_med = 2 }",
                )
                new_blk = head + tail
            if new_blk != blk:
                write_txt_lf(p_ait, txt[: m_blk.start()] + new_blk + txt[e:])
                stats["fra_342_aitemp_patched"] = 1

    # 1d. common/scripted_triggers/KR_formation_availability_381.txt
    p_381 = out / "common/scripted_triggers/KR_formation_availability_381.txt"
    if p_381.is_file():
        txt = read_text_safe(p_381)
        lines = txt.splitlines()
        changed = False
        for i, ln in enumerate(lines):
            if ln.startswith("kr381_legal_kr342_fra_armor_profile ="):
                nln = ln.replace("has_design_based_on = trm_cavalry_tank_chassis", "has_design_based_on = trm_medium_tank_chassis")
                if nln != ln:
                    lines[i] = nln
                    changed = True
                    stats["fra_381_legal_patched"] += 1
            elif ln.startswith("kr381_legal_kr342_fra_armor_late_profile ="):
                nln = ln.replace("OR = { has_tech = motorised_infantry }", "OR = { has_tech = mechanised_infantry }").replace(
                    "has_design_based_on = motorized_equipment has_design_based_on = infantry_uniforms has_design_based_on = trm_medium_tank_chassis",
                    "has_design_based_on = mechanized_equipment has_design_based_on = infantry_uniforms has_design_based_on = trm_medium_tank_chassis",
                )
                if nln != ln:
                    lines[i] = nln
                    changed = True
                    stats["fra_381_legal_patched"] += 1
        if changed:
            write_txt_lf(p_381, "\n".join(lines) + "\n")

    # 2. common/scripted_effects/KR_major_342.txt (FRA armor share 0.10 -> 0.18 + medium/mech resource counts)
    p_342 = out / "common/scripted_effects/KR_major_342.txt"
    if p_342.is_file():
        txt = read_text_safe(p_342)
        old_fra_goal = (
            "        set_temp_variable = { kr342_medium_armor_goal = kr340_division_goal }\n"
            "        multiply_temp_variable = { kr342_medium_armor_goal = 0.1 }\n"
            "        set_temp_variable = { kr342_best = 0 }\n"
            "        if = { limit = { has_country_flag = kr342_fra_armor }\n"
            "            set_temp_variable = { kr342_supported = kr342_medium_armor_goal }\n"
            "            set_temp_variable = { kr342_resource_pool = { value = num_equipment@trm_cavalry_tank_chassis\n"
            "                add = num_equipment_in_armies@trm_cavalry_tank_chassis } }"
        )
        new_fra_goal = (
            "        set_temp_variable = { kr342_medium_armor_goal = kr340_division_goal }\n"
            "        multiply_temp_variable = { kr342_medium_armor_goal = 0.18 }\n"
            "        set_temp_variable = { kr342_best = 0 }\n"
            "        if = { limit = { has_country_flag = kr342_fra_armor }\n"
            "            set_temp_variable = { kr342_supported = kr342_medium_armor_goal }\n"
            "            set_temp_variable = { kr342_resource_pool = { value = num_equipment@trm_medium_tank_chassis\n"
            "                add = num_equipment_in_armies@trm_medium_tank_chassis } }"
        )
        if old_fra_goal in txt:
            txt = txt.replace(old_fra_goal, new_fra_goal, 1)
            stats["fra_342_goal_patched"] += 1
        old_fra_late_mech = (
            "        if = { limit = { has_country_flag = kr342_fra_armor_late }\n"
            "            set_temp_variable = { kr342_supported = kr342_medium_armor_goal }\n"
            "            set_temp_variable = { kr342_resource_pool = { value = num_equipment@trm_medium_tank_chassis\n"
            "                add = num_equipment_in_armies@trm_medium_tank_chassis } }\n"
            "            clamp_temp_variable = { var = kr342_resource_pool min = 0 }\n"
            "            divide_temp_variable = { kr342_resource_pool = 200 }\n"
            "            clamp_temp_variable = { var = kr342_supported max = kr342_resource_pool }\n"
            "            set_temp_variable = { kr342_resource_pool = { value = num_equipment@motorized_equipment\n"
            "                add = num_equipment_in_armies@motorized_equipment } }\n"
            "            clamp_temp_variable = { var = kr342_resource_pool min = 0 }\n"
            "            divide_temp_variable = { kr342_resource_pool = 515 }"
        )
        new_fra_late_mech = (
            "        if = { limit = { has_country_flag = kr342_fra_armor_late }\n"
            "            set_temp_variable = { kr342_supported = kr342_medium_armor_goal }\n"
            "            set_temp_variable = { kr342_resource_pool = { value = num_equipment@trm_medium_tank_chassis\n"
            "                add = num_equipment_in_armies@trm_medium_tank_chassis } }\n"
            "            clamp_temp_variable = { var = kr342_resource_pool min = 0 }\n"
            "            divide_temp_variable = { kr342_resource_pool = 200 }\n"
            "            clamp_temp_variable = { var = kr342_supported max = kr342_resource_pool }\n"
            "            set_temp_variable = { kr342_resource_pool = { value = num_equipment@mechanized_equipment\n"
            "                add = num_equipment_in_armies@mechanized_equipment } }\n"
            "            clamp_temp_variable = { var = kr342_resource_pool min = 0 }\n"
            "            divide_temp_variable = { kr342_resource_pool = 480 }"
        )
        if old_fra_late_mech in txt:
            txt = txt.replace(old_fra_late_mech, new_fra_late_mech, 1)
            stats["fra_342_goal_patched"] += 1
        if stats["fra_342_goal_patched"]:
            write_txt_lf(p_342, txt)

    # 3. KR_major_air_armour_350.txt: stop FRA light-tank spam once medium tanks unlock & raise FRA medium factories
    p_350 = out / "common/ai_strategy/KR_major_air_armour_350.txt"
    if p_350.is_file():
        txt = read_text_safe(p_350)
        fra_med_gate = "NOT = { OR = { has_tech = tech_trm_medium_tank_chassis_fra_d2_1 has_country_flag = kr092_model_fra_f38_s35_created has_design_based_on = trm_medium_tank_chassis } }"
        for old_s, new_s in [
            (
                "has_tech = tech_trm_french_armour has_design_based_on = trm_light_tank_chassis",
                f"has_tech = tech_trm_french_armour {fra_med_gate} has_design_based_on = trm_light_tank_chassis",
            ),
            (
                "has_tech = tech_trm_french_armour num_of_military_factories > 19 has_design_based_on = trm_light_tank_chassis",
                f"has_tech = tech_trm_french_armour {fra_med_gate} num_of_military_factories > 19 has_design_based_on = trm_light_tank_chassis",
            ),
            (
                "ai_strategy = { type = equipment_variant_production_factor id = trm_medium_tank_chassis value = 75 }",
                "ai_strategy = { type = equipment_variant_production_factor id = trm_medium_tank_chassis value = 95 }",
            ),
            (
                "ai_strategy = { type = equipment_production_min_factories_archetype id = trm_medium_tank_chassis value = 3 }",
                "ai_strategy = { type = equipment_production_min_factories_archetype id = trm_medium_tank_chassis value = 4 }",
            ),
            (
                "ai_strategy = { type = equipment_production_min_factories_archetype id = trm_medium_tank_chassis value = 6 }",
                "ai_strategy = { type = equipment_production_min_factories_archetype id = trm_medium_tank_chassis value = 8 }",
            ),
            (
                "ai_strategy = { type = equipment_production_min_factories_archetype id = trm_medium_tank_chassis value = 9 }",
                "ai_strategy = { type = equipment_production_min_factories_archetype id = trm_medium_tank_chassis value = 12 }",
            ),
        ]:
            cnt = txt.count(old_s)
            if cnt:
                txt = txt.replace(old_s, new_s)
                stats["fra_350_prod_patched"] += cnt
        if stats["fra_350_prod_patched"]:
            write_txt_lf(p_350, txt)

    # 4. templates_FRA.txt: disable legacy foot-infantry light-tank template once FRA has medium tanks
    p_tf = out / "common/ai_templates/templates_FRA.txt"
    if p_tf.is_file():
        txt = read_text_safe(p_tf)
        old_la = "modifier = { add = 140 has_country_flag = { flag = ai_light_armor_template value = 1 } }"
        new_la = "modifier = { add = 140 has_country_flag = { flag = ai_light_armor_template value = 1 } NOT = { OR = { has_country_flag = kr342_fra_armor has_design_based_on = trm_medium_tank_chassis } } }"
        if old_la in txt:
            txt = txt.replace(old_la, new_la, 1)
            write_txt_lf(p_tf, txt)
            stats["fra_legacy_light_retired"] = 1

    # 5. Fix the 15x missing gun breakthrough bug on ALL 10 British & French KR tank guns in KR_tank_modules_092.txt
    #    (base had additive breakthrough = 0.09..0.28 instead of native BICE 1.50..4.30!)
    p_mod92 = out / "common/units/equipment/modules/KR_tank_modules_092.txt"
    if p_mod92.is_file():
        txt = read_text_safe(p_mod92)
        gun_brk_fixes = {
            "kbi092_trm_weapon_c_eng_40_2pdr": "2.40",
            "kbi092_trm_weapon_c_eng_57_6pdr_mk3": "3.22",
            "kbi092_trm_weapon_c_eng_57_6pdr_mk5": "3.25",
            "kbi092_trm_weapon_c_eng_75_mk5": "2.90",
            "kbi092_trm_weapon_c_eng_76_mk2": "3.80",
            "kbi092_trm_weapon_c_eng_76_17pdr": "4.30",
            "kbi092_trm_weapon_c_fra_37_sa38": "1.50",
            "kbi092_trm_weapon_c_fra_47_sa34": "1.70",
            "kbi092_trm_weapon_c_fra_47_sa35": "2.25",
            "kbi092_trm_weapon_c_fra_75_apx": "3.25",
        }
        guns_fixed = 0
        for gname, target_brk in gun_brk_fixes.items():
            m = re.search(rf"(?m)^\t{re.escape(gname)}\s*=\s*\{{", txt)
            if not m:
                continue
            o = txt.index("{", m.start())
            d = 0
            e = len(txt)
            for j in range(o, len(txt)):
                if txt[j] == "{":
                    d += 1
                elif txt[j] == "}":
                    d -= 1
                    if d == 0:
                        e = j + 1
                        break
            blk = txt[m.start() : e]
            new_blk, n = re.subn(r"(\bbreakthrough\s*=\s*)0\.[0-9]+", rf"\g<1>{target_brk}", blk, count=1)
            if n:
                txt = txt[: m.start()] + new_blk + txt[e:]
                guns_fixed += 1
        if guns_fixed:
            write_txt_lf(p_mod92, txt)
            stats["eng_fra_gun_brk_fixed"] = guns_fixed

    # 6. Upgrade Britain (ENG) armored divisions:
    #    - Fix kr342_eng_armor OOB light arty -> medium arty (`artillery_brigade_mot_med`)
    #    - Unblock dead kr342_eng_armor_late (was locked behind vanilla `tech_trm_medium_tank_chassis_eng_mk8_1`
    #      & `trm_medium_tank_chassis` which KR ENG never uses; ENG's cruiser/medium tanks m1..m5 use `trm_cavalry_tank_chassis`)
    #      -> unlock at 1940+ with `mechanised_infantry` + `6 mechanized + 5 trm_cavalry_armor + 2 artillery_brigade_mot_med`!
    eng_fixed = 0
    if p_eff.is_file():
        txt = read_text_safe(p_eff)
        old_eng_e = "has_country_flag = kr342_eng_armor } date > 1937.12.31 has_tech = gw_artillery has_tech = interwar_antiair has_tech = interwar_antitank has_tech = motorised_infantry has_tech = subtech_recon_mot_1 has_tech = tech_Headquarters has_tech = tech_engineers has_tech = tech_liaison_cars has_tech = tech_logistics_company has_tech = tech_maintenance_company has_tech = tech_trm_cavalry_tank_chassis_eng_mk1_1 }"
        new_eng_e = "has_country_flag = kr342_eng_armor } date > 1937.12.31 has_tech = gw_artillery has_tech = interwar_antiair has_tech = interwar_antitank has_tech = motorised_infantry has_tech = subtech_recon_mot_1 has_tech = tech_Headquarters has_tech = tech_engineers has_tech = tech_liaison_cars has_tech = tech_logistics_company has_tech = tech_maintenance_company OR = { has_tech = tech_trm_cavalry_tank_chassis_eng_mk1_1 has_tech = kbi092_tech_model_eng_m1 has_design_based_on = trm_cavalry_tank_chassis } }"
        if old_eng_e in txt:
            txt = txt.replace(old_eng_e, new_eng_e, 1)
            eng_fixed += 1
        old_eng_l = "has_country_flag = kr342_eng_armor_late } date > 1940.12.31 has_tech = gw_artillery has_tech = interwar_antiair has_tech = interwar_antitank has_tech = motorised_infantry has_tech = subtech_recon_mot_1 has_tech = tech_Headquarters has_tech = tech_engineers has_tech = tech_liaison_cars has_tech = tech_logistics_company has_tech = tech_maintenance_company has_tech = tech_trm_medium_tank_chassis_eng_mk8_1 }"
        new_eng_l = "has_country_flag = kr342_eng_armor_late } date > 1939.12.31 has_tech = gw_artillery has_tech = interwar_antiair has_tech = interwar_antitank has_tech = mechanised_infantry has_tech = subtech_recon_mot_1 has_tech = tech_Headquarters has_tech = tech_engineers has_tech = tech_liaison_cars has_tech = tech_logistics_company has_tech = tech_maintenance_company OR = { has_tech = kbi092_tech_model_eng_m2 has_tech = kbi092_tech_model_eng_m3 has_design_based_on = trm_cavalry_tank_chassis } }"
        if old_eng_l in txt:
            txt = txt.replace(old_eng_l, new_eng_l, 1)
            eng_fixed += 1
        if eng_fixed:
            write_txt_lf(p_eff, txt)

    eng_oob_e = out / "history/units/kr342_eng_armor.txt"
    if eng_oob_e.is_file():
        t = read_text_safe(eng_oob_e)
        nt = t.replace("artillery_brigade_mot ", "artillery_brigade_mot_med ")
        if nt != t:
            write_txt_lf(eng_oob_e, nt)
            eng_fixed += 1

    eng_oob_l = out / "history/units/kr342_eng_armor_late.txt"
    if eng_oob_l.is_file():
        t = read_text_safe(eng_oob_l)
        nt = t.replace("motorized = {", "mechanized = {").replace("trm_medium_armor", "trm_cavalry_armor")
        if nt != t:
            write_txt_lf(eng_oob_l, nt)
            eng_fixed += 1

    if p_ait.is_file():
        txt = read_text_safe(p_ait)
        m_blk = re.search(r"kr342_eng_medium_armor_role\s*=\s*\{", txt)
        if m_blk:
            o = txt.index("{", m_blk.start())
            d = 0
            e = len(txt)
            for j in range(o, len(txt)):
                if txt[j] == "{":
                    d += 1
                elif txt[j] == "}":
                    d -= 1
                    if d == 0:
                        e = j + 1
                        break
            blk = txt[m_blk.start() : e]
            late_idx = blk.find("kr342_eng_armor_late_profile")
            if late_idx != -1:
                head = blk[:late_idx]
                tail = blk[late_idx:]
                tail = (
                    tail.replace(
                        "check_variable = { num_equipment@motorized_equipment > 514 }",
                        "check_variable = { num_equipment@mechanized_equipment > 479 }",
                    )
                    .replace(
                        "check_variable = { num_equipment@trm_medium_tank_chassis > 199 }",
                        "check_variable = { num_equipment@trm_cavalry_tank_chassis > 199 }",
                    )
                    .replace(
                        "regiments = { motorized = 6 trm_medium_armor = 5 artillery_brigade_mot_med = 2 }",
                        "regiments = { mechanized = 6 trm_cavalry_armor = 5 artillery_brigade_mot_med = 2 }",
                    )
                )
                new_blk = head + tail
                if new_blk != blk:
                    write_txt_lf(p_ait, txt[: m_blk.start()] + new_blk + txt[e:])
                    eng_fixed += 1

    if p_381.is_file():
        txt = read_text_safe(p_381)
        lines = txt.splitlines()
        changed = False
        for i, ln in enumerate(lines):
            if ln.startswith("kr381_legal_kr342_eng_armor_late_profile ="):
                nln = (
                    ln.replace("OR = { has_tech = motorised_infantry }", "OR = { has_tech = mechanised_infantry }")
                    .replace(
                        "has_design_based_on = motorized_equipment has_design_based_on = infantry_uniforms has_design_based_on = trm_medium_tank_chassis",
                        "has_design_based_on = mechanized_equipment has_design_based_on = infantry_uniforms has_design_based_on = trm_cavalry_tank_chassis",
                    )
                )
                if nln != ln:
                    lines[i] = nln
                    changed = True
                    eng_fixed += 1
        if changed:
            write_txt_lf(p_381, "\n".join(lines) + "\n")

    if p_342.is_file():
        txt = read_text_safe(p_342)
        old_eng_pool = (
            "        if = { limit = { has_country_flag = kr342_eng_armor_late }\n"
            "            set_temp_variable = { kr342_supported = kr342_medium_armor_goal }\n"
            "            set_temp_variable = { kr342_resource_pool = { value = num_equipment@trm_medium_tank_chassis\n"
            "                add = num_equipment_in_armies@trm_medium_tank_chassis } }"
        )
        new_eng_pool = (
            "        if = { limit = { has_country_flag = kr342_eng_armor_late }\n"
            "            set_temp_variable = { kr342_supported = kr342_medium_armor_goal }\n"
            "            set_temp_variable = { kr342_resource_pool = { value = num_equipment@trm_cavalry_tank_chassis\n"
            "                add = num_equipment_in_armies@trm_cavalry_tank_chassis } }"
        )
        if old_eng_pool in txt:
            write_txt_lf(p_342, txt.replace(old_eng_pool, new_eng_pool, 1))
            eng_fixed += 1

    if p_350.is_file():
        txt = read_text_safe(p_350)
        old_ec = "ai_strategy = { type = equipment_variant_production_factor id = trm_cavalry_tank_chassis value = 55 }"
        new_ec = "ai_strategy = { type = equipment_variant_production_factor id = trm_cavalry_tank_chassis value = 90 }"
        if old_ec in txt:
            # First occurrence is kr350_eng_cruiser
            write_txt_lf(p_350, txt.replace(old_ec, new_ec, 1))
            eng_fixed += 1

    stats["eng_armor_fixed"] = eng_fixed
    return stats


GEA_NAVAL_OOB = """# BICE-KR Standalone: German East Asia (GEA) Ostasienflotte Opening Navy
# Faithful 1:1 port of Kaiserreich's formidable Ostasienflotte (140 warships + 7 slipways)
# onto native BICE-KR NRM hulls and `kr118_naval_opening` Imperial German ship variants.

units = {
	fleet = {
		name = "Ostasienflotte"
		naval_base = 12299 # Singapore
		task_force = {
			name = "I. Flugzeugträgerkampfgruppe"
			location = 12299 # Singapore
			ship = { name = "SMS Rhein" definition = light_carrier start_experience_factor = 0.25 equipment = { nrm_ship_hull_carrier_cruiser = { amount = 1 owner = GEA version_name = "Rhein Class" } } }
			ship = { name = "SMS Weser" definition = fleet_carrier start_experience_factor = 0.25 equipment = { nrm_ship_hull_carrier_capital = { amount = 1 owner = GEA version_name = "Weser Class" } } }
			ship = { name = "SMS Elbe" definition = fleet_carrier start_experience_factor = 0.25 equipment = { nrm_ship_hull_carrier_capital = { amount = 1 owner = GEA version_name = "Weser Class" } } }
			ship = { name = "SMS Bayern" definition = battleship start_experience_factor = 0.25 equipment = { nrm_ship_hull_capital_1 = { amount = 1 owner = GEA version_name = "Bayern Class" } } }
			ship = { name = "SMS Sachsen" definition = battleship start_experience_factor = 0.25 equipment = { nrm_ship_hull_capital_1 = { amount = 1 owner = GEA version_name = "Bayern Class" } } }
			ship = { name = "SMS Baden" definition = battleship start_experience_factor = 0.25 equipment = { nrm_ship_hull_capital_1 = { amount = 1 owner = GEA version_name = "Bayern Class" } } }
			ship = { name = "SMS Württemberg" definition = battleship start_experience_factor = 0.25 equipment = { nrm_ship_hull_capital_1 = { amount = 1 owner = GEA version_name = "Bayern Class" } } }
			ship = { name = "SMS Prinz Heinrich" definition = battle_cruiser start_experience_factor = 0.25 equipment = { nrm_ship_hull_capital_1 = { amount = 1 owner = GEA version_name = "Prinz Heinrich Class" } } }
			ship = { name = "SMS Prinz Adalbert" definition = battle_cruiser start_experience_factor = 0.25 equipment = { nrm_ship_hull_capital_1 = { amount = 1 owner = GEA version_name = "Prinz Heinrich Class" } } }
			ship = { name = "SMS Yorck" definition = heavy_cruiser start_experience_factor = 0.25 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "Yorck Class" } } }
			ship = { name = "SMS Roon" definition = heavy_cruiser start_experience_factor = 0.25 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "Yorck Class" } } }
			ship = { name = "SMS Blücher" definition = heavy_cruiser start_experience_factor = 0.25 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "Yorck Class" } } }
			ship = { name = "SMS Dresden" definition = light_cruiser start_experience_factor = 0.20 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "Cöln Class" } } }
			ship = { name = "SMS Wiesbaden" definition = light_cruiser start_experience_factor = 0.20 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "Cöln Class" } } }
			ship = { name = "SMS Magdeburg" definition = light_cruiser start_experience_factor = 0.20 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "Cöln Class" } } }
			ship = { name = "SMS Leipzig" definition = light_cruiser start_experience_factor = 0.20 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "Cöln Class" } } }
			ship = { name = "SMS Rostock" definition = light_cruiser start_experience_factor = 0.20 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "Cöln Class" } } }
			ship = { name = "SMS Frauenlob" definition = light_cruiser start_experience_factor = 0.20 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "Cöln Class" } } }
			ship = { name = "SMS Dortmund" definition = light_cruiser start_experience_factor = 0.20 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "Hamburg Class" } } }
			ship = { name = "SMS H245" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS H246" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS H247" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS H248" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS V249" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS V250" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS V251" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS V252" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS V253" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS V200" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
		}
		task_force = {
			name = "I. Schlacht Geschwader"
			location = 12299 # Singapore
			ship = { name = "SMS Elsaß" pride_of_the_fleet = yes definition = battleship start_experience_factor = 0.30 equipment = { nrm_ship_hull_capital_3 = { amount = 1 owner = GEA version_name = "Elsaß Class" } } }
			ship = { name = "SMS Pommern" definition = battleship start_experience_factor = 0.30 equipment = { nrm_ship_hull_capital_3 = { amount = 1 owner = GEA version_name = "Elsaß Class" } } }
			ship = { name = "SMS Graf von Waldersee" definition = battle_cruiser start_experience_factor = 0.25 equipment = { nrm_ship_hull_capital_1 = { amount = 1 owner = GEA version_name = "Prinz Heinrich Class" } } }
			ship = { name = "SMS Mackensen" definition = battle_cruiser start_experience_factor = 0.25 equipment = { nrm_ship_hull_capital_1 = { amount = 1 owner = GEA version_name = "Mackensen Class" } } }
			ship = { name = "SMS Graf Spee" definition = battle_cruiser start_experience_factor = 0.25 equipment = { nrm_ship_hull_capital_1 = { amount = 1 owner = GEA version_name = "Mackensen Class" } } }
			ship = { name = "SMS Prinz Eitel Friedrich" definition = battle_cruiser start_experience_factor = 0.25 equipment = { nrm_ship_hull_capital_1 = { amount = 1 owner = GEA version_name = "Mackensen Class" } } }
			ship = { name = "SMS Fürst Bismarck" definition = battle_cruiser start_experience_factor = 0.25 equipment = { nrm_ship_hull_capital_1 = { amount = 1 owner = GEA version_name = "Mackensen Class" } } }
			ship = { name = "SMS Würzburg" definition = light_cruiser start_experience_factor = 0.25 equipment = { nrm_ship_hull_cruiser_2 = { amount = 1 owner = GEA version_name = "Straßburg Class" } } }
			ship = { name = "SMS Hanover" definition = light_cruiser start_experience_factor = 0.25 equipment = { nrm_ship_hull_cruiser_2 = { amount = 1 owner = GEA version_name = "Straßburg Class" } } }
			ship = { name = "SMS Bonn" definition = light_cruiser start_experience_factor = 0.20 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "Hamburg Class" } } }
			ship = { name = "SMS Marienwerder" definition = light_cruiser start_experience_factor = 0.20 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "München Class" } } }
			ship = { name = "SMS Ansbach" definition = light_cruiser start_experience_factor = 0.20 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "München Class" } } }
			ship = { name = "SMS Bayreuth" definition = light_cruiser start_experience_factor = 0.20 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "München Class" } } }
			ship = { name = "SMS V254" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS V255" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS S256" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS S257" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS S258" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS S259" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS S260" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS S261" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS S262" definition = destroyer start_experience_factor = 0.20 equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
		}
		task_force = {
			name = "I. Aufklärungsgruppe"
			location = 13669 # Qingdao
			ship = { name = "SMS Admiral Scheer" definition = pocket_battleship start_experience_factor = 0.25 equipment = { nrm_ship_hull_panzerschiff_3 = { amount = 1 owner = GEA version_name = "Admiral Scheer Class" } } }
			ship = { name = "SMS Prinz Waldemar" definition = pocket_battleship start_experience_factor = 0.25 equipment = { nrm_ship_hull_panzerschiff_3 = { amount = 1 owner = GEA version_name = "Admiral Scheer Class" } } }
			ship = { name = "SMS Admiral Pohl" definition = pocket_battleship start_experience_factor = 0.25 equipment = { nrm_ship_hull_panzerschiff_3 = { amount = 1 owner = GEA version_name = "Admiral Scheer Class" } } }
			ship = { name = "SMS Friedrich Carl" definition = pocket_battleship start_experience_factor = 0.25 equipment = { nrm_ship_hull_panzerschiff_3 = { amount = 1 owner = GEA version_name = "Admiral Scheer Class" } } }
			ship = { name = "SMS Oldenburg" definition = light_cruiser start_experience_factor = 0.25 equipment = { nrm_ship_hull_cruiser_2 = { amount = 1 owner = GEA version_name = "Straßburg Class" } } }
			ship = { name = "SMS Bremen" definition = light_cruiser start_experience_factor = 0.25 equipment = { nrm_ship_hull_cruiser_2 = { amount = 1 owner = GEA version_name = "Straßburg Class" } } }
			ship = { name = "SMS Königsberg" definition = light_cruiser start_experience_factor = 0.20 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "Cöln Class" } } }
			ship = { name = "SMS Cöln" definition = light_cruiser start_experience_factor = 0.20 equipment = { nrm_ship_hull_cruiser_1 = { amount = 1 owner = GEA version_name = "Cöln Class" } } }
			ship = { name = "SMS Z1" definition = destroyer start_experience_factor = 0.25 equipment = { nrm_ship_hull_destroyer_2 = { amount = 1 owner = GEA version_name = "Zerstörer 1934" } } }
			ship = { name = "SMS Z2" definition = destroyer start_experience_factor = 0.25 equipment = { nrm_ship_hull_destroyer_2 = { amount = 1 owner = GEA version_name = "Zerstörer 1934" } } }
			ship = { name = "SMS Z3" definition = destroyer start_experience_factor = 0.25 equipment = { nrm_ship_hull_destroyer_2 = { amount = 1 owner = GEA version_name = "Zerstörer 1934" } } }
			ship = { name = "SMS Z4" definition = destroyer start_experience_factor = 0.25 equipment = { nrm_ship_hull_destroyer_2 = { amount = 1 owner = GEA version_name = "Zerstörer 1934" } } }
			ship = { name = "SMS Z5" definition = destroyer start_experience_factor = 0.25 equipment = { nrm_ship_hull_destroyer_2 = { amount = 1 owner = GEA version_name = "Zerstörer 1934" } } }
			ship = { name = "SMS Z6" definition = destroyer start_experience_factor = 0.25 equipment = { nrm_ship_hull_destroyer_2 = { amount = 1 owner = GEA version_name = "Zerstörer 1934" } } }
			ship = { name = "SMS Z7" definition = destroyer start_experience_factor = 0.25 equipment = { nrm_ship_hull_destroyer_2 = { amount = 1 owner = GEA version_name = "Zerstörer 1934" } } }
			ship = { name = "SMS Z8" definition = destroyer start_experience_factor = 0.25 equipment = { nrm_ship_hull_destroyer_2 = { amount = 1 owner = GEA version_name = "Zerstörer 1934" } } }
		}
		task_force = {
			name = "1. Torpedobootflottille"
			location = 12299 # Singapore
			ship = { name = "SMS S263" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS S264" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS S265" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS S266" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS S267" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS V268" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS V269" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "B97 Class" } } }
			ship = { name = "SMS V174" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
		}
		task_force = {
			name = "2. Torpedobootflottille"
			location = 4401 # Saigon
			ship = { name = "SMS V178" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V179" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V180" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V181" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V182" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V183" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V184" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V185" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
		}
		task_force = {
			name = "3. Torpedobootflottille"
			location = 12299 # Singapore
			ship = { name = "SMS V189" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V190" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V191" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V192" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V193" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V194" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V195" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V196" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
		}
		task_force = {
			name = "4. Torpedobootflottille"
			location = 13669 # Qingdao
			ship = { name = "SMS V175" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V176" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V177" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V186" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V187" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V188" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V197" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V198" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
			ship = { name = "SMS V199" definition = destroyer equipment = { nrm_ship_hull_destroyer_1 = { amount = 1 owner = GEA version_name = "V170 Class" } } }
		}
		task_force = {
			name = "I. U-Boots Flottille"
			location = 12299 # Singapore
			ship = { name = "SM U-235" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-236" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-237" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-238" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-239" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-240" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-241" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-242" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-243" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-244" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-245" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-246" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
		}
		task_force = {
			name = "II. U-Boots Flottille"
			location = 12299 # Singapore
			ship = { name = "SM U-247" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-248" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-249" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-250" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-251" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-252" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-253" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-254" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-255" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-256" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
		}
		task_force = {
			name = "III. U-Boots Flottille"
			location = 4119 # Haiphong
			ship = { name = "SM U-257" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-258" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-259" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-260" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-261" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-262" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-263" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-264" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-265" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
			ship = { name = "SM U-266" definition = coastal_submarine equipment = { nrm_ship_hull_submarine_small_2 = { amount = 1 owner = GEA version_name = "Type II" } } }
		}
		task_force = {
			name = "IV. U-Boots Flottille"
			location = 13669 # Qingdao
			ship = { name = "SM U-278" definition = patrol_submarine equipment = { nrm_ship_hull_submarine_3 = { amount = 1 owner = GEA version_name = "Type VII" } } }
			ship = { name = "SM U-279" definition = patrol_submarine equipment = { nrm_ship_hull_submarine_3 = { amount = 1 owner = GEA version_name = "Type VII" } } }
			ship = { name = "SM U-280" definition = patrol_submarine equipment = { nrm_ship_hull_submarine_3 = { amount = 1 owner = GEA version_name = "Type VII" } } }
			ship = { name = "SM U-281" definition = patrol_submarine equipment = { nrm_ship_hull_submarine_3 = { amount = 1 owner = GEA version_name = "Type VII" } } }
			ship = { name = "SM U-282" definition = patrol_submarine equipment = { nrm_ship_hull_submarine_3 = { amount = 1 owner = GEA version_name = "Type VII" } } }
			ship = { name = "SM U-283" definition = patrol_submarine equipment = { nrm_ship_hull_submarine_3 = { amount = 1 owner = GEA version_name = "Type VII" } } }
			ship = { name = "SM U-284" definition = patrol_submarine equipment = { nrm_ship_hull_submarine_3 = { amount = 1 owner = GEA version_name = "Type VII" } } }
			ship = { name = "SM U-285" definition = patrol_submarine equipment = { nrm_ship_hull_submarine_3 = { amount = 1 owner = GEA version_name = "Type VII" } } }
		}
	}
}

### Production ###
instant_effect = {
	add_equipment_production = {
		equipment = {
			type = nrm_ship_hull_carrier_2
			creator = "GEA"
			version_name = "Graf Zeppelin Class"
		}
		name = "SMS Graf Zeppelin"
		requested_factories = 2
		progress = 0.50
		amount = 1
	}
	add_equipment_production = {
		equipment = {
			type = nrm_ship_hull_carrier_2
			creator = "GEA"
			version_name = "Graf Zeppelin Class"
		}
		name = "SMS Peter Strasser"
		requested_factories = 2
		progress = 0.40
		amount = 1
	}
	add_equipment_production = {
		equipment = {
			type = nrm_ship_hull_capital_2
			creator = "GEA"
			version_name = "Scharnhorst Class"
		}
		name = "SMS Thüringen"
		requested_factories = 2
		progress = 0.85
		amount = 1
	}
	add_equipment_production = {
		equipment = {
			type = nrm_ship_hull_capital_2
			creator = "GEA"
			version_name = "Scharnhorst Class"
		}
		name = "SMS Braunschweig"
		requested_factories = 2
		progress = 0.75
		amount = 1
	}
	add_equipment_production = {
		equipment = {
			type = nrm_ship_hull_destroyer_2
			creator = "GEA"
			version_name = "Zerstörer 1934"
		}
		requested_factories = 2
		progress = 0.70
		amount = 1
	}
	add_equipment_production = {
		equipment = {
			type = nrm_ship_hull_destroyer_2
			creator = "GEA"
			version_name = "Zerstörer 1934"
		}
		requested_factories = 2
		progress = 0.60
		amount = 1
	}
	add_equipment_production = {
		equipment = {
			type = nrm_ship_hull_submarine_3
			creator = "GEA"
			version_name = "Type VII"
		}
		requested_factories = 1
		progress = 0.50
		amount = 1
	}
}
"""

GEA_HISTORY_NAVAL_BLOCK = """
# BICE-KR Standalone: German East Asia (GEA) Ostasienflotte Opening Navy & Naval Technologies
add_manpower = 150000
add_offsite_building = { type = dockyard level = 7 }
set_technology = {
	mtg_transport = 1
	early_ship_hull_submarine = 1
	basic_ship_hull_submarine = 1
	improved_ship_hull_submarine = 1
	early_ship_hull_light = 1
	basic_ship_hull_light = 1
	early_ship_hull_cruiser = 1
	basic_ship_hull_cruiser = 1
	improved_ship_hull_cruiser = 1
	early_ship_hull_heavy = 1
	basic_ship_hull_heavy = 1
	improved_ship_hull_heavy = 1
	early_ship_hull_carrier = 1
	basic_ship_hull_carrier = 1
	smoke_generator = 1
	basic_depth_charges = 1
	improved_depth_charges = 1
	sonar = 1
	improved_sonar = 1
	basic_cruiser_armor_scheme = 1
	improved_cruiser_armor_scheme = 1
	basic_heavy_armor_scheme = 1
	panzerschiffe = 1
	panzerschiffe_improved = 1
	pre_dreadnoughts = 1
	basic_naval_mines = 1
	submarine_mine_laying = 1
	early_fire_control_system = 1
	basic_fire_control_system = 1
	nrm_battery_basic = 1
	nrm_battery_early_6 = 1
	nrm_battery_early_8 = 1
	nrm_battery_early_11 = 1
	nrm_battery_early_12 = 1
	nrm_battery_early_14 = 1
	nrm_battery_early_15 = 1
	nrm_battery_early_16 = 1
	nrm_battery_improved_4 = 1
	nrm_battery_improved_5 = 1
	nrm_battery_improved_6 = 1
	nrm_battery_improved_8 = 1
	nrm_battery_improved_11 = 1
	nrm_battery_improved_12 = 1
	nrm_battery_improved_15 = 1
	nrm_battery_improved_18 = 1
	nrm_early_antiair = 1
	nrm_basic_antiair = 1
	nrm_early_heavy_antiair = 1
	nrm_basic_heavy_antiair = 1
	basic_torpedo = 1
	airplane_launcher = 1
	improved_ship_torpedo_launcher = 1
	improved_sub_torpedo_launcher = 1
	early_engine = 1
	improved_engine = 1
	early_diesel = 1
	large_diesel = 1
	early_sub_diesel = 1
	damage_control_1 = 1
	damage_control_2 = 1
	fire_control_methods_1 = 1
	fire_control_methods_2 = 1
	basic_light_shell = 1
	basic_medium_shell = 1
	basic_heavy_shell = 1
	improved_heavy_shell = 1
}
if = {
	limit = { date < 1936.1.2 }
	kr118_naval_opening = yes
	set_naval_oob = "bicekr_GEA_naval"
}
"""


def patch_gea_ostasiatische_navy(out: Path) -> dict[str, int]:
    """
    Restore German East Asia's (GEA) formidable Kaiserreich Ostasienflotte navy in BICE-KR Standalone:
      - Emits `history/units/bicekr_GEA_naval.txt` (140 warships + 7 major ships in slipways across
        Singapore, Saigon, Haiphong, and Qingdao using native BICE-KR NRM hulls & `kr118_naval_opening` variants).
      - Patches `history/countries/GEA - German East Asia.txt` with German naval technologies,
        `kr118_naval_opening = yes`, `set_naval_oob = "bicekr_GEA_naval"`, starting crew manpower,
        and Kaiserreich's 7 offsite dockyards.
      - Adds Singapore Imperial Naval Yard (`dockyard = 3`, `shipyard_capital_building = 1`) in
        `history/states/336 - Singapore.txt`.
    """
    stats = {"oob_written": 0, "history_patched": 0, "singapore_yard_patched": 0}

    oob_p = out / "history/units/bicekr_GEA_naval.txt"
    write_txt_lf(oob_p, GEA_NAVAL_OOB)
    stats["oob_written"] = 1

    gea_hist = out / "history/countries/GEA - German East Asia.txt"
    if gea_hist.is_file():
        txt = read_text_safe(gea_hist)
        if 'set_naval_oob = "bicekr_GEA_naval"' not in txt:
            block = GEA_HISTORY_NAVAL_BLOCK
            if re.search(r"(?m)^\s*add_manpower\s*=", txt):
                block = block.replace("add_manpower = 150000\n", "", 1)
            if re.search(r"add_offsite_building\s*=\s*\{[^}]*\btype\s*=\s*dockyard\b", txt):
                block = block.replace("add_offsite_building = { type = dockyard level = 7 }\n", "", 1)
            write_txt_lf(gea_hist, txt.rstrip() + "\n" + block)
            stats["history_patched"] = 1

    sg_state = out / "history/states/336 - Singapore.txt"
    if sg_state.is_file():
        stxt = read_text_safe(sg_state)
        if "shipyard_capital_building" not in stxt and "power_plant = 1" in stxt:
            stxt = stxt.replace(
                "power_plant = 1",
                "power_plant = 1\n\t\t\tdockyard = 3\n\t\t\tshipyard_capital_building = 1",
                1,
            )
            write_txt_lf(sg_state, stxt)
            stats["singapore_yard_patched"] = 1

    return stats


def patch_prewar_civil_wars_and_eastasia_balance(out: Path) -> dict[str, int]:
    """
    Comprehensive pre-WW2 conflict pacing & East Asia balance pass:
      1. Italian Civil War (`ITA`/`SRI`/`SIC`/`PAP`):
         - Lowers Italian Republic (`ITA`) surrender limit (-35% during Italian unification war,
           and -75% the instant Milan [province 3780] falls via `on_state_control_changed` + `on_weekly`),
           guaranteeing `ITA` capitulates immediately upon losing Milan!
         - High-priority (`priority = 520`) rush `front_control` for all AI Italian civil-war belligerents
           plus AI-only escalation after 1938.3.1 so Italy unifies cleanly before WW2.
      2. Spanish Civil War (`SPA`/`SPR`/`SWF`):
         - AI-only decisive escalation (1937.10.1 & 1938.6.1) boosting offensive breakthrough and
           lowering surrender limit (-15% -> -30%) so the 3-way mountain deadlock resolves before WW2.
      3. American Civil War & Canadian Intervention (`USA`/`WCA`/`APG`/`ACC`/`NEE` + `IMP`/`CAN`):
         - High-priority (`priority = 520`) rush `front_control` for ACW factions and intervening
           AI Canada/Entente (`front_unit_request = 220`, `front_armor_score = 700`), plus AI-only
           ACW escalation (1938.2.1 & 1938.9.1) so ACW & Canadian intervention finish before WW2.
      4. East Asia Nerf for Fengtian (`FNG`) + Japan (`JAP`):
         - Trims `FNG`'s inflated 1936 Manchuria factories (`48 CIV + 32 MIL` -> `40 CIV + 20 MIL`).
         - Adds AI-only `bicekr_fng_clique_inefficiency` and `bicekr_jap_china_quagmire` (active ONLY
           when AI JAP is fighting Chinese tags; leaves Japan's Navy & Southern Operation vs GEA/DEI intact).
    """
    stats = {
        "fng_states_trimmed": 0,
        "ideas_written": 0,
        "ai_strategy_written": 0,
        "on_actions_written": 0,
        "loc_written": 0,
    }

    # 1. Trim Fengtian's inflated 1936 starting industry (48 CIV + 32 MIL -> 40 CIV + 20 MIL)
    fng_state_trims = [
        ("history/states/716 - Liaoning.txt", [("industrial_complex = 11", "industrial_complex = 7"), ("arms_factory = 16", "arms_factory = 10")]),
        ("history/states/885 - Songjiang.txt", [("industrial_complex = 5", "industrial_complex = 3"), ("arms_factory = 5", "arms_factory = 3")]),
        ("history/states/886 - Jilin.txt", [("industrial_complex = 5", "industrial_complex = 3"), ("arms_factory = 5", "arms_factory = 3")]),
        ("history/states/714 - Qiqihar.txt", [("arms_factory = 6", "arms_factory = 4")]),
    ]
    for rel, repls in fng_state_trims:
        sp = out / rel
        if sp.is_file():
            txt = read_text_safe(sp)
            changed = False
            for old_s, new_s in repls:
                if old_s in txt:
                    txt = txt.replace(old_s, new_s, 1)
                    changed = True
            if changed:
                write_txt_lf(sp, txt)
                stats["fng_states_trimmed"] += 1

    # 2. Emit common/ideas/zz_bicekr_prewar_balance.txt
    ideas_txt = """ideas = {
	country = {
		# Italian Republic: fragile northern state; losing Milan (30/49 = 61.2% VP) causes immediate capitulation
		bicekr_ita_republic_fragile = {
			picture = ITA_papal_state_ns
			allowed = { original_tag = ITA }
			removal_cost = -1
			modifier = {
				surrender_limit = -0.35
			}
		}
		bicekr_ita_milan_fallen = {
			picture = ITA_papal_state_ns
			allowed = { original_tag = ITA }
			removal_cost = -1
			modifier = {
				surrender_limit = -0.75
			}
		}
		# AI-only pre-war Italian Unification War decisive escalation
		bicekr_italy_cw_escalation = {
			picture = bicekr_maj_combined_arms
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				army_attack_factor = 0.14
				breakthrough_factor = 0.18
				org_loss_when_moving = -0.10
				surrender_limit = -0.15
			}
		}
		# AI-only Spanish Civil War decisive escalation (breaks 3-way mountain stalemate before WW2)
		bicekr_spain_cw_escalation_1 = {
			picture = bicekr_maj_artillery_ordnance
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				army_attack_factor = 0.16
				breakthrough_factor = 0.20
				army_speed_factor = 0.10
				surrender_limit = -0.15
			}
		}
		bicekr_spain_cw_escalation_2 = {
			picture = bicekr_maj_war_mobilization
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				army_attack_factor = 0.22
				breakthrough_factor = 0.25
				army_speed_factor = 0.12
				surrender_limit = -0.30
			}
		}
		# AI-only American Civil War & Canadian Intervention decisive escalation
		bicekr_acw_escalation_1 = {
			picture = bicekr_maj_combined_arms
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				army_attack_factor = 0.16
				breakthrough_factor = 0.20
				army_speed_factor = 0.12
				surrender_limit = -0.15
			}
		}
		bicekr_acw_escalation_2 = {
			picture = bicekr_maj_war_mobilization
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				army_attack_factor = 0.24
				breakthrough_factor = 0.28
				army_speed_factor = 0.15
				surrender_limit = -0.30
			}
		}
		# East Asia Balance: tone down AI Fengtian + AI Japan land dominance in China
		bicekr_fng_clique_inefficiency = {
			picture = bicekr_maj_steel_foundry
			allowed = { original_tag = FNG }
			removal_cost = -1
			modifier = {
				industrial_capacity_factory = -0.15
				army_attack_factor = -0.08
				army_org_factor = -0.08
				planning_speed = -0.10
			}
		}
		bicekr_jap_china_quagmire = {
			picture = bicekr_maj_rail_logistics
			allowed = { original_tag = JAP }
			removal_cost = -1
			modifier = {
				army_attack_factor = -0.10
				army_org_factor = -0.08
				supply_consumption_factor = 0.15
				industrial_capacity_factory = -0.12
			}
		}
	}
}
"""
    write_txt_lf(out / "common/ideas/zz_bicekr_prewar_balance.txt", ideas_txt)
    stats["ideas_written"] = 1

    # 3. Emit common/ai_strategy/zz_bicekr_prewar_civil_wars.txt
    ai_cw_txt = """# BICE-KR Standalone: Pre-WW2 Civil War & Canadian ACW Intervention Offensive AI
# High-priority (520) front_control guarantees Italy, ACW, and Canadian intervention fight decisively
# and resolve cleanly before WW2 outbreak.

bicekr_italy_cw_push = {
	allowed = {
		OR = {
			original_tag = SRI
			original_tag = ITA
			original_tag = SIC
			original_tag = PAP
		}
	}
	enable = {
		is_ai = yes
		has_capitulated = no
		any_enemy_country = { kr230_is_italian_tag = yes }
		NOT = { has_war_with = GER }
		NOT = { has_war_with = FRA }
		NOT = { has_war_with = ENG }
		NOT = { has_war_with = AUS }
	}
	abort_when_not_enabled = yes
	ai_strategy = {
		type = front_unit_request
		country_trigger = { kr230_is_italian_tag = yes has_war_with = FROM }
		value = 300
	}
	ai_strategy = {
		type = front_control
		area = europe
		country_trigger = { kr230_is_italian_tag = yes has_war_with = FROM }
		ratio = 0.0
		priority = 520
		ordertype = front
		execution_type = rush
		execute_order = yes
		manual_attack = yes
	}
}

bicekr_acw_factions_push = {
	allowed = {
		OR = {
			original_tag = USA
			original_tag = WCA
			original_tag = APG
			original_tag = ACC
			original_tag = NEE
		}
	}
	enable = {
		is_ai = yes
		has_capitulated = no
		has_global_flag = kr085_us_real_war
		NOT = { has_global_flag = kr085_us_war_over }
		any_enemy_country = {
			OR = { tag = USA tag = WCA tag = APG tag = ACC tag = NEE tag = IMP tag = CAN }
		}
	}
	abort_when_not_enabled = yes
	ai_strategy = {
		type = front_control
		country_trigger = {
			OR = { tag = USA tag = WCA tag = APG tag = ACC tag = NEE tag = IMP tag = CAN }
			has_war_with = FROM
		}
		ratio = 0.0
		priority = 520
		ordertype = front
		execution_type = rush
		execute_order = yes
		manual_attack = yes
	}
}

bicekr_can_acw_intervention_push = {
	allowed = { always = yes }
	enable = {
		is_ai = yes
		has_capitulated = no
		has_global_flag = kr085_us_real_war
		NOT = { has_global_flag = kr085_us_war_over }
		OR = {
			tag = IMP
			tag = CAN
			is_in_faction_with = IMP
			is_in_faction_with = CAN
		}
		NOT = { OR = { tag = USA tag = WCA tag = APG tag = ACC tag = NEE } }
		any_enemy_country = { OR = { tag = USA tag = WCA tag = APG tag = ACC } }
		NOT = { has_war_with = ENG }
		NOT = { has_war_with = FRA }
		NOT = { has_war_with = GER }
	}
	abort_when_not_enabled = yes
	ai_strategy = {
		type = front_unit_request
		country_trigger = { OR = { tag = USA tag = WCA tag = APG tag = ACC } has_war_with = FROM }
		value = 220
	}
	ai_strategy = {
		type = front_control
		country_trigger = { OR = { tag = USA tag = WCA tag = APG tag = ACC } has_war_with = FROM }
		ratio = 0.0
		priority = 520
		ordertype = front
		execution_type = rush
		execute_order = yes
		manual_attack = yes
	}
	ai_strategy = { type = front_armor_score id = "WCA" value = 700 }
	ai_strategy = { type = front_armor_score id = "USA" value = 600 }
	ai_strategy = { type = front_armor_score id = "APG" value = 600 }
	ai_strategy = { type = front_armor_score id = "ACC" value = 600 }
}
"""
    write_txt_lf(out / "common/ai_strategy/zz_bicekr_prewar_civil_wars.txt", ai_cw_txt)
    stats["ai_strategy_written"] = 1

    # 4. Emit common/on_actions/zz_bicekr_prewar_balance_on_actions.txt
    oa_txt = """# BICE-KR Standalone: Pre-WW2 Civil War Resolution & East Asia Balance On-Actions (Zero on_daily)
on_actions = {
	# Instant Milan-fallen capitulation trigger for AI Italian Republic (ITA) in pre-war unification war
	on_state_control_changed = {
		effect = {
			if = {
				limit = {
					ITA = {
						exists = yes
						is_ai = yes
						has_capitulated = no
						any_enemy_country = { kr230_is_italian_tag = yes }
						NOT = { has_war_with = GER }
						NOT = { has_war_with = FRA }
						NOT = { has_war_with = ENG }
						NOT = { has_war_with = AUS }
						NOT = { controls_province = 3780 }
						NOT = { has_idea = bicekr_ita_milan_fallen }
					}
				}
				ITA = { add_ideas = bicekr_ita_milan_fallen }
			}
		}
	}

	on_weekly = {
		effect = {
			# --- 1. AI Italian Republic (ITA) low surrender threshold & instant Milan capitulation ---
			if = {
				limit = { tag = ITA }
				if = {
					limit = {
						exists = yes
						is_ai = yes
						has_capitulated = no
						any_enemy_country = { kr230_is_italian_tag = yes }
						NOT = { has_war_with = GER }
						NOT = { has_war_with = FRA }
						NOT = { has_war_with = ENG }
						NOT = { has_war_with = AUS }
					}
					if = {
						limit = { NOT = { has_idea = bicekr_ita_republic_fragile } }
						add_ideas = bicekr_ita_republic_fragile
					}
					if = {
						limit = { NOT = { controls_province = 3780 } NOT = { has_idea = bicekr_ita_milan_fallen } }
						add_ideas = bicekr_ita_milan_fallen
					}
					else_if = {
						limit = { controls_province = 3780 has_idea = bicekr_ita_milan_fallen }
						remove_ideas = bicekr_ita_milan_fallen
					}
				}
				else = {
					if = { limit = { has_idea = bicekr_ita_republic_fragile } remove_ideas = bicekr_ita_republic_fragile }
					if = { limit = { has_idea = bicekr_ita_milan_fallen } remove_ideas = bicekr_ita_milan_fallen }
				}
			}

			# --- 2. AI-only Italian Unification War escalation (after 1938.3.1) ---
			if = {
				limit = { OR = { original_tag = SRI original_tag = ITA original_tag = SIC original_tag = PAP } }
				if = {
					limit = {
						is_ai = yes
						has_capitulated = no
						date > 1938.3.1
						any_enemy_country = { kr230_is_italian_tag = yes }
						NOT = { has_war_with = GER }
						NOT = { has_war_with = FRA }
						NOT = { has_war_with = ENG }
						NOT = { has_war_with = AUS }
						NOT = { any_country = { kr230_is_italian_tag = yes is_ai = no } }
					}
					if = {
						limit = { NOT = { has_idea = bicekr_italy_cw_escalation } }
						add_ideas = bicekr_italy_cw_escalation
					}
				}
				else_if = {
					limit = { has_idea = bicekr_italy_cw_escalation }
					remove_ideas = bicekr_italy_cw_escalation
				}
			}

			# --- 3. AI-only Spanish Civil War decisive escalation (1937.10.1 -> 1938.6.1) ---
			if = {
				limit = { original_tag = SPA }
				if = {
					limit = {
						is_ai = yes
						has_capitulated = no
						has_global_flag = spanish_civil_war
						has_war = yes
						NOT = { any_country = { original_tag = SPA is_ai = no } }
					}
					if = {
						limit = { date > 1938.6.1 }
						if = { limit = { has_idea = bicekr_spain_cw_escalation_1 } remove_ideas = bicekr_spain_cw_escalation_1 }
						if = { limit = { NOT = { has_idea = bicekr_spain_cw_escalation_2 } } add_ideas = bicekr_spain_cw_escalation_2 }
					}
					else_if = {
						limit = { date > 1937.10.1 }
						if = { limit = { NOT = { has_idea = bicekr_spain_cw_escalation_1 } } add_ideas = bicekr_spain_cw_escalation_1 }
					}
				}
				else = {
					if = { limit = { has_idea = bicekr_spain_cw_escalation_1 } remove_ideas = bicekr_spain_cw_escalation_1 }
					if = { limit = { has_idea = bicekr_spain_cw_escalation_2 } remove_ideas = bicekr_spain_cw_escalation_2 }
				}
			}

			# --- 4. AI-only American Civil War & Canadian Intervention escalation (1938.2.1 -> 1938.9.1) ---
			if = {
				limit = { OR = { tag = USA tag = WCA tag = APG tag = ACC tag = NEE tag = IMP tag = CAN } }
				if = {
					limit = {
						is_ai = yes
						has_capitulated = no
						has_global_flag = kr085_us_real_war
						NOT = { has_global_flag = kr085_us_war_over }
						has_war = yes
						any_enemy_country = { OR = { tag = USA tag = WCA tag = APG tag = ACC tag = NEE tag = IMP tag = CAN } }
						NOT = { has_war_with = ENG }
						NOT = { has_war_with = FRA }
						NOT = { has_war_with = GER }
						NOT = { any_country = { OR = { tag = USA tag = WCA tag = APG tag = ACC tag = NEE tag = IMP tag = CAN } is_ai = no } }
					}
					if = {
						limit = { date > 1938.9.1 }
						if = { limit = { has_idea = bicekr_acw_escalation_1 } remove_ideas = bicekr_acw_escalation_1 }
						if = { limit = { NOT = { has_idea = bicekr_acw_escalation_2 } } add_ideas = bicekr_acw_escalation_2 }
					}
					else_if = {
						limit = { date > 1938.2.1 }
						if = { limit = { NOT = { has_idea = bicekr_acw_escalation_1 } } add_ideas = bicekr_acw_escalation_1 }
					}
				}
				else = {
					if = { limit = { has_idea = bicekr_acw_escalation_1 } remove_ideas = bicekr_acw_escalation_1 }
					if = { limit = { has_idea = bicekr_acw_escalation_2 } remove_ideas = bicekr_acw_escalation_2 }
				}
			}

			# --- 5. East Asia Balance: AI Fengtian clique inefficiency & AI Japan China quagmire ---
			if = {
				limit = { tag = FNG }
				if = {
					limit = { is_ai = yes has_capitulated = no }
					if = { limit = { NOT = { has_idea = bicekr_fng_clique_inefficiency } } add_ideas = bicekr_fng_clique_inefficiency }
				}
				else_if = {
					limit = { has_idea = bicekr_fng_clique_inefficiency }
					remove_ideas = bicekr_fng_clique_inefficiency
				}
			}
			if = {
				limit = { tag = JAP }
				if = {
					limit = {
						is_ai = yes
						has_capitulated = no
						any_enemy_country = { is_chinese_tag = yes }
					}
					if = { limit = { NOT = { has_idea = bicekr_jap_china_quagmire } } add_ideas = bicekr_jap_china_quagmire }
				}
				else_if = {
					limit = { has_idea = bicekr_jap_china_quagmire }
					remove_ideas = bicekr_jap_china_quagmire
				}
			}
		}
	}
}
"""
    write_txt_lf(out / "common/on_actions/zz_bicekr_prewar_balance_on_actions.txt", oa_txt)
    stats["on_actions_written"] = 1

    # 5. Emit Chinese & English localisation (UTF-8 with BOM)
    loc_zh = """l_simp_chinese:
 bicekr_ita_republic_fragile:0 "动荡的北方共和体制"
 bicekr_ita_republic_fragile_desc:0 "意大利共和国高度依赖米兰的工业与金融中枢；一旦米兰失守，威尼斯与弗留利的残余力量将难以维系政权。"
 bicekr_ita_milan_fallen:0 "米兰陷落"
 bicekr_ita_milan_fallen_desc:0 "共和国心脏米兰已落入敌手，军政体系迅速瓦解。"
 bicekr_italy_cw_escalation:0 "半岛统一决战"
 bicekr_italy_cw_escalation_desc:0 "随着战局进入决战阶段，交战双方均投入全部机动力量以求在大战爆发前完成意大利统一。"
 bicekr_spain_cw_escalation_1:0 "伊比利亚决战攻势"
 bicekr_spain_cw_escalation_1_desc:0 "西班牙内战各方放弃长期消耗，全面转向重点突破。"
 bicekr_spain_cw_escalation_2:0 "伊比利亚总决战"
 bicekr_spain_cw_escalation_2_desc:0 "漫长的内战已令后方精疲力竭，决定伊比利亚命运的最后攻势全面展开。"
 bicekr_acw_escalation_1:0 "北美内战决战动员"
 bicekr_acw_escalation_1_desc:0 "北美各方与干涉力量转向全面机动突破，力争在欧陆大战前定鼎乾坤。"
 bicekr_acw_escalation_2:0 "北美总决战"
 bicekr_acw_escalation_2_desc:0 "美洲内战进入最后关头，任何重大枢纽失守都将导致崩溃。"
 bicekr_fng_clique_inefficiency:0 "关东军系派阀掣肘"
 bicekr_fng_clique_inefficiency_desc:0 "奉系内部派系倾轧与满铁/日本顾问的利益分歧限制了关外军工与野战部队的实际动员效率。"
 bicekr_jap_china_quagmire:0 "华北大陆泥潭"
 bicekr_jap_china_quagmire_desc:0 "广袤的中国战场拉长了日军补给线并持续消耗陆军兵员与后勤，令其难以在东亚大陆轻松速胜。"
"""
    loc_en = """l_english:
 bicekr_ita_republic_fragile:0 "Fragile Northern Republic"
 bicekr_ita_republic_fragile_desc:0 "The Italian Republic depends overwhelmingly on Milan; if Milan falls, the regime collapses."
 bicekr_ita_milan_fallen:0 "Fall of Milan"
 bicekr_ita_milan_fallen_desc:0 "With Milan lost, the Italian Republic can no longer sustain organized resistance."
 bicekr_italy_cw_escalation:0 "Peninsular Unification Push"
 bicekr_italy_cw_escalation_desc:0 "Italian factions commit all reserves to decide unification before the Weltkrieg."
 bicekr_spain_cw_escalation_1:0 "Iberian Breakthrough Drive"
 bicekr_spain_cw_escalation_1_desc:0 "Spanish civil war factions abandon trench stalemate for decisive offensives."
 bicekr_spain_cw_escalation_2:0 "Final Iberian Reckoning"
 bicekr_spain_cw_escalation_2_desc:0 "Exhausted fronts across Iberia push toward a swift decisive conclusion."
 bicekr_acw_escalation_1:0 "North American Decisive Push"
 bicekr_acw_escalation_1_desc:0 "American factions and intervening forces accelerate operations to settle the war."
 bicekr_acw_escalation_2:0 "Final American Reckoning"
 bicekr_acw_escalation_2_desc:0 "War exhaustion across North America accelerates collapse once key hubs fall."
 bicekr_fng_clique_inefficiency:0 "Manchurian Clique Friction"
 bicekr_fng_clique_inefficiency_desc:0 "Factional politics and competing Mantetsu interests curb Fengtian's industrial and field efficiency."
 bicekr_jap_china_quagmire:0 "Continental Quagmire"
 bicekr_jap_china_quagmire_desc:0 "Extended supply lines and vast Chinese terrain strain Japanese land operations in China."
"""
    (out / "localisation/simp_chinese/zz_bicekr_prewar_balance_l_simp_chinese.yml").write_bytes(b"\xef\xbb\xbf" + loc_zh.encode("utf-8"))
    (out / "localisation/english/zz_bicekr_prewar_balance_l_english.yml").write_bytes(b"\xef\xbb\xbf" + loc_en.encode("utf-8"))
    stats["loc_written"] = 2

    return stats







