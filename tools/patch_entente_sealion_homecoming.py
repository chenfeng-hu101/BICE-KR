# -*- coding: utf-8 -*-
"""
BICE-KR Standalone Strategic Late-War & Naval Patch:
  1. Post-France Britain Landing Surge (Operation Sealion for GER + Channel/Irish Sea
     Liberation Surge for Entente once FRA falls/capitulates).
  2. Canada (IMP/CAN) & Entente North Atlantic Convoy Escort & ASW Priority (stops massive
     convoy losses to UoB raiders).
  3. Authentic KR Homecoming & Territory Integration Mechanics for Restored United Kingdom (GBR)
     and National France (NFA) — state transfer, London/Paris capitals, progressive coring &
     post-syndicalist reconstruction spirits/decisions, and exile corps transfer.
  4. Post-3I Entente vs. Germany Offensive Decision & AI (once Third Internationale falls AND
     Russia is still resisting Germany, after British/French homecoming integration).
"""

from __future__ import annotations

from pathlib import Path
import re

from env_paths import read_text_safe, write_txt_lf


def patch_post_france_homecoming_and_escort(out: Path) -> dict[str, int]:
    stats = {
        "ai_areas_written": 0,
        "ai_strategy_written": 0,
        "shipbuilding_written": 0,
        "air_mix_written": 0,
        "legacy_naval_fixed": 0,
        "ire_staging_fixed": 0,
        "kr765_unblocked": 0,
        "ideas_written": 0,
        "decisions_written": 0,
        "effects_written": 0,
        "events_written": 0,
        "on_actions_written": 0,
        "loc_written": 0,
    }

    # 0. Define real KR-map naval AI areas for HOI4 1.20 `type = naval_dominance` (takes area name, NOT numeric region ID!)
    # Verified KR map sea regions around Britain & Ireland:
    #   18 = English Channel, 43 = Western Approaches (incl. Irish Sea), 16 = North Sea, 173 = Eastern North Sea, 42 = Bay of Biscay
    naval_areas_txt = """# BICE-KR Standalone: Authentic KR-map Naval AI Areas for HOI4 1.20 naval_dominance
areas = {
\tbicekr_navy_british_waters = {
\t\tstrategic_regions = {
\t\t\t18
\t\t\t43
\t\t\t16
\t\t\t173
\t\t\t42
\t\t}
\t}
\tbicekr_navy_irish_channel = {
\t\tstrategic_regions = {
\t\t\t43
\t\t\t18
\t\t}
\t}
\tbicekr_navy_north_atlantic = {
\t\tstrategic_regions = {
\t\t\t43
\t\t\t44
\t\t\t45
\t\t\t47
\t\t\t49
\t\t\t50
\t\t\t51
\t\t\t54
\t\t\t55
\t\t\t56
\t\t}
\t}
}
"""
    write_txt_lf(out / "common/ai_areas/zz_bicekr_naval_areas.txt", naval_areas_txt)
    stats["ai_areas_written"] = 1

    # Also fix BICE-imported `navy_britain` in common/ai_areas/default.txt (was pointing to 273=Western Japan & 226=US East Coast!)
    p_areas = out / "common/ai_areas/default.txt"
    if p_areas.is_file():
        atxt = read_text_safe(p_areas)
        new_atxt, n = re.subn(
            r"(navy_britain\s*=\s*\{\s*strategic_regions\s*=\s*\{)[^}]*(\}\s*\})",
            r"\1\n\t\t\t16\n\t\t\t173\n\t\t\t18\n\t\t\t43\n\t\t\t42\n\t\t\2",
            atxt,
            count=1,
            flags=re.S,
        )
        if n:
            write_txt_lf(p_areas, new_atxt)
            stats["ai_areas_written"] += 1

    # 1. AI Strategies: Post-France Sealion (GER & Entente), Anti-Ireland Pileup, ENG Preemptive Ireland Invasion, Canada Convoy Escort, & Post-3I Entente vs GER
    # IMPORTANT HOI4 1.20 SEMANTICS:
    #   - `naval_mission_threshold`: NEGATIVE lowers score threshold (AI deploys fleets eagerly); POSITIVE raises threshold (blocks mission!)
    #   - `naval_dominance`: takes `ai_area` name (`bicekr_navy_*`) and value 0..100 (percentage priority)
    #   - `strike_force_home_base` / `naval_invasion_support_priority`: takes numeric strategic region ID (18, 43, 16, 42, 173)
    ai_strat = """# BICE-KR Standalone: Active Hochseeflotte, Post-France Britain Invasions, Ireland Anti-Pileup, ENG Preemptive Ireland Strike, Canada Convoy Escort, & Post-3I Entente vs Germany

# 1A-0. German High Seas Fleet (Kaiserliche Marine) Sails Out Immediately at War — Does NOT Wait for France to Fall!
bicekr_ger_hochseeflotte_active_war = {
\tallowed = { original_tag = GER }
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tOR = {
\t\t\thas_war_with = ENG
\t\t\thas_war_with = GBP
\t\t\thas_war_with = FRA
\t\t\thas_war_with = JAP
\t\t\thas_war_with = USA
\t\t\thas_war_with = RUS
\t\t}
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = naval_mission_threshold id = MISSION_STRIKE_FORCE value = -650 }
\tai_strategy = { type = naval_mission_threshold id = MISSION_PATROL value = -650 }
\tai_strategy = { type = naval_mission_threshold id = MISSION_CONVOY_ESCORT value = -500 }
\tai_strategy = { type = naval_mission_threshold id = MISSION_NAVAL_INVASION_SUPPORT value = -550 }
\tai_strategy = { type = naval_dominance id = bicekr_navy_british_waters value = 85 }
\tai_strategy = { type = naval_dominance id = bicekr_navy_irish_channel value = 75 }
\tai_strategy = { type = naval_dominance id = bicekr_navy_north_atlantic value = 60 }
\tai_strategy = { type = strike_force_home_base id = 16 value = 420 }
\tai_strategy = { type = strike_force_home_base id = 173 value = 360 }
\tai_strategy = { type = strike_force_home_base id = 18 value = 320 }
}

# 1A. Germany Operation Sealion Surge after Commune of France falls/capitulates
bicekr_ger_sealion_after_france = {
\tallowed = { original_tag = GER }
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tOR = {
\t\t\thas_war_with = ENG
\t\t\thas_war_with = GBP
\t\t}
\t\tOR = {
\t\t\tNOT = { country_exists = FRA }
\t\t\tFRA = { has_capitulated = yes }
\t\t}
\t\tOR = {
\t\t\tENG = { exists = yes has_capitulated = no }
\t\t\tGBP = { exists = yes has_capitulated = no }
\t\t}
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = invade id = ENG value = 2800 }
\tai_strategy = { type = invade id = GBP value = 2800 }
\tai_strategy = { type = naval_invasion_focus value = 220 }
\tai_strategy = { type = naval_invasion_dominance_weight value = 180 }
\tai_strategy = { type = naval_mission_threshold id = MISSION_STRIKE_FORCE value = -650 }
\tai_strategy = { type = naval_mission_threshold id = MISSION_PATROL value = -650 }
\tai_strategy = { type = naval_mission_threshold id = MISSION_NAVAL_INVASION_SUPPORT value = -650 }
\tai_strategy = {
\t\ttype = invasion_unit_request
\t\tcountry_trigger = { OR = { tag = ENG tag = GBP } has_war_with = FROM }
\t\tstate_trigger = { is_great_britain = yes is_coastal = yes }
\t\tvalue = 320
\t}
\tai_strategy = { type = naval_dominance id = bicekr_navy_british_waters value = 90 }
\tai_strategy = { type = naval_dominance id = bicekr_navy_irish_channel value = 85 }
\tai_strategy = { type = strike_force_home_base id = 18 value = 450 }
\tai_strategy = { type = strike_force_home_base id = 16 value = 350 }
\tai_strategy = { type = naval_invasion_support_priority id = 18 value = 550 }
\tai_strategy = { type = naval_invasion_support_priority id = 16 value = 450 }
\tai_strategy = { type = naval_invasion_support_priority id = 43 value = 400 }
\tai_strategy = { type = area_priority id = britain value = 220 }
}

# 1B. Entente Focused Liberation of Great Britain after France falls/capitulates
bicekr_entente_britain_landing_after_france = {
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tOR = {
\t\t\tNOT = { country_exists = FRA }
\t\t\tFRA = { has_capitulated = yes }
\t\t}
\t\tOR = {
\t\t\thas_war_with = ENG
\t\t\thas_war_with = GBP
\t\t}
\t\tkr462_entente_member = yes
\t\tOR = {
\t\t\tENG = { exists = yes has_capitulated = no }
\t\t\tGBP = { exists = yes has_capitulated = no }
\t\t}
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = invade id = ENG value = 3800 }
\tai_strategy = { type = invade id = GBP value = 3800 }
\tai_strategy = { type = naval_invasion_focus value = 260 }
\tai_strategy = { type = naval_invasion_dominance_weight value = 200 }
\tai_strategy = { type = naval_mission_threshold id = MISSION_STRIKE_FORCE value = -700 }
\tai_strategy = { type = naval_mission_threshold id = MISSION_PATROL value = -700 }
\tai_strategy = { type = naval_mission_threshold id = MISSION_NAVAL_INVASION_SUPPORT value = -700 }
\tai_strategy = {
\t\ttype = invasion_unit_request
\t\tcountry_trigger = { OR = { tag = ENG tag = GBP } has_war_with = FROM }
\t\tstate_trigger = { is_great_britain = yes is_coastal = yes }
\t\tvalue = 400
\t}
\tai_strategy = { type = naval_dominance id = bicekr_navy_irish_channel value = 95 }
\tai_strategy = { type = naval_dominance id = bicekr_navy_british_waters value = 90 }
\tai_strategy = { type = strike_force_home_base id = 43 value = 450 }
\tai_strategy = { type = strike_force_home_base id = 18 value = 400 }
\tai_strategy = { type = naval_invasion_support_priority id = 43 value = 550 }
\tai_strategy = { type = naval_invasion_support_priority id = 18 value = 500 }
\tai_strategy = { type = naval_invasion_support_priority id = 42 value = 400 }
\tai_strategy = { type = naval_invasion_support_priority id = 16 value = 350 }
\tai_strategy = { type = area_priority id = britain value = 260 }
}

# 1C. Prevent Allied/Reichspakt Overstacking on Uninvaded Ireland (stops 40+ idle divisions choking Dublin/Belfast supply!)
bicekr_prevent_ireland_pileup = {
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tNOT = { original_tag = IRE }
\t\tIRE = {
\t\t\texists = yes
\t\t\thas_capitulated = no
\t\t\tsurrender_progress < 0.05
\t\t\tOR = {
\t\t\t\tis_in_faction_with = PREV
\t\t\t\tgives_military_access_to = PREV
\t\t\t}
\t\t}
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = dont_defend_ally_borders id = IRE value = 750 }
\tai_strategy = { type = force_defend_ally_borders id = IRE value = -400 }
\tai_strategy = {
\t\ttype = front_unit_request
\t\tstate_trigger = { OR = { state = 113 state = 119 state = 134 state = 135 } }
\t\tvalue = -250
\t}
}

# 1D. Union of Britain (ENG) Preemptive Invasion of Hostile Ireland (eliminates enemy unsinkable staging base in Dublin/Belfast!)
bicekr_eng_preemptive_invade_ireland = {
\tallowed = {
\t\tOR = {
\t\t\toriginal_tag = ENG
\t\t\toriginal_tag = GBP
\t\t}
\t}
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tsurrender_progress < 0.15
\t\thas_war_with = IRE
\t\tIRE = { exists = yes has_capitulated = no }
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = invade id = IRE value = 3200 }
\tai_strategy = { type = naval_invasion_focus value = 240 }
\tai_strategy = { type = naval_invasion_dominance_weight value = 180 }
\tai_strategy = { type = naval_mission_threshold id = MISSION_STRIKE_FORCE value = -650 }
\tai_strategy = { type = naval_mission_threshold id = MISSION_PATROL value = -650 }
\tai_strategy = { type = naval_mission_threshold id = MISSION_NAVAL_INVASION_SUPPORT value = -650 }
\tai_strategy = { type = naval_dominance id = bicekr_navy_irish_channel value = 95 }
\tai_strategy = { type = naval_dominance id = bicekr_navy_british_waters value = 85 }
\tai_strategy = { type = strike_force_home_base id = 43 value = 450 }
\tai_strategy = { type = naval_invasion_support_priority id = 43 value = 550 }
\tai_strategy = {
\t\ttype = invasion_unit_request
\t\tcountry_trigger = { tag = IRE has_war_with = FROM }
\t\tstate_trigger = { OR = { state = 113 state = 119 state = 135 state = 134 } is_coastal = yes }
\t\tvalue = 420
\t}
\tai_strategy = {
\t\ttype = front_unit_request
\t\tcountry_trigger = { has_war_with = FROM }
\t\tstate_trigger = { OR = { state = 113 state = 119 state = 135 state = 134 } }
\t\tvalue = 260
\t}
\tai_strategy = {
\t\ttype = front_control
\t\tcountry_trigger = { OR = { tag = IRE is_in_faction_with = IRE } has_war_with = FROM }
\t\tstate_trigger = { OR = { state = 113 state = 119 state = 135 state = 134 } }
\t\tratio = 0.45
\t\tpriority = 320
\t\tordertype = front
\t\texecution_type = balanced
\t\texecute_order = yes
\t}
}

# 2A. Canada (IMP/CAN) & GBR North Atlantic Convoy Escort & ASW Doctrine
bicekr_can_atlantic_convoy_escort = {
\tallowed = {
\t\tOR = {
\t\t\toriginal_tag = IMP
\t\t\toriginal_tag = CAN
\t\t\toriginal_tag = GBR
\t\t}
\t}
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tOR = {
\t\t\thas_war_with = ENG
\t\t\thas_war_with = GBP
\t\t\thas_war_with = FRA
\t\t\thas_war_with = GER
\t\t}
\t}
\tabort_when_not_enabled = yes
\t# NEGATIVE naval_mission_threshold lowers required score so AI eagerly deploys escorts & patrols; POSITIVE suppresses raiding!
\tai_strategy = { type = naval_mission_threshold id = MISSION_CONVOY_ESCORT value = -650 }
\tai_strategy = { type = naval_mission_threshold id = MISSION_PATROL value = -450 }
\tai_strategy = { type = naval_mission_threshold id = MISSION_CONVOY_RAIDING value = 600 }
\tai_strategy = { type = naval_convoy_raid_region id = 18 value = -200 }
\t# Protect North Atlantic sea lanes & contest British waters
\tai_strategy = { type = naval_dominance id = bicekr_navy_north_atlantic value = 80 }
\tai_strategy = { type = naval_dominance id = bicekr_navy_irish_channel value = 85 }
\t# Build escort screens & destroyers to sustain Atlantic escort groups
\tai_strategy = { type = role_ratio id = naval_screen value = 45 }
\tai_strategy = { type = role_ratio id = naval_escort value = 35 }
\tai_strategy = { type = unit_ratio id = screen_ship value = 50 }
}

# 2B. Emergency Convoy Replenishment for Canada/GBR when convoy stockpile drops low
bicekr_can_convoy_replenishment = {
	allowed = {
		OR = {
			original_tag = IMP
			original_tag = CAN
			original_tag = GBR
		}
	}
	enable = {
		is_ai = yes
		has_capitulated = no
		has_war = yes
		has_equipment = { convoy < 450 }
	}
	abort_when_not_enabled = yes
	ai_strategy = { type = equipment_production_factor id = convoy value = 90 }
	ai_strategy = { type = equipment_production_min_factories_archetype id = convoy value = 6 }
}

# 3. Post-3I Entente Preparation & War Strategy Against Germany (once authorized)
bicekr_entente_post3i_ger_war = {
	enable = {
		has_global_flag = bicekr_entente_ger_war_authorized
		is_ai = yes
		has_capitulated = no
		kr462_entente_member = yes
		GER = { exists = yes has_capitulated = no }
		NOT = { is_in_faction_with = GER }
	}
	abort_when_not_enabled = yes
	ai_strategy = { type = declare_war id = GER value = 400 }
	ai_strategy = { type = prepare_for_war id = GER value = 200 }
	ai_strategy = { type = invade id = GER value = 1200 }
	ai_strategy = { type = naval_invasion_focus value = 150 }
	ai_strategy = { type = naval_invasion_dominance_weight value = 110 }
	ai_strategy = {
		type = front_unit_request
		country_trigger = { OR = { tag = GER tag = FRP is_in_faction_with = GER } }
		value = 180
	}
	ai_strategy = { type = front_armor_score id = "GER" value = 1100 }
	ai_strategy = {
		type = front_control
		area = europe
		country_trigger = { OR = { tag = GER tag = FRP is_in_faction_with = GER } has_war_with = FROM }
		ratio = 0.55
		priority = 335
		ordertype = front
		execution_type = balanced
		execute_order = yes
	}
}
"""
    write_txt_lf(out / "common/ai_strategy/zz_bicekr_post_france_britain_invasion.txt", ai_strat)
    stats["ai_strategy_written"] = 1

    # 1b. Fix legacy KR_Entente_staging_667.txt Ireland over-stacking (was dumping 50% of Entente armies into Dublin 113 / Cork 135!)
    p667 = out / "common/ai_strategy/KR_Entente_staging_667.txt"
    if p667.is_file():
        t667 = read_text_safe(p667)
        t667_new = t667.replace(
            "ratio = 0.5 states = { 113 135 114 1 171 14 15 17 29 983 }",
            "ratio = 0.18 states = { 114 1 171 14 15 17 29 983 }",
        )
        t667_new = t667_new.replace(
            "enable = { kr667_european_muster = yes IRE = { exists = yes has_capitulated = no is_in_faction_with = PREV } }",
            "enable = { kr667_european_muster = yes IRE = { exists = yes has_capitulated = no surrender_progress > 0.05 is_in_faction_with = PREV } }",
        )
        if t667_new != t667:
            write_txt_lf(p667, t667_new)
            stats["ire_staging_fixed"] = 1

    # 1c. Fix inverted `naval_mission_threshold` sign & invalid numeric `naval_dominance` in KR_geographic_priorities_675.txt & KR_Entente_escort_682.txt
    for legacy_rel in (
        "common/ai_strategy/KR_geographic_priorities_675.txt",
        "common/ai_strategy/KR_Entente_escort_682.txt",
    ):
        lp = out / legacy_rel
        if not lp.is_file():
            continue
        ltxt = read_text_safe(lp)
        # Flip positive naval_mission_threshold values to negative so they LOWER the mission threshold instead of raising/blocking it!
        ltxt2 = re.sub(
            r"(type\s*=\s*naval_mission_threshold\s+id\s*=\s*MISSION_[A-Z_]+\s+value\s*=\s*)(\d+)",
            r"\1-\2",
            ltxt,
        )
        # Convert numeric naval_dominance IDs around Britain/Atlantic to valid HOI4 1.20 ai_area names
        ltxt2 = re.sub(
            r"type\s*=\s*naval_dominance\s+id\s*=\s*(?:18|16|42|43)\s+value\s*=\s*\d+",
            "type = naval_dominance id = bicekr_navy_british_waters value = 85",
            ltxt2,
        )
        ltxt2 = re.sub(
            r"type\s*=\s*naval_dominance\s+id\s*=\s*(?:44|45|46|47|48|49|50|51|54|55|56)\s+value\s*=\s*\d+",
            "type = naval_dominance id = bicekr_navy_north_atlantic value = 75",
            ltxt2,
        )
        if ltxt2 != ltxt:
            write_txt_lf(lp, ltxt2)
            stats["legacy_naval_fixed"] += 1

    # 1d. Neutralize vanilla-WWII BICE `EAI_naval_strategies.txt` paralysis on KR Kaiserliche Marine (`GER_naval_missions_early_war` = 20000 & `GER_avoid_ENG`)
    p_eai = out / "common/ai_strategy/EAI_naval_strategies.txt"
    if p_eai.is_file():
        etxt = read_text_safe(p_eai)
        etxt2 = etxt
        # Disable GER_naval_missions_early_war (was blocking all German naval missions with threshold = 20000 while FRA is alive!)
        etxt2 = etxt2.replace(
            "GER_naval_missions_early_war = {\n\tallowed = { tag = GER }\n\tenable = {",
            "GER_naval_missions_early_war = {\n\tallowed = { tag = GER }\n\tenable = {\n\t\talways = no # Disabled for KR Kaiserliche Marine",
        )
        # Disable GER_avoid_ENG (was setting naval_avoid_region = 5000 on Bay of Biscay 42 & bogus BICE IDs 226/273/272)
        etxt2 = etxt2.replace(
            "GER_avoid_ENG = {\n\tallowed = { tag = GER }\n\tenable = {",
            "GER_avoid_ENG = {\n\tallowed = { tag = GER }\n\tenable = {\n\t\talways = no # Disabled for KR Kaiserliche Marine",
        )
        if etxt2 != etxt:
            write_txt_lf(p_eai, etxt2)
            stats["legacy_naval_fixed"] += 1

    # 1e. Major-Power Shipbuilding Revival (`unit_ratio` + `role_ratio` + `equipment_production_factor` + base NRM blueprints!)
    # Fixes idle dockyards across GER, USA, ENG, FRA, JAP, ITA, IMP/CAN, NFA, RUS, AUS & enables GER Carrier Program!
    shipbuilding_strat = """# BICE-KR Standalone: Major-Power Shipbuilding Ratios & Carrier Programs
# Fixes idle dockyards by supplying concrete HOI4 `unit_ratio` + `role_ratio` + `equipment_production_factor`.

bicekr_shipbuilding_ger = {
\tallowed = { original_tag = GER }
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tnum_of_naval_factories > 0
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = dockyard_to_military_factory_ratio value = 20 }
\tai_strategy = { type = building_target id = dockyard value = 32 }
\tai_strategy = { type = unit_ratio id = carrier value = 16 }
\tai_strategy = { type = unit_ratio id = capital_ship value = 24 }
\tai_strategy = { type = unit_ratio id = screen_ship value = 45 }
\tai_strategy = { type = unit_ratio id = submarine value = 15 }
\tai_strategy = { type = unit_ratio id = convoy value = 12 }
\tai_strategy = { type = role_ratio id = naval_carrier value = 22 }
\tai_strategy = { type = role_ratio id = naval_carrier_light value = 10 }
\tai_strategy = { type = role_ratio id = naval_capital_bb value = 22 }
\tai_strategy = { type = role_ratio id = naval_capital_bc value = 10 }
\tai_strategy = { type = role_ratio id = naval_cruiser_heavy value = 14 }
\tai_strategy = { type = role_ratio id = naval_cruiser_light value = 22 }
\tai_strategy = { type = role_ratio id = naval_screen value = 38 }
\tai_strategy = { type = role_ratio id = naval_escort value = 16 }
\tai_strategy = { type = role_ratio id = naval_submarine value = 18 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_carrier value = 75 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_capital value = 55 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_cruiser value = 45 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_destroyer value = 55 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_submarine value = 35 }
\tai_strategy = { type = build_ship id = carrier value = 85 }
\tai_strategy = { type = build_ship id = capital_ship value = 60 }
\tai_strategy = { type = build_ship id = screen_ship value = 70 }
\tai_strategy = { type = build_ship id = submarine value = 45 }
}

bicekr_shipbuilding_usa = {
\tallowed = {
\t\tOR = {
\t\t\toriginal_tag = USA
\t\t\toriginal_tag = WCA
\t\t\toriginal_tag = APG
\t\t\toriginal_tag = ACC
\t\t\toriginal_tag = CSA
\t\t\toriginal_tag = TEX
\t\t\toriginal_tag = PSA
\t\t\toriginal_tag = NEE
\t\t}
\t}
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tnum_of_naval_factories > 0
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = dockyard_to_military_factory_ratio value = 28 }
\tai_strategy = { type = building_target id = dockyard value = 48 }
\tai_strategy = { type = unit_ratio id = carrier value = 26 }
\tai_strategy = { type = unit_ratio id = capital_ship value = 22 }
\tai_strategy = { type = unit_ratio id = screen_ship value = 42 }
\tai_strategy = { type = unit_ratio id = submarine value = 10 }
\tai_strategy = { type = unit_ratio id = convoy value = 20 }
\tai_strategy = { type = role_ratio id = naval_carrier value = 32 }
\tai_strategy = { type = role_ratio id = naval_carrier_light value = 16 }
\tai_strategy = { type = role_ratio id = naval_capital_bb value = 22 }
\tai_strategy = { type = role_ratio id = naval_cruiser_heavy value = 16 }
\tai_strategy = { type = role_ratio id = naval_cruiser_light value = 22 }
\tai_strategy = { type = role_ratio id = naval_screen value = 36 }
\tai_strategy = { type = role_ratio id = naval_escort value = 22 }
\tai_strategy = { type = role_ratio id = naval_submarine value = 14 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_carrier value = 90 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_capital value = 55 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_cruiser value = 50 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_destroyer value = 60 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_submarine value = 30 }
\tai_strategy = { type = equipment_production_factor id = convoy value = 50 }
\tai_strategy = { type = build_ship id = carrier value = 95 }
\tai_strategy = { type = build_ship id = capital_ship value = 65 }
\tai_strategy = { type = build_ship id = screen_ship value = 75 }
\tai_strategy = { type = build_ship id = submarine value = 35 }
}

bicekr_shipbuilding_eng_jap = {
\tallowed = {
\t\tOR = {
\t\t\toriginal_tag = ENG
\t\t\toriginal_tag = GBP
\t\t\toriginal_tag = GBR
\t\t\toriginal_tag = JAP
\t\t}
\t}
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tnum_of_naval_factories > 0
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = unit_ratio id = carrier value = 22 }
\tai_strategy = { type = unit_ratio id = capital_ship value = 22 }
\tai_strategy = { type = unit_ratio id = screen_ship value = 45 }
\tai_strategy = { type = unit_ratio id = submarine value = 11 }
\tai_strategy = { type = unit_ratio id = convoy value = 18 }
\tai_strategy = { type = role_ratio id = naval_carrier value = 28 }
\tai_strategy = { type = role_ratio id = naval_carrier_light value = 14 }
\tai_strategy = { type = role_ratio id = naval_capital_bb value = 20 }
\tai_strategy = { type = role_ratio id = naval_cruiser_heavy value = 14 }
\tai_strategy = { type = role_ratio id = naval_cruiser_light value = 24 }
\tai_strategy = { type = role_ratio id = naval_screen value = 38 }
\tai_strategy = { type = role_ratio id = naval_escort value = 22 }
\tai_strategy = { type = role_ratio id = naval_submarine value = 14 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_carrier value = 80 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_capital value = 55 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_cruiser value = 45 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_destroyer value = 60 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_submarine value = 30 }
\tai_strategy = { type = equipment_production_factor id = convoy value = 45 }
}

bicekr_shipbuilding_regional_majors = {
\tallowed = {
\t\tOR = {
\t\t\toriginal_tag = FRA
\t\t\toriginal_tag = NFA
\t\t\toriginal_tag = ITA
\t\t\toriginal_tag = SRI
\t\t\toriginal_tag = SIC
\t\t\toriginal_tag = IMP
\t\t\toriginal_tag = CAN
\t\t\toriginal_tag = RUS
\t\t\toriginal_tag = AUS
\t\t}
\t}
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tnum_of_naval_factories > 0
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = unit_ratio id = carrier value = 12 }
\tai_strategy = { type = unit_ratio id = capital_ship value = 20 }
\tai_strategy = { type = unit_ratio id = screen_ship value = 48 }
\tai_strategy = { type = unit_ratio id = submarine value = 20 }
\tai_strategy = { type = unit_ratio id = convoy value = 15 }
\tai_strategy = { type = role_ratio id = naval_carrier value = 14 }
\tai_strategy = { type = role_ratio id = naval_capital_bb value = 18 }
\tai_strategy = { type = role_ratio id = naval_cruiser_heavy value = 12 }
\tai_strategy = { type = role_ratio id = naval_cruiser_light value = 24 }
\tai_strategy = { type = role_ratio id = naval_screen value = 42 }
\tai_strategy = { type = role_ratio id = naval_escort value = 22 }
\tai_strategy = { type = role_ratio id = naval_submarine value = 22 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_carrier value = 45 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_capital value = 45 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_cruiser value = 45 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_destroyer value = 55 }
\tai_strategy = { type = equipment_production_factor id = nrm_ship_hull_submarine value = 40 }
\tai_strategy = { type = equipment_production_factor id = convoy value = 35 }
}
"""
    write_txt_lf(out / "common/ai_strategy/zz_bicekr_major_shipbuilding.txt", shipbuilding_strat)
    stats["shipbuilding_written"] += 1

    # Always-available base NRM ai_equipment blueprints for all major tags (match_value=500 so 1940-43 national designs at 1000 take precedence once researched)
    major_tags_str = "GER USA WCA APG ACC CSA TEX PSA NEE ENG GBP GBR FRA NFA JAP ITA SRI SIC IMP CAN RUS AUS"
    base_nav_bp = f"""# BICE-KR Standalone: Base NRM AI Ship Blueprints for All Major Naval Powers
# Ensures GER, USA, and every major always have valid buildable designs from 1936 onward (zero idle dockyards).

bicekr_base_naval_carrier = {{
\tcategory = naval
\tavailable_for = {{ {major_tags_str} }}
\troles = {{ naval_carrier }}
\tpriority = {{ factor = 1 }}
\tbicekr_base_cv_match = {{
\t\trole_icon_index = 53
\t\tpriority = {{ factor = 1 }}
\t\ttarget_variant = {{ type = nrm_ship_hull_carrier match_value = 500 }}
\t}}
}}
bicekr_base_naval_carrier_light = {{
\tcategory = naval
\tavailable_for = {{ {major_tags_str} }}
\troles = {{ naval_carrier_light }}
\tpriority = {{ factor = 1 }}
\tbicekr_base_cvl_match = {{
\t\trole_icon_index = 53
\t\tpriority = {{ factor = 1 }}
\t\ttarget_variant = {{ type = nrm_ship_hull_carrier_light match_value = 500 }}
\t}}
}}
bicekr_base_naval_capital_bb = {{
\tcategory = naval
\tavailable_for = {{ {major_tags_str} }}
\troles = {{ naval_capital_bb naval_capital_bc }}
\tpriority = {{ factor = 1 }}
\tbicekr_base_bb_match = {{
\t\trole_icon_index = 49
\t\tpriority = {{ factor = 1 }}
\t\ttarget_variant = {{ type = nrm_ship_hull_capital match_value = 500 }}
\t}}
}}
bicekr_base_naval_cruiser = {{
\tcategory = naval
\tavailable_for = {{ {major_tags_str} }}
\troles = {{ naval_cruiser_heavy naval_cruiser_light }}
\tpriority = {{ factor = 1 }}
\tbicekr_base_cr_match = {{
\t\trole_icon_index = 44
\t\tpriority = {{ factor = 1 }}
\t\ttarget_variant = {{ type = nrm_ship_hull_cruiser match_value = 500 }}
\t}}
}}
bicekr_base_naval_screen = {{
\tcategory = naval
\tavailable_for = {{ {major_tags_str} }}
\troles = {{ naval_screen naval_escort }}
\tpriority = {{ factor = 1 }}
\tbicekr_base_dd_match = {{
\t\trole_icon_index = 39
\t\tpriority = {{ factor = 1 }}
\t\ttarget_variant = {{ type = nrm_ship_hull_destroyer match_value = 500 }}
\t}}
}}
bicekr_base_naval_submarine = {{
\tcategory = naval
\tavailable_for = {{ {major_tags_str} }}
\troles = {{ naval_submarine }}
\tpriority = {{ factor = 1 }}
\tbicekr_base_ss_match = {{
\t\trole_icon_index = 56
\t\tpriority = {{ factor = 1 }}
\t\ttarget_variant = {{ type = nrm_ship_hull_submarine match_value = 500 }}
\t}}
}}
"""
    write_txt_lf(out / "common/ai_equipment/zz_bicekr_major_naval_blueprints.txt", base_nav_bp)
    stats["shipbuilding_written"] += 1

    # Remove GER's anti-carrier penalty (-30 -> +75) in KR_ai_shipyard_policy_396.txt
    p396 = out / "common/ai_strategy/KR_ai_shipyard_policy_396.txt"
    if p396.is_file():
        t396 = read_text_safe(p396)
        t396_new = t396.replace(
            "ai_strategy = { type = build_ship id = carrier value = -30 }",
            "ai_strategy = { type = build_ship id = carrier value = 75 }\n ai_strategy = { type = build_ship id = capital_ship value = 55 }",
        )
        if t396_new != t396:
            write_txt_lf(p396, t396_new)
            stats["shipbuilding_written"] += 1

    # Stop KR_GER_land_industry_564.txt from blocking German dockyards when under 32 dockyards
    p564 = out / "common/ai_strategy/KR_GER_land_industry_564.txt"
    if p564.is_file():
        t564 = read_text_safe(p564)
        t564_new = t564.replace(
            "enable = { is_ai = yes exists = yes tag = GER has_capitulated = no }",
            "enable = { is_ai = yes exists = yes tag = GER has_capitulated = no num_of_naval_factories > 31 }",
        )
        if t564_new != t564:
            write_txt_lf(p564, t564_new)
            stats["shipbuilding_written"] += 1

    # Allow GER, FRA, IMP, CAN, GBR, NFA, SRI, RUS, CSA, TEX, PSA to research carrier hulls & carrier doctrines!
    p_rt = out / "common/scripted_triggers/_ai_RESEARCH_scripted_triggers.txt"
    if p_rt.is_file():
        rt = read_text_safe(p_rt)
        rt_new = rt
        extra_cv_tags = "\n\t\ttag = GER\n\t\ttag = FRA\n\t\ttag = CAN\n\t\ttag = IMP\n\t\ttag = GBR\n\t\ttag = GBP\n\t\ttag = NFA\n\t\ttag = SRI\n\t\ttag = RUS\n\t\ttag = WCA\n\t\ttag = APG\n\t\ttag = ACC\n\t\ttag = CSA\n\t\ttag = TEX\n\t\ttag = PSA"
        for trig_name in ("ai_carrier_hull_tech", "ai_escort_carrier_hull_tech", "ai_carrier_hull_conversion_tech"):
            rt_new = re.sub(
                rf"({trig_name}\s*=\s*\{{[^}}]*?tag\s*=\s*ITA\b)",
                rf"\1{extra_cv_tags}",
                rt_new,
                count=1,
                flags=re.S,
            )
        rt_new = re.sub(
            r"(ai_carrier_doctrine_tech\s*=\s*\{[^}]*?tag\s*=\s*ITA\b)",
            r"\1\n\t\ttag = GER\n\t\ttag = CAN\n\t\ttag = IMP\n\t\ttag = GBR\n\t\ttag = NFA\n\t\ttag = SRI\n\t\ttag = RUS",
            rt_new,
            count=1,
            flags=re.S,
        )
        if rt_new != rt:
            write_txt_lf(p_rt, rt_new)
            stats["shipbuilding_written"] += 1

    # 1f. Upgrade Global Air Force Production Mix:
    #   - Include Multirole Fighters (`mr_fighter_equipment`) IN PARALLEL as part of the core fighter mix (~20-22%)
    #   - Add Naval Bombers (`nav_bomber_equipment` / `heavy_nav_bomber_equipment` / `flying_boat_equipment`) for coastal/naval powers (~10-12%)
    #   - Add Carrier Aircraft (`cv_fighter_equipment` + `cv_nav_bomber_equipment`/`cv_CAS_equipment`) whenever a nation operates or builds carriers (~12-14% combined)
    p455 = out / "common/scripted_effects/KR_air_production_455.txt"
    if p455.is_file():
        new_455 = """kr455_floor_quantity = {
\tset_temp_variable = { kr455_fraction = kr455_quantity }
\tround_temp_variable = kr455_quantity
\tif = { limit = { check_variable = { kr455_quantity > kr455_fraction } } subtract_from_temp_variable = { kr455_quantity = 1 } }
\tsubtract_from_temp_variable = { kr455_fraction = kr455_quantity }
}
kr455_limit_fighter_extra = { if = { limit = { is_ai = yes NOT = { has_country_flag = ai_fighter_production_focus } }
\tif = { limit = { OR = { has_country_flag = ai_production/fighter_equipment NOT = { has_global_flag = ai_country_defence } } } clamp_temp_variable = { var = extra_mult@fighter_equipment max = 1.5 } }
\tif = { limit = { OR = { has_country_flag = ai_production/fighter_alt_equipment NOT = { has_global_flag = ai_country_defence } } } clamp_temp_variable = { var = extra_mult@fighter_alt_equipment max = 1.5 } }
\tif = { limit = { OR = { has_country_flag = ai_production/interceptor_equipment NOT = { has_global_flag = ai_country_defence } } } clamp_temp_variable = { var = extra_mult@interceptor_equipment max = 1.5 } }
\tif = { limit = { OR = { has_country_flag = ai_production/mr_fighter_equipment NOT = { has_global_flag = ai_country_defence } } } clamp_temp_variable = { var = extra_mult@mr_fighter_equipment max = 1.5 } }
\tif = { limit = { OR = { has_country_flag = ai_production/heavy_fighter_equipment NOT = { has_global_flag = ai_country_defence } } } clamp_temp_variable = { var = extra_mult@heavy_fighter_equipment max = 1.5 } }
} }
kr455_update_air_floors = { if = { limit = { is_ai = yes }
\tset_temp_variable = { kr455_budget = ai_air_factory_ratio?0 }
\tadd_to_temp_variable = { kr455_budget = 100 }
\tmultiply_temp_variable = { kr455_budget = num_of_military_factories }
\tdivide_temp_variable = { kr455_budget = 500 }
\tround_temp_variable = kr455_budget clamp_temp_variable = { var = kr455_budget min = 0 }
\tif = { limit = { has_global_flag = ai_country_defence NOT = { has_country_flag = ai_has_air_production } } set_temp_variable = { kr455_budget = 0 } }
\t# KR native air budget + BICE-KR 7-role allocation (Fighter + Multirole + CAS + TAC + Naval Bomber + CV Fighter + CV Strike)
\tif = { limit = { NOT = { has_global_flag = ai_country_defence } }
\t\tset_temp_variable = { kr455_budget = num_of_military_factories }
\t\tif = { limit = { date < 1938.1.1 }
\t\t\tmultiply_temp_variable = { kr455_budget = 0.075 }
\t\t\tif = { limit = { num_of_military_factories < 10 } set_temp_variable = { kr455_budget = 0 } }
\t\t}
\t\telse_if = { limit = { tag = ENG has_tech = tech_spitfire_equipment_1 } multiply_temp_variable = { kr455_budget = 0.34 } }
\t\telse_if = { limit = { tag = ENG has_tech = tech_hawker_hurricane_equipment_1 } multiply_temp_variable = { kr455_budget = 0.22 } }
\t\telse_if = { limit = { tag = ENG } multiply_temp_variable = { kr455_budget = 0.12 } }
\t\telse_if = { limit = { tag = FRA OR = { has_tech = tech_ms_406_fighter_equipment_1 has_tech = tech_d_520_fighter_equipment_1 } } multiply_temp_variable = { kr455_budget = 0.27 } }
\t\telse_if = { limit = { tag = FRA } multiply_temp_variable = { kr455_budget = 0.12 } }
\t\telse_if = { limit = { tag = GER has_equipment = { infantry_equipment < 0 } } multiply_temp_variable = { kr455_budget = 0.22 } }
\t\telse_if = { limit = { tag = GER has_country_flag = kr684_armour_quota_full } multiply_temp_variable = { kr455_budget = 0.39 } }
\t\telse_if = { limit = { tag = GER } multiply_temp_variable = { kr455_budget = 0.34 } }
\t\telse_if = { limit = { tag = USA } multiply_temp_variable = { kr455_budget = 0.30 } }
\t\telse_if = { limit = { tag = JAP } multiply_temp_variable = { kr455_budget = 0.26 } }
\t\telse_if = { limit = { tag = AUS } multiply_temp_variable = { kr455_budget = 0.25 } }
\t\telse_if = { limit = { tag = RUS OR = { has_tech = tech_yak_1_equipment_1 has_tech = tech_lagg_1_equipment_1 has_tech = tech_lagg_3_equipment_1 has_tech = tech_mig_1_equipment_1 } } multiply_temp_variable = { kr455_budget = 0.24 } }
\t\telse_if = { limit = { tag = RUS } multiply_temp_variable = { kr455_budget = 0.12 } }
\t\telse = { multiply_temp_variable = { kr455_budget = 0.18 } }
\t\tround_temp_variable = kr455_budget
\t}

\tset_temp_variable = { kr455_quantity = kr455_budget } multiply_temp_variable = { kr455_quantity = 0.9 }
\tkr455_floor_quantity = yes if = { limit = { check_variable = { kr455_fraction > 0 } } add_to_temp_variable = { kr455_quantity = 1 } }
\tset_temp_variable = { kr455_floor_budget = kr455_quantity }
\tset_temp_variable = { kr455_permission_changed = 0 }
\tif = { limit = { check_variable = { kr455_applied@token:fighter_equipment?0 > 0 } NOT = { has_design_based_on = fighter_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:fighter_alt_equipment?0 > 0 } NOT = { has_design_based_on = fighter_alt_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:interceptor_equipment?0 > 0 } NOT = { has_design_based_on = interceptor_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:mr_fighter_equipment?0 > 0 } NOT = { has_design_based_on = mr_fighter_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:heavy_fighter_equipment?0 > 0 } NOT = { has_design_based_on = heavy_fighter_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:CAS_equipment?0 > 0 } NOT = { has_design_based_on = CAS_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:twin_cas_equipment?0 > 0 } NOT = { has_design_based_on = twin_cas_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:tac_bomber_equipment?0 > 0 } NOT = { has_design_based_on = tac_bomber_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:light_bomber_equipment?0 > 0 } NOT = { has_design_based_on = light_bomber_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:fast_bomber_equipment?0 > 0 } NOT = { has_design_based_on = fast_bomber_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:nav_bomber_equipment?0 > 0 } NOT = { has_design_based_on = nav_bomber_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:heavy_nav_bomber_equipment?0 > 0 } NOT = { has_design_based_on = heavy_nav_bomber_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:flying_boat_equipment?0 > 0 } NOT = { has_design_based_on = flying_boat_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:cv_fighter_equipment?0 > 0 } NOT = { has_design_based_on = cv_fighter_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:cv_mr_fighter_equipment?0 > 0 } NOT = { has_design_based_on = cv_mr_fighter_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:cv_nav_bomber_equipment?0 > 0 } NOT = { has_design_based_on = cv_nav_bomber_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }
\tif = { limit = { check_variable = { kr455_applied@token:cv_CAS_equipment?0 > 0 } NOT = { has_design_based_on = cv_CAS_equipment } } set_temp_variable = { kr455_permission_changed = 1 } }

\tif = { limit = { OR = { check_variable = { kr455_permission_changed = 1 } NOT = { has_country_flag = kr455_air_floor_cooldown } check_variable = { kr455_applied_total?0 > kr455_floor_budget } } }
\t\tif = { limit = { NOT = { has_country_flag = kr455_classes_v2_initialized } }
\t\t\tclear_array = kr455_air_classes
\t\t\tadd_to_array = { kr455_air_classes = token:fighter_equipment } set_variable = { kr455_role@token:fighter_equipment = 1 }
\t\t\tadd_to_array = { kr455_air_classes = token:fighter_alt_equipment } set_variable = { kr455_role@token:fighter_alt_equipment = 1 }
\t\t\tadd_to_array = { kr455_air_classes = token:interceptor_equipment } set_variable = { kr455_role@token:interceptor_equipment = 1 }
\t\t\tadd_to_array = { kr455_air_classes = token:mr_fighter_equipment } set_variable = { kr455_role@token:mr_fighter_equipment = 4 }
\t\t\tadd_to_array = { kr455_air_classes = token:heavy_fighter_equipment } set_variable = { kr455_role@token:heavy_fighter_equipment = 4 }
\t\t\tadd_to_array = { kr455_air_classes = token:CAS_equipment } set_variable = { kr455_role@token:CAS_equipment = 2 }
\t\t\tadd_to_array = { kr455_air_classes = token:twin_cas_equipment } set_variable = { kr455_role@token:twin_cas_equipment = 2 }
\t\t\tadd_to_array = { kr455_air_classes = token:tac_bomber_equipment } set_variable = { kr455_role@token:tac_bomber_equipment = 3 }
\t\t\tadd_to_array = { kr455_air_classes = token:light_bomber_equipment } set_variable = { kr455_role@token:light_bomber_equipment = 3 }
\t\t\tadd_to_array = { kr455_air_classes = token:fast_bomber_equipment } set_variable = { kr455_role@token:fast_bomber_equipment = 3 }
\t\t\tadd_to_array = { kr455_air_classes = token:nav_bomber_equipment } set_variable = { kr455_role@token:nav_bomber_equipment = 5 }
\t\t\tadd_to_array = { kr455_air_classes = token:heavy_nav_bomber_equipment } set_variable = { kr455_role@token:heavy_nav_bomber_equipment = 5 }
\t\t\tadd_to_array = { kr455_air_classes = token:flying_boat_equipment } set_variable = { kr455_role@token:flying_boat_equipment = 5 }
\t\t\tadd_to_array = { kr455_air_classes = token:cv_fighter_equipment } set_variable = { kr455_role@token:cv_fighter_equipment = 6 }
\t\t\tadd_to_array = { kr455_air_classes = token:cv_mr_fighter_equipment } set_variable = { kr455_role@token:cv_mr_fighter_equipment = 6 }
\t\t\tadd_to_array = { kr455_air_classes = token:cv_nav_bomber_equipment } set_variable = { kr455_role@token:cv_nav_bomber_equipment = 7 }
\t\t\tadd_to_array = { kr455_air_classes = token:cv_CAS_equipment } set_variable = { kr455_role@token:cv_CAS_equipment = 7 }
\t\t\tset_country_flag = kr455_classes_initialized
\t\t\tset_country_flag = kr455_classes_v2_initialized
\t\t}
\t\tfor_each_loop = { array = kr455_air_classes set_variable = { kr455_selected@var:v = 0 } set_variable = { kr455_target@var:v = 0 } }
\t\tset_temp_variable = { kr455_weight_total = 0 }
\t\tset_temp_variable = { kr455_w_fighter = 46 }
\t\tset_temp_variable = { kr455_w_mr = 20 }
\t\tset_temp_variable = { kr455_w_cas = 18 }
\t\tset_temp_variable = { kr455_w_tac = 12 }
\t\tset_temp_variable = { kr455_w_nav = 10 }
\t\tset_temp_variable = { kr455_w_cvf = 7 }
\t\tset_temp_variable = { kr455_w_cvs = 7 }
\t\tif = { limit = { OR = { tag = GER tag = AUS tag = ENG tag = FRA tag = RUS tag = USA tag = JAP } }
\t\t\tset_temp_variable = { kr455_w_fighter = 50 }
\t\t\tset_temp_variable = { kr455_w_mr = 22 }
\t\t\tset_temp_variable = { kr455_w_cas = 16 }
\t\t\tset_temp_variable = { kr455_w_tac = 10 }
\t\t}
\t\tif = { limit = { kr396_naval_builder = yes } set_temp_variable = { kr455_w_nav = 12 } }

\t\t# Role 1: Core Air-Superiority Fighter
\t\tset_temp_variable = { kr455_has_fighter = 0 } set_temp_variable = { kr455_quota_fighter = 0 }
\t\tif = { limit = { tag = RUS has_tech = tech_yak_1_equipment_1 NOT = { has_tech = tech_lagg_3_equipment_1 } has_design_based_on = fighter_alt_equipment } set_variable = { kr455_selected@token:fighter_alt_equipment = 1 } set_temp_variable = { kr455_has_fighter = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_fighter } }
\t\telse_if = { limit = { OR = { AND = { tag = FRA has_tech = tech_d_520_fighter_equipment_1 NOT = { has_tech = tech_ms_450_fighter_equipment_1 } } AND = { tag = ENG has_tech = tech_hawker_hurricane_equipment_1 NOT = { has_tech = tech_spitfire_equipment_1 } } } has_design_based_on = mr_fighter_equipment } set_variable = { kr455_selected@token:mr_fighter_equipment = 1 } set_temp_variable = { kr455_has_fighter = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_fighter } }
\t\telse_if = { limit = { has_design_based_on = fighter_equipment } set_variable = { kr455_selected@token:fighter_equipment = 1 } set_temp_variable = { kr455_has_fighter = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_fighter } }
\t\telse_if = { limit = { has_design_based_on = fighter_alt_equipment } set_variable = { kr455_selected@token:fighter_alt_equipment = 1 } set_temp_variable = { kr455_has_fighter = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_fighter } }
\t\telse_if = { limit = { has_design_based_on = interceptor_equipment } set_variable = { kr455_selected@token:interceptor_equipment = 1 } set_temp_variable = { kr455_has_fighter = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_fighter } }

\t\t# Role 4: Multirole Fighter (PARALLEL core combat aircraft alongside pure fighters!)
\t\tset_temp_variable = { kr455_has_mr = 0 } set_temp_variable = { kr455_quota_mr = 0 }
\t\tif = { limit = { has_design_based_on = mr_fighter_equipment check_variable = { kr455_selected@token:mr_fighter_equipment = 0 } } set_variable = { kr455_selected@token:mr_fighter_equipment = 1 } set_temp_variable = { kr455_has_mr = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_mr } }
\t\telse_if = { limit = { has_design_based_on = heavy_fighter_equipment check_variable = { kr455_selected@token:mr_fighter_equipment = 0 } num_of_military_factories > 29 } set_variable = { kr455_selected@token:heavy_fighter_equipment = 1 } set_temp_variable = { kr455_has_mr = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_mr } }

\t\t# Role 2: Close Air Support
\t\tset_temp_variable = { kr455_has_cas = 0 } set_temp_variable = { kr455_quota_cas = 0 }
\t\tif = { limit = { has_design_based_on = CAS_equipment } set_variable = { kr455_selected@token:CAS_equipment = 1 } set_temp_variable = { kr455_has_cas = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_cas } }
\t\telse_if = { limit = { has_design_based_on = twin_cas_equipment } set_variable = { kr455_selected@token:twin_cas_equipment = 1 } set_temp_variable = { kr455_has_cas = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_cas } }

\t\t# Role 3: Tactical Bomber
\t\tset_temp_variable = { kr455_has_tac = 0 } set_temp_variable = { kr455_quota_tac = 0 }
\t\tif = { limit = { has_design_based_on = tac_bomber_equipment } set_variable = { kr455_selected@token:tac_bomber_equipment = 1 } set_temp_variable = { kr455_has_tac = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_tac } }
\t\telse_if = { limit = { has_design_based_on = light_bomber_equipment } set_variable = { kr455_selected@token:light_bomber_equipment = 1 } set_temp_variable = { kr455_has_tac = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_tac } }
\t\telse_if = { limit = { has_design_based_on = fast_bomber_equipment } set_variable = { kr455_selected@token:fast_bomber_equipment = 1 } set_temp_variable = { kr455_has_tac = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_tac } }

\t\t# Role 5: Naval Bomber (for coastal industrial / maritime nations; O(1) dockyard check)
\t\tset_temp_variable = { kr455_has_nav = 0 } set_temp_variable = { kr455_quota_nav = 0 }
\t\tif = { limit = { num_of_military_factories > 19 num_of_naval_factories > 0 }
\t\t\tif = { limit = { has_design_based_on = nav_bomber_equipment } set_variable = { kr455_selected@token:nav_bomber_equipment = 1 } set_temp_variable = { kr455_has_nav = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_nav } }
\t\t\telse_if = { limit = { has_design_based_on = heavy_nav_bomber_equipment } set_variable = { kr455_selected@token:heavy_nav_bomber_equipment = 1 } set_temp_variable = { kr455_has_nav = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_nav } }
\t\t\telse_if = { limit = { has_design_based_on = flying_boat_equipment } set_variable = { kr455_selected@token:flying_boat_equipment = 1 } set_temp_variable = { kr455_has_nav = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_nav } }
\t\t}

\t\t# Roles 6 & 7: Carrier Aircraft (for nations operating or building aircraft carriers!)
\t\tset_temp_variable = { kr455_has_cvf = 0 } set_temp_variable = { kr455_quota_cvf = 0 }
\t\tset_temp_variable = { kr455_has_cvs = 0 } set_temp_variable = { kr455_quota_cvs = 0 }
\t\tif = { limit = { num_of_military_factories > 24 num_of_naval_factories > 4 OR = { has_navy_size = { size > 0 type = carrier } has_tech = early_ship_hull_carrier has_tech = basic_ship_hull_carrier } }
\t\t\tif = { limit = { has_design_based_on = cv_fighter_equipment } set_variable = { kr455_selected@token:cv_fighter_equipment = 1 } set_temp_variable = { kr455_has_cvf = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_cvf } }
\t\t\telse_if = { limit = { has_design_based_on = cv_mr_fighter_equipment } set_variable = { kr455_selected@token:cv_mr_fighter_equipment = 1 } set_temp_variable = { kr455_has_cvf = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_cvf } }
\t\t\tif = { limit = { has_design_based_on = cv_nav_bomber_equipment } set_variable = { kr455_selected@token:cv_nav_bomber_equipment = 1 } set_temp_variable = { kr455_has_cvs = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_cvs } }
\t\t\telse_if = { limit = { has_design_based_on = cv_CAS_equipment } set_variable = { kr455_selected@token:cv_CAS_equipment = 1 } set_temp_variable = { kr455_has_cvs = 1 } add_to_temp_variable = { kr455_weight_total = kr455_w_cvs } }
\t\t}

\t\t# Seed 1 minimum factory per active role in priority order, then distribute remainder proportionally
\t\tset_temp_variable = { kr455_remaining = kr455_floor_budget }
\t\tif = { limit = { check_variable = { kr455_has_fighter = 1 } check_variable = { kr455_remaining > 0 } } set_temp_variable = { kr455_quota_fighter = 1 } subtract_from_temp_variable = { kr455_remaining = 1 } }
\t\tif = { limit = { check_variable = { kr455_has_mr = 1 } check_variable = { kr455_remaining > 0 } } set_temp_variable = { kr455_quota_mr = 1 } subtract_from_temp_variable = { kr455_remaining = 1 } }
\t\tif = { limit = { check_variable = { kr455_has_cas = 1 } check_variable = { kr455_remaining > 0 } } set_temp_variable = { kr455_quota_cas = 1 } subtract_from_temp_variable = { kr455_remaining = 1 } }
\t\tif = { limit = { check_variable = { kr455_has_tac = 1 } check_variable = { kr455_remaining > 0 } } set_temp_variable = { kr455_quota_tac = 1 } subtract_from_temp_variable = { kr455_remaining = 1 } }
\t\tif = { limit = { check_variable = { kr455_has_nav = 1 } check_variable = { kr455_remaining > 0 } } set_temp_variable = { kr455_quota_nav = 1 } subtract_from_temp_variable = { kr455_remaining = 1 } }
\t\tif = { limit = { check_variable = { kr455_has_cvf = 1 } check_variable = { kr455_remaining > 0 } } set_temp_variable = { kr455_quota_cvf = 1 } subtract_from_temp_variable = { kr455_remaining = 1 } }
\t\tif = { limit = { check_variable = { kr455_has_cvs = 1 } check_variable = { kr455_remaining > 0 } } set_temp_variable = { kr455_quota_cvs = 1 } subtract_from_temp_variable = { kr455_remaining = 1 } }

\t\tset_temp_variable = { kr455_distributed = 0 }
\t\tif = { limit = { check_variable = { kr455_has_fighter = 1 } check_variable = { kr455_weight_total > 0 } } set_temp_variable = { kr455_quantity = kr455_remaining } multiply_temp_variable = { kr455_quantity = kr455_w_fighter } divide_temp_variable = { kr455_quantity = kr455_weight_total } kr455_floor_quantity = yes add_to_temp_variable = { kr455_quota_fighter = kr455_quantity } add_to_temp_variable = { kr455_distributed = kr455_quantity } }
\t\tif = { limit = { check_variable = { kr455_has_mr = 1 } check_variable = { kr455_weight_total > 0 } } set_temp_variable = { kr455_quantity = kr455_remaining } multiply_temp_variable = { kr455_quantity = kr455_w_mr } divide_temp_variable = { kr455_quantity = kr455_weight_total } kr455_floor_quantity = yes add_to_temp_variable = { kr455_quota_mr = kr455_quantity } add_to_temp_variable = { kr455_distributed = kr455_quantity } }
\t\tif = { limit = { check_variable = { kr455_has_cas = 1 } check_variable = { kr455_weight_total > 0 } } set_temp_variable = { kr455_quantity = kr455_remaining } multiply_temp_variable = { kr455_quantity = kr455_w_cas } divide_temp_variable = { kr455_quantity = kr455_weight_total } kr455_floor_quantity = yes add_to_temp_variable = { kr455_quota_cas = kr455_quantity } add_to_temp_variable = { kr455_distributed = kr455_quantity } }
\t\tif = { limit = { check_variable = { kr455_has_tac = 1 } check_variable = { kr455_weight_total > 0 } } set_temp_variable = { kr455_quantity = kr455_remaining } multiply_temp_variable = { kr455_quantity = kr455_w_tac } divide_temp_variable = { kr455_quantity = kr455_weight_total } kr455_floor_quantity = yes add_to_temp_variable = { kr455_quota_tac = kr455_quantity } add_to_temp_variable = { kr455_distributed = kr455_quantity } }
\t\tif = { limit = { check_variable = { kr455_has_nav = 1 } check_variable = { kr455_weight_total > 0 } } set_temp_variable = { kr455_quantity = kr455_remaining } multiply_temp_variable = { kr455_quantity = kr455_w_nav } divide_temp_variable = { kr455_quantity = kr455_weight_total } kr455_floor_quantity = yes add_to_temp_variable = { kr455_quota_nav = kr455_quantity } add_to_temp_variable = { kr455_distributed = kr455_quantity } }
\t\tif = { limit = { check_variable = { kr455_has_cvf = 1 } check_variable = { kr455_weight_total > 0 } } set_temp_variable = { kr455_quantity = kr455_remaining } multiply_temp_variable = { kr455_quantity = kr455_w_cvf } divide_temp_variable = { kr455_quantity = kr455_weight_total } kr455_floor_quantity = yes add_to_temp_variable = { kr455_quota_cvf = kr455_quantity } add_to_temp_variable = { kr455_distributed = kr455_quantity } }
\t\tif = { limit = { check_variable = { kr455_has_cvs = 1 } check_variable = { kr455_weight_total > 0 } } set_temp_variable = { kr455_quantity = kr455_remaining } multiply_temp_variable = { kr455_quantity = kr455_w_cvs } divide_temp_variable = { kr455_quantity = kr455_weight_total } kr455_floor_quantity = yes add_to_temp_variable = { kr455_quota_cvs = kr455_quantity } add_to_temp_variable = { kr455_distributed = kr455_quantity } }

\t\tsubtract_from_temp_variable = { kr455_remaining = kr455_distributed }
\t\tif = { limit = { check_variable = { kr455_has_fighter = 1 } } add_to_temp_variable = { kr455_quota_fighter = kr455_remaining } }
\t\telse_if = { limit = { check_variable = { kr455_has_mr = 1 } } add_to_temp_variable = { kr455_quota_mr = kr455_remaining } }
\t\telse_if = { limit = { check_variable = { kr455_has_cas = 1 } } add_to_temp_variable = { kr455_quota_cas = kr455_remaining } }
\t\telse_if = { limit = { check_variable = { kr455_has_tac = 1 } } add_to_temp_variable = { kr455_quota_tac = kr455_remaining } }

\t\t# Special case: if mr_fighter was selected as the primary fighter (FRA D.520 / ENG Hurricane pre-Spitfire), give it the fighter quota
\t\tset_variable = { kr455_applied_total = 0 }
\t\tfor_each_loop = { array = kr455_air_classes
\t\t\tif = { limit = { check_variable = { kr455_selected@var:v = 1 } }
\t\t\t\tif = { limit = { check_variable = { kr455_role@var:v = 1 } } set_variable = { kr455_target@var:v = kr455_quota_fighter } }
\t\t\t\telse_if = { limit = { check_variable = { kr455_role@var:v = 4 } check_variable = { kr455_has_mr = 0 } } set_variable = { kr455_target@var:v = kr455_quota_fighter } }
\t\t\t\telse_if = { limit = { check_variable = { kr455_role@var:v = 4 } } set_variable = { kr455_target@var:v = kr455_quota_mr } }
\t\t\t\telse_if = { limit = { check_variable = { kr455_role@var:v = 2 } } set_variable = { kr455_target@var:v = kr455_quota_cas } }
\t\t\t\telse_if = { limit = { check_variable = { kr455_role@var:v = 3 } } set_variable = { kr455_target@var:v = kr455_quota_tac } }
\t\t\t\telse_if = { limit = { check_variable = { kr455_role@var:v = 5 } } set_variable = { kr455_target@var:v = kr455_quota_nav } }
\t\t\t\telse_if = { limit = { check_variable = { kr455_role@var:v = 6 } } set_variable = { kr455_target@var:v = kr455_quota_cvf } }
\t\t\t\telse_if = { limit = { check_variable = { kr455_role@var:v = 7 } } set_variable = { kr455_target@var:v = kr455_quota_cvs } }
\t\t\t}
\t\t\tset_temp_variable = { kr455_delta = kr455_target@var:v?0 }
\t\t\tset_temp_variable = { kr455_quantity = kr455_applied@var:v?0 }
\t\t\tkr455_floor_quantity = yes
\t\t\tsubtract_from_temp_variable = { kr455_delta = kr455_quantity }
\t\t\tif = { limit = { NOT = { check_variable = { kr455_delta = 0 } } }
\t\t\t\tmeta_effect = { text = { add_ai_strategy = { type = equipment_production_min_factories_archetype id = [EQ] value = [DELTA] } } EQ = "[?v.GetTokenKey]" DELTA = "[?kr455_delta]" }
\t\t\t}
\t\t\tset_variable = { kr455_applied@var:v = kr455_target@var:v?0 }
\t\t\tadd_to_variable = { kr455_applied_total = kr455_target@var:v?0 }
\t\t}
\t\tset_country_flag = { flag = kr455_air_floor_cooldown days = 30 }
\t}
} }
"""
        write_txt_lf(p455, new_455)
        stats["air_mix_written"] += 1

    air_mix_strat = """# BICE-KR Standalone: Air Production Mix — Multirole Core + Naval Bombers + Carrier Air Groups

bicekr_air_multirole_core = {
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tnum_of_military_factories > 19
\t\thas_design_based_on = mr_fighter_equipment
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = equipment_variant_production_factor id = mr_fighter_equipment value = 115 }
\tai_strategy = { type = equipment_production_factor id = mr_fighter_equipment value = 55 }
}

bicekr_air_naval_bombers = {
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tnum_of_military_factories > 19
\t\tnum_of_naval_factories > 0
\t\tOR = {
\t\t\thas_design_based_on = nav_bomber_equipment
\t\t\thas_design_based_on = heavy_nav_bomber_equipment
\t\t\thas_design_based_on = flying_boat_equipment
\t\t}
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = equipment_variant_production_factor id = nav_bomber_equipment value = 75 }
\tai_strategy = { type = equipment_production_factor id = nav_bomber_equipment value = 45 }
\tai_strategy = { type = equipment_variant_production_factor id = heavy_nav_bomber_equipment value = 45 }
\tai_strategy = { type = build_airplane id = naval_bomber value = 65 }
}

bicekr_air_carrier_airgroups = {
\tenable = {
\t\tis_ai = yes
\t\thas_capitulated = no
\t\tnum_of_military_factories > 24
\t\tnum_of_naval_factories > 4
\t\tOR = {
\t\t\thas_navy_size = { size > 0 type = carrier }
\t\t\thas_tech = early_ship_hull_carrier
\t\t\thas_tech = basic_ship_hull_carrier
\t\t}
\t}
\tabort_when_not_enabled = yes
\tai_strategy = { type = equipment_variant_production_factor id = cv_fighter_equipment value = 85 }
\tai_strategy = { type = equipment_production_factor id = cv_fighter_equipment value = 55 }
\tai_strategy = { type = equipment_variant_production_factor id = cv_nav_bomber_equipment value = 85 }
\tai_strategy = { type = equipment_production_factor id = cv_nav_bomber_equipment value = 55 }
\tai_strategy = { type = equipment_variant_production_factor id = cv_CAS_equipment value = 60 }
\tai_strategy = { type = equipment_production_factor id = cv_CAS_equipment value = 35 }
}
"""
    write_txt_lf(out / "common/ai_strategy/zz_bicekr_air_mix.txt", air_mix_strat)
    stats["air_mix_written"] += 1

    # 2. Unblock KR_entente_strike_765.txt so kr765_entente_wait does NOT override our Homecoming-authorized war
    p765 = out / "common/ai_strategy/KR_entente_strike_765.txt"
    if p765.is_file():
        txt = read_text_safe(p765)
        old_wait = (
            "kr765_entente_wait = {\n"
            "\tenable = {\n"
            "\t\tkr765_entente_ready = yes\n"
            "\t\tNOT = { kr765_usa_in_entente = yes }\n"
            "\t}"
        )
        new_wait = (
            "kr765_entente_wait = {\n"
            "\tenable = {\n"
            "\t\tkr765_entente_ready = yes\n"
            "\t\tNOT = { kr765_usa_in_entente = yes }\n"
            "\t\tNOT = { has_global_flag = bicekr_entente_ger_war_authorized }\n"
            "\t}"
        )
        if old_wait in txt:
            write_txt_lf(p765, txt.replace(old_wait, new_wait, 1))
            stats["kr765_unblocked"] = 1

    # 3. KR Homecoming Reconstruction & Metropole Integration National Spirits
    ideas_txt = """# BICE-KR Standalone: KR Homecoming Reconstruction & Integration Spirits
ideas = {
	country = {
		bicekr_gbr_homecoming_1 = {
			picture = GBR_devastation
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				stability_factor = -0.15
				industrial_capacity_factory = -0.25
				industrial_capacity_dockyard = -0.20
				conscription_factor = -0.25
				consumer_goods_factor = 0.12
			}
		}
		bicekr_gbr_homecoming_2 = {
			picture = GBR_admiralty
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				stability_factor = -0.05
				industrial_capacity_factory = -0.10
				conscription_factor = -0.10
				consumer_goods_factor = 0.05
			}
		}
		bicekr_nfa_metropole_1 = {
			picture = NFA_anti_communard
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				stability_factor = -0.12
				industrial_capacity_factory = -0.20
				conscription_factor = -0.20
				consumer_goods_factor = 0.10
			}
		}
		bicekr_nfa_metropole_2 = {
			picture = NFA_anti_communard
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				stability_factor = -0.05
				industrial_capacity_factory = -0.08
				conscription_factor = -0.08
				consumer_goods_factor = 0.04
			}
		}
	}
}
"""
    write_txt_lf(out / "common/ideas/zz_bicekr_entente_homecoming.txt", ideas_txt)
    stats["ideas_written"] = 1

    # 4. Scripted Effects for KR Britain/France Homecoming, Territory Integration & Post-3I Entente vs GER Check
    effects_txt = """# BICE-KR Standalone: KR Homecoming Territory Integration & Post-3I Entente vs Germany Effects

bicekr_trigger_gbr_homecoming = {
	# Triggered when ENG & GBP are defeated and any Entente member owns London (126)
	if = {
		limit = {
			NOT = { has_global_flag = bicekr_gbr_homecoming_started }
			ENG = { exists = no }
			GBP = { exists = no }
			126 = {
				owner = {
					OR = {
						kr462_entente_member = yes
						original_tag = GBR
					}
				}
			}
		}
		set_global_flag = bicekr_gbr_homecoming_started
		# If Canada holds London and GBR doesn't exist yet, run native kr578_restore_britain first
		if = {
			limit = { NOT = { country_exists = GBR } }
			if = {
				limit = { IMP = { exists = yes owns_state = 126 } }
				IMP = { kr578_restore_britain = yes }
			}
			else_if = {
				limit = { CAN = { exists = yes owns_state = 126 } }
				CAN = { kr578_restore_britain = yes }
			}
			else = {
				126 = {
					owner = {
						GBR = {
							set_country_flag = ENG_armor
							set_country_flag = ENG_air
							set_major = yes
							inherit_technology = PREV
							transfer_state = 126
							126 = { add_core_of = GBR }
							set_capital = { state = 126 remember_old_capital = no }
							set_research_slots = 4
							set_stability = 0.45
							set_war_support = 0.30
							add_manpower = 150000
						}
						if = {
							limit = { is_in_faction = yes }
							faction_leader = { add_to_faction = GBR }
						}
					}
				}
			}
		}
		if = {
			limit = { country_exists = GBR }
			# Transfer all Entente-owned Great Britain states to GBR and core them
			every_state = {
				limit = {
					is_great_britain = yes
					owner = {
						NOT = { tag = GBR }
						OR = {
							kr462_entente_member = yes
							is_in_faction_with = GBR
						}
					}
				}
				GBR = { transfer_state = PREV }
				add_core_of = GBR
			}
			GBR = {
				if = {
					limit = { owns_state = 126 }
					set_capital = { state = 126 remember_old_capital = no }
				}
				every_owned_state = {
					limit = { is_great_britain = yes }
					add_core_of = GBR
				}
				if = {
					limit = {
						NOT = { has_idea = bicekr_gbr_homecoming_1 }
						NOT = { has_idea = bicekr_gbr_homecoming_2 }
						NOT = { has_country_flag = bicekr_gbr_homecoming_done }
					}
					add_ideas = bicekr_gbr_homecoming_1
				}
				add_manpower = 180000
				add_equipment_to_stockpile = { type = infantry_equipment amount = 18000 }
				add_equipment_to_stockpile = { type = support_equipment amount = 1200 }
				add_equipment_to_stockpile = { type = artillery_equipment amount = 600 }
				add_equipment_to_stockpile = { type = convoy amount = 150 }
				add_to_tech_sharing_group = entente_research
				country_event = { id = bicekr_entente_homecoming.1 days = 2 }
			}
		}
	}
}

bicekr_trigger_nfa_homecoming = {
	# Triggered when FRA is defeated and NFA owns Paris (16) or at least 5 mainland French states
	if = {
		limit = {
			NOT = { has_global_flag = bicekr_nfa_homecoming_started }
			FRA = { exists = no }
			NFA = {
				exists = yes
				has_capitulated = no
				OR = {
					owns_state = 16
					num_of_controlled_states > 18
				}
				any_owned_state = { is_mainland_france = yes }
			}
		}
		set_global_flag = bicekr_nfa_homecoming_started
		# Consolidate any Entente-owned mainland France states into NFA
		every_state = {
			limit = {
				is_mainland_france = yes
				owner = {
					NOT = { tag = NFA }
					is_in_faction_with = NFA
					NOT = { original_tag = GER }
				}
			}
			NFA = { transfer_state = PREV }
		}
		NFA = {
			if = {
				limit = { owns_state = 16 }
				16 = { add_core_of = NFA }
				set_capital = { state = 16 remember_old_capital = no }
			}
			if = {
				limit = {
					NOT = { has_idea = bicekr_nfa_metropole_1 }
					NOT = { has_idea = bicekr_nfa_metropole_2 }
					NOT = { has_country_flag = bicekr_nfa_homecoming_done }
				}
				add_ideas = bicekr_nfa_metropole_1
			}
			set_country_flag = bicekr_nfa_homecoming_timer
			country_event = { id = bicekr_entente_homecoming.2 days = 2 }
		}
	}
}

bicekr_check_post3i_entente_vs_ger = {
	# Once 3I (FRA + ENG + GBP) have fallen, Russia is still resisting GER, and Entente has
	# integrated its restored homeland (or Germany occupies Paris/London/FRP), let Entente consider attacking GER!
	if = {
		limit = {
			NOT = { has_global_flag = bicekr_entente_ger_war_authorized }
			NOT = { has_global_flag = bicekr_entente_ger_war_cooldown }
			OR = { NOT = { country_exists = FRA } FRA = { has_capitulated = yes } }
			OR = { NOT = { country_exists = ENG } ENG = { has_capitulated = yes } }
			OR = { NOT = { country_exists = GBP } GBP = { has_capitulated = yes } }
			GER = { exists = yes has_capitulated = no }
			RUS = {
				exists = yes
				has_capitulated = no
				has_war_with = GER
				surrender_progress < 0.78
			}
			OR = {
				has_global_flag = bicekr_gbr_homecoming_done
				has_global_flag = bicekr_nfa_homecoming_done
				AND = {
					has_global_flag = bicekr_gbr_homecoming_started
					16 = { owner = { OR = { tag = GER tag = FRP is_in_faction_with = GER } } }
				}
				AND = {
					has_global_flag = bicekr_nfa_homecoming_started
					126 = { owner = { OR = { tag = GER is_in_faction_with = GER } } }
				}
			}
		}
		# Pick the active Entente leader (GBR > IMP > CAN > NFA)
		if = {
			limit = {
				GBR = {
					exists = yes
					is_subject = no
					has_capitulated = no
					kr462_entente_member = yes
					NOT = { has_war_with = GER }
					NOT = { is_in_faction_with = GER }
					NOT = { has_war_with = USA }
				}
			}
			set_global_flag = { flag = bicekr_entente_ger_war_cooldown days = 180 value = 1 }
			GBR = { country_event = { id = bicekr_entente_homecoming.10 days = 5 } }
		}
		else_if = {
			limit = {
				IMP = {
					exists = yes
					is_subject = no
					has_capitulated = no
					kr462_entente_member = yes
					NOT = { has_war_with = GER }
					NOT = { is_in_faction_with = GER }
					NOT = { has_war_with = USA }
				}
			}
			set_global_flag = { flag = bicekr_entente_ger_war_cooldown days = 180 value = 1 }
			IMP = { country_event = { id = bicekr_entente_homecoming.10 days = 5 } }
		}
		else_if = {
			limit = {
				CAN = {
					exists = yes
					is_subject = no
					has_capitulated = no
					kr462_entente_member = yes
					NOT = { has_war_with = GER }
					NOT = { is_in_faction_with = GER }
					NOT = { has_war_with = USA }
				}
			}
			set_global_flag = { flag = bicekr_entente_ger_war_cooldown days = 180 value = 1 }
			CAN = { country_event = { id = bicekr_entente_homecoming.10 days = 5 } }
		}
		else_if = {
			limit = {
				NFA = {
					exists = yes
					is_subject = no
					has_capitulated = no
					kr462_entente_member = yes
					NOT = { has_war_with = GER }
					NOT = { is_in_faction_with = GER }
					NOT = { has_war_with = USA }
				}
			}
			set_global_flag = { flag = bicekr_entente_ger_war_cooldown days = 180 value = 1 }
			NFA = { country_event = { id = bicekr_entente_homecoming.10 days = 5 } }
		}
	}
}
"""
    write_txt_lf(out / "common/scripted_effects/zz_bicekr_entente_homecoming.txt", effects_txt)
    stats["effects_written"] = 1

    # 5. Decisions: British & French Homecoming Integration + Post-3I Entente Strike on Germany
    decisions_txt = """# BICE-KR Standalone: KR Homecoming Integration & Post-3I Entente Offensive Decisions
bicekr_entente_homecoming_cat = {
	bicekr_gbr_integrate_stage_1 = {
		icon = generic_construction
		allowed = { original_tag = GBR }
		visible = { has_idea = bicekr_gbr_homecoming_1 }
		available = { owns_state = 126 controls_state = 126 }
		cost = 35
		days_remove = 90
		fire_only_once = yes
		remove_effect = {
			swap_ideas = {
				remove_idea = bicekr_gbr_homecoming_1
				add_idea = bicekr_gbr_homecoming_2
			}
			add_stability = 0.08
			every_owned_state = {
				limit = { is_great_britain = yes NOT = { is_core_of = GBR } }
				add_core_of = GBR
			}
		}
		ai_will_do = { factor = 200 }
	}

	bicekr_gbr_integrate_stage_2 = {
		icon = generic_army_support
		allowed = { original_tag = GBR }
		visible = { has_idea = bicekr_gbr_homecoming_2 }
		available = { owns_state = 126 controls_state = 126 }
		cost = 35
		days_remove = 90
		fire_only_once = yes
		remove_effect = {
			remove_ideas = bicekr_gbr_homecoming_2
			add_stability = 0.07
			add_war_support = 0.10
			set_country_flag = bicekr_gbr_homecoming_done
			set_global_flag = bicekr_gbr_homecoming_done
			every_owned_state = {
				limit = { is_great_britain = yes NOT = { is_core_of = GBR } }
				add_core_of = GBR
			}
		}
		ai_will_do = { factor = 200 }
	}

	bicekr_nfa_integrate_stage_1 = {
		icon = generic_political_discourse
		allowed = { original_tag = NFA }
		visible = { has_idea = bicekr_nfa_metropole_1 }
		available = { any_owned_state = { is_mainland_france = yes is_controlled_by = NFA } }
		cost = 35
		days_remove = 90
		fire_only_once = yes
		remove_effect = {
			swap_ideas = {
				remove_idea = bicekr_nfa_metropole_1
				add_idea = bicekr_nfa_metropole_2
			}
			add_stability = 0.08
			every_owned_state = {
				limit = { is_mainland_france = yes NOT = { is_core_of = NFA } }
				add_core_of = NFA
			}
		}
		ai_will_do = { factor = 200 }
	}

	bicekr_nfa_integrate_stage_2 = {
		icon = generic_army_support
		allowed = { original_tag = NFA }
		visible = { has_idea = bicekr_nfa_metropole_2 }
		available = { any_owned_state = { is_mainland_france = yes is_controlled_by = NFA } }
		cost = 35
		days_remove = 90
		fire_only_once = yes
		remove_effect = {
			remove_ideas = bicekr_nfa_metropole_2
			add_stability = 0.07
			add_war_support = 0.10
			set_country_flag = bicekr_nfa_homecoming_done
			set_global_flag = bicekr_nfa_homecoming_done
			every_owned_state = {
				limit = { is_mainland_france = yes NOT = { is_core_of = NFA } }
				add_core_of = NFA
			}
		}
		ai_will_do = { factor = 200 }
	}

	bicekr_entente_strike_germany_decision = {
		icon = generic_ignite_civil_war
		allowed = {
			OR = {
				original_tag = GBR
				original_tag = IMP
				original_tag = CAN
				original_tag = NFA
			}
		}
		visible = {
			NOT = { has_global_flag = bicekr_entente_ger_war_authorized }
			kr462_entente_member = yes
			is_subject = no
			OR = { NOT = { country_exists = FRA } FRA = { has_capitulated = yes } }
			OR = { NOT = { country_exists = ENG } ENG = { has_capitulated = yes } }
			GER = { exists = yes has_capitulated = no }
			RUS = { exists = yes has_capitulated = no has_war_with = GER }
			NOT = { has_war_with = GER }
			NOT = { is_in_faction_with = GER }
		}
		available = {
			OR = {
				has_global_flag = bicekr_gbr_homecoming_done
				has_global_flag = bicekr_nfa_homecoming_done
				16 = { owner = { OR = { tag = GER tag = FRP is_in_faction_with = GER } } }
				126 = { owner = { OR = { tag = GER is_in_faction_with = GER } } }
			}
		}
		cost = 25
		days_remove = 30
		fire_only_once = yes
		complete_effect = {
			set_global_flag = bicekr_entente_ger_war_authorized
			if = {
				limit = { has_non_aggression_pact_with = GER }
				diplomatic_relation = { country = GER relation = non_aggression_pact active = no }
			}
			every_other_country = {
				limit = { is_in_faction_with = ROOT has_non_aggression_pact_with = GER }
				diplomatic_relation = { country = GER relation = non_aggression_pact active = no }
			}
		}
		remove_effect = {
			if = {
				limit = { NOT = { has_war_with = GER } GER = { exists = yes has_capitulated = no } }
				declare_war_on = { target = GER type = annex_everything }
				news_event = { id = bicekr_entente_homecoming.11 days = 1 }
			}
		}
		ai_will_do = {
			base = 0
			modifier = {
				add = 60
				has_global_flag = bicekr_entente_ger_war_authorized
			}
		}
	}
}
"""
    write_txt_lf(out / "common/decisions/zz_bicekr_entente_homecoming.txt", decisions_txt)
    write_txt_lf(
        out / "common/decisions/categories/zz_bicekr_entente_homecoming_cat.txt",
        "bicekr_entente_homecoming_cat = {\n"
        "\ticon = generic_political_actions\n"
        "\tpriority = 95\n"
        "\tallowed = {\n"
        "\t\tOR = {\n"
        "\t\t\toriginal_tag = GBR\n"
        "\t\t\toriginal_tag = NFA\n"
        "\t\t\toriginal_tag = IMP\n"
        "\t\t\toriginal_tag = CAN\n"
        "\t\t}\n"
        "\t}\n"
        "\tvisible = {\n"
        "\t\tOR = {\n"
        "\t\t\thas_global_flag = bicekr_gbr_homecoming_started\n"
        "\t\t\thas_global_flag = bicekr_nfa_homecoming_started\n"
        "\t\t\thas_global_flag = kr764_france_fell\n"
        "\t\t}\n"
        "\t}\n"
        "}\n",
    )
    stats["decisions_written"] = 1

    # 6. Events: GBR Homecoming, NFA Homecoming, Entente-vs-GER Council Event, & Global News Event
    events_txt = """add_namespace = bicekr_entente_homecoming

country_event = {
	id = bicekr_entente_homecoming.1
	title = bicekr_entente_homecoming.1.t
	desc = bicekr_entente_homecoming.1.d
	picture = GFX_report_event_british_inspect_troops
	is_triggered_only = yes

	option = {
		name = bicekr_entente_homecoming.1.a
		add_political_power = 75
		add_stability = 0.05
	}
}

country_event = {
	id = bicekr_entente_homecoming.2
	title = bicekr_entente_homecoming.2.t
	desc = bicekr_entente_homecoming.2.d
	picture = GFX_report_event_french_british_officers
	is_triggered_only = yes

	option = {
		name = bicekr_entente_homecoming.2.a
		add_political_power = 75
		add_stability = 0.05
	}
}

country_event = {
	id = bicekr_entente_homecoming.10
	title = bicekr_entente_homecoming.10.t
	desc = bicekr_entente_homecoming.10.d
	picture = GFX_report_event_french_british_officers
	is_triggered_only = yes

	option = {
		name = bicekr_entente_homecoming.10.a
		set_global_flag = bicekr_entente_ger_war_authorized
		if = {
			limit = { has_non_aggression_pact_with = GER }
			diplomatic_relation = { country = GER relation = non_aggression_pact active = no }
		}
		every_other_country = {
			limit = { is_in_faction_with = ROOT has_non_aggression_pact_with = GER }
			diplomatic_relation = { country = GER relation = non_aggression_pact active = no }
		}
		country_event = { id = bicekr_entente_homecoming.12 days = 30 }
		ai_chance = {
			base = 70
			modifier = {
				add = 20
				OR = {
					16 = { owner = { OR = { tag = GER tag = FRP is_in_faction_with = GER } } }
					126 = { owner = { OR = { tag = GER is_in_faction_with = GER } } }
				}
			}
			modifier = {
				add = 10
				RUS = { surrender_progress < 0.45 }
			}
			modifier = {
				factor = 0.5
				has_war = yes
			}
		}
	}

	option = {
		name = bicekr_entente_homecoming.10.b
		add_political_power = 25
		ai_chance = {
			base = 30
		}
	}
}

country_event = {
	id = bicekr_entente_homecoming.12
	hidden = yes
	is_triggered_only = yes

	immediate = {
		if = {
			limit = {
				has_global_flag = bicekr_entente_ger_war_authorized
				GER = { exists = yes has_capitulated = no }
				RUS = { exists = yes has_capitulated = no has_war_with = GER }
				NOT = { has_war_with = GER }
				NOT = { is_in_faction_with = GER }
			}
			declare_war_on = { target = GER type = annex_everything }
			news_event = { id = bicekr_entente_homecoming.11 days = 1 }
		}
		else = {
			clr_global_flag = bicekr_entente_ger_war_authorized
		}
	}
}

news_event = {
	id = bicekr_entente_homecoming.11
	title = bicekr_entente_homecoming.11.t
	desc = bicekr_entente_homecoming.11.d
	picture = GFX_news_event_generic_sign_treaty2
	major = yes
	is_triggered_only = yes

	option = {
		name = bicekr_entente_homecoming.11.a
	}
}
"""
    write_txt_lf(out / "events/zz_bicekr_entente_homecoming.txt", events_txt)
    stats["events_written"] = 1

    # 7. On-actions: Monthly global check for GBR/NFA Homecoming & Post-3I Entente vs Germany
    oa_txt = """on_actions = {
	on_monthly = {
		effect = {
			if = {
				limit = {
					OR = {
						original_tag = IMP
						original_tag = CAN
						original_tag = GBR
						original_tag = NFA
					}
					NOT = { check_variable = { global.bicekr_homecoming_last_day = global.num_days } }
				}
				set_variable = { global.bicekr_homecoming_last_day = global.num_days }
				bicekr_trigger_gbr_homecoming = yes
				bicekr_trigger_nfa_homecoming = yes
				bicekr_check_post3i_entente_vs_ger = yes
			}
		}
	}
}
"""
    write_txt_lf(out / "common/on_actions/zz_bicekr_entente_homecoming.txt", oa_txt)
    stats["on_actions_written"] = 1

    # 8. Localisation (English + Simplified Chinese)
    en_loc = """l_english:
 bicekr_entente_homecoming_cat:0 "Entente Homecoming & Reclamation"
 bicekr_entente_homecoming_cat_desc:0 "Following the defeat of the Third Internationale, the restored governments of Britain and France must reintegrate their homeland provinces and rebuild their armed forces before deciding the future of Europe."
 bicekr_gbr_homecoming_1:0 "Post-Syndicalist Devastation"
 bicekr_gbr_homecoming_1_desc:0 "Years of syndicalist rule and the liberation campaign have left British industry, dockyards, and local administration in urgent need of reconstruction."
 bicekr_gbr_homecoming_2:0 "British Reconstruction Underway"
 bicekr_gbr_homecoming_2_desc:0 "Civil administration has been restored across Great Britain and industrial mobilization is steadily recovering."
 bicekr_nfa_metropole_1:0 "Metropole Reconstruction"
 bicekr_nfa_metropole_1_desc:0 "Returning from exile to the French mainland requires pacifying syndicalist remnants and reintegrating the metropolitan départements."
 bicekr_nfa_metropole_2:0 "Metropole Consolidation"
 bicekr_nfa_metropole_2_desc:0 "The French Republic is rapidly restoring order, infrastructure, and military conscription across the Metropole."
 bicekr_gbr_integrate_stage_1:0 "Reintegrate British Administration & Industry"
 bicekr_gbr_integrate_stage_2:0 "Restore the Home Army & Royal Navy"
 bicekr_nfa_integrate_stage_1:0 "Integrate Metropolitan Départements"
 bicekr_nfa_integrate_stage_2:0 "Restore Metropolitan Mobilization"
 bicekr_entente_strike_germany_decision:0 "Strike the Reichspakt"
 bicekr_entente_homecoming.1.t:0 "Return of the King"
 bicekr_entente_homecoming.1.d:0 "The Union Jack once more flies over Buckingham Palace. With the syndicalist regime defeated, exiles and imperial cadres are returning across the Atlantic to rebuild Great Britain and restore the United Kingdom to its historic place at the helm of the Entente."
 bicekr_entente_homecoming.1.a:0 "God Save the King!"
 bicekr_entente_homecoming.2.t:0 "Return to the Metropole"
 bicekr_entente_homecoming.2.d:0 "After decades in African exile, the Tricolore has returned to mainland France. Provisional prefects are moving into the liberated provinces to dismantle syndicalist institutions, rebuild industry, and integrate the Metropole."
 bicekr_entente_homecoming.2.a:0 "Vive la France!"
 bicekr_entente_homecoming.10.t:0 "The German Question"
 bicekr_entente_homecoming.10.d:0 "The Third Internationale has fallen, yet the Reichspakt remains locked in a titanic struggle against Russia in the East. With Britain and France returning home and rebuilding their strength, our commanders urge us to strike Germany now while the Wehrmacht is pinned down in Eastern Europe."
 bicekr_entente_homecoming.10.a:0 "Prepare the Western Offensive — Strike Germany!"
 bicekr_entente_homecoming.10.b:0 "Consolidate our homecoming first."
 bicekr_entente_homecoming.11.t:0 "The Entente Declares War on Germany!"
 bicekr_entente_homecoming.11.d:0 "With the Third Internationale defeated and Russia still fighting fiercely in the East, the restored powers of the Entente have launched a grand offensive against the German Empire to break Reichspakt hegemony in Western Europe."
 bicekr_entente_homecoming.11.a:0 "Europe burns once again!"
"""
    zh_loc = """l_simp_chinese:
 bicekr_entente_homecoming_cat:0 "协约国归乡与领土整合"
 bicekr_entente_homecoming_cat_desc:0 "随着第三国际的覆灭，重返本土的英国与法国政府必须整合光复的本土省份、清除工团残余并重建军队，随后再决定欧洲的最终命运。"
 bicekr_gbr_homecoming_1:0 "工团战后创伤与重建"
 bicekr_gbr_homecoming_1_desc:0 "长期的工团统治与光复战役使不列颠本土的工业、船坞与地方行政体系亟待重建与整合。"
 bicekr_gbr_homecoming_2:0 "不列颠本土恢复中"
 bicekr_gbr_homecoming_2_desc:0 "英国各地的民事行政已逐步恢复，本土工业与征兵体系正稳步复苏。"
 bicekr_nfa_metropole_1:0 "法兰西本土重建"
 bicekr_nfa_metropole_1_desc:0 "从非洲流亡归返本土后，政府必须肃清工团残余、修复基础设施并逐步整合法兰西本土各省。"
 bicekr_nfa_metropole_2:0 "法兰西本土巩固中"
 bicekr_nfa_metropole_2_desc:0 "法兰西本土的秩序、工业与兵役体系正在迅速恢复。"
 bicekr_gbr_integrate_stage_1:0 "重组大英本土行政与工业"
 bicekr_gbr_integrate_stage_2:0 "重建本土陆军与皇家海军"
 bicekr_nfa_integrate_stage_1:0 "整合法兰西本土省份"
 bicekr_nfa_integrate_stage_2:0 "恢复法兰西本土总动员"
 bicekr_entente_strike_germany_decision:0 "趁俄德激战进攻帝国公约"
 bicekr_entente_homecoming.1.t:0 "王者归来：光复不列颠"
 bicekr_entente_homecoming.1.d:0 "米字旗再次飘扬在白金汉宫上空。随着不列颠联盟的覆灭，流亡海外的王室与帝国骨干正横渡大西洋返乡，重启大英本土的行政整合与军事重建。"
 bicekr_entente_homecoming.1.a:0 "天佑吾王！"
 bicekr_entente_homecoming.2.t:0 "重返法兰西本土"
 bicekr_entente_homecoming.2.d:0 "历经数十年海外流亡，三色旗终于重返法兰西本土。临时省长与军队正进驻各光复省份，着手清除工团旧制、修复工业并全面整合本土领土。"
 bicekr_entente_homecoming.2.a:0 "法兰西万岁！"
 bicekr_entente_homecoming.10.t:0 "对德意志帝国的决断"
 bicekr_entente_homecoming.10.d:0 "第三国际已经倒台，而德意志帝国的精锐主力仍在东线与俄国陷入苦战。随着英法重返本土并完成初步整合，协约国参谋部主张趁德军深陷东欧之际发动反攻，收复失地并打破帝国公约在西欧的霸权。"
 bicekr_entente_homecoming.10.a:0 "动员西线兵力——向德国宣战！"
 bicekr_entente_homecoming.10.b:0 "先巩固归乡成果，暂缓开战。"
 bicekr_entente_homecoming.11.t:0 "协约国向德意志帝国宣战！"
 bicekr_entente_homecoming.11.d:0 "在第三国际投降、俄国仍在东线顽强抵抗之际，完成归乡整合的协约国列强正式向德意志帝国宣战，西欧战火再度燃起！"
 bicekr_entente_homecoming.11.a:0 "欧陆战火重燃！"
"""
    (out / "localisation/english/zz_bicekr_entente_homecoming_l_english.yml").write_bytes(
        b"\xef\xbb\xbf" + en_loc.encode("utf-8")
    )
    (out / "localisation/simp_chinese/zz_bicekr_entente_homecoming_l_simp_chinese.yml").write_bytes(
        b"\xef\xbb\xbf" + zh_loc.encode("utf-8")
    )
    stats["loc_written"] = 2

    return stats
