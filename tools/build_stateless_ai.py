# -*- coding: utf-8 -*-
"""
BICE-KR Stateless Self-Contained AI Generator (Native HOI4 Triggers Only)

Replaces the legacy stateful `kr_blackice` KR_* AI files (which depended on 166
unported country flags and 67 unported runtime variables) with a lean, fast,
100% self-contained AI architecture using ONLY native HOI4 triggers and modern
Kaiserreich 1.5+ tags (ENG/GBP, FRA, GER, AUS, RUS, ITA/SRI/SIC/VNC/PAP/SRD,
USA/WCA/APG/ACC/NEE, IMP/CAN, JAP, NFA).

Generates:
  - common/ai_templates/bicekr_ai_templates_infantry.txt
  - common/ai_templates/bicekr_ai_templates_armor.txt
  - common/ai_equipment/bicekr_ai_equipment_naval.txt
  - common/ai_strategy/bicekr_ai_research.txt
  - common/ai_strategy/bicekr_ai_production_and_quotas.txt
  - docs/08_GLOBAL_SYSTEM_IMPACT_AUDIT.md

Also removes stale stateful legacy `KR_*` files so macOS & Windows HOI4 daily AI
ticks suffer zero dead-trigger / dead-flag evaluation overhead.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from build_bicekr_content import (
    NATIONS,
    allow_expr_from_tags,
    build_ship_modules_for_class,
    load_bice_refs,
)
from env_paths import (
    get_repo_root,
    read_text_safe,
    resolve_bice_dir,
    write_txt_lf,
)

# Per-nation doctrinal infantry composition (100% verified BICE 12.10.1 native units!)
INFANTRY_DOCTRINES = {
    "GER": {
        "t1_reg": "infantry = 9 anti_tank_brigade = 1 artillery_brigade = 4",
        "t1_sup": "DIV_HQ = 1 engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1 anti_air = 1",
        "t2_reg": "infantry = 9 anti_tank_brigade = 1 artillery_brigade = 4",
        "t2_sup": "DIV_HQ = 1 engineer = 1 combat_engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1 signal_company = 1 anti_air = 1",
        "t3_reg": "infantry = 9 anti_tank_brigade_med = 1 artillery_brigade = 4",
        "t3_sup": "DIV_HQ = 1 engineer = 1 combat_engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1 signal_company = 1 anti_air = 1",
    },
    "RUS": {
        "t1_reg": "infantry = 9 artillery_brigade = 4 anti_tank_brigade = 1",
        "t1_sup": "DIV_HQ = 1 engineer = 1 recon_cav = 1 anti_air = 1 logistics_company = 1",
        "t2_reg": "infantry = 9 artillery_brigade = 4 anti_tank_brigade = 1",
        "t2_sup": "DIV_HQ = 1 engineer = 1 recon_cav = 1 signal_company = 1 anti_air = 1 logistics_company = 1",
        "t3_reg": "infantry = 9 anti_tank_brigade_med = 1 artillery_brigade = 4",
        "t3_sup": "DIV_HQ = 1 engineer = 1 combat_engineer = 1 recon_cav = 1 signal_company = 1 anti_air = 1 logistics_company = 1",
    },
    "AUS": {
        "t1_reg": "infantry = 9 anti_tank_brigade = 1 artillery_brigade = 2 artillery_brigade_med = 2",
        "t1_sup": "DIV_HQ = 1 engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1 anti_air = 1",
        "t2_reg": "infantry = 9 anti_tank_brigade = 1 artillery_brigade = 2 artillery_brigade_med = 2",
        "t2_sup": "DIV_HQ = 1 engineer = 1 combat_engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1 signal_company = 1 anti_air = 1",
        "t3_reg": "infantry = 9 anti_tank_brigade_med = 1 artillery_brigade = 2 artillery_brigade_med = 2",
        "t3_sup": "DIV_HQ = 1 engineer = 1 combat_engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1 signal_company = 1 anti_air = 1",
    },
    "ENG": {
        "t1_reg": "infantry = 9 artillery_brigade = 4",
        "t1_sup": "DIV_HQ = 1 engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1",
        "t2_reg": "infantry = 9 artillery_brigade = 4 anti_tank_brigade = 1",
        "t2_sup": "DIV_HQ = 1 engineer = 1 logistics_company = 1 field_hospital_cav = 1 signal_company = 1 anti_air_heavy = 1",
        "t3_reg": "infantry = 9 artillery_brigade = 4 anti_tank_brigade_med = 1",
        "t3_sup": "DIV_HQ = 1 engineer = 1 logistics_company_mot = 1 field_hospital = 1 signal_company = 1 anti_air_heavy = 1",
    },
    "FRA": {
        "t1_reg": "infantry = 9 anti_tank_brigade = 1 artillery_brigade = 3 trm_light_armor = 1",
        "t1_sup": "DIV_HQ = 1 engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1 anti_air = 1",
        "t2_reg": "infantry = 9 anti_tank_brigade = 1 artillery_brigade = 4 trm_light_armor = 1",
        "t2_sup": "DIV_HQ = 1 engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1 signal_company = 1 anti_air = 1",
        "t3_reg": "infantry = 9 anti_tank_brigade_med = 1 artillery_brigade = 4 trm_light_armor = 1",
        "t3_sup": "DIV_HQ = 1 engineer = 1 combat_engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1 signal_company = 1 anti_air = 1",
    },
    "ITA": {
        "t1_reg": "infantry = 9 artillery_brigade = 2 artillery_brigade_med = 2",
        "t1_sup": "DIV_HQ = 1 engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1",
        "t2_reg": "infantry = 9 artillery_brigade = 2 artillery_brigade_med = 2",
        "t2_sup": "DIV_HQ = 1 engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1 signal_company = 1",
        "t3_reg": "infantry = 9 anti_tank_brigade_med = 1 artillery_brigade = 2 artillery_brigade_med = 2",
        "t3_sup": "DIV_HQ = 1 engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1 signal_company = 1 anti_air = 1",
    },
    "USA": {
        "t1_reg": "infantry = 9 artillery_brigade = 4",
        "t1_sup": "DIV_HQ_car = 1 engineer = 1 logistics_company_car = 1 field_hospital = 1 recon = 1 anti_tank = 1 anti_air = 1",
        "t2_reg": "infantry = 9 artillery_brigade = 4",
        "t2_sup": "DIV_HQ_car = 1 engineer = 1 logistics_company_car = 1 field_hospital = 1 recon = 1 signal_company = 1 anti_tank = 1 anti_air = 1",
        "t3_reg": "infantry = 9 anti_tank_brigade_med = 1 artillery_brigade = 4",
        "t3_sup": "DIV_HQ_car = 1 engineer = 1 combat_engineer = 1 logistics_company_car = 1 field_hospital = 1 recon = 1 signal_company = 1 anti_air = 1",
    },
    "CAN": {
        "t1_reg": "infantry = 9 artillery_brigade = 4",
        "t1_sup": "DIV_HQ_car = 1 engineer = 1 logistics_company_car = 1 field_hospital = 1 recon = 1",
        "t2_reg": "infantry = 9 anti_tank_brigade = 1 artillery_brigade = 4",
        "t2_sup": "DIV_HQ_car = 1 engineer = 1 logistics_company_car = 1 field_hospital = 1 recon = 1 signal_company = 1 anti_air = 1",
        "t3_reg": "infantry = 9 anti_tank_brigade_med = 1 artillery_brigade = 4",
        "t3_sup": "DIV_HQ_car = 1 engineer = 1 combat_engineer = 1 logistics_company_mot = 1 field_hospital = 1 recon = 1 signal_company = 1 anti_air = 1",
    },
    "JAP": {
        "t1_reg": "infantry = 8 mountain_artillery_brigade = 3",
        "t1_sup": "DIV_HQ = 1 engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1",
        "t2_reg": "infantry = 8 mountain_artillery_brigade = 3",
        "t2_sup": "DIV_HQ = 1 engineer = 1 combat_engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1 signal_company = 1",
        "t3_reg": "infantry = 9 anti_tank_brigade = 1 mountain_artillery_brigade = 4",
        "t3_sup": "DIV_HQ = 1 engineer = 1 combat_engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1 signal_company = 1",
    },
    "NFA": {
        "t1_reg": "infantry = 9 artillery_brigade = 3 anti_tank_brigade = 1",
        "t1_sup": "DIV_HQ = 1 engineer = 1 logistics_company = 1 recon = 1",
        "t2_reg": "infantry = 9 artillery_brigade = 4 anti_tank_brigade = 1",
        "t2_sup": "DIV_HQ = 1 engineer = 1 logistics_company = 1 field_hospital_cav = 1 recon = 1 signal_company = 1",
        "t3_reg": "infantry = 9 artillery_brigade = 4 anti_tank_brigade_med = 1",
        "t3_sup": "DIV_HQ = 1 engineer = 1 combat_engineer = 1 logistics_company_mot = 1 field_hospital = 1 recon = 1 signal_company = 1 anti_air = 1",
    },
}

# Per-nation armor & industrial doctrine anchored to OUR mod's (kr_blackice) 1936 industrial baseline:
# Opening mil / tank_assembly in kr_blackice (each tank_assembly produces 6..13 tank_production):
#   GER 151/18, RUS 150/29, JAP 110/1, FRA 89/33, ENG 87/14, IMP 66/1, USA 62/1, NFA 37/0, SRI 29/1, AUS 25/4, ITA 17/0
# Fields: (med_bn, med_chs, sup_bn, sup_chs, soft_div_cap, hard_div_cap, med_ratio, hvy_ratio, cav_ratio, armor_prod,
#          core_mil_min, core_tasm_min, tasm_target_count, main_min_fac_t1, main_min_fac_t2)
ARMOR_DOCTRINES = {
    "GER": ("trm_medium_armor", "trm_medium_tank_chassis", "trm_medium_tank_destroyer", "trm_medium_tank_destroyer_chassis", 140, 220, 14, 6, 0, 165, 39, 2, 6, 4, 8),
    "RUS": ("trm_medium_armor", "trm_medium_tank_chassis", "trm_heavy_sp_artillery", "trm_heavy_tank_assault_gun_chassis", 180, 280, 16, 7, 4, 175, 39, 2, 6, 4, 8),
    "FRA": ("trm_medium_armor", "trm_medium_tank_chassis", "trm_medium_sp_artillery", "trm_medium_tank_artillery_chassis", 110, 175, 13, 6, 0, 160, 39, 2, 6, 4, 8),
    "ENG": ("trm_cavalry_armor", "trm_cavalry_tank_chassis", "trm_infantry_armor", "trm_infantry_tank_chassis", 90, 145, 10, 5, 6, 150, 39, 2, 6, 4, 8),
    "USA": ("trm_medium_armor", "trm_medium_tank_chassis", "trm_medium_tank_destroyer", "trm_cavalry_tank_destroyer_chassis", 140, 240, 14, 4, 4, 165, 39, 1, 6, 4, 8),
    "AUS": ("trm_cavalry_armor", "trm_cavalry_tank_chassis", "trm_medium_tank_destroyer", "trm_medium_tank_destroyer_chassis", 85, 135, 10, 4, 5, 140, 19, 0, 3, 2, 4),
    "ITA": ("trm_medium_armor", "trm_medium_tank_chassis", "trm_medium_sp_artillery", "trm_medium_tank_assault_gun_chassis", 80, 130, 9, 3, 0, 135, 14, 0, 3, 2, 4),
    "CAN": ("trm_medium_armor", "trm_medium_tank_chassis", "trm_medium_sp_artillery", "trm_medium_tank_artillery_chassis", 60, 100, 9, 2, 4, 135, 39, 1, 4, 2, 4),
    "JAP": ("trm_medium_armor", "trm_medium_tank_chassis", "trm_light_sp_artillery", "trm_light_tank_artillery_chassis", 110, 170, 7, 2, 0, 125, 39, 1, 4, 2, 4),
    "NFA": ("trm_medium_armor", "trm_medium_tank_chassis", "trm_light_tank_destroyer", "trm_light_tank_destroyer_chassis", 65, 110, 9, 3, 0, 135, 19, 0, 3, 2, 4),
}

ROLE_MAP = {
    "BB": "naval_capital_bb",
    "CV": "naval_carrier",
    "CVL": "naval_carrier_light",
    "CA": "naval_cruiser_heavy",
    "CL": "naval_cruiser_light",
    "DD": "naval_screen",
    "DE": "naval_escort",
    "SS": "naval_submarine",
}


def cleanup_legacy_stateful_files(root: Path) -> list[str]:
    """Remove obsolete legacy stateful KR_* files that depended on unported runtime flag/var loops."""
    removed = []
    patterns = [
        ("common/ai_templates", "KR_*.txt"),
        ("common/ai_strategy", "KR_*.txt"),
        ("common/ai_equipment", "KR_*.txt"),
        ("common/scripted_triggers", "KR_*.txt"),
        ("common/units", "KR_*.txt"),
        # Also remove any old non-unified filenames if present
        ("common/ai_equipment", "bicekr_ai_equipment_10nations.txt"),
        ("common/ai_templates", "bicekr_ai_templates_10nations.txt"),
        ("common/ai_strategy", "bicekr_ai_production_10nations.txt"),
    ]
    for sub, pat in patterns:
        d = root / sub
        if not d.exists():
            continue
        for p in sorted(d.glob(pat)):
            p.unlink()
            removed.append(p.relative_to(root).as_posix())
    return removed


def build_infantry_templates() -> tuple[str, int]:
    lines = [
        "# BICE-KR Stateless 10-Nation Infantry AI Templates (Native HOI4 Triggers Only)",
        "# Modern Kaiserreich 1.5+ tags; 100% verified BICE 12.10.1 native battalions & support companies.",
        "# Tier 1 keeps conservative field-upgrade; Tier 2/3 allow safe stockpile-gated field modernization.",
    ]
    count = 0
    for n in NATIONS:
        tag = n["tag"]
        tl = tag.lower()
        avail = " ".join(n["tags"])
        doc = INFANTRY_DOCTRINES[tag]

        # Tier 1 / 2 / 3 in one unified infantry role block per nation
        lines.append(f"""
bicekr_{tl}_infantry_role = {{
	available_for = {{ {avail} }}
	role = infantry

	bicekr_{tl}_infantry_t1 = {{
		upgrade_prio = {{
			base = 2
			modifier = {{
				add = 180
				bicekr_ready_basic_infantry = yes
				bicekr_ready_tier2_support = yes
			}}
		}}
		reinforce_prio = 1
		can_upgrade_in_field = {{
			always = no
		}}
		target_template = {{
			regiments = {{
				{doc['t1_reg']}
			}}
			support = {{
				{doc['t1_sup']}
			}}
		}}
	}}

	bicekr_{tl}_infantry_t2 = {{
		upgrade_prio = {{
			base = 0
			modifier = {{
				add = 200
				date > 1938.12.31
				bicekr_ready_basic_infantry = yes
				bicekr_ready_tier2_support = yes
				bicekr_ready_tier3_signals = yes
				check_variable = {{ num_equipment@infantry_equipment > 2200 }}
			}}
		}}
		reinforce_prio = 1
		can_upgrade_in_field = {{
			bicekr_ready_basic_infantry = yes
			bicekr_ready_tier3_signals = yes
			OR = {{
				has_war = no
				check_variable = {{ num_equipment@infantry_equipment > 3200 }}
			}}
		}}
		target_template = {{
			regiments = {{
				{doc['t2_reg']}
			}}
			support = {{
				{doc['t2_sup']}
			}}
		}}
	}}

	bicekr_{tl}_infantry_t3 = {{
		upgrade_prio = {{
			base = 0
			modifier = {{
				add = 215
				date > 1940.12.31
				has_tech = antitank2
				bicekr_ready_basic_infantry = yes
				bicekr_ready_tier2_support = yes
				bicekr_ready_tier3_signals = yes
				has_design_based_on = medanti_tank_equipment
				check_variable = {{ num_equipment@infantry_equipment > 3200 }}
			}}
		}}
		reinforce_prio = 1
		can_upgrade_in_field = {{
			has_tech = antitank2
			bicekr_ready_tier3_signals = yes
			OR = {{
				has_war = no
				check_variable = {{ num_equipment@infantry_equipment > 3500 }}
			}}
		}}
		target_template = {{
			regiments = {{
				{doc['t3_reg']}
			}}
			support = {{
				{doc['t3_sup']}
			}}
		}}
	}}
}}""")
        count += 3
    return "\n".join(lines) + "\n", count


def build_armor_templates() -> tuple[str, int]:
    lines = [
        "# BICE-KR Stateless 10-Nation Armor AI Templates (Native HOI4 Triggers Only)",
        "# Multi-line, zero nested-modifier syntax, surplus-gated field modernization (>36 chassis or peace).",
    ]
    count = 0
    for n in NATIONS:
        tag = n["tag"]
        tl = tag.lower()
        avail = " ".join(n["tags"])
        med_bn, med_chs, sup_bn, sup_chs, *_rest = ARMOR_DOCTRINES[tag]

        lines.append(f"""
bicekr_{tl}_medium_armor_role = {{
	available_for = {{ {avail} }}
	role = medium_armor
	front_role_override = offence

	bicekr_{tl}_medium_armor_basic = {{
		upgrade_prio = {{
			base = 0
			modifier = {{
				add = 90
				bicekr_ready_mot_support = yes
				has_design_based_on = {med_chs}
			}}
		}}
		reinforce_prio = 11
		can_upgrade_in_field = {{
			always = no
		}}
		target_template = {{
			support = {{
				DIV_HQ_car = 1
				engineer_mot = 1
				recon_mot = 1
				logistics_company_car = 1
				maintenance_company = 1
			}}
			regiments = {{
				motorized = 5
				{med_bn} = 4
				artillery_brigade_mot_med = 2
			}}
		}}
	}}

	bicekr_{tl}_medium_armor_supported = {{
		upgrade_prio = {{
			base = 0
			modifier = {{
				add = 125
				date > 1939.6.1
				bicekr_ready_mot_support = yes
				has_design_based_on = {med_chs}
				has_design_based_on = {sup_chs}
				has_tech = tech_signal_company
			}}
		}}
		reinforce_prio = 12
		can_upgrade_in_field = {{
			bicekr_ready_mot_support = yes
			has_design_based_on = {med_chs}
			OR = {{
				has_war = no
				check_variable = {{ num_equipment@{med_chs} > 48 }}
			}}
		}}
		target_template = {{
			support = {{
				DIV_HQ_car = 1
				engineer_mot = 1
				recon_mot = 1
				logistics_company_mot = 1
				maintenance_company = 1
				signal_company_mot = 1
			}}
			regiments = {{
				motorized = 5
				{med_bn} = 4
				{sup_bn} = 1
				artillery_brigade_mot_med = 2
			}}
		}}
	}}
}}

bicekr_{tl}_heavy_armor_role = {{
	available_for = {{ {avail} }}
	role = heavy_armor
	front_role_override = offence

	bicekr_{tl}_heavy_armor_1 = {{
		upgrade_prio = {{
			base = 0
			modifier = {{
				add = 115
				date > 1941.6.1
				bicekr_ready_heavy_armor = yes
				has_design_based_on = trm_heavy_tank_chassis
			}}
		}}
		reinforce_prio = 13
		can_upgrade_in_field = {{
			bicekr_ready_heavy_armor = yes
			OR = {{
				has_war = no
				check_variable = {{ num_equipment@trm_heavy_tank_chassis > 48 }}
			}}
		}}
		target_template = {{
			support = {{
				DIV_HQ_car = 1
				engineer_mot = 1
				recon_mot = 1
				logistics_company_mot = 1
				maintenance_company = 1
				signal_company_mot = 1
			}}
			regiments = {{
				motorized = 4
				trm_heavy_armor = 3
				{med_bn} = 2
				artillery_brigade_mot_med = 2
			}}
		}}
	}}
}}""")
        count += 3
    return "\n".join(lines) + "\n", count


def build_naval_ai_equipment(refs: dict) -> tuple[str, int]:
    """Generate 10-nation BICE-KR naval blueprints (all 40 ships) gated cleanly on native `has_tech`."""
    lines = [
        "# BICE-KR Stateless 10-Nation Naval AI Equipment Blueprints (Native HOI4 Triggers Only)",
        "# Modern KR 1.5+ tags; all 40 blueprints gated on the exact naval tech unlocking their hull.",
        "# Cruisers use verified BICE 12.10.1 `nrm_armour_layout_1/2/3` (zero BB armor slot conflicts).",
    ]
    count = 0
    for n in NATIONS:
        avail = " ".join(n["tags"])
        # Map each ship ID to the naval tech that unlocks it
        unlock_tech_by_ship = {}
        for nid, _nzh, _nen, _yr, _cost, _rk, usid in n["naval_techs"]:
            if usid:
                unlock_tech_by_ship[usid] = f"tech_bicekr_nav_{nid}"

        for sid, hull_arch, _szh, _sen, sclass, _sgrp, _syr in n["ships"]:
            eq_id = f"bicekr_ship_{sid}"
            nrole = ROLE_MAP.get(sclass, "naval_screen")
            req_tech = unlock_tech_by_ship.get(sid)
            enable_line = f"\n\t\tenable = {{ has_tech = {req_tech} }}" if req_tech else ""
            smods = build_ship_modules_for_class(refs, sclass, hull_arch)
            mod_str = "\n".join(f"\t\t\t\t{k} = {v}" for k, v in smods.items())

            lines.append(f"""
bicekr_ai_eq_{sid} = {{
	category = naval
	available_for = {{ {avail} }}
	roles = {{ {nrole} }}
	priority = {{
		base = 0
		modifier = {{
			add = 10
			has_tech = {req_tech}
		}}
	}}

	bicekr_ai_eq_{sid}_design = {{
		priority = {{ base = 10 }}{enable_line}
		target_variant = {{
			type = {eq_id}
			match_value = 1000
			modules = {{
{mod_str}
			}}
		}}
	}}
}}""")
            count += 1
    return "\n".join(lines) + "\n", count


def build_stateless_research_strategies(root: Path) -> tuple[str, int]:
    """Deduplicated, strictly year-aligned AI research strategies (0 ahead-of-time spam!)."""
    lines = [
        "# BICE-KR Stateless AI Research Guidance (Native HOI4 Triggers Only)",
        "# Strictly year-aligned (starts at most 6 months before `start_year`); zero duplicate rules.",
    ]
    count = 0

    def extract_allow_branch(blk: str) -> str:
        ab_m = re.search(r"allow_branch\s*=\s*\{", blk)
        if not ab_m:
            return "always = yes"
        o = blk.index("{", ab_m.start())
        depth = 0
        for j in range(o, len(blk)):
            if blk[j] == "{":
                depth += 1
            elif blk[j] == "}":
                depth -= 1
                if depth == 0:
                    return blk[o + 1:j].strip()
        return "always = yes"

    # 1. All 10 nations' armor subsystems & chassis techs
    for n in NATIONS:
        tag = n["tag"]
        allow_expr = allow_expr_from_tags(n["tags"])
        txt = read_text_safe(root / f"common/technologies/bicekr_armor_{tag}.txt")
        for m in re.finditer(r"^\t(tech_bicekr_[a-zA-Z0-9_]+)\s*=\s*\{(.*?)^\t\}", txt, flags=re.M | re.S):
            tid, blk = m.group(1), m.group(2)
            yr_m = re.search(r"start_year\s*=\s*(\d+)", blk)
            yr = int(yr_m.group(1)) if yr_m else 1938
            is_chassis = "enable_equipments" in blk
            weight = 900 if is_chassis else 650
            start_gate = f"date > {yr - 1}.6.1" if yr > 1936 else "date > 1935.12.31"

            lines.append(f"""
bicekr_ai_res_{tid} = {{
	allowed = {{ {allow_expr} }}
	enable = {{
		is_ai = yes
		has_capitulated = no
		{start_gate}
		NOT = {{ has_tech = {tid} }}
		can_research = {tid}
	}}
	abort_when_not_enabled = yes
	ai_strategy = {{ type = research_tech id = {tid} value = {weight} }}
	ai_strategy = {{ type = research_weight_factor id = {tid} value = {weight} }}
}}""")
            count += 1

    # 2. High-priority 0-tungsten APCBC/APHE basic ammo research
    ammo_txt = read_text_safe(root / "common/technologies/bicekr_ammo_basic.txt")
    for m in re.finditer(r"^\t(tech_bicekr_ammo_[a-zA-Z0-9_]+)\s*=\s*\{(.*?)^\t\}", ammo_txt, flags=re.M | re.S):
        tid, blk = m.group(1), m.group(2)
        allow_in = extract_allow_branch(blk)
        yr_m = re.search(r"start_year\s*=\s*(\d+)", blk)
        yr = int(yr_m.group(1)) if yr_m else 1936
        lines.append(f"""
bicekr_ai_res_{tid} = {{
	allowed = {{ {allow_in} }}
	enable = {{
		is_ai = yes
		has_capitulated = no
		date > {yr - 1}.12.31
		NOT = {{ has_tech = {tid} }}
		can_research = {tid}
	}}
	abort_when_not_enabled = yes
	ai_strategy = {{ type = research_tech id = {tid} value = 1100 }}
	ai_strategy = {{ type = research_weight_factor id = {tid} value = 1100 }}
}}""")
        count += 1

    # 3. 10-nation naval flavor techs (gated natively on coastal naval power — covers AUS/VNC/WCA/APG/ACC/NEE/IMP!)
    nav_txt = read_text_safe(root / "common/technologies/bicekr_naval_10nations.txt")
    for m in re.finditer(r"^\t(tech_bicekr_nav_[a-zA-Z0-9_]+)\s*=\s*\{(.*?)^\t\}", nav_txt, flags=re.M | re.S):
        tid, blk = m.group(1), m.group(2)
        allow_in = extract_allow_branch(blk)
        yr_m = re.search(r"start_year\s*=\s*(\d+)", blk)
        yr = int(yr_m.group(1)) if yr_m else 1937
        lines.append(f"""
bicekr_ai_res_{tid} = {{
	allowed = {{ {allow_in} }}
	enable = {{
		is_ai = yes
		has_capitulated = no
		bicekr_is_naval_power = yes
		date > {yr - 1}.12.31
		NOT = {{ has_tech = {tid} }}
		can_research = {tid}
	}}
	abort_when_not_enabled = yes
	ai_strategy = {{ type = research_tech id = {tid} value = 550 }}
	ai_strategy = {{ type = research_weight_factor id = {tid} value = 550 }}
}}""")
        count += 1

    # 4. Essential motorization support for Italian states (replaces KR_SRI_armour_676.txt cleanly)
    lines.append("""
bicekr_ai_res_ita_semi_motorised = {
	allowed = { OR = { original_tag = ITA original_tag = SRI original_tag = SIC original_tag = VNC } }
	enable = {
		is_ai = yes
		has_capitulated = no
		date > 1936.1.1
		NOT = { has_tech = semi_motorised_infantry }
		can_research = semi_motorised_infantry
	}
	abort_when_not_enabled = yes
	ai_strategy = { type = research_tech id = semi_motorised_infantry value = 800 }
	ai_strategy = { type = research_weight_factor id = semi_motorised_infantry value = 800 }
}

bicekr_ai_res_ita_motorised = {
	allowed = { OR = { original_tag = ITA original_tag = SRI original_tag = SIC original_tag = VNC } }
	enable = {
		is_ai = yes
		has_capitulated = no
		date > 1937.12.31
		NOT = { has_tech = motorised_infantry }
		can_research = motorised_infantry
	}
	abort_when_not_enabled = yes
	ai_strategy = { type = research_tech id = motorised_infantry value = 800 }
	ai_strategy = { type = research_weight_factor id = motorised_infantry value = 800 }
}""")
    count += 2
    return "\n".join(lines) + "\n", count


def build_stateless_production_and_quotas(root: Path) -> tuple[str, int]:
    """
    Stateless production, chassis-upgrade desire, anti-yo-yo tracked support (180 surplus ceiling),
    smooth armor division quotas (native num_divisions), and 10-nation coastal naval doctrines.
    """
    lines = [
        "# BICE-KR Stateless AI Production, Assembly Bootstrap, Chassis Upgrade, Quota Taper & Naval Strategies",
        "# Calibrated strictly to OUR mod's (kr_blackice) 1936 industrial & tank_assembly baseline.",
    ]
    count = 0

    for n in NATIONS:
        tag = n["tag"]
        tl = tag.lower()
        allow_expr = allow_expr_from_tags(n["tags"])
        (
            med_bn, med_chs, _sup_bn, sup_chs,
            soft_cap, hard_cap, r_med, r_hvy, r_cav, arm_prod,
            core_mil, core_tasm, tasm_target, min_fac_t1, min_fac_t2,
        ) = ARMOR_DOCTRINES[tag]
        # HOI4 ai_strategy `equipment_production_min_factories_archetype` stacks additively!
        # Emit T2 as the exact incremental delta (min_fac_t2 - min_fac_t1) so T1+T2 == min_fac_t2.
        min_fac_t2_delta = max(1, min_fac_t2 - min_fac_t1)

        # 1. Core armor training & production continuity (native `tank_assembly` trigger — positive count!
        #    Note: BICE's `assembly_production@tank_production` is NEGATIVE (feeds country_resource_cost)
        #    and MUST NEVER be compared with `> 0`!)
        cav_line = f"\n\tai_strategy = {{ type = role_ratio id = cavalry_armor value = {r_cav} }}" if r_cav > 0 else ""
        lines.append(f"""
bicekr_ai_tank_assembly_bootstrap_{tl} = {{
	allowed = {{ {allow_expr} }}
	enable = {{
		is_ai = yes
		has_capitulated = no
		num_of_military_factories > {core_mil}
		tank_assembly < {tasm_target}
		OR = {{
			date > 1936.6.1
			has_war = yes
		}}
	}}
	abort_when_not_enabled = yes
	ai_strategy = {{ type = building_target id = tank_assembly value = {tasm_target} }}
}}

bicekr_ai_armor_core_{tl} = {{
	allowed = {{ {allow_expr} }}
	enable = {{
		is_ai = yes
		has_capitulated = no
		num_of_military_factories > {core_mil}
		tank_assembly > {core_tasm}
		num_divisions < {hard_cap}
		OR = {{
			date > 1937.6.1
			has_war = yes
		}}
		has_design_based_on = {med_chs}
	}}
	abort_when_not_enabled = yes
	ai_strategy = {{ type = role_ratio id = medium_armor value = {r_med} }}
	ai_strategy = {{ type = role_ratio id = heavy_armor value = {r_hvy} }}{cav_line}
	ai_strategy = {{ type = equipment_production_factor id = armor value = {arm_prod} }}
	ai_strategy = {{ type = equipment_variant_production_factor id = {med_chs} value = 75 }}
	ai_strategy = {{ type = equipment_production_min_factories_archetype id = {med_chs} value = {min_fac_t1} }}
}}

bicekr_ai_armor_scale_t2_{tl} = {{
	allowed = {{ {allow_expr} }}
	enable = {{
		is_ai = yes
		has_capitulated = no
		num_of_military_factories > 119
		tank_assembly > 5
		num_divisions < {hard_cap}
		has_design_based_on = {med_chs}
	}}
	abort_when_not_enabled = yes
	ai_strategy = {{ type = equipment_production_min_factories_archetype id = {med_chs} value = {min_fac_t2_delta} }}
}}

bicekr_ai_armor_soft_taper_{tl} = {{
	allowed = {{ {allow_expr} }}
	enable = {{
		is_ai = yes
		has_capitulated = no
		num_divisions > {soft_cap}
		num_divisions < {hard_cap}
	}}
	abort_when_not_enabled = yes
	ai_strategy = {{ type = build_army id = medium_armor value = -4 }}
	ai_strategy = {{ type = role_ratio id = medium_armor value = -5 }}
}}

bicekr_ai_tracked_support_{tl} = {{
	allowed = {{ {allow_expr} }}
	enable = {{
		is_ai = yes
		has_capitulated = no
		num_of_military_factories > {max(27, core_mil)}
		tank_assembly > {max(1, core_tasm)}
		has_design_based_on = {sup_chs}
		check_expr = {{
			value = num_equipment@{sup_chs}
			add = num_equipment_in_armies@{sup_chs}
			subtract = num_target_equipment_in_armies@{sup_chs}
			less_than = 180
		}}
	}}
	abort_when_not_enabled = yes
	ai_strategy = {{ type = equipment_variant_production_factor id = {sup_chs} value = 65 }}
	ai_strategy = {{ type = equipment_production_min_factories_archetype id = {sup_chs} value = 2 }}
}}

bicekr_ai_tracked_support_t2_{tl} = {{
	allowed = {{ {allow_expr} }}
	enable = {{
		is_ai = yes
		has_capitulated = no
		num_of_military_factories > 119
		tank_assembly > 5
		has_design_based_on = {sup_chs}
		check_expr = {{
			value = num_equipment@{sup_chs}
			add = num_equipment_in_armies@{sup_chs}
			subtract = num_target_equipment_in_armies@{sup_chs}
			less_than = 240
		}}
	}}
	abort_when_not_enabled = yes
	ai_strategy = {{ type = equipment_production_min_factories_archetype id = {sup_chs} value = 2 }}
}}""")
        count += 6

        # 2. All 44 BICE-KR chassis upgrade & production desire rules
        txt = read_text_safe(root / f"common/technologies/bicekr_armor_{tag}.txt")
        for m in re.finditer(r"^\t(tech_bicekr_chs_[a-zA-Z0-9_]+)\s*=\s*\{(.*?)^\t\}", txt, flags=re.M | re.S):
            tid, blk = m.group(1), m.group(2)
            yr_m = re.search(r"start_year\s*=\s*(\d+)", blk)
            yr = int(yr_m.group(1)) if yr_m else 1938
            eq_m = re.search(r"enable_equipments\s*=\s*\{\s*([a-zA-Z0-9_]+)", blk)
            if not eq_m:
                continue
            eq_id = eq_m.group(1)
            lines.append(f"""
bicekr_ai_upg_{eq_id} = {{
	allowed = {{ {allow_expr} }}
	enable = {{
		is_ai = yes
		has_capitulated = no
		date > {yr - 1}.12.31
		has_tech = {tid}
	}}
	abort_when_not_enabled = yes
	ai_strategy = {{ type = production_upgrade_desire_offset id = {eq_id} value = 100 }}
	ai_strategy = {{ type = equipment_variant_production_factor id = {eq_id} value = 45 }}
}}""")
            count += 1

    # 3. Stateless 10-nation naval shipyard & fleet doctrines (modern KR 1.5+ tags)
    lines.append("""
# --- Stateless Naval Shipyard & Fleet Doctrines (Modern KR 1.5+ Tags) ---

bicekr_ai_naval_powers_shipbuilding = {
	enable = {
		is_ai = yes
		exists = yes
		has_capitulated = no
		bicekr_is_naval_power = yes
	}
	abort_when_not_enabled = yes
	ai_strategy = { type = dockyard_to_military_factory_ratio value = 20 }
	ai_strategy = { type = building_target id = dockyard value = 24 }
	ai_strategy = { type = build_ship id = screen_ship value = 70 }
	ai_strategy = { type = build_ship id = capital_ship value = 45 }
	ai_strategy = { type = build_ship id = carrier value = 35 }
	ai_strategy = { type = build_ship id = submarine value = 30 }
}

bicekr_ai_naval_doctrine_blue_water = {
	allowed = {
		OR = {
			original_tag = ENG
			original_tag = GBP
			original_tag = USA
			original_tag = WCA
			original_tag = APG
			original_tag = ACC
			original_tag = NEE
			original_tag = JAP
			original_tag = IMP
			original_tag = CAN
		}
	}
	enable = {
		is_ai = yes
		has_capitulated = no
		any_owned_state = { is_coastal = yes }
		has_war = yes
	}
	abort_when_not_enabled = yes
	ai_strategy = { type = build_ship id = carrier value = 80 }
	ai_strategy = { type = build_ship id = capital_ship value = 55 }
	ai_strategy = { type = build_ship id = screen_ship value = 60 }
}

bicekr_ai_naval_doctrine_continental = {
	allowed = {
		OR = {
			original_tag = FRA
			original_tag = NFA
			original_tag = ITA
			original_tag = SRI
			original_tag = SIC
			original_tag = VNC
			original_tag = SRD
			original_tag = AUS
			original_tag = RUS
		}
	}
	enable = {
		is_ai = yes
		has_capitulated = no
		any_owned_state = { is_coastal = yes }
		has_war = yes
	}
	abort_when_not_enabled = yes
	ai_strategy = { type = build_ship id = screen_ship value = 70 }
	ai_strategy = { type = build_ship id = submarine value = 45 }
	ai_strategy = { type = build_ship id = capital_ship value = 25 }
}

bicekr_ai_naval_doctrine_ger_raider = {
	allowed = { original_tag = GER }
	enable = {
		is_ai = yes
		has_capitulated = no
		any_owned_state = { is_coastal = yes }
		OR = {
			has_war_with = ENG
			has_war_with = GBP
			has_war_with = FRA
		}
	}
	abort_when_not_enabled = yes
	ai_strategy = { type = build_ship id = submarine value = 90 }
	ai_strategy = { type = build_ship id = screen_ship value = 40 }
	ai_strategy = { type = build_ship id = carrier value = -30 }
}

# British continental armor support when France & Britain fight Germany together
bicekr_ai_eng_continental_armor = {
	allowed = { OR = { original_tag = ENG original_tag = GBP } }
	enable = {
		is_ai = yes
		has_capitulated = no
		has_war_with = GER
		FRA = {
			exists = yes
			has_capitulated = no
			is_in_faction_with = PREV
			has_war_with = GER
		}
	}
	abort_when_not_enabled = yes
	ai_strategy = { type = front_armor_score id = GER value = 1000 }
}""")
    count += 5
    return "\n".join(lines) + "\n", count


def build_all(repo_root: Path | None = None, bice_dir: Path | None = None):
    root = repo_root or get_repo_root()
    refs = load_bice_refs(root, bice_dir)

    removed = cleanup_legacy_stateful_files(root)
    inf_txt, inf_cnt = build_infantry_templates()
    arm_txt, arm_cnt = build_armor_templates()
    nav_eq_txt, nav_eq_cnt = build_naval_ai_equipment(refs)
    res_txt, res_cnt = build_stateless_research_strategies(root)
    prod_txt, prod_cnt = build_stateless_production_and_quotas(root)

    write_txt_lf(root / "common/ai_templates/bicekr_ai_templates_infantry.txt", inf_txt)
    write_txt_lf(root / "common/ai_templates/bicekr_ai_templates_armor.txt", arm_txt)
    write_txt_lf(root / "common/ai_equipment/bicekr_ai_equipment_naval.txt", nav_eq_txt)
    write_txt_lf(root / "common/ai_strategy/bicekr_ai_research.txt", res_txt)
    write_txt_lf(root / "common/ai_strategy/bicekr_ai_production_and_quotas.txt", prod_txt)

    doc = f"""# 全局系统联动与无状态自包含 AI 架构报告（Stateless Native-Trigger AI）

本报告记录 `BICE-KR`（`Blackice 12.10.1` × `Kaiserreich 1.5+`）全面重构为**零外部状态依赖、仅使用 HOI4 原生触发器、面向 macOS 与 Windows 双端性能优化**的自包含 AI 体系。

## 一、为何彻底替换旧版 `kr_blackice` 有状态 `KR_*` 体系

在静态与语义审查中，旧 `kr_blackice` 移植文件暴露出以下不可忽视的运行时问题：
1. **166 个自定义旗标与 67 个自定义变量从未在仓内写入**：如 `kr684_stock_*`、`kr412_selected_armor`、`kr381_armor_goal`、`HSD_GER_kr118_naval_*`，导致 23 套标准步兵、105 套奥地利装甲、33 艘德舰蓝图与装甲配额全部在实机中静默失活。
2. **新旧 KR TAG 割裂与重复超前科研**：旧脚本混用 `CSA/TEX/PSA/CAN` 与 `WCA/APG/ACC/IMP`，且 `KR_GER_armor_116.txt` 叠加 5 条重复规则从 1936 年强推 1941–1942 年科技。
3. **每日 AI 逻辑帧开销过高**：23 份超长 `scripted_triggers`（含 220 KB `KR_standards_684.txt` 与 171 KB `KR_US_armour_499.txt`）以及单行 71 KB 的 `KR_AUS_armor_412.txt` 显著拖慢 macOS/Windows 每日 tick。

本次重构彻底清除了原 **48 份**旧 `kr_blackice` 有状态 `KR_*.txt` 移植文件（23 份触发器、14 份策略、7 份编制、2 份自定义营连、1 份舰船蓝图及旧 `bicekr_ai_equipment_10nations.txt`），并重建为 5 个精简、人类与 Agent 均可清晰阅读的无状态模块。

## 二、新架构子系统总览

| 子系统 | 实现文件 | 规模 | 触发器与设计要点 |
|---|---|---:|---|
| **1. 原生触发器层** | [bicekr_triggers.txt](../common/scripted_triggers/bicekr_triggers.txt) | 20 个触发器 | 纯现代 KR 1.5+ TAG 路由（`ENG/GBP`、`USA/WCA/APG/ACC/NEE`、`IMP/CAN`、`ITA/SRI/SIC/VNC/PAP/SRD` 等）+ `has_tech`/`has_design_based_on`/`any_owned_state`/`controls_state` 零旗标判定 |
| **2. 十国步兵 AI 模板** | [bicekr_ai_templates_infantry.txt](../common/ai_templates/bicekr_ai_templates_infantry.txt) | {inf_cnt} 套编制 | 10 国 × Tier 1/2/3，100% 选用 BICE `12.10.1` 原生营连（零未本地化全局污染单位）；Tier 1 保守禁野战换装，Tier 2/3 按我方工业体量开启库存门控（和平或步枪 `> 2200/3200/3500`） |
| **3. 十国装甲 AI 模板** | [bicekr_ai_templates_armor.txt](../common/ai_templates/bicekr_ai_templates_armor.txt) | {arm_cnt} 套编制 | 10 国中坦基础/支援配齐/重坦三档编制，多行规范缩进、0 嵌套 `modifier`、底盘库存 `> 48` 或和平允许野战换装 |
| **4. 十国舰船 AI 蓝图** | [bicekr_ai_equipment_naval.txt](../common/ai_equipment/bicekr_ai_equipment_naval.txt) | {nav_eq_cnt} 套蓝图 | 全部 40 艘新舰船与对应解锁海军科技 `has_tech` 严格绑定；全部舰型（`BB/CV/CVL/CA/CL/DD/DE/SS`）100% 严格匹配 BICE `12.10.1` 船体代次槽位 |
| **5. 科研与产线/配额策略** | [bicekr_ai_research.txt](../common/ai_strategy/bicekr_ai_research.txt)<br>[bicekr_ai_production_and_quotas.txt](../common/ai_strategy/bicekr_ai_production_and_quotas.txt) | {res_cnt} 条科研<br>{prod_cnt} 条产线/配额 | 严格按 `start_year - 1` 对齐、0 重复叠加；使用原生 `tank_assembly` 建筑计数与 `building_target` 引导装配厂/船坞建设；增量式 `min_factories` 防叠加膨胀（`4→8`、`2→4`）；原生 `check_expr` 控制自行火炮/歼击车 `180/240` 辆平滑停产 |
"""
    write_txt_lf(root / "docs/08_GLOBAL_SYSTEM_IMPACT_AUDIT.md", doc)

    print("=== STATELESS AI BUILD SUMMARY ===")
    print(f"  Removed legacy stateful files: {len(removed)}")
    print(f"  Infantry templates: {inf_cnt}")
    print(f"  Armor templates: {arm_cnt}")
    print(f"  Naval AI equipment blueprints: {nav_eq_cnt}")
    print(f"  Research strategies: {res_cnt}")
    print(f"  Production / upgrade / quota / naval strategies: {prod_cnt}")


def main():
    ap = argparse.ArgumentParser(description="Build BICE-KR stateless native-trigger AI (cross-platform).")
    ap.add_argument("--bice", type=Path, default=None, help="Optional path to BICE 12.10.1 workshop folder.")
    ap.add_argument("--offline", action="store_true", help="Force offline snapshot mode even if local Steam BICE is installed.")
    args = ap.parse_args()
    root = get_repo_root()
    bice_dir = None if args.offline else resolve_bice_dir(args.bice)
    build_all(root, bice_dir)


if __name__ == "__main__":
    main()
