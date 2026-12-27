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

from env_paths import read_text_safe, write_txt_lf


def patch_post_france_homecoming_and_escort(out: Path) -> dict[str, int]:
    stats = {
        "ai_strategy_written": 0,
        "kr765_unblocked": 0,
        "ideas_written": 0,
        "decisions_written": 0,
        "effects_written": 0,
        "events_written": 0,
        "on_actions_written": 0,
        "loc_written": 0,
    }

    # 1. AI Strategies: Post-France Sealion (GER & Entente), Canada Convoy Escort, & Post-3I Entente vs GER
    ai_strat = """# BICE-KR Standalone: Post-France Britain Invasions, Canada Convoy Escort, & Post-3I Entente vs Germany

# 1A. Germany Operation Sealion Surge after Commune of France falls/capitulates
bicekr_ger_sealion_after_france = {
	allowed = { original_tag = GER }
	enable = {
		is_ai = yes
		has_capitulated = no
		OR = {
			has_war_with = ENG
			has_war_with = GBP
		}
		OR = {
			NOT = { country_exists = FRA }
			FRA = { has_capitulated = yes }
		}
		OR = {
			ENG = { exists = yes has_capitulated = no }
			GBP = { exists = yes has_capitulated = no }
		}
	}
	abort_when_not_enabled = yes
	ai_strategy = { type = invade id = ENG value = 2600 }
	ai_strategy = { type = invade id = GBP value = 2600 }
	ai_strategy = { type = naval_invasion_focus value = 180 }
	ai_strategy = { type = naval_invasion_dominance_weight value = 150 }
	ai_strategy = { type = naval_mission_threshold id = MISSION_STRIKE_FORCE value = 220 }
	ai_strategy = { type = naval_mission_threshold id = MISSION_PATROL value = 200 }
	ai_strategy = { type = naval_mission_threshold id = MISSION_NAVAL_INVASION_SUPPORT value = 180 }
	ai_strategy = {
		type = invasion_unit_request
		country_trigger = { OR = { tag = ENG tag = GBP } has_war_with = FROM }
		state_trigger = { is_great_britain = yes is_coastal = yes }
		value = 280
	}
	ai_strategy = { type = naval_dominance id = 18 value = 450 }
	ai_strategy = { type = naval_invasion_support_priority id = 18 value = 450 }
	ai_strategy = { type = naval_dominance id = 16 value = 350 }
	ai_strategy = { type = naval_invasion_support_priority id = 16 value = 350 }
	ai_strategy = { type = area_priority id = britain value = 180 }
}

# 1B. Entente Focused Liberation of Great Britain after France falls/capitulates
bicekr_entente_britain_landing_after_france = {
	enable = {
		is_ai = yes
		has_capitulated = no
		kr462_entente_member = yes
		OR = {
			has_war_with = ENG
			has_war_with = GBP
		}
		OR = {
			NOT = { country_exists = FRA }
			FRA = { has_capitulated = yes }
		}
		OR = {
			ENG = { exists = yes has_capitulated = no }
			GBP = { exists = yes has_capitulated = no }
		}
	}
	abort_when_not_enabled = yes
	ai_strategy = { type = invade id = ENG value = 3800 }
	ai_strategy = { type = invade id = GBP value = 3800 }
	ai_strategy = { type = naval_invasion_focus value = 240 }
	ai_strategy = { type = naval_invasion_dominance_weight value = 180 }
	ai_strategy = { type = naval_mission_threshold id = MISSION_STRIKE_FORCE value = 240 }
	ai_strategy = { type = naval_mission_threshold id = MISSION_PATROL value = 220 }
	ai_strategy = { type = naval_mission_threshold id = MISSION_NAVAL_INVASION_SUPPORT value = 160 }
	ai_strategy = {
		type = invasion_unit_request
		country_trigger = { OR = { tag = ENG tag = GBP } has_war_with = FROM }
		state_trigger = { is_great_britain = yes is_coastal = yes }
		value = 360
	}
	ai_strategy = { type = naval_dominance id = 18 value = 450 }
	ai_strategy = { type = naval_invasion_support_priority id = 18 value = 450 }
	ai_strategy = { type = naval_dominance id = 43 value = 420 }
	ai_strategy = { type = naval_invasion_support_priority id = 43 value = 420 }
	ai_strategy = { type = naval_dominance id = 42 value = 400 }
	ai_strategy = { type = naval_invasion_support_priority id = 42 value = 400 }
	ai_strategy = { type = naval_dominance id = 16 value = 340 }
	ai_strategy = { type = naval_invasion_support_priority id = 16 value = 340 }
	ai_strategy = { type = area_priority id = britain value = 240 }
}

# 2A. Canada (IMP/CAN) & GBR North Atlantic Convoy Escort & ASW Doctrine
bicekr_can_atlantic_convoy_escort = {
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
		OR = {
			has_war_with = ENG
			has_war_with = GBP
			has_war_with = FRA
			has_war_with = GER
		}
	}
	abort_when_not_enabled = yes
	# Strongly prioritize convoy escort & ASW over commerce raiding
	ai_strategy = { type = naval_mission_threshold id = MISSION_CONVOY_ESCORT value = 450 }
	ai_strategy = { type = naval_mission_threshold id = MISSION_PATROL value = 220 }
	ai_strategy = { type = naval_mission_threshold id = MISSION_CONVOY_RAIDING value = -250 }
	ai_strategy = { type = naval_convoy_raid_region id = 18 value = -200 }
	# Protect North Atlantic sea lanes from Halifax/St. Lawrence to Britain & Portugal/Morocco
	ai_strategy = { type = naval_dominance id = 42 value = 260 }
	ai_strategy = { type = naval_dominance id = 43 value = 220 }
	ai_strategy = { type = naval_dominance id = 44 value = 280 }
	ai_strategy = { type = naval_dominance id = 45 value = 260 }
	ai_strategy = { type = naval_dominance id = 46 value = 260 }
	ai_strategy = { type = naval_dominance id = 47 value = 280 }
	ai_strategy = { type = naval_dominance id = 48 value = 220 }
	ai_strategy = { type = naval_dominance id = 54 value = 220 }
	ai_strategy = { type = naval_dominance id = 55 value = 200 }
	# Build escort screens & destroyers to sustain Atlantic escort groups
	ai_strategy = { type = role_ratio id = naval_screen value = 45 }
	ai_strategy = { type = role_ratio id = naval_escort value = 35 }
	ai_strategy = { type = unit_ratio id = screen_ship value = 50 }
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
		is_ai = yes
		has_capitulated = no
		kr462_entente_member = yes
		has_global_flag = bicekr_entente_ger_war_authorized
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
					num_of_owned_states > 18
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
        "\tvisible = {\n"
        "\t\tOR = {\n"
        "\t\t\toriginal_tag = GBR\n"
        "\t\t\toriginal_tag = NFA\n"
        "\t\t\toriginal_tag = IMP\n"
        "\t\t\toriginal_tag = CAN\n"
        "\t\t}\n"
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
				}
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
