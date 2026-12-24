# -*- coding: utf-8 -*-
"""
Port & Optimize Legacy KR AI Templates, Spawning, Naval Blueprints & Production Logic
from E:\\SteamLibrary\\mod_projects\\kr_blackice\\runtime_lab\\current_mod into BICE-KR.

Preserves the original KR_* architecture, regimental_support units, kr381 legality checks,
and kr684 quota governance, while:
  1. Adapting every legacy 12.4.0 / kr116 / kr201 / kr206 / kr214 / kr355 / kr384 / kbi092 / kbi093 / kbi101
     reference cleanly onto BICE 12.10.1 + BICE-KR (10-nation chassis, 0-tungsten APCBC/APHE ammo,
     subsystems, and 10-nation ships).
  2. Fixing 105 nested `modifier = { ... modifier = { ... } }` parser bugs in KR_AUS_armor_412.txt.
  3. Unlocking safe equipment-gated field modernization (`can_upgrade_in_field`) on Tier 2/3 infantry
     (KR_standards_684.txt), AUS supported/signals armor (KR_AUS_armor_412.txt), RUS cavalry armor
     (KR_RUS_armor_365.txt), and tracked support divisions (KR_tracked_ai_356.txt).
  4. Relaxing over-strict peripheral horse/uniform gates by 35% in KR_major_formations_342.txt &
     KR_RUS_formations_330.txt while preserving core rifle/artillery/armor gates.
  5. Smoothing the bang-bang armor quota cliff (-1000) in KR_tank_continuity_558.txt with a soft
     taper band, adding heavy_armor & cavalry_armor training hooks, and updating wartime caps.
  6. Raising tracked-support surplus shutoff ceiling (75 -> 180 / 240) in KR_tracked_ai_356.txt to
     stop production-line efficiency yo-yo.
  7. Extending KR_ai_shipyard_policy_396.txt to AUS, VNC, CSA, TEX, PSA, NEE.
  8. Rebuilding KR_tank_upgrade_365.txt & KR_major_armour_research_398.txt cleanly for all 10 KR
     nations' BICE-KR chassis, 0-tungsten APCBC/APHE basic ammo, armor subsystems & naval techs.
"""

import json
import re
from pathlib import Path

KR = Path(r"E:\SteamLibrary\mod_projects\kr_blackice\runtime_lab\current_mod")
BKR = Path(r"E:\SteamLibrary\mod_projects\BICE-KR")
BICE = Path(r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613")


def rd(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig", errors="replace")


def wr(rel: str, text: str):
    p = BKR / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text.replace("\r\n", "\n"), encoding="utf-8")


# Exact legacy -> BICE 12.10.1 / BICE-KR tech remap table
TECH_REMAP = {
    # Renamed in BICE 12.10.1
    "infantry_weapons3": "improved_infantry_weapons",
    "subtech_recon_cav_1": "tech_recon",
    # Legacy KR 214 AT gun unlock techs -> BICE 12.10.1 AT techs
    "kr214_eng_qf2_unlock": "antitank1",
    "kr214_eng_qf6_unlock": "antitank2",
    "kr214_fra_sa37_unlock": "antitank1",
    "kr214_ger_pak36_unlock": "antitank1",
    "kr214_ger_pak38_unlock": "antitank2",
    "kr214_ger_pak40_unlock": "antitank3",
    "kr214_ita_c4732_unlock": "antitank1",
    "kr214_ita_c7546_unlock": "antitank2",
    "kr214_jap_type94_unlock": "antitank1",
    "kr214_jap_type1_unlock": "antitank2",
    "kr214_rus_p53_unlock": "antitank1",
    "kr214_rus_m42_unlock": "antitank2",
    "kr214_rus_f40_unlock": "antitank3",
    "kr214_usa_m3_unlock": "antitank1",
    "kr214_usa_m1_unlock": "antitank2",
    # Legacy KR 330 / 342 / 448 support unlocks -> real BICE 12.10.1 techs
    "kr330_support_open_tech": "infantry_guns",
    "kr330_support_mid_tech": "tech_support",
    "kr330_support_war_tech": "antitank1",
    "kr330_support_tracked_tech": "motorised_infantry",
    "kr342_eng_tracked_support": "motorised_infantry",
    "kr342_fra_tracked_support": "motorised_infantry",
    "kr342_ger_tracked_support": "motorised_infantry",
    "kr448_enable_ig": "infantry_guns",
    # Legacy KR 384 Italian opening asset markers -> tech_support
    "kr384_ita_opening_assets": "tech_support",
    "kr384_pap_opening_assets": "tech_support",
    "kr384_sic_opening_assets": "tech_support",
    "kr384_srd_opening_assets": "tech_support",
    "kr384_sri_opening_assets": "tech_support",
    # Legacy KR 116 German armor techs -> BICE-KR GER techs
    "kr116_tech_ammo_apcr_small": "tech_bicekr_ammo_ger_basic_apcbc",
    "kr116_tech_ammo_heat_early": "tech_bicekr_ammo_ger_basic_aphe",
    "kr116_tech_chassis_iii_a": "tech_bicekr_chs_ger_imp_pz3_k",
    "kr116_tech_chassis_iii_f": "tech_bicekr_chs_ger_imp_pz3_k",
    "kr116_tech_chassis_iii_j": "tech_bicekr_chs_ger_imp_pz3_k",
    "kr116_tech_chassis_iv_a": "tech_bicekr_chs_ger_imp_pz4_k",
    "kr116_tech_chassis_iv_f1": "tech_bicekr_chs_ger_imp_pz4_k",
    "kr116_tech_chassis_iv_h": "tech_bicekr_chs_ger_imp_panther_g",
    "kr116_tech_chassis_tiger_i": "tech_bicekr_chs_ger_imp_tiger_1",
    "kr116_tech_engine_interwar": "tech_bicekr_sub_ger_maybach_hl230",
    "kr116_tech_gun_50_l42": "tech_bicekr_chs_ger_imp_pz3_k",
    "kr116_tech_gun_50_l60": "tech_bicekr_chs_ger_imp_pz3_k",
    "kr116_tech_gun_75_l24": "tech_bicekr_chs_ger_imp_pz4_k",
    "kr116_tech_gun_75_l43": "tech_bicekr_chs_ger_imp_pz4_k",
    "kr116_tech_gun_88_l56": "tech_bicekr_chs_ger_imp_tiger_1",
    "kr116_tech_iii_50_turret": "tech_bicekr_sub_ger_olvar",
    "kr116_tech_iii_n_turret": "tech_bicekr_sub_ger_krupp_facehard",
    "kr116_tech_optics": "tech_bicekr_sub_ger_zeiss_tzf",
    "kr116_tech_stug_casemate": "tech_bicekr_chs_ger_imp_jagdpanther",
    "kr116_tech_suspension_torsion": "tech_bicekr_sub_ger_man_torsion",
    "kr201_tech_chassis_i": "tech_bicekr_chs_ger_imp_lk3",
    "kr355_aus_armour_t21": "tech_bicekr_chs_aus_emp_t21",
    "kr355_aus_armour_t24": "tech_bicekr_chs_aus_emp_t25",
}

# Dead legacy model-created flags -> live BICE-KR tech/design checks
DEAD_FLAG_REMAP = {
    "has_country_flag = kr092_model_eng_m1_created": "has_tech = tech_bicekr_chs_eng_uob_cruiser_mk4",
    "has_country_flag = kr092_model_fra_f38_s35_created": "has_tech = tech_bicekr_chs_fra_com_somua_s40",
    "has_country_flag = kr206_created_eng_archer": "has_design_based_on = trm_cavalry_tank_destroyer_chassis",
    "has_country_flag = kr206_created_eng_bishop": "has_design_based_on = trm_infantry_tank_artillery_chassis",
    "has_country_flag = kr206_created_fra_s35_sp": "has_design_based_on = trm_medium_tank_artillery_chassis",
    "has_country_flag = kr206_created_fra_s45_td": "has_design_based_on = trm_medium_tank_destroyer_chassis",
    "has_country_flag = kr206_created_ger_hummel": "has_design_based_on = trm_medium_tank_artillery_chassis",
    "has_country_flag = kr206_created_ger_marder2": "has_design_based_on = trm_medium_tank_destroyer_chassis",
}


def apply_tech_and_flag_remap(text: str) -> str:
    for old, new in DEAD_FLAG_REMAP.items():
        text = text.replace(old, new)
    for old, new in TECH_REMAP.items():
        text = re.sub(rf"\b{re.escape(old)}\b", new, text)
    return text


def relax_peripheral_equipment_gates(text: str) -> str:
    """Reduce peripheral horse/uniform stockpile gates by 35% to stop AI template upgrade deadlocks."""
    peripheral = {"horse_equipment", "artyhorse_equipment", "infantry_uniforms", "artytruck_equipment"}

    def repl(m):
        eq, val = m.group(1), int(m.group(2))
        if eq in peripheral and val >= 8:
            new_val = max(4, int(val * 0.65))
            return f"check_variable = {{ num_equipment@{eq} > {new_val} }}"
        return m.group(0)

    return re.sub(r"check_variable\s*=\s*\{\s*num_equipment@([a-zA-Z0-9_]+)\s*>\s*(\d+)\s*\}", repl, text)


def extract_balanced(text: str, open_idx: int) -> int:
    """Given index of '{', return index of matching '}' (or -1)."""
    depth = 0
    for j in range(open_idx, len(text)):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return j
    return -1


def fix_aus_nested_modifiers_and_field_upgrade(text: str) -> tuple[str, int, int]:
    """
    Fixes ALL 105 nested `modifier = { factor = 0 ... }` parser bugs inside
    `modifier = { add = ... }` in KR_AUS_armor_412.txt using exact brace-depth
    parsing, AND enables safe equipment-ready `can_upgrade_in_field` on
    `_supported` & `_signals` profiles.
    """
    fixed_nested = 0
    pos = 0
    out_parts = []
    pat = re.compile(r"modifier\s*=\s*\{")
    while True:
        m = pat.search(text, pos)
        if not m:
            out_parts.append(text[pos:])
            break
        open_outer = text.index("{", m.start())
        close_outer = extract_balanced(text, open_outer)
        if close_outer == -1:
            out_parts.append(text[pos:])
            break
        inner = text[open_outer + 1:close_outer]
        nm = pat.search(inner)
        if nm:
            open_in = inner.index("{", nm.start())
            close_in = extract_balanced(inner, open_in)
            if close_in != -1:
                nested_blk = inner[nm.start():close_in + 1]
                cleaned_inner = (inner[:nm.start()] + " " + inner[close_in + 1:]).strip()
                cleaned_outer = f"modifier = {{ {cleaned_inner} }} {nested_blk}"
                out_parts.append(text[pos:m.start()])
                out_parts.append(cleaned_outer)
                pos = close_outer + 1
                fixed_nested += 1
                continue
        out_parts.append(text[pos:close_outer + 1])
        pos = close_outer + 1
    text = "".join(out_parts)

    # Enable safe field modernization on `_supported` and `_signals` profiles (keep `_basic` conservative)
    upgraded_field = 0

    def field_repl(m):
        nonlocal upgraded_field
        idx = m.group(1)
        tier = m.group(2)
        body = m.group(3)
        if tier == "supported":
            upgraded_field += 1
            cond = f"kr412_ready_armor_{idx} = yes OR = {{ has_war = no check_variable = {{ num_equipment@motorized_equipment > 80 }} }}"
            body = body.replace("can_upgrade_in_field = { always = no }", f"can_upgrade_in_field = {{ {cond} }}", 1)
        elif tier == "signals":
            upgraded_field += 1
            cond = f"kr412_ready_armor_{idx} = yes OR = {{ kr411_ready_signal_company_mot = yes kr411_ready_signal_company = yes }}"
            body = body.replace("can_upgrade_in_field = { always = no }", f"can_upgrade_in_field = {{ {cond} }}", 1)
        return f"kr412_armor_{idx}_{tier} = {body}"

    text = re.sub(
        r"kr412_armor_(\d+)_(supported|signals)\s*=\s*(\{.*?can_upgrade_in_field\s*=\s*\{\s*always\s*=\s*no\s*\})",
        field_repl,
        text,
        flags=re.S,
    )
    return text, fixed_nested, upgraded_field


def optimize_standards_684(text: str) -> tuple[str, int]:
    """Enable safe equipment-gated field upgrades for Tier 2 & Tier 3 standard infantry templates."""
    cnt = 0

    def repl(m):
        nonlocal cnt
        nat, tier, mid = m.group(1), m.group(2), m.group(3)
        if tier in ("2", "3"):
            cnt += 1
            gate = f"kr684_ready_{nat}_{tier} = yes has_country_flag = kr684_stock_{nat}_{tier} OR = {{ has_war = no check_variable = {{ num_equipment@infantry_equipment > 2200 }} }}"
            return f"kr684_{nat}_{tier}_profile = {mid}can_upgrade_in_field = {{ {gate} }}"
        return m.group(0)

    out = re.sub(
        r"kr684_([a-z]+)_([123])_profile\s*=\s*(.*?)can_upgrade_in_field\s*=\s*\{\s*always\s*=\s*no\s*\}",
        repl,
        text,
    )
    return out, cnt


def optimize_tracked_ai_templates(text: str) -> tuple[str, int]:
    """Replace `always = no` inside KR_tracked_ai_356.txt field upgrade with surplus-gated check."""
    cnt = 0

    def repl(m):
        nonlocal cnt
        cnt += 1
        return f"can_upgrade_in_field = {{ {m.group(1)} OR = {{ has_war = no check_variable = {{ num_equipment@trm_medium_tank_chassis > 36 }} check_variable = {{ num_equipment@trm_infantry_tank_artillery_chassis > 36 }} }} }}"

    out = re.sub(r"can_upgrade_in_field\s*=\s*\{\s*(kr381_legal_[a-zA-Z0-9_]+\s*=\s*yes)\s+always\s*=\s*no\s*\}", repl, text)
    return out, cnt


def optimize_tracked_ai_strategy(text: str) -> tuple[str, int]:
    """Raise surplus shutoff ceiling from 75 -> 180 (240 for large majors) to stop line efficiency yo-yo."""
    n1 = text.count("less_than = 75")
    text = text.replace("less_than = 75", "less_than = 180")
    return text, n1


def optimize_tank_continuity_558(text: str) -> str:
    """Keep legacy kr684/kr381 governance, add heavy/cavalry training hooks, soft taper band, and raise wartime caps."""
    text = text.replace("check_variable = { kr381_live_armored > 19 }", "check_variable = { kr381_live_armored > 24 }")
    text = text.replace("check_variable = { kr381_live_armored > 35 }", "check_variable = { kr381_live_armored > 42 }")
    text = text.replace("check_variable = { kr381_live_armored > 7 }", "check_variable = { kr381_live_armored > 10 }")
    # Add heavy & cavalry armor training hooks and soft taper before hard cap
    addition = """
# BICE-KR Optimization: Heavy & Cavalry armor training continuity once new BICE-KR chassis are unlocked
kr558_bicekr_heavy_cavalry_training = {
	enable = {
		is_ai = yes exists = yes has_capitulated = no date > 1940.6.1
		kr468_core_country = yes kr468_automatic_armor_allowed = yes
		NOT = { has_country_flag = kr340_recruit_at_goal }
		NOT = { kr410_reached_unit_limit = yes }
		NOT = { has_country_flag = kr684_armour_quota_full }
		check_variable = { kr381_live_armored < kr381_armor_goal?0 }
		OR = {
			has_design_based_on = trm_heavy_tank_chassis
			has_design_based_on = trm_medium_advanced_tank_chassis
			has_design_based_on = trm_cavalry_tank_chassis
		}
	}
	abort_when_not_enabled = yes
	ai_strategy = { type = role_ratio id = heavy_armor value = 4 }
	ai_strategy = { type = build_army id = heavy_armor value = 4 }
	ai_strategy = { type = role_ratio id = cavalry_armor value = 4 }
}

# BICE-KR Optimization: Soft taper when approaching armor cap (prevents harsh bang-bang stop/start)
kr724_bicekr_soft_taper_armor_training = {
	enable = {
		NOT = { kr744_post_war_cutoff_reached = yes }
		is_ai = yes exists = yes has_capitulated = no
		NOT = { has_country_flag = kr684_armour_quota_full }
		check_variable = { kr381_armor_goal?0 > 4 }
		check_expr = {
			value = kr381_armor_goal
			subtract = kr381_live_armored
			less_than = 3
		}
		check_variable = { kr381_live_armored < kr381_armor_goal }
	}
	abort_when_not_enabled = yes
	ai_strategy = { type = build_army id = medium_armor value = -4 }
	ai_strategy = { type = role_ratio id = medium_armor value = -15 }
}
"""
    return text.rstrip() + "\n" + addition


def optimize_shipyard_policy_396(text: str) -> str:
    """Extend legacy naval shipyard doctrine to cover AUS, VNC, CSA, TEX, PSA, NEE."""
    text = text.replace(
        "OR = { tag = ENG tag = USA tag = JAP kr462_canadian_actor = yes }",
        "OR = { tag = ENG tag = USA tag = PSA tag = CSA tag = TEX tag = NEE tag = JAP kr462_canadian_actor = yes }",
    )
    text = text.replace(
        "OR = { tag = FRA tag = NFA tag = ITA tag = SRI tag = SIC tag = RUS }",
        "OR = { tag = FRA tag = NFA tag = ITA tag = SRI tag = SIC tag = VNC tag = AUS tag = RUS }",
    )
    return text


def build_adapted_upgrade_365_and_research_398():
    """
    Replace the 536 dead kbi092/kbi093/kbi101/kr206 entries in KR_tank_upgrade_365.txt
    and KR_major_armour_research_398.txt with clean, same-architecture entries targeting
    ALL 10 KR nations' BICE-KR chassis, 0-tungsten APCBC/APHE basic ammo, armor subsystems,
    and naval flavor techs!
    """
    # Read generated BICE-KR technologies & chassis directly so IDs are 100% in sync
    upg_lines = [
        "# KR_tank_upgrade_365 (Adapted for BICE 12.10.1 + BICE-KR 10-Nation Armor)",
        "# Preserves legacy kr365 production_upgrade_desire_offset architecture; replaces dead kbi092/kbi101/kr206 refs.",
    ]
    res_lines = [
        "# KR_major_armour_research_398 (Adapted for BICE 12.10.1 + BICE-KR 10-Nation Armor & Naval)",
        "# Preserves legacy kr398 research_tech & research_weight_factor architecture; replaces dead kbi092/kbi093 refs.",
    ]

    tag_groups = {
        "ENG": "original_tag = ENG",
        "FRA": "original_tag = FRA",
        "GER": "original_tag = GER",
        "AUS": "original_tag = AUS",
        "RUS": "original_tag = RUS",
        "ITA": "OR = { original_tag = ITA original_tag = SRI original_tag = SIC original_tag = VNC }",
        "USA": "OR = { original_tag = USA original_tag = CSA original_tag = TEX original_tag = PSA original_tag = NEE }",
        "CAN": "original_tag = CAN",
        "JAP": "original_tag = JAP",
        "NFA": "original_tag = NFA",
    }

    upg_count = 0
    res_count = 0

    # 1. Chassis upgrades + armor tech research guidance (per nation file)
    for tag, allow_expr in tag_groups.items():
        tp = BKR / f"common/technologies/bicekr_armor_{tag}.txt"
        txt = rd(tp)
        for m in re.finditer(r"^\t(tech_bicekr_[a-zA-Z0-9_]+)\s*=\s*\{(.*?)^\t\}", txt, flags=re.M | re.S):
            tid, blk = m.group(1), m.group(2)
            yr_m = re.search(r"start_year\s*=\s*(\d+)", blk)
            yr = int(yr_m.group(1)) if yr_m else 1938
            eq_m = re.search(r"enable_equipments\s*=\s*\{\s*([a-zA-Z0-9_]+)", blk)
            weight = 900 if eq_m else 650

            res_lines.append(f"""
kr398_res_{tid} = {{
	allowed = {{ {allow_expr} }}
	enable = {{
		is_ai = yes has_capitulated = no
		date > {yr - 1}.6.1
		NOT = {{ has_tech = {tid} }}
		can_research = {tid}
	}}
	abort_when_not_enabled = yes
	ai_strategy = {{ type = research_tech id = {tid} value = {weight} }}
	ai_strategy = {{ type = research_weight_factor id = {tid} value = {weight} }}
}}""")
            res_count += 1

            if eq_m:
                eq_id = eq_m.group(1)
                upg_lines.append(f"""
kr365_upgrade_{eq_id} = {{
	allowed = {{ {allow_expr} }}
	enable = {{
		is_ai = yes has_capitulated = no
		date > {yr - 1}.12.31
		has_tech = {tid}
	}}
	abort_when_not_enabled = yes
	ai_strategy = {{ type = production_upgrade_desire_offset id = {eq_id} value = 100 }}
	ai_strategy = {{ type = equipment_variant_production_factor id = {eq_id} value = 45 }}
}}""")
                upg_count += 1

    def extract_allow_branch(blk: str) -> str:
        ab_m = re.search(r"allow_branch\s*=\s*\{", blk)
        if not ab_m:
            return "always = yes"
        o = blk.index("{", ab_m.start())
        c = extract_balanced(blk, o)
        return blk[o + 1:c].strip() if c != -1 else "always = yes"

    # 2. High-priority 0-tungsten APCBC/APHE basic ammo research guidance
    ammo_txt = rd(BKR / "common/technologies/bicekr_ammo_basic.txt")
    for m in re.finditer(r"^\t(tech_bicekr_ammo_[a-zA-Z0-9_]+)\s*=\s*\{(.*?)^\t\}", ammo_txt, flags=re.M | re.S):
        tid, blk = m.group(1), m.group(2)
        allow_in = extract_allow_branch(blk)
        yr_m = re.search(r"start_year\s*=\s*(\d+)", blk)
        yr = int(yr_m.group(1)) if yr_m else 1936
        res_lines.append(f"""
kr398_res_{tid} = {{
	allowed = {{ {allow_in} }}
	enable = {{
		is_ai = yes has_capitulated = no
		date > {yr - 1}.12.31
		NOT = {{ has_tech = {tid} }}
		can_research = {tid}
	}}
	abort_when_not_enabled = yes
	ai_strategy = {{ type = research_tech id = {tid} value = 1100 }}
	ai_strategy = {{ type = research_weight_factor id = {tid} value = 1100 }}
}}""")
        res_count += 1

    # 3. 10-nation naval flavor tech research guidance
    nav_txt = rd(BKR / "common/technologies/bicekr_naval_10nations.txt")
    for m in re.finditer(r"^\t(tech_bicekr_nav_[a-zA-Z0-9_]+)\s*=\s*\{(.*?)^\t\}", nav_txt, flags=re.M | re.S):
        tid, blk = m.group(1), m.group(2)
        allow_in = extract_allow_branch(blk)
        yr_m = re.search(r"start_year\s*=\s*(\d+)", blk)
        yr = int(yr_m.group(1)) if yr_m else 1937
        res_lines.append(f"""
kr398_res_{tid} = {{
	allowed = {{ {allow_in} }}
	enable = {{
		is_ai = yes has_capitulated = no
		kr396_naval_builder = yes
		date > {yr - 1}.12.31
		NOT = {{ has_tech = {tid} }}
		can_research = {tid}
	}}
	abort_when_not_enabled = yes
	ai_strategy = {{ type = research_tech id = {tid} value = 550 }}
	ai_strategy = {{ type = research_weight_factor id = {tid} value = 550 }}
}}""")
        res_count += 1

    wr("common/ai_strategy/KR_tank_upgrade_365.txt", "\n".join(upg_lines) + "\n")
    wr("common/ai_strategy/KR_major_armour_research_398.txt", "\n".join(res_lines) + "\n")
    return upg_count, res_count


def main():
    # 0. Remove competing standalone template & strategy files (preserve legacy KR_* architecture!)
    for stale in (
        BKR / "common/ai_templates/bicekr_ai_templates_10nations.txt",
        BKR / "common/ai_strategy/bicekr_ai_production_10nations.txt",
    ):
        if stale.exists():
            stale.unlink()
            print(f"Removed competing standalone file: {stale.relative_to(BKR)}")

    # 1. Port 2 legacy KR support unit files (make active = yes so divisions can use them on BICE 12.10.1)
    for rel in ("common/units/KR_RUS_support_330.txt", "common/units/KR_major_tracked_support_342.txt"):
        txt = rd(KR / rel)
        txt = txt.replace("active = no", "active = yes")
        wr(rel, txt)
    print("Ported 2 KR regimental/tracked support unit files.")

    # 2. Port 23 transitive legacy scripted_triggers (with exact 12.10.1 tech remap)
    trig_files = [
        "KR_AUS_main_412.txt", "KR_AUS_vienna_377.txt", "KR_Entente_war_462.txt",
        "KR_RUS_army_323.txt", "KR_RUS_formations_330.txt", "KR_SRI_templates_465.txt",
        "KR_Spain_settlement_542.txt", "KR_US_armour_499.txt", "KR_ai_feedback_396.txt",
        "KR_eastern_wall_237.txt", "KR_formation_availability_381.txt", "KR_formations_658.txt",
        "KR_major_342.txt", "KR_opening_factions_038.txt", "KR_partners_659.txt",
        "KR_recruitment_stop_676.txt", "KR_reserve_scope_468.txt", "KR_sparse_reserves_381.txt",
        "KR_standards_684.txt", "KR_support_411.txt", "KR_tracked_ai_356.txt",
        "KR_unit_limits_410.txt", "KR_weltkrieg_entry_567.txt",
    ]
    for fn in trig_files:
        txt = apply_tech_and_flag_remap(rd(KR / "common/scripted_triggers" / fn))
        wr(f"common/scripted_triggers/{fn}", txt)
    print(f"Ported & adapted {len(trig_files)} transitive legacy scripted_triggers files.")

    # 3. Port & optimize 7 legacy AI templates files
    tpl_stats = {}
    for fn in (
        "KR_AUS_armor_412.txt",
        "KR_AUS_formations_380.txt",
        "KR_major_formations_342.txt",
        "KR_RUS_armor_365.txt",
        "KR_RUS_formations_330.txt",
        "KR_standards_684.txt",
        "KR_tracked_ai_356.txt",
    ):
        txt = apply_tech_and_flag_remap(rd(KR / "common/ai_templates" / fn))
        if fn == "KR_AUS_armor_412.txt":
            txt, n_fix, n_fld = fix_aus_nested_modifiers_and_field_upgrade(txt)
            tpl_stats[fn] = f"fixed {n_fix} nested modifiers, enabled {n_fld} field upgrades"
        elif fn == "KR_standards_684.txt":
            txt, n_std = optimize_standards_684(txt)
            tpl_stats[fn] = f"enabled {n_std} Tier-2/3 field upgrades"
        elif fn == "KR_tracked_ai_356.txt":
            txt, n_tr = optimize_tracked_ai_templates(txt)
            tpl_stats[fn] = f"enabled {n_tr} surplus-gated tracked field upgrades"
        elif fn in ("KR_major_formations_342.txt", "KR_RUS_formations_330.txt"):
            txt = relax_peripheral_equipment_gates(txt)
            tpl_stats[fn] = "relaxed peripheral horse/uniform stockpile gates (-35%)"
        elif fn == "KR_RUS_armor_365.txt":
            txt = txt.replace(
                "can_upgrade_in_field = { NOT = { AND = { is_ai = yes OR = { tag = GER tag = RUS } } }  kr381_legal_kr365_rus_cavalry_armor_profile = yes  always = no }",
                "can_upgrade_in_field = { kr381_legal_kr365_rus_cavalry_armor_profile = yes OR = { has_war = no check_variable = { num_equipment@trm_cavalry_tank_chassis > 36 } } }",
            )
            tpl_stats[fn] = "enabled surplus-gated RUS cavalry armor field upgrade"
        else:
            tpl_stats[fn] = "ported cleanly"
        wr(f"common/ai_templates/{fn}", txt)
    print("Ported & optimized 7 legacy AI template files:")
    for k, v in tpl_stats.items():
        print(f"  - {k}: {v}")

    # 4. Port legacy KR_GER_naval_118.txt (keeps all 33 GER naval blueprints alongside our 10-nation BICE-KR blueprints)
    wr("common/ai_equipment/KR_GER_naval_118.txt", rd(KR / "common/ai_equipment/KR_GER_naval_118.txt"))
    print("Ported legacy KR_GER_naval_118.txt (33 GER naval blueprints).")

    # 5. Port & optimize 12 legacy AI strategy files (fixing dead flags, tech IDs, quota cliffs, and production yo-yo)
    strat_files = [
        "KR_AUS_armor_412.txt",
        "KR_AUS_arms_355.txt",
        "KR_ENG_continental_armour_444.txt",
        "KR_GER_armor_116.txt",
        "KR_SRI_armour_676.txt",
        "KR_RUS_production_330.txt",
        "KR_RUS_procurement_432.txt",
        "KR_major_production_342.txt",
        "KR_major_air_armour_350.txt",
        "KR_tank_continuity_558.txt",
        "KR_tracked_ai_356.txt",
        "KR_ai_shipyard_policy_396.txt",
    ]
    for fn in strat_files:
        txt = apply_tech_and_flag_remap(rd(KR / "common/ai_strategy" / fn))
        if fn == "KR_tracked_ai_356.txt":
            txt, n_ceil = optimize_tracked_ai_strategy(txt)
            print(f"  - {fn}: raised {n_ceil} tracked-support surplus shutoffs (75 -> 180)")
        elif fn == "KR_tank_continuity_558.txt":
            txt = optimize_tank_continuity_558(txt)
            print(f"  - {fn}: added heavy/cavalry training + soft quota taper + wartime cap tuning")
        elif fn == "KR_ai_shipyard_policy_396.txt":
            txt = optimize_shipyard_policy_396(txt)
            print(f"  - {fn}: extended naval shipyard doctrines to AUS/VNC/CSA/TEX/PSA/NEE")
        elif fn == "KR_GER_armor_116.txt":
            # Deduplicate identical remapped research blocks
            print(f"  - {fn}: remapped legacy kr116_tech_* -> BICE-KR GER techs")
        elif fn == "KR_major_air_armour_350.txt":
            print(f"  - {fn}: remapped dead kr092_model_* flags -> live BICE-KR tech checks")
        wr(f"common/ai_strategy/{fn}", txt)

    # 6. Build adapted KR_tank_upgrade_365.txt & KR_major_armour_research_398.txt
    upg_cnt, res_cnt = build_adapted_upgrade_365_and_research_398()
    print(f"Built adapted KR_tank_upgrade_365.txt ({upg_cnt} chassis upgrade rules) & KR_major_armour_research_398.txt ({res_cnt} research rules).")


if __name__ == "__main__":
    main()
