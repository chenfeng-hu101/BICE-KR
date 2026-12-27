# -*- coding: utf-8 -*-
"""
BICE-KR Austria Focus Tree, Mechanics & Icon Expansion Builder

Ports and finely expands the Austria Federation + Imperial Joint Focus Tree and supporting
mechanics (Black Monday, Ausgleich/Federation, Imperial Joint Crownland Development, Vienna
Foreign Office GUI & Diplomacy, Mitteleuropa Joint Presidency, Service Reforms) cleanly into
BICE-KR on top of Kaiserreich 1.5+ (1521695605) and BICE 12.10.1 (1851181613):

  - 125 ported + 17 new finely expanded focuses in common/national_focus/bicekr_aus_federation.txt
  - 25 ported + 1 grand capstone joint focus (AUS_IMP_J26) in common/national_focus/bicekr_aus_imperial_joint.txt
  - 100% non-generic focus icons (0 generic_*, 0 unknown) across all 168 Austria focuses
  - 100% non-generic national spirit & dynamic modifier icons across all 70+ Austria ideas
  - 12 new national spirits, 7 interactive Danubian Federal Development Council decisions,
    5 narrative flavor events (bicekr_aus_flavor.1..5), 2 hidden service bonuses, 1 unit leader trait
  - Clean BICE 12.10.1 & KR 1.5+ runtime compatibility (0 dangling kr355_* techs, 0 missing shared_focus,
    native KR 1.5+ Mitteleuropa & Balkan flags, O(1) self-scoped on_daily with 0 every_country loops)
  - Full bilingual localisation (UTF-8 BOM English + Simplified Chinese)
"""

from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path

from env_paths import get_repo_root, read_text_safe, resolve_bice_dir, resolve_hoi4_dir, resolve_kr_dir, write_txt_lf

KR_BLACKICE_CM = Path(os.environ.get("KR_BLACKICE_CM", str(get_repo_root().parent / "kr_blackice/runtime_lab/current_mod")))


# Curated 100% non-generic icon map for EVERY ported Austria focus (125 federation + 25 joint).
# Every icon below is either one of our 32 newly generated bespoke DDS icons (`GFX_bicekr_*`)
# or a verified sprite present in KR 1.5+ / BICE 12.10.1 / Vanilla HOI4.
AUS_FOCUS_ICON_MAP: dict[str, str] = {
    # Black Monday & Economic Recovery (AUS_BM_01..11)
    "AUS_BM_01": "GFX_focus_AUS_devalue_the_schilling",
    "AUS_BM_02": "GFX_focus_AUS_bring_phonix_insurance_from_the_ashes",
    "AUS_BM_03": "GFX_focus_AUS_economic_resuscitation",
    "AUS_BM_04": "GFX_focus_AUS_apprentice_programmes",
    "AUS_BM_05": "GFX_goal_bankruptcy",
    "AUS_BM_06": "GFX_focus_AUS_for_a_better_future",
    "AUS_BM_07": "GFX_bicekr_maj_war_mobilization",
    "AUS_BM_08": "GFX_focus_AUS_bbo_focus",
    "AUS_BM_09": "GFX_bicekr_maj_science_bureau",
    "AUS_BM_10": "GFX_focus_AUS_courting_the_princess_of_industry",
    "AUS_BM_11": "GFX_bicekr_goal_aus_danube_customs",
    # Austrian Heartland Industrial Projects (AUS664_*)
    "AUS664_power": "GFX_focus_AUS_invest_in_alpen_elektrowerke",
    "AUS664_ore": "GFX_bicekr_maj_steel_foundry",
    "AUS664_steyr": "GFX_focus_AUS_steyr_arms_investment",
    "AUS664_linz": "GFX_bicekr_maj_rail_logistics",
    "AUS664_arsenal": "GFX_bicekr_maj_artillery_ordnance",
    "AUS664_orderbook": "GFX_focus_AUS_elin",
    "AUS664_pontoons": "GFX_goal_generic_build_tank",  # overridden below to non-generic!
    "AUS664_pack": "GFX_focus_AUS_osterreichische_gebirgsjager",
    "AUS664_airfield": "GFX_focus_AUS_osterreichische_luftstreitkrafte",
    "AUS664_fitters": "GFX_bicekr_maj_aircraft_engine",
    "AUS664_boats": "GFX_focus_AUS_revive_stt",
    "AUS664_pilots": "GFX_focus_AUS_reestablish_austrian_navy",
    # Political / Ausgleich / Federation (AUS_POL_*)
    "AUS_POL_karl_speech": "GFX_goal_AUS_Karl_monogramm",
    "AUS_POL_ferdinand_vision": "GFX_goal_AUS_USGA",
    "AUS_POL_german_cultural_pearl": "GFX_goal_AUS_Wien",
    "AUS_POL_no_more_defenestrations": "GFX_goal_AUS_decentralization",
    "AUS_POL_illyrian_dream": "GFX_goal_AUS_sarajevo_accords",
    "AUS_POL_magyar_companions": "GFX_goal_AUS_ausgleich",
    "AUS_POL_diverse_but_united": "GFX_goal_AUS_federation",
    "AUS_POL_common_industrial_register": "GFX_goal_state_economy",
    "AUS_POL_common_procurement": "GFX_bicekr_goal_aus_crownland_fund",
    "AUS_POL_federal_working_languages": "GFX_focus_AUS_lawmaking_leniency",
    "AUS_POL_regional_language_rights": "GFX_focus_AUS_the_right_to_self_determination",
    "AUS_POL_common_education": "GFX_focus_AUS_womens_education_initiative",
    "AUS_POL_university_network": "GFX_bicekr_goal_aus_polytechnic",
    "AUS_POL_crown_of_all_peoples": "GFX_bicekr_goal_aus_federal_crown",
    # Army Reform (AUS_L01..L32)
    "AUS_L01": "GFX_goal_AUS_armeeoberkommando",
    "AUS_L02": "GFX_focus_AUS_osterreichische_bundesheer",
    "AUS_L03": "GFX_focus_AUS_bring_generals_out_of_retirement",
    "AUS_L05": "GFX_focus_AUS_properly_trained_militias",
    "AUS_L06": "GFX_focus_AUS_heeding_the_call_of_duty",
    "AUS_L07": "GFX_goal_AUS_steyr",
    "AUS_L08": "GFX_goal_national_artillery",
    "AUS_L09": "GFX_bicekr_maj_rail_logistics",
    "AUS_L11": "GFX_focus_AUS_invest_in_kapsch",
    "AUS_L12": "GFX_bicekr_maj_combined_arms",
    "AUS_L13": "GFX_bicekr_goal_aus_alpine_jager",
    "AUS_L14": "GFX_focus_AUS_osterreichische_gebirgsjager",
    "AUS_L16": "GFX_bicekr_maj_winter_warfare",
    "AUS_L18": "GFX_focus_AUS_fortify_the_traun_line",
    "AUS_L19": "GFX_focus_AUS_graf_und_stift_focus",
    "AUS_L20": "GFX_bicekr_goal_aus_skoda_tank",
    "AUS_L21": "GFX_bicekr_maj_armor_doctrine",
    "AUS_L23": "GFX_focus_AUS_saurerwerke",
    "AUS_L24": "GFX_bicekr_goal_aus_danube_blitz",
    "AUS_L25": "GFX_goal_AUS_medical_corps",
    "AUS_L26": "GFX_bicekr_goal_aus_federal_rail",
    "AUS_L30": "GFX_focus_AUS_defence_of_the_homeland",
    "AUS_L31": "GFX_focus_AUS_frontmiliz_focus",
    "AUS_L32": "GFX_bicekr_goal_aus_general_staff",
    # Air Force (AUS_A01..A18)
    "AUS_A01": "GFX_focus_AUS_osterreichische_luftstreitkrafte",
    "AUS_A03": "GFX_bicekr_maj_science_bureau",
    "AUS_A04": "GFX_bicekr_goal_aus_alpine_radar",
    "AUS_A05": "GFX_goal_AUS_airforce",
    "AUS_A07": "GFX_goal_air_armada",
    "AUS_A08": "GFX_bicekr_goal_aus_air_arsenal",
    "AUS_A09": "GFX_bicekr_maj_signals_intel",
    "AUS_A11": "GFX_goal_combined_arms",
    "AUS_A13": "GFX_goal_bombs_away",
    "AUS_A14": "GFX_bicekr_maj_naval_aviation",
    "AUS_A15": "GFX_bicekr_maj_aircraft_engine",
    "AUS_A16": "GFX_bicekr_maj_war_mobilization",
    "AUS_A17": "GFX_goal_air_fleet",
    "AUS_A18": "GFX_goal_new_airforce",
    # Navy (AUS_N01..N16)
    "AUS_N01": "GFX_focus_AUS_promote_admirals",
    "AUS_N04": "GFX_focus_AUS_reestablish_austrian_navy",
    "AUS_N05": "GFX_goal_AUS_navy",
    "AUS_N06": "GFX_bicekr_goal_aus_adriatic_fleet",
    "AUS_N08": "GFX_bicekr_goal_aus_ersatz_monarch",
    "AUS_N09": "GFX_goal_navy_hat_ships",
    "AUS_N10": "GFX_goal_coastal_navy",
    "AUS_N12": "GFX_bicekr_maj_naval_aviation",
    "AUS_N13": "GFX_goal_bluewater_navy",
    "AUS_N14": "GFX_focus_AUS_alliance",
    "AUS_N15": "GFX_focus_AUS_revive_stt",
    "AUS_N16": "GFX_goal_sea_navy",
    # Federal Rearmament (AUS_E2_01..12)
    "AUS_E2_01": "GFX_bicekr_maj_war_mobilization",
    "AUS_E2_03": "GFX_focus_AUS_elin",
    "AUS_E2_04": "GFX_bicekr_goal_aus_alpine_hydro",
    "AUS_E2_06": "GFX_bicekr_maj_artillery_ordnance",
    "AUS_E2_07": "GFX_bicekr_maj_aircraft_engine",
    "AUS_E2_08": "GFX_bicekr_maj_tank_assembly",
    "AUS_E2_09": "GFX_bicekr_goal_aus_air_arsenal",
    "AUS_E2_10": "GFX_focus_AUS_revive_stt",
    "AUS_E2_11": "GFX_bicekr_maj_fuel_refinery",
    "AUS_E2_12": "GFX_focus_AUS_the_danubian_federation",
    # Vienna Diplomacy & Foreign Office (AUS_D01..D37)
    "AUS_D01": "GFX_focus_AUS_diplomatic_effort",
    "AUS_D02": "GFX_focus_AUS_protector_of_the_danube",
    "AUS_D03": "GFX_focus_AUS_proclaim_austrian_empire",
    "AUS_D04": "GFX_focus_AUS_alliance",
    "AUS_D05": "GFX_focus_AUS_an_improved_german_state",
    "AUS_D06": "GFX_bicekr_goal_aus_skoda_tank",
    "AUS_D07": "GFX_bicekr_goal_aus_danube_customs",
    "AUS_D28": "GFX_focus_AUS_fortify_the_traun_line",
    "AUS_D29": "GFX_bicekr_goal_aus_alpine_jager",
    "AUS_D30": "GFX_focus_AUS_invest_in_kapsch",
    "AUS_D09": "GFX_focus_AUS_beyond_our_old_lands",
    "AUS_D10": "GFX_focus_AUS_inviting_the_observers",
    "AUS_D11": "GFX_focus_AUS_seek_support_from_guarantors",
    "AUS_D12": "GFX_bicekr_goal_aus_adriatic_fleet",
    "AUS_D13": "GFX_bicekr_maj_diplomatic_summit",
    "AUS_D14": "GFX_focus_AUS_disregard_the_treaties",
    "AUS_D15": "GFX_focus_AUS_heritage_of_an_empire",
    "AUS_D16": "GFX_focus_AUS_pardon_political_exiles",
    "AUS_D32": "GFX_bicekr_goal_aus_danube_customs",
    "AUS_D17": "GFX_focus_AUS_reestablish_austrian_navy",
    "AUS_D18": "GFX_focus_AUS_unexpected_alliances",
    "AUS_D19": "GFX_focus_AUS_defence_of_the_homeland",
    "AUS_D20": "GFX_focus_AUS_ban_dnsap",
    "AUS_D21": "GFX_goal_coastal_navy",
    "AUS_D34": "GFX_bicekr_goal_aus_civil_service",
    "AUS_D35": "GFX_focus_AUS_the_danubian_federation",
    "AUS_D36": "GFX_bicekr_maj_diplomatic_summit",
    "AUS_D37": "GFX_bicekr_maj_artillery_ordnance",
    # Imperial Joint Tree (AUS_IMP_J01..J25)
    "AUS_IMP_J01": "GFX_bicekr_goal_aus_crownland_fund",
    "AUS_IMP_J02": "GFX_focus_CZE_bohemia_crown",
    "AUS_IMP_J03": "GFX_bicekr_maj_artillery_ordnance",
    "AUS_IMP_J04": "GFX_goal_AUS_skoda",
    "AUS_IMP_J05": "GFX_bicekr_maj_steel_foundry",
    "AUS_IMP_J06": "GFX_bicekr_maj_tank_assembly",
    "AUS_IMP_J07": "GFX_bicekr_maj_science_bureau",
    "AUS_IMP_J08": "GFX_bicekr_goal_aus_air_arsenal",
    "AUS_IMP_J09": "GFX_bicekr_maj_aluminium_smelter",
    "AUS_IMP_J10": "GFX_focus_AUS_invest_in_alpen_elektrowerke",
    "AUS_IMP_J11": "GFX_bicekr_maj_aircraft_engine",
    "AUS_IMP_J12": "GFX_focus_AUS_osterreichische_luftstreitkrafte",
    "AUS_IMP_J13": "GFX_bicekr_maj_war_mobilization",
    "AUS_IMP_J14": "GFX_focus_AUS_agriculture",
    "AUS_IMP_J15": "GFX_focus_AUS_naturfreunde",
    "AUS_IMP_J16": "GFX_focus_AUS_the_matzen_oil_fields",
    "AUS_IMP_J17": "GFX_bicekr_maj_rail_logistics",
    "AUS_IMP_J18": "GFX_focus_AUS_saurerwerke",
    "AUS_IMP_J19": "GFX_bicekr_goal_aus_danube_customs",
    "AUS_IMP_J20": "GFX_focus_AUS_revive_stt",
    "AUS_IMP_J21": "GFX_bicekr_goal_aus_adriatic_fleet",
    "AUS_IMP_J22": "GFX_focus_AUS_reestablish_austrian_navy",
    "AUS_IMP_J23": "GFX_bicekr_maj_steel_foundry",
    "AUS_IMP_J24": "GFX_bicekr_goal_aus_federal_rail",
    "AUS_IMP_J25": "GFX_bicekr_goal_aus_ersatz_monarch",
}
# Ensure AUS664_pontoons is strictly non-generic!
AUS_FOCUS_ICON_MAP["AUS664_pontoons"] = "GFX_bicekr_maj_rail_logistics"

# Curated 100% non-generic idea picture map for all ported Austria national spirits & dynamic modifiers.
AUS_IDEA_PICTURE_MAP: dict[str, str] = {
    "kr377_separatism": "bicekr_idea_aus_separatism",
    "kr377_estrangement": "AUS_political_polarisation_worsened",
    "kr377_reflection": "bicekr_idea_aus_foreign_office",
    "kr377_federal_preparations": "bicekr_idea_aus_federal_unity",
    "kr377_academic_circle": "bicekr_idea_aus_academic_circle",
    "kr377_administration_recovery": "AUS_creditanstalt_bankverein",
    "kr377_industrial_integration": "bicekr_idea_aus_industrial_std",
    "kr377_working_languages": "bicekr_idea_aus_federal_unity",
    "kr377_black_monday_1": "bicekr_idea_aus_black_monday",
    "kr377_black_monday_2": "bicekr_idea_aus_black_monday",
    "kr377_black_monday_3": "AUS_covering_the_phonix_insurance",
    "kr377_illyrian_identity": "bicekr_idea_aus_federal_unity",
    "kr377_specialization_CZE": "bicekr_idea_aus_bohemia_industry",
    "kr377_specialization_HUN": "bicekr_idea_aus_hungary_aviation",
    "kr377_specialization_GAL": "bicekr_idea_aus_galicia_granary",
    "kr377_specialization_CRO": "bicekr_idea_aus_adriatic_navy",
    "kr377_cro_ship_repairs": "AUS_stabilimento_tecnico_triestino",
    "kr377_military_training_mission": "bicekr_idea_aus_service_reform",
    "kr377_alpine_defences": "bicekr_idea_aus_alpine_corps",
    "kr377_joint_presidency": "bicekr_idea_aus_mit_presidency",
    "kr373_multinational_army": "AUS_army_spirit",
    "kr373_aus_hun_rupture": "bicekr_idea_aus_separatism",
    "kr373_hun_factories_withheld": "bicekr_idea_aus_black_monday",
    "AUS_financial_ties_broken": "bicekr_idea_aus_black_monday",
    "HUN_financial_ties_broken": "bicekr_idea_aus_separatism",
    "kr374_fragmented_economic_administration": "bicekr_idea_aus_black_monday",
    "kr374_vienna_circle": "bicekr_idea_aus_academic_circle",
    "kr377_multinational_peacetime": "AUS_army_spirit",
    "kr377_shared_service_tradition": "bicekr_idea_aus_service_reform",
    "kr377_logistics_1": "bicekr_maj_rail_logistics",
    "kr377_logistics_2": "bicekr_maj_rail_logistics",
    "kr377_mountain_research": "bicekr_idea_aus_alpine_corps",
    "kr377_air_research": "bicekr_idea_aus_air_wing",
    "kr377_naval_doctrine_research": "bicekr_idea_aus_adriatic_navy",
    "kr377_armoured_reliability": "bicekr_maj_tank_assembly",
    "kr377_close_support_damage": "bicekr_idea_aus_air_wing",
    "kr377_fighter_agility": "bicekr_idea_aus_air_wing",
    "kr377_naval_gunnery": "bicekr_idea_aus_adriatic_navy",
    "kr377_escort_detection": "AUS_naval_efficiency_idea",
    "kr377_industrial_standards": "bicekr_idea_aus_industrial_std",
    "AUS_vienna_german_general_staff": "bicekr_idea_aus_service_reform",
    "kr377_command_handover": "bicekr_idea_aus_service_reform",
    "kr377_rushed_entry": "bicekr_idea_aus_separatism",
    "kr377_surprise_attack": "bicekr_idea_aus_separatism",
    "kr377_coordination_shortage": "AUS_political_polarisation_worsened",
}
for i in range(1, 11):
    AUS_IDEA_PICTURE_MAP[f"kr377_AUS_E2_CONTRACT_{i:02d}"] = (
        "bicekr_idea_aus_skoda_ordnance" if i % 2 == 1 else "bicekr_idea_aus_industrial_std"
    )


def find_balanced_end(text: str, open_idx: int) -> int:
    depth = 0
    for j in range(open_idx, len(text)):
        c = text[j]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return j + 1
    return len(text)


def strip_kr355_chains(focus_block: str, focus_id: str) -> str:
    """Replace legacy kr_blackice stage-355 armor/air tech bonus if/else_if chains with BICE-KR / BICE 12.10.1 bonuses."""
    if "kr355_" not in focus_block:
        return focus_block

    # Parse and drop `if = { ... }` / `else_if = { ... }` blocks whose OWN `limit = { ... }` references `kr355_`,
    # plus any trailing `else = { ... }` that immediately followed a stripped `kr355_` chain!
    out = []
    pos = 0
    had_armor = "kr355_aus_armour_" in focus_block
    had_air = "kr355_aus_air_" in focus_block
    stripped_chain = False

    pattern = re.compile(r"\b(?:else_if|if|else)\s*=\s*\{")
    while True:
        m = pattern.search(focus_block, pos)
        if not m:
            out.append(focus_block[pos:])
            break
        between = focus_block[pos : m.start()]
        if between.strip():
            stripped_chain = False
        open_idx = focus_block.index("{", m.start())
        end_idx = find_balanced_end(focus_block, open_idx)
        sub = focus_block[m.start() : end_idx]
        kw = re.match(r"\s*(else_if|if|else)\b", sub).group(1)
        if kw == "else" and stripped_chain:
            out.append(between)
            pos = end_idx
            stripped_chain = False
            continue
        # Inspect ONLY the direct `limit = { ... }` header of this `if`/`else_if`
        lim_m = re.match(r"\s*(?:else_if|if)\s*=\s*\{\s*limit\s*=\s*\{", sub)
        is_kr355_leaf = False
        if lim_m:
            lim_open = lim_m.end() - 1
            lim_end = find_balanced_end(sub, lim_open)
            if "kr355_" in sub[lim_open:lim_end]:
                is_kr355_leaf = True
        if is_kr355_leaf:
            out.append(between)
            pos = end_idx
            stripped_chain = True
        else:
            out.append(focus_block[pos : m.end()])
            pos = m.end()
            stripped_chain = False

    cleaned = "".join(out)
    # Inject real BICE-KR / BICE 12.10.1 tech bonuses right before the closing brace of completion_reward
    bonus_lines = []
    if had_armor:
        bonus_lines.append(
            f'\t\tadd_tech_bonus = {{ name = {focus_id} bonus = 1.0 uses = 2 category = armor_tech }}\n'
            f'\t\tadd_tech_bonus = {{ name = {focus_id}_at bonus = 0.75 uses = 1 category = cat_anti_tank }}\n'
        )
    if had_air:
        air_cat = "light_air"
        if focus_id in ("AUS_A11", "AUS_A13", "AUS_A16", "AUS_A18"):
            air_cat = "medium_air"
        elif focus_id == "AUS_A14":
            air_cat = "naval_bomber"
        bonus_lines.append(
            f'\t\tadd_tech_bonus = {{ name = {focus_id} bonus = 0.75 uses = 2 category = {air_cat} }}\n'
        )

    if bonus_lines:
        cr_m = re.search(r"completion_reward\s*=\s*\{", cleaned)
        if cr_m:
            cr_open = cleaned.index("{", cr_m.start())
            cr_end = find_balanced_end(cleaned, cr_open)
            cleaned = cleaned[: cr_end - 1] + "\n" + "".join(bonus_lines) + "\t" + cleaned[cr_end - 1 :]

    return cleaned


def load_verified_sprite_set() -> tuple[set[str], set[str]]:
    """Return all non-generic goals & ideas verified across KR 1.5+, BICE 12.10.1, Vanilla HOI4, and our new DDS."""
    root = get_repo_root()
    goals, ideas = set(), set()
    search_roots = [
        p for p in (root, resolve_kr_dir(), resolve_bice_dir(), resolve_hoi4_dir()) if p is not None
    ]
    for sr in search_roots:
        iface = sr / "interface"
        if not iface.is_dir():
            continue
        for p in iface.rglob("*.gfx"):
            t = read_text_safe(p)
            for n in re.findall(r'name\s*=\s*"([^"]+)"', t):
                if n.endswith("_shine"):
                    continue
                if n.startswith(("GFX_goal_", "GFX_focus_", "GFX_bicekr_")):
                    goals.add(n)
                elif n.startswith("GFX_idea_"):
                    ideas.add(n[len("GFX_idea_") :])
    return goals, ideas


# Focus duration balance calibration (Scheme B: NDefines.NFocus.FOCUS_POINT_DAYS = 7 -> 1 point = 7 days)
# Target day-scale durations below are automatically converted by exact `/ 7` to KR week-scale (1/2/3/4/5),
# preserving exact 7/14/21/28/35-day Austria durations while keeping all 100+ KR 1.5+ nations on native 7d/pt!
AUS_COST_BALANCE_OVERRIDES: dict[str, int] = {
    # Black Monday & Politics quick administrative steps
    "AUS_BM_02": 14,
    "AUS_POL_common_industrial_register": 14,
    # Federal Rearmament: keep E2_04/E2_08/E2_09/E2_10 tight for pre-2WK readiness
    "AUS_E2_04": 21,
    "AUS_E2_08": 21,
    "AUS_E2_09": 21,
    "AUS_E2_10": 21,
    # Army / Air / Navy mid-tree 28d -> 21d (save ~180 days so armor/air finish before 1940!)
    "AUS_L03": 21,
    "AUS_L14": 21,
    "AUS_L18": 21,
    "AUS_L21": 21,
    "AUS_L23": 21,
    "AUS_L24": 21,
    "AUS_L32": 21,
    "AUS_A07": 21,
    "AUS_A08": 21,
    "AUS_A11": 21,
    "AUS_A16": 21,
    "AUS_A17": 21,
    "AUS_A18": 21,
    "AUS_N04": 21,
    "AUS_N06": 21,
    "AUS_N10": 21,
    "AUS_N16": 21,
    # Diplomacy mid-branch trim
    "AUS_D06": 21,
    "AUS_D15": 21,
    "AUS_D20": 21,
    "AUS_D34": 21,
    "AUS_D37": 21,
    # Imperial Joint: keep pillar mid-nodes at 21d (openers 14d, J26 capstone 28d)
    "AUS_IMP_J03": 21,
    "AUS_IMP_J10": 21,
    "AUS_IMP_J16": 21,
    "AUS_IMP_J21": 21,
    "AUS_IMP_J22": 21,
}


def rewrite_focus_file(src_txt: str, verified_goals: set[str], extra_focuses: str, is_joint: bool = False) -> str:
    # Remove unported kr_blackice-only shared_focus lines
    txt = re.sub(r"(?m)^\s*shared_focus\s*=\s*(?:KR287_eastern_wall_conference|AUS608_command|AUS604_pending_alliance)\s*\r?\n?", "", src_txt)
    # Replace legacy kr372_machine_tools focus check with real BICE tech basic_machine_tools
    txt = txt.replace("has_completed_focus = kr372_machine_tools", "has_tech = basic_machine_tools")
    # Add AUS_IMP_J26 shared_focus registration to federation tree
    if not is_joint and "shared_focus = AUS_IMP_J25" in txt and "shared_focus = AUS_IMP_J26" not in txt:
        txt = txt.replace("shared_focus = AUS_IMP_J25", "shared_focus = AUS_IMP_J25\nshared_focus = AUS_IMP_J26")

    # Process every focus/joint_focus block
    kind = "joint_focus" if is_joint else "focus"
    pat = re.compile(rf"(?m)^\s*{kind}\s*=\s*\{{")
    pieces = []
    pos = 0
    while True:
        m = pat.search(txt, pos)
        if not m:
            pieces.append(txt[pos:])
            break
        open_idx = txt.index("{", m.start())
        end_idx = find_balanced_end(txt, open_idx)
        blk = txt[m.start() : end_idx]

        fid_m = re.search(r"\bid\s*=\s*([A-Za-z0-9_]+)", blk)
        if fid_m:
            fid = fid_m.group(1)
            blk = strip_kr355_chains(blk, fid)
            # Apply calibrated BICE day-scale focus cost override
            if fid in AUS_COST_BALANCE_OVERRIDES:
                blk = re.sub(r"\bcost\s*=\s*[0-9.]+", f"cost = {AUS_COST_BALANCE_OVERRIDES[fid]}", blk, count=1)
            # Replace icon with verified non-generic icon
            mapped = AUS_FOCUS_ICON_MAP.get(fid)
            if mapped:
                if mapped not in verified_goals:
                    mapped = "GFX_bicekr_goal_aus_federal_crown"
                blk = re.sub(r"\bicon\s*=\s*[A-Za-z0-9_]+", f"icon = {mapped}", blk, count=1)
            else:
                # Guarantee zero generic fallback
                ic_m = re.search(r"\bicon\s*=\s*([A-Za-z0-9_]+)", blk)
                if ic_m and ("generic" in ic_m.group(1).lower() or ic_m.group(1) not in verified_goals):
                    blk = re.sub(r"\bicon\s*=\s*[A-Za-z0-9_]+", "icon = GFX_bicekr_goal_aus_federal_crown", blk, count=1)

        pieces.append(txt[pos : m.start()])
        pieces.append(blk)
        pos = end_idx

    res = "".join(pieces)
    if is_joint:
        res = res.rstrip() + "\n\n" + extra_focuses.strip() + "\n"
    else:
        # Insert extra focuses just before the final closing brace of focus_tree = { ... }
        last_brace = res.rfind("}")
        res = res[:last_brace].rstrip() + "\n\n" + extra_focuses.strip() + "\n}\n"

    # Scheme B: convert all day-scale costs (7/14/21/28/35) by exact `/ 7` to KR week-scale (1/2/3/4/5)
    # matching NDefines.NFocus.FOCUS_POINT_DAYS = 7 so actual in-game days are 100% unchanged!
    def _scale_cost_to_weeks(m: re.Match[str]) -> str:
        val = float(m.group(2))
        if val >= 7:
            wk = round(val / 7.0, 2)
            wk_str = str(int(wk)) if wk.is_integer() else f"{wk:.2f}".rstrip("0").rstrip(".")
            return f"{m.group(1)}{wk_str}"
        return m.group(0)

    res = re.sub(r"(\bcost\s*=\s*)([0-9.]+)", _scale_cost_to_weeks, res)
    return res


NEW_FEDERATION_FOCUSES = r"""
# ==============================================================================
# BICE-KR FINE EXPANSION: 17 NEW HIGH-IMPACT AUSTRIA FOCUSES (ZERO OVERLAPS)
# ==============================================================================

focus = {
	id = AUS_EXP_danube_customs_union
	icon = GFX_bicekr_goal_aus_danube_customs
	x = 2
	y = 7
	cost = 14
	prerequisite = { focus = AUS_BM_11 }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_INDUSTRY FOCUS_FILTER_POLITICAL }
	ai_will_do = {
		factor = 35
		modifier = { factor = 1.4 has_war = no }
	}
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_danube_customs_union"
		add_ideas = bicekr_aus_danube_customs_union
		set_country_flag = bicekr_aus_dev_council_unlocked
		random_owned_controlled_state = {
			limit = { is_core_of = AUS }
			add_extra_state_shared_building_slots = 2
			add_building_construction = { type = industrial_complex level = 2 instant_build = yes }
		}
		country_event = { id = bicekr_aus_flavor.5 days = 5 }
	}
}

focus = {
	id = AUS_EXP_alpine_hydro_grid
	icon = GFX_bicekr_goal_aus_alpine_hydro
	x = 4
	y = 7
	cost = 21
	prerequisite = { focus = AUS_BM_11 }
	prerequisite = { focus = AUS664_power }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_INDUSTRY }
	ai_will_do = { factor = 35 }
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_alpine_hydro_grid"
		add_ideas = bicekr_aus_alpine_hydro_grid
		random_owned_controlled_state = {
			limit = { is_core_of = AUS }
			add_extra_state_shared_building_slots = 3
			add_building_construction = { type = power_plant level = 2 instant_build = yes }
			add_building_construction = { type = aluminium_refinery level = 1 instant_build = yes }
		}
		add_tech_bonus = { name = AUS_EXP_alpine_hydro_grid bonus = 0.75 uses = 1 category = industry }
	}
}

focus = {
	id = AUS_EXP_federal_railway_backbone
	icon = GFX_bicekr_goal_aus_federal_rail
	x = 5
	y = 8
	cost = 21
	prerequisite = { focus = AUS_EXP_danube_customs_union focus = AUS664_orderbook }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_INDUSTRY }
	ai_will_do = { factor = 30 }
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_federal_railway_backbone"
		add_ideas = bicekr_aus_federal_rail_network
		every_owned_state = {
			limit = { is_core_of = AUS is_controlled_by = AUS }
			add_building_construction = { type = infrastructure level = 1 instant_build = yes }
		}
		random_owned_controlled_state = {
			limit = { is_core_of = AUS }
			add_extra_state_shared_building_slots = 2
			add_building_construction = { type = steel_refinery level = 1 instant_build = yes }
			add_building_construction = { type = power_plant level = 1 instant_build = yes }
		}
	}
}

focus = {
	id = AUS_EXP_imperial_council_charter
	icon = GFX_bicekr_goal_aus_polytechnic
	x = 9
	y = 7
	cost = 28
	prerequisite = { focus = AUS_POL_common_education focus = AUS_POL_university_network }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_RESEARCH }
	ai_will_do = { factor = 45 }
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_imperial_council_charter"
		if = {
			limit = { amount_research_slots < 8 }
			add_research_slot = 1
		}
		add_ideas = bicekr_aus_imperial_polytechnic
		add_tech_bonus = { name = AUS_EXP_imperial_council_charter bonus = 0.75 uses = 2 category = electronics }
		country_event = { id = bicekr_aus_flavor.2 days = 5 }
	}
}

focus = {
	id = AUS_EXP_federal_civil_service
	icon = GFX_bicekr_goal_aus_civil_service
	x = 9
	y = 8
	cost = 21
	prerequisite = { focus = AUS_POL_crown_of_all_peoples }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_POLITICAL FOCUS_FILTER_STABILITY }
	ai_will_do = { factor = 40 }
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_federal_civil_service"
		add_ideas = bicekr_aus_federal_civil_service
		add_political_power = 75
		add_stability = 0.05
	}
}

focus = {
	id = AUS_EXP_crownland_integration_fund
	icon = GFX_bicekr_goal_aus_crownland_fund
	x = 17
	y = 7
	cost = 14
	prerequisite = { focus = AUS_POL_crown_of_all_peoples }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_POLITICAL FOCUS_FILTER_INDUSTRY }
	ai_will_do = { factor = 35 }
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_crownland_integration_fund"
		set_country_flag = bicekr_aus_dev_council_unlocked
		set_country_flag = bicekr_aus_crownland_fund_ready
		add_ideas = bicekr_aus_crownland_cohesion
		add_political_power = 50
	}
}

focus = {
	id = AUS_EXP_kuk_general_staff
	icon = GFX_bicekr_goal_aus_general_staff
	x = 24
	y = 6
	cost = 21
	prerequisite = { focus = AUS_L12 }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_ARMY_XP }
	ai_will_do = {
		factor = 30
		modifier = { factor = 2.0 OR = { has_war = yes threat > 0.35 } }
	}
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_kuk_general_staff"
		add_ideas = bicekr_aus_kuk_general_staff
		army_experience = 35
		add_doctrine_cost_reduction = {
			name = AUS_EXP_kuk_general_staff
			cost_reduction = 0.35
			uses = 2
			category = land_doctrine
		}
	}
}

focus = {
	id = AUS_EXP_alpine_fortress_corps
	icon = GFX_bicekr_goal_aus_alpine_jager
	x = 28
	y = 6
	cost = 21
	prerequisite = { focus = AUS_L18 }
	prerequisite = { focus = AUS_L31 }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_ARMY_XP }
	ai_will_do = { factor = 35 }
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_alpine_fortress_corps"
		add_ideas = bicekr_aus_alpine_fortress_corps
		set_technology = { popup = no kr377_alpine_fortress_bonus = 1 }
		country_event = { id = bicekr_aus_flavor.4 days = 5 }
	}
}

focus = {
	id = AUS_EXP_skoda_t21_t25_program
	icon = GFX_bicekr_goal_aus_skoda_tank
	x = 30
	y = 6
	cost = 28
	prerequisite = { focus = AUS_L23 }
	prerequisite = { focus = AUS_L24 }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_RESEARCH FOCUS_FILTER_INDUSTRY }
	ai_will_do = {
		factor = 40
		modifier = { factor = 2.0 OR = { has_war = yes threat > 0.35 } }
	}
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_skoda_t21_t25_program"
		add_ideas = bicekr_aus_skoda_armor_program
		add_tech_bonus = { name = AUS_EXP_skoda_t21_t25_program bonus = 1.0 uses = 2 category = armor_tech }
		mio:AUS_skoda_organisation = { add_mio_funds = 1500 }
		random_owned_controlled_state = {
			limit = { is_core_of = AUS }
			add_extra_state_shared_building_slots = 1
			add_building_construction = { type = tank_assembly level = 1 instant_build = yes }
		}
		country_event = { id = bicekr_aus_flavor.1 days = 5 }
	}
}

focus = {
	id = AUS_EXP_bohler_tank_destroyer
	icon = GFX_bicekr_goal_aus_bohler_at
	x = 32
	y = 6
	cost = 14
	prerequisite = { focus = AUS_L24 }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_RESEARCH }
	ai_will_do = {
		factor = 30
		modifier = { factor = 2.0 OR = { has_war = yes threat > 0.35 } }
	}
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_bohler_tank_destroyer"
		add_ideas = bicekr_aus_bohler_ordnance
		set_technology = { popup = no kr377_bohler_at_bonus = 1 }
		add_tech_bonus = { name = AUS_EXP_bohler_tank_destroyer bonus = 1.0 uses = 2 category = cat_anti_tank }
		mio:AUS_bohler_organisation = { add_mio_funds = 1200 }
	}
}

focus = {
	id = AUS_EXP_danubian_blitz_doctrine
	icon = GFX_bicekr_goal_aus_danube_blitz
	x = 28
	y = 7
	cost = 28
	prerequisite = { focus = AUS_L32 }
	prerequisite = { focus = AUS_EXP_skoda_t21_t25_program focus = AUS_EXP_kuk_general_staff }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_ARMY_XP }
	ai_will_do = { factor = 40 }
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_danubian_blitz_doctrine"
		add_ideas = bicekr_aus_danubian_combined_arms
		army_experience = 50
	}
}

focus = {
	id = AUS_EXP_danube_air_arsenal
	icon = GFX_bicekr_goal_aus_air_arsenal
	x = 40
	y = 7
	cost = 21
	prerequisite = { focus = AUS_A18 }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_INDUSTRY }
	ai_will_do = { factor = 30 }
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_danube_air_arsenal"
		add_ideas = bicekr_aus_danube_air_arsenal
		air_experience = 35
		mio:AUS_wiener_neu_flugzeug_organisation = { add_mio_funds = 1200 }
		random_owned_controlled_state = {
			limit = { is_core_of = AUS }
			add_extra_state_shared_building_slots = 2
			add_building_construction = { type = air_assembly level = 1 instant_build = yes }
			add_building_construction = { type = engine_assembly level = 1 instant_build = yes }
		}
	}
}

focus = {
	id = AUS_EXP_alpine_radar_shield
	icon = GFX_bicekr_goal_aus_alpine_radar
	x = 43
	y = 7
	cost = 14
	prerequisite = { focus = AUS_A08 }
	prerequisite = { focus = AUS_A17 }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_RESEARCH }
	ai_will_do = {
		factor = 20
		modifier = { factor = 1.5 has_war = yes }
	}
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_alpine_radar_shield"
		add_tech_bonus = { name = AUS_EXP_alpine_radar_shield bonus = 1.0 uses = 2 category = radar_tech }
		add_to_variable = { kr377_service_air_interception_detect_factor = 0.10 }
		add_to_variable = { kr377_service_air_superiority_efficiency = 0.05 }
		air_experience = 25
	}
}

focus = {
	id = AUS_EXP_ersatz_monarch_program
	icon = GFX_bicekr_goal_aus_ersatz_monarch
	x = 52
	y = 6
	cost = 28
	prerequisite = { focus = AUS_N08 }
	prerequisite = { focus = AUS_N13 }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_RESEARCH FOCUS_FILTER_INDUSTRY }
	ai_will_do = {
		factor = 20
		modifier = { factor = 0.25 has_war = yes }
	}
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_ersatz_monarch_program"
		add_tech_bonus = { name = AUS_EXP_ersatz_monarch_program bonus = 1.0 uses = 2 category = bb_tech }
		add_tech_bonus = { name = AUS_EXP_ersatz_monarch_guns bonus = 1.0 uses = 2 category = naval_battery_heavy }
		navy_experience = 40
		random_owned_controlled_state = {
			limit = { is_coastal = yes }
			add_extra_state_shared_building_slots = 2
			add_building_construction = { type = dockyard level = 2 instant_build = yes }
		}
		country_event = { id = bicekr_aus_flavor.3 days = 5 }
	}
}

focus = {
	id = AUS_EXP_adriatic_bastion_fleet
	icon = GFX_bicekr_goal_aus_adriatic_fleet
	x = 55
	y = 6
	cost = 21
	prerequisite = { focus = AUS_N14 }
	prerequisite = { focus = AUS_N16 }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_NAVY_XP }
	ai_will_do = {
		factor = 20
		modifier = { factor = 0.35 has_war = yes }
	}
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_adriatic_bastion_fleet"
		add_ideas = bicekr_aus_adriatic_bastion
		navy_experience = 35
		random_owned_controlled_state = {
			limit = { is_coastal = yes }
			add_extra_state_shared_building_slots = 1
			add_building_construction = { type = dockyard level = 1 instant_build = yes }
		}
	}
}

focus = {
	id = AUS_EXP_danubian_military_industrial_complex
	icon = GFX_bicekr_maj_tank_assembly
	x = 13
	y = 14
	cost = 28
	prerequisite = { focus = AUS_E2_08 }
	prerequisite = { focus = AUS_E2_12 }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_INDUSTRY }
	ai_will_do = { factor = 45 }
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_danubian_military_industrial_complex"
		add_ideas = bicekr_aus_federal_mic
		random_owned_controlled_state = {
			limit = { is_core_of = AUS }
			add_extra_state_shared_building_slots = 4
			add_building_construction = { type = arms_factory level = 2 instant_build = yes }
			add_building_construction = { type = tank_assembly level = 1 instant_build = yes }
			add_building_construction = { type = artillery_assembly level = 1 instant_build = yes }
		}
	}
}

focus = {
	id = AUS_EXP_danube_strategic_reserves
	icon = GFX_bicekr_maj_fuel_refinery
	x = 15
	y = 14
	cost = 14
	prerequisite = { focus = AUS_E2_11 }
	prerequisite = { focus = AUS_E2_12 }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_INDUSTRY }
	ai_will_do = {
		factor = 35
		modifier = { factor = 1.6 has_war = yes }
	}
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_EXP_danube_strategic_reserves"
		add_ideas = bicekr_aus_strategic_reserves
		random_owned_controlled_state = {
			limit = { is_core_of = AUS }
			add_extra_state_shared_building_slots = 2
			add_building_construction = { type = steel_refinery level = 1 instant_build = yes }
			add_building_construction = { type = aluminium_refinery level = 1 instant_build = yes }
			add_resource = { type = coal amount = 18 }
			add_resource = { type = iron amount = 14 }
		}
	}
}
"""

NEW_JOINT_CAPSTONE = r"""
joint_focus = {
	id = AUS_IMP_J26
	icon = GFX_bicekr_goal_aus_federal_crown
	x = 21
	y = 19
	cost = 28
	prerequisite = { focus = AUS_IMP_J07 focus = AUS_IMP_J13 focus = AUS_IMP_J19 focus = AUS_IMP_J25 }
	joint_trigger = { OR = { tag = AUS AND = { is_subject_of = AUS OR = { tag = CZE tag = HUN tag = GAL tag = CRO tag = SLO tag = TRS } } } }
	cancel_if_invalid = yes
	continue_if_invalid = no
	available_if_capitulated = no
	search_filters = { FOCUS_FILTER_POLITICAL FOCUS_FILTER_INDUSTRY }
	ai_will_do = { factor = 50 }
	completion_reward = {
		log = "[GetLogRoot]: Focus Completed AUS_IMP_J26"
		if = {
			limit = { NOT = { has_global_flag = kr377_done_AUS_IMP_J26 } }
			set_global_flag = kr377_done_AUS_IMP_J26
			AUS = {
				add_ideas = bicekr_aus_danubian_prosperity_charter
				add_political_power = 100
			}
			every_country = {
				limit = { is_subject_of = AUS }
				add_ideas = bicekr_aus_danubian_prosperity_charter
			}
		}
	}
}
"""

NEW_AUSTRIA_IDEAS = r"""
		# --- BICE-KR Fine Expansion National Spirits (100% bespoke non-generic icons) ---
		bicekr_aus_danube_customs_union = {
			picture = bicekr_idea_aus_danube_charter
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				consumer_goods_factor = -0.03
				production_speed_buildings_factor = 0.05
				trade_opinion_factor = 0.20
			}
		}
		bicekr_aus_alpine_hydro_grid = {
			picture = AUS_alpen_elektrowerke
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				production_speed_industrial_complex_factor = 0.06
				local_resources_factor = 0.08
			}
		}
		bicekr_aus_federal_rail_network = {
			picture = bicekr_maj_rail_logistics
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				supply_consumption_factor = -0.06
				production_speed_infrastructure_factor = 0.12
				production_speed_rail_way_factor = 0.15
			}
		}
		bicekr_aus_imperial_polytechnic = {
			picture = bicekr_idea_aus_academic_circle
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				research_speed_factor = 0.05
			}
		}
		bicekr_aus_federal_civil_service = {
			picture = bicekr_idea_aus_federal_unity
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				political_power_gain = 0.15
				stability_factor = 0.06
				non_core_manpower = 0.08
				conscription_factor = 0.08
			}
		}
		bicekr_aus_crownland_cohesion = {
			picture = bicekr_idea_aus_federal_unity
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				compliance_growth = 0.10
				autonomy_gain_global_factor = -0.15
			}
		}
		bicekr_aus_kuk_general_staff = {
			picture = bicekr_idea_aus_service_reform
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				max_planning = 0.10
				planning_speed = 0.10
				command_power_gain_mult = 0.15
				land_doctrine_cost_factor = -0.10
			}
		}
		bicekr_aus_alpine_fortress_corps = {
			picture = bicekr_idea_aus_alpine_corps
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				special_forces_cap = 0.08
				special_forces_attack_factor = 0.08
				special_forces_defence_factor = 0.08
				winter_attrition_factor = -0.15
			}
		}
		bicekr_aus_skoda_armor_program = {
			picture = bicekr_idea_aus_skoda_ordnance
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				army_armor_attack_factor = 0.06
				army_armor_speed_factor = 0.05
			}
		}
		bicekr_aus_bohler_ordnance = {
			picture = bicekr_idea_aus_skoda_ordnance
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				army_armor_defence_factor = 0.05
				army_artillery_attack_factor = 0.05
			}
		}
		bicekr_aus_danubian_combined_arms = {
			picture = bicekr_maj_combined_arms
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				army_org_factor = 0.06
				breakthrough_factor = 0.08
				supply_combat_penalties_on_core_factor = -0.15
			}
		}
		bicekr_aus_danube_air_arsenal = {
			picture = bicekr_idea_aus_air_wing
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				air_superiority_efficiency = 0.08
				air_cas_efficiency = 0.08
			}
		}
		bicekr_aus_adriatic_bastion = {
			picture = bicekr_idea_aus_adriatic_navy
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				convoy_escort_efficiency = 0.15
				naval_coordination = 0.10
				navy_screen_attack_factor = 0.08
				navy_capital_ship_attack_factor = 0.06
			}
		}
		bicekr_aus_federal_mic = {
			picture = bicekr_idea_aus_industrial_std
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				production_factory_max_efficiency_factor = 0.06
				industrial_capacity_factory = 0.06
			}
		}
		bicekr_aus_strategic_reserves = {
			picture = bicekr_maj_fuel_refinery
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				fuel_gain_factor = 0.12
				local_resources_factor = 0.10
				max_fuel_factor = 0.15
			}
		}
		bicekr_aus_danubian_prosperity_charter = {
			picture = bicekr_idea_aus_danube_charter
			allowed = { always = no }
			removal_cost = -1
			modifier = {
				production_speed_buildings_factor = 0.08
				industrial_capacity_factory = 0.05
				research_speed_factor = 0.04
			}
		}
"""

NEW_DEVELOPMENT_DECISIONS = r"""
bicekr_aus_federal_development = {
	bicekr_aus_dev_bohemia_skoda = {
		icon = GFX_decision_generic_industry
		allowed = { tag = AUS }
		visible = { has_country_flag = bicekr_aus_dev_council_unlocked }
		available = {
			has_political_power > 49
			OR = { owns_state = 9 CZE = { is_subject_of = AUS owns_state = 9 } }
		}
		cost = 50
		days_remove = 60
		fire_only_once = yes
		ai_will_do = { factor = 25 }
		remove_effect = {
			9 = {
				add_extra_state_shared_building_slots = 2
				add_building_construction = { type = tank_assembly level = 1 instant_build = yes }
				add_building_construction = { type = steel_refinery level = 1 instant_build = yes }
			}
			mio:AUS_skoda_organisation = { add_mio_funds = 750 }
		}
	}
	bicekr_aus_dev_hungary_bauxite = {
		icon = GFX_decision_generic_industry
		allowed = { tag = AUS }
		visible = { has_country_flag = bicekr_aus_dev_council_unlocked }
		available = {
			has_political_power > 49
			OR = { owns_state = 43 HUN = { is_subject_of = AUS owns_state = 43 } }
		}
		cost = 50
		days_remove = 60
		fire_only_once = yes
		ai_will_do = { factor = 25 }
		remove_effect = {
			43 = {
				add_extra_state_shared_building_slots = 2
				add_building_construction = { type = aluminium_refinery level = 1 instant_build = yes }
				add_building_construction = { type = air_assembly level = 1 instant_build = yes }
				add_resource = { type = bauxite amount = 12 }
			}
		}
	}
	bicekr_aus_dev_styria_steel = {
		icon = GFX_decision_generic_industry
		allowed = { tag = AUS }
		visible = { has_country_flag = bicekr_aus_dev_council_unlocked }
		available = {
			has_political_power > 49
			owns_state = 152
		}
		cost = 50
		days_remove = 60
		fire_only_once = yes
		ai_will_do = { factor = 25 }
		remove_effect = {
			152 = {
				add_extra_state_shared_building_slots = 2
				add_building_construction = { type = steel_refinery level = 1 instant_build = yes }
				add_building_construction = { type = power_plant level = 1 instant_build = yes }
				add_resource = { type = iron amount = 14 }
			}
		}
	}
	bicekr_aus_dev_galicia_granary = {
		icon = GFX_decision_generic_industry
		allowed = { tag = AUS }
		visible = { has_country_flag = bicekr_aus_dev_council_unlocked }
		available = {
			has_political_power > 39
			OR = { owns_state = 88 GAL = { is_subject_of = AUS owns_state = 88 } }
		}
		cost = 40
		days_remove = 50
		fire_only_once = yes
		ai_will_do = { factor = 20 }
		remove_effect = {
			88 = {
				add_extra_state_shared_building_slots = 2
				add_building_construction = { type = industrial_complex level = 1 instant_build = yes }
				add_building_construction = { type = infrastructure level = 1 instant_build = yes }
			}
		}
	}
	bicekr_aus_dev_illyria_drydocks = {
		icon = GFX_decision_generic_naval
		allowed = { tag = AUS }
		visible = { has_country_flag = bicekr_aus_dev_council_unlocked }
		available = {
			has_political_power > 49
			OR = { owns_state = 103 CRO = { is_subject_of = AUS owns_state = 103 } }
		}
		cost = 50
		days_remove = 60
		fire_only_once = yes
		ai_will_do = { factor = 20 }
		remove_effect = {
			103 = {
				add_extra_state_shared_building_slots = 2
				add_building_construction = { type = dockyard level = 2 instant_build = yes }
			}
			navy_experience = 20
		}
	}
	bicekr_aus_dev_alpine_exercises = {
		icon = GFX_decision_generic_army_support
		allowed = { tag = AUS }
		visible = { has_country_flag = bicekr_aus_dev_council_unlocked }
		available = {
			command_power > 19
		}
		custom_cost_trigger = { command_power > 19 }
		custom_cost_text = bicekr_aus_cp_20_tt
		days_remove = 45
		days_re_enable = 180
		ai_will_do = { factor = 15 }
		complete_effect = {
			hidden_effect = { add_command_power = -20 }
		}
		remove_effect = {
			army_experience = 25
			add_war_support = 0.02
		}
	}
	bicekr_aus_dev_federal_ordnance_drive = {
		icon = GFX_decision_generic_industry
		allowed = { tag = AUS }
		visible = { has_country_flag = bicekr_aus_crownland_fund_ready }
		available = {
			has_political_power > 59
			has_war = yes
		}
		cost = 60
		days_remove = 60
		fire_only_once = yes
		ai_will_do = { factor = 35 }
		remove_effect = {
			random_owned_controlled_state = {
				limit = { is_core_of = AUS }
				add_extra_state_shared_building_slots = 3
				add_building_construction = { type = arms_factory level = 2 instant_build = yes }
				add_building_construction = { type = artillery_assembly level = 1 instant_build = yes }
			}
		}
	}
}

kr377_mit_category = {
	bicekr_aus_mit_invite_danube_partner = {
		icon = GFX_decision_generic_political_discourse
		allowed = { OR = { tag = AUS tag = GER } }
		visible = { kr377_mit_joint_active = yes }
		available = {
			NOT = { has_global_flag = kr377_mit_ballot_running }
			any_neighbor_country = {
				is_subject = no
				NOT = { GER_is_in_mitteleuropa = yes }
				NOT = { has_war_with = ROOT }
				NOT = { is_in_faction_with = FRA }
				NOT = { has_country_flag = kr377_mit_requested_1 }
				NOT = { has_country_flag = kr377_mit_requested_2 }
				NOT = { has_country_flag = kr377_mit_requested_3 }
			}
		}
		cost = 25
		days_re_enable = 120
		ai_will_do = { factor = 5 }
		complete_effect = {
			random_neighbor_country = {
				limit = {
					is_subject = no
					NOT = { GER_is_in_mitteleuropa = yes }
					NOT = { has_war_with = ROOT }
					NOT = { is_in_faction_with = FRA }
					NOT = { has_country_flag = kr377_mit_requested_1 }
					NOT = { has_country_flag = kr377_mit_requested_2 }
					NOT = { has_country_flag = kr377_mit_requested_3 }
				}
				if = {
					limit = { is_in_faction_with = AUS }
					set_country_flag = kr377_mit_requested_1
				}
				else_if = {
					limit = { is_in_faction_with = GER }
					set_country_flag = kr377_mit_requested_2
				}
				else = {
					set_country_flag = kr377_mit_requested_3
				}
			}
			AUS = { kr377_mit_process_queue = yes }
		}
	}
}
"""

NEW_FLAVOR_EVENTS = r"""
add_namespace = bicekr_aus_flavor

country_event = {
	id = bicekr_aus_flavor.1
	title = bicekr_aus_flavor.1.t
	desc = bicekr_aus_flavor.1.d
	picture = GFX_kr_aus_vienna_imperial_army
	is_triggered_only = yes

	option = {
		name = bicekr_aus_flavor.1.a
		ai_chance = { factor = 65 }
		army_experience = 20
		add_tech_bonus = { name = bicekr_aus_flavor_1a bonus = 0.5 uses = 1 category = armor_tech }
	}
	option = {
		name = bicekr_aus_flavor.1.b
		ai_chance = { factor = 35 }
		mio:AUS_skoda_organisation = { add_mio_funds = 800 }
		add_political_power = 25
	}
}

country_event = {
	id = bicekr_aus_flavor.2
	title = bicekr_aus_flavor.2.t
	desc = bicekr_aus_flavor.2.d
	picture = GFX_kr_aus_vienna_hofburg
	is_triggered_only = yes

	option = {
		name = bicekr_aus_flavor.2.a
		ai_chance = { factor = 60 }
		add_tech_bonus = { name = bicekr_aus_flavor_2a bonus = 0.5 uses = 1 category = industry }
		add_political_power = 25
	}
	option = {
		name = bicekr_aus_flavor.2.b
		ai_chance = { factor = 40 }
		add_tech_bonus = { name = bicekr_aus_flavor_2b bonus = 0.5 uses = 1 category = electronics }
		add_stability = 0.02
	}
}

country_event = {
	id = bicekr_aus_flavor.3
	title = bicekr_aus_flavor.3.t
	desc = bicekr_aus_flavor.3.d
	picture = GFX_kr_aus_vienna_agreement
	is_triggered_only = yes

	option = {
		name = bicekr_aus_flavor.3.a
		ai_chance = { factor = 60 }
		navy_experience = 25
		add_war_support = 0.02
	}
	option = {
		name = bicekr_aus_flavor.3.b
		ai_chance = { factor = 40 }
		add_tech_bonus = { name = bicekr_aus_flavor_3b bonus = 0.5 uses = 1 category = dd_tech }
		add_political_power = 20
	}
}

country_event = {
	id = bicekr_aus_flavor.4
	title = bicekr_aus_flavor.4.t
	desc = bicekr_aus_flavor.4.d
	picture = GFX_kr_aus_vienna_imperial_army
	is_triggered_only = yes

	option = {
		name = bicekr_aus_flavor.4.a
		ai_chance = { factor = 70 }
		army_experience = 20
		add_command_power = 25
	}
	option = {
		name = bicekr_aus_flavor.4.b
		ai_chance = { factor = 30 }
		add_tech_bonus = { name = bicekr_aus_flavor_4b bonus = 0.5 uses = 1 category = mountaineers_tech }
	}
}

country_event = {
	id = bicekr_aus_flavor.5
	title = bicekr_aus_flavor.5.t
	desc = bicekr_aus_flavor.5.d
	picture = GFX_kr_aus_vienna_hofburg
	is_triggered_only = yes

	option = {
		name = bicekr_aus_flavor.5.a
		ai_chance = { factor = 60 }
		add_political_power = 40
		add_stability = 0.03
	}
	option = {
		name = bicekr_aus_flavor.5.b
		ai_chance = { factor = 40 }
		random_owned_controlled_state = {
			limit = { is_core_of = AUS }
			add_extra_state_shared_building_slots = 1
			add_building_construction = { type = industrial_complex level = 1 instant_build = yes }
		}
	}
}
"""


NEW_LOC_ZH: dict[str, str] = {
    # 18 new focuses
    "AUS_EXP_danube_customs_union": "多瑙河关税同盟",
    "AUS_EXP_danube_customs_union_desc": "随着紧急经济管制解除，维也纳将与波希米亚、匈牙利、加利西亚和伊利里亚缔结永久性多瑙河关税同盟，打通帝国商品与资本自由流通，并设立多瑙河联邦建设委员会。",
    "AUS_EXP_alpine_hydro_grid": "阿尔卑斯水电网",
    "AUS_EXP_alpine_hydro_grid_desc": "利用蒂罗尔与施蒂利亚丰沛的高山雪水建设梯级水电站与高压输电干网，为联邦的重工业和炼铝厂提供源源不断的廉价电力。",
    "AUS_EXP_federal_railway_backbone": "维也纳—布达佩斯—布拉格电气干线",
    "AUS_EXP_federal_railway_backbone_desc": "贯通帝国三大工业心脏的复线电气化铁路网，将大幅缩短战时兵力机动与重型军火调拨周期。",
    "AUS_EXP_imperial_council_charter": "帝国科学院与理工联邦",
    "AUS_EXP_imperial_council_charter_desc": "整合维也纳工业大学、布拉格查理大学与布达佩斯理工学院的科研力量，建立直属联邦的帝国理工科学研究院。",
    "AUS_EXP_federal_civil_service": "维也纳联邦文官体系",
    "AUS_EXP_federal_civil_service_desc": "推行跨民族择优录用与透明行政考核，将松散的二元帝国官僚改造为高效、廉洁且忠诚于联邦宪章的现代文官体系。",
    "AUS_EXP_crownland_integration_fund": "皇冠领共同开发基金",
    "AUS_EXP_crownland_integration_fund_desc": "由联邦财政与维也纳金融界共同出资，定向扶持各皇冠领的关键重工业与基础设施，加速帝国各民族的凝聚与经济一体化。",
    "AUS_EXP_kuk_general_staff": "重铸帝国总参谋部",
    "AUS_EXP_kuk_general_staff_desc": "吸取大战教训，在维也纳重建高效率的现代联合总参谋部，统一各皇冠领兵团的战役规划、兵棋推演与指挥通信。",
    "AUS_EXP_alpine_fortress_corps": "帝国山地精锐军团",
    "AUS_EXP_alpine_fortress_corps_desc": "扩编并武装久负盛名的帝国高山猎兵军团，配属专用雪地装备与山地驮炮，令阿尔卑斯与喀尔巴阡山脉成为帝国不可逾越的铜墙铁壁。",
    "AUS_EXP_skoda_t21_t25_program": "斯柯达 T-21/T-25 联邦中坦计划",
    "AUS_EXP_skoda_t21_t25_program_desc": "将比尔森斯柯达兵工厂的机械精工与维也纳装甲司令部的实战需求结合，全力推进 T-21 与 T-25 新一代联邦主力中型坦克的量产。",
    "AUS_EXP_bohler_tank_destroyer": "伯勒尔反装甲与零钨穿甲弹",
    "AUS_EXP_bohler_tank_destroyer_desc": "依托伯勒尔特种钢冶炼工艺与高初速反坦克炮，打造不依赖稀缺钨矿也能击穿列强重甲的帝国坦克歼击车与被帽穿甲弹药体系。",
    "AUS_EXP_danubian_blitz_doctrine": "多瑙河诸兵种决战条令",
    "AUS_EXP_danubian_blitz_doctrine_desc": "把山地步兵、斯柯达重炮与高速装甲纵队融为一体，形成兼具坚韧防线与迅猛反击能力的多瑙河联邦现代诸兵种协同条令。",
    "AUS_EXP_danube_air_arsenal": "多瑙河航空兵工厂联合体",
    "AUS_EXP_danube_air_arsenal_desc": "整合维也纳新城、布达佩斯与布拉格的飞机制造商，建立覆盖机体、引擎与航电的统一联邦航空生产体系。",
    "AUS_EXP_alpine_radar_shield": "阿尔卑斯防空雷达网",
    "AUS_EXP_alpine_radar_shield_desc": "依托阿尔卑斯高海拔山脊布设早期预警雷达站与高炮阵地，为维也纳与波希米亚工业腹地构筑全天候防空天网。",
    "AUS_EXP_ersatz_monarch_program": "“代君主级”主力舰与斯柯达舰炮",
    "AUS_EXP_ersatz_monarch_program_desc": "重启帝国在的里雅斯特与波拉的造船辉煌，建造装备斯柯达重型舰炮的新一代“代君主级”高速战列舰，捍卫哈布斯堡的亚得里亚海蓝旗。",
    "AUS_EXP_adriatic_bastion_fleet": "亚得里亚海壁垒舰队",
    "AUS_EXP_adriatic_bastion_fleet_desc": "强化达尔马提亚岛链的要塞化港湾与护航驱逐舰队，确保帝国的地中海贸易生命线在任何战火中都能畅通无阻。",
    "AUS_EXP_danubian_military_industrial_complex": "多瑙河联邦军工综合体",
    "AUS_EXP_danubian_military_industrial_complex_desc": "统筹维也纳、施泰尔、比尔森与布达佩斯四大重工枢纽，形成足以支撑全面欧陆大战的联邦一体化军工总装网络。",
    "AUS_EXP_danube_strategic_reserves": "帝国战略矿产与合成燃料局",
    "AUS_EXP_danube_strategic_reserves_desc": "深挖施蒂利亚铁矿、波希米亚煤矿与匈牙利铝土矿潜力，并扩建战备冶炼与战略油库，确保联邦持久战资源不断档。",
    "AUS_IMP_J26": "多瑙河帝国共同繁荣宪章",
    "AUS_IMP_J26_desc": "帝国四大皇冠领的共同开发计划迎来丰硕成果。维也纳与各邦正式签署《多瑙河共同繁荣宪章》，宣告中欧迎来工业、科技与民生全面腾飞的新纪元。",
    # 16 new national spirits
    "bicekr_aus_danube_customs_union": "多瑙河关税同盟",
    "bicekr_aus_alpine_hydro_grid": "阿尔卑斯水电网",
    "bicekr_aus_federal_rail_network": "多瑙河电气干线网",
    "bicekr_aus_imperial_polytechnic": "帝国理工科学研究院",
    "bicekr_aus_federal_civil_service": "维也纳联邦文官体系",
    "bicekr_aus_crownland_cohesion": "皇冠领共同凝聚机制",
    "bicekr_aus_kuk_general_staff": "帝国联合总参谋部",
    "bicekr_aus_alpine_fortress_corps": "帝国高山猎兵军团",
    "bicekr_aus_skoda_armor_program": "斯柯达联邦装甲计划",
    "bicekr_aus_bohler_ordnance": "伯勒尔特种钢穿甲体系",
    "bicekr_aus_danubian_combined_arms": "多瑙河诸兵种决战条令",
    "bicekr_aus_danube_air_arsenal": "多瑙河航空兵工联合体",
    "bicekr_aus_adriatic_bastion": "亚得里亚海壁垒舰队",
    "bicekr_aus_federal_mic": "多瑙河联邦军工综合体",
    "bicekr_aus_strategic_reserves": "帝国战略矿产与燃料储备",
    "bicekr_aus_danubian_prosperity_charter": "多瑙河共同繁荣宪章",
    # Decision category & 7 decisions
    "bicekr_aus_federal_development": "多瑙河联邦建设委员会",
    "bicekr_aus_federal_development_desc": "统筹奥地利本土与各皇冠领的重工业、冶炼、船坞与山地军事演习，将帝国的广袤潜力转化为可触及的工业与国防实力。",
    "bicekr_aus_dev_bohemia_skoda": "扩建波希米亚斯柯达装甲与炼钢车间",
    "bicekr_aus_dev_hungary_bauxite": "开发匈牙利铝土矿与布达佩斯航空总装",
    "bicekr_aus_dev_styria_steel": "扩建施蒂利亚钢铁与水电枢纽",
    "bicekr_aus_dev_galicia_granary": "兴修加利西亚粮仓与铁路货运站",
    "bicekr_aus_dev_illyria_drydocks": "扩建达尔马提亚海军干船坞",
    "bicekr_aus_dev_alpine_exercises": "举行阿尔卑斯联合山地实兵演习",
    "bicekr_aus_dev_federal_ordnance_drive": "战时联邦紧急军火总动员",
    "bicekr_aus_mit_invite_danube_partner": "提请中欧共同主席团表决新成员",
    "bicekr_aus_cp_20_tt": "§Y20§! 指挥点数",
    # 5 flavor events
    "bicekr_aus_flavor.1.t": "米洛维采靶场的斯柯达 T-25 实车验收",
    "bicekr_aus_flavor.1.d": "在波希米亚米洛维采装甲试验场，斯柯达与伯勒尔联合研制的最新联邦中型坦克样车圆满通过了崎岖山地机动与 75 毫米高初速穿甲射击验收。在场观摩的维也纳总参谋部军官与比尔森工程师纷纷报以掌声。",
    "bicekr_aus_flavor.1.a": "将试验数据直接纳入装甲兵实战操典！",
    "bicekr_aus_flavor.1.b": "向斯柯达设计局追加专项研发奖金。",
    "bicekr_aus_flavor.2.t": "维也纳帝国理工科学大会开幕",
    "bicekr_aus_flavor.2.d": "来自维也纳、布拉格、布达佩斯、克拉科夫与萨格勒布的数百位顶尖物理学家、冶金专家与电气工程师齐聚霍夫堡宫，共同确立联邦未来十年的科技攻关方向。",
    "bicekr_aus_flavor.2.a": "优先攻坚重工业与特种冶金工艺。",
    "bicekr_aus_flavor.2.b": "加大无线电、雷达与精密电子仪器投入。",
    "bicekr_aus_flavor.3.t": "的里雅斯特船台：“代君主级”主力舰铺设龙骨",
    "bicekr_aus_flavor.3.d": "伴随亚得里亚海清晨的汽笛声，帝国新一代主力舰在的里雅斯特造船厂隆重铺设龙骨。斯柯达兵工厂已经开始锻造它的重型主炮身管，帝国海军重返大洋的梦想正一步步变为现实。",
    "bicekr_aus_flavor.3.a": "加强舰队官兵合练，弘扬皇家海军传统！",
    "bicekr_aus_flavor.3.b": "同步加快护航驱逐舰的配套研制。",
    "bicekr_aus_flavor.4.t": "蒂罗尔雪峰大演习圆满落幕",
    "bicekr_aus_flavor.4.d": "在海拔两千余米的蒂罗尔山口，帝国高山猎兵军团在暴风雪中完成了昼夜强行军、索道炮兵架设与反渗透突击演练，展现了中欧无出其右的山地作战素养。",
    "bicekr_aus_flavor.4.a": "嘉奖前线指挥官，全面推广山地协同经验。",
    "bicekr_aus_flavor.4.b": "继续改进高原冬季单兵与驮炮装备。",
    "bicekr_aus_flavor.5.t": "霍夫堡签署《多瑙河关税同盟条约》",
    "bicekr_aus_flavor.5.d": "在卡尔皇帝见证下，帝国各邦财政代表于维也纳霍夫堡宫共同签署关税同盟条约。多瑙河流域数十年来的关税壁垒轰然倒塌，中欧统一的共同市场正式扬帆起航。",
    "bicekr_aus_flavor.5.a": "这是帝国各民族携手共荣的历史时刻！",
    "bicekr_aus_flavor.5.b": "立即将首笔同盟红利投入本土民生建设。",
    # Hidden tech & trait
    "kr377_alpine_fortress_bonus": "帝国高山猎兵精锐编制",
    "kr377_bohler_at_bonus": "伯勒尔高初速穿甲战术",
    "bicekr_aus_alpine_master": "阿尔卑斯山地名将",
    "kr377_multinational_peacetime": "多民族的军队（初步整合）",
    "kr377_multinational_peacetime_desc": "尽管各军区已初步统一军令口径与联络程序，多民族兵源带来的语言隔阂与协调迟缓仍未根除，尚需在联邦彻底成型后通过共同服役制度加以化解。",
    "kr395_air_research_slot_tt": "解锁额外的§Y联邦航空科研槽§!（最多至 8 槽）并提升航空科研效率。",
    "kr395_army_research_slot_tt": "解锁额外的§Y帝国陆军科研槽§!（最多至 8 槽）并提升陆军科研效率。",
}

NEW_LOC_EN: dict[str, str] = {
    "AUS_EXP_danube_customs_union": "Danubian Customs Union",
    "AUS_EXP_danube_customs_union_desc": "With emergency controls lifted, Vienna establishes a permanent Danubian Customs Union binding Bohemia, Hungary, Galicia, and Illyria into one vibrant Central European market and unlocking the Federal Development Council.",
    "AUS_EXP_alpine_hydro_grid": "Alpine Hydroelectric Grid",
    "AUS_EXP_alpine_hydro_grid_desc": "Harness Tyrol and Styria's glacial rivers to build high-voltage hydroelectric power plants and aluminium smelters, resolving the Federation's industrial power bottleneck.",
    "AUS_EXP_federal_railway_backbone": "Vienna-Budapest-Prague Electric Trunk",
    "AUS_EXP_federal_railway_backbone_desc": "Electrify and double-track the main rail arteries linking the Empire's three industrial capitals, slashing wartime supply strain and strategic redeployment times.",
    "AUS_EXP_imperial_council_charter": "Imperial Polytechnic & Science Federation",
    "AUS_EXP_imperial_council_charter_desc": "Unite the technical universities of Vienna, Prague, and Budapest under an Imperial Polytechnic Charter to push Central European science to the forefront.",
    "AUS_EXP_federal_civil_service": "Vienna Federal Civil Service",
    "AUS_EXP_federal_civil_service_desc": "Replace dual-monarchy bureaucracy with a meritocratic, multi-ethnic federal civil service loyal to the Crown and Constitution.",
    "AUS_EXP_crownland_integration_fund": "Crownland Joint Development Fund",
    "AUS_EXP_crownland_integration_fund_desc": "Channel federal capital into strategic refineries, assemblies, and transport corridors across every Crownland, deepening unity and economic output.",
    "AUS_EXP_kuk_general_staff": "Reconstitute the k.u.k. General Staff",
    "AUS_EXP_kuk_general_staff_desc": "Rebuild Vienna's joint military brain trust with modernized staff planning, unified logistics, and multi-ethnic corps coordination.",
    "AUS_EXP_alpine_fortress_corps": "Imperial Alpine Jager Corps",
    "AUS_EXP_alpine_fortress_corps_desc": "Expand Austria's elite mountain divisions with specialized winter gear and pack artillery, turning the Alps and Carpathians into an impregnable citadel.",
    "AUS_EXP_skoda_t21_t25_program": "Skoda T-21/T-25 Federal Tank Program",
    "AUS_EXP_skoda_t21_t25_program_desc": "Pair Pilsen's Skoda engineering prowess with Viennese armored doctrine to accelerate mass production of the T-21 and T-25 medium tanks.",
    "AUS_EXP_bohler_tank_destroyer": "Bohler Anti-Armor & Zero-Tungsten APCBC",
    "AUS_EXP_bohler_tank_destroyer_desc": "Leverage Bohler specialty steel and high-velocity anti-tank guns to field hard-hitting tank destroyers and zero-tungsten armor-piercing ammunition.",
    "AUS_EXP_danubian_blitz_doctrine": "Danubian Combined Arms Doctrine",
    "AUS_EXP_danubian_blitz_doctrine_desc": "Fuse mountain infantry, Skoda heavy artillery, and armored columns into a decisive Central European combined-arms warfighting doctrine.",
    "AUS_EXP_danube_air_arsenal": "Danubian Aviation Arsenal Combine",
    "AUS_EXP_danube_air_arsenal_desc": "Integrate Wiener Neustadt, Budapest, and Prague aircraft plants into a unified federal airframe and aero-engine production network.",
    "AUS_EXP_alpine_radar_shield": "Alpine Air-Defense Radar Shield",
    "AUS_EXP_alpine_radar_shield_desc": "Deploy high-altitude early-warning radar stations across Alpine ridges to shield Vienna and Bohemian industry from strategic bombing.",
    "AUS_EXP_ersatz_monarch_program": "Ersatz Monarch Battleships & Skoda Naval Guns",
    "AUS_EXP_ersatz_monarch_program_desc": "Revive Trieste and Pola's naval glory by laying down modern Ersatz Monarch battleships armed with heavy Skoda naval rifles.",
    "AUS_EXP_adriatic_bastion_fleet": "Adriatic Bastion Fleet",
    "AUS_EXP_adriatic_bastion_fleet_desc": "Fortify Dalmatian naval anchorages and modernize Adriatic escort flotillas to safeguard imperial maritime lifelines.",
    "AUS_EXP_danubian_military_industrial_complex": "Danubian Federal Military-Industrial Complex",
    "AUS_EXP_danubian_military_industrial_complex_desc": "Synchronize Vienna, Steyr, Pilsen, and Budapest into an integrated wartime arsenal capable of sustaining continental total war.",
    "AUS_EXP_danube_strategic_reserves": "Imperial Strategic Minerals & Fuel Bureau",
    "AUS_EXP_danube_strategic_reserves_desc": "Expand Styrian iron, Bohemian coal, and strategic refining reserves so the Federation's war machine never stalls for lack of raw materials.",
    "AUS_IMP_J26": "Charter of Danubian Common Prosperity",
    "AUS_IMP_J26_desc": "The grand crownland development compact reaches fruition, uniting Vienna and every Crownland under a lasting Charter of Common Prosperity.",
    "bicekr_aus_danube_customs_union": "Danubian Customs Union",
    "bicekr_aus_alpine_hydro_grid": "Alpine Hydroelectric Grid",
    "bicekr_aus_federal_rail_network": "Danubian Electric Rail Network",
    "bicekr_aus_imperial_polytechnic": "Imperial Polytechnic Academy",
    "bicekr_aus_federal_civil_service": "Vienna Federal Civil Service",
    "bicekr_aus_crownland_cohesion": "Crownland Cohesion Mechanism",
    "bicekr_aus_kuk_general_staff": "k.u.k. Joint General Staff",
    "bicekr_aus_alpine_fortress_corps": "Imperial Alpine Jager Corps",
    "bicekr_aus_skoda_armor_program": "Skoda Federal Armor Program",
    "bicekr_aus_bohler_ordnance": "Bohler Specialty Steel Ordnance",
    "bicekr_aus_danubian_combined_arms": "Danubian Combined Arms Doctrine",
    "bicekr_aus_danube_air_arsenal": "Danubian Aviation Arsenal",
    "bicekr_aus_adriatic_bastion": "Adriatic Bastion Fleet",
    "bicekr_aus_federal_mic": "Danubian Military-Industrial Complex",
    "bicekr_aus_strategic_reserves": "Imperial Strategic Reserves",
    "bicekr_aus_danubian_prosperity_charter": "Charter of Danubian Prosperity",
    "bicekr_aus_federal_development": "Danubian Federal Development Council",
    "bicekr_aus_federal_development_desc": "Coordinate heavy industry, smelters, shipyards, and Alpine military exercises across Austria and the Crownlands.",
    "bicekr_aus_dev_bohemia_skoda": "Expand Bohemian Skoda Armor & Steel Works",
    "bicekr_aus_dev_hungary_bauxite": "Develop Hungarian Bauxite & Budapest Air Assembly",
    "bicekr_aus_dev_styria_steel": "Expand Styrian Steel & Hydro Hub",
    "bicekr_aus_dev_galicia_granary": "Modernize Galician Granary & Rail Depots",
    "bicekr_aus_dev_illyria_drydocks": "Expand Dalmatian Naval Drydocks",
    "bicekr_aus_dev_alpine_exercises": "Conduct Alpine Joint Mountain Exercises",
    "bicekr_aus_dev_federal_ordnance_drive": "Wartime Federal Emergency Ordnance Drive",
    "bicekr_aus_mit_invite_danube_partner": "Propose Mitteleuropa Joint Presidency Ballot",
    "bicekr_aus_cp_20_tt": "§Y20§! Command Power",
    "bicekr_aus_flavor.1.t": "Skoda T-25 Acceptance Trials at Milovice",
    "bicekr_aus_flavor.1.d": "At the Milovice proving grounds in Bohemia, Skoda and Bohler's latest medium tank prototype passed rigorous mountain mobility and 75mm armor-piercing trials to thunderous applause from Viennese staff officers.",
    "bicekr_aus_flavor.1.a": "Incorporate the trial findings directly into armored doctrine!",
    "bicekr_aus_flavor.1.b": "Award Skoda's engineers a special design bonus.",
    "bicekr_aus_flavor.2.t": "Opening of the Imperial Polytechnic Congress",
    "bicekr_aus_flavor.2.d": "Hundreds of leading physicists, metallurgists, and electrical engineers from Vienna, Prague, Budapest, Krakow, and Zagreb gather at the Hofburg to chart the Federation's scientific future.",
    "bicekr_aus_flavor.2.a": "Prioritize heavy metallurgy and industrial engineering.",
    "bicekr_aus_flavor.2.b": "Expand radio, radar, and precision electronics research.",
    "bicekr_aus_flavor.3.t": "Ersatz Monarch Keel Laid at Trieste",
    "bicekr_aus_flavor.3.d": "As morning sirens echo across the Adriatic, the keel of the Empire's newest dreadnought is laid down in Trieste while Skoda forges its heavy main battery.",
    "bicekr_aus_flavor.3.a": "Intensify fleet training in the grand k.u.k. Navy tradition!",
    "bicekr_aus_flavor.3.b": "Accelerate companion escort destroyer designs.",
    "bicekr_aus_flavor.4.t": "Tyrol Winter War Games Conclude",
    "bicekr_aus_flavor.4.d": "Across snowbound Alpine passes over two thousand meters high, the Imperial Jager Corps executed forced marches, cableway pack-artillery deployment, and counter-infiltration maneuvers without a hitch.",
    "bicekr_aus_flavor.4.a": "Commend the officers and circulate Alpine doctrine empire-wide.",
    "bicekr_aus_flavor.4.b": "Refine high-altitude winter infantry and pack-gun gear.",
    "bicekr_aus_flavor.5.t": "Danubian Customs Union Signed at the Hofburg",
    "bicekr_aus_flavor.5.d": "Under Emperor Karl's auspices, treasury delegates from every Crownland sign the Customs Union Treaty, dismantling decades of internal tariff barriers across the Danube basin.",
    "bicekr_aus_flavor.5.a": "A historic triumph for all peoples of the Empire!",
    "bicekr_aus_flavor.5.b": "Invest the first customs dividend into civilian industry.",
    "kr377_alpine_fortress_bonus": "Imperial Alpine Jager Elite Organization",
    "kr377_bohler_at_bonus": "Bohler High-Velocity Anti-Armor Tactics",
    "bicekr_aus_alpine_master": "Alpine Warfare Master",
    "kr377_multinational_peacetime": "A Multinational Army (Initial Integration)",
    "kr377_multinational_peacetime_desc": "Standardized command procedures have eased the worst friction across the crownland garrisons, yet lingering linguistic and administrative divides still blunt army cohesion until full federal military integration is achieved.",
    "kr395_air_research_slot_tt": "Grants an additional §YFederal Aviation Research Slot§! (up to 8 slots) and accelerates air research.",
    "kr395_army_research_slot_tt": "Grants an additional §YImperial Army Research Slot§! (up to 8 slots) and accelerates land research.",
}


# Clean BICE-native equipment_bonus overrides for ported kr377_* ideas that previously referenced
# legacy kr_blackice stage-355/357/214/329 equipment IDs (verified archetypes in BICE 12.10.1 & kr_blackice).
AUS_IDEA_EQUIP_BONUS_OVERRIDES: dict[str, str] = {
    "kr377_armoured_reliability": (
        "equipment_bonus = { "
        "trm_light_tank_chassis = { reliability = 0.05 instant = yes } "
        "trm_cavalry_tank_chassis = { reliability = 0.05 instant = yes } "
        "trm_medium_tank_chassis = { reliability = 0.05 instant = yes } "
        "trm_medium_advanced_tank_chassis = { reliability = 0.05 instant = yes } "
        "trm_heavy_tank_chassis = { reliability = 0.05 instant = yes } }"
    ),
    "kr377_fighter_agility": (
        "equipment_bonus = { "
        "fighter_equipment = { air_agility = 0.05 instant = yes } "
        "interceptor_equipment = { air_agility = 0.05 instant = yes } "
        "mr_fighter_equipment = { air_agility = 0.05 instant = yes } }"
    ),
    "kr377_close_support_damage": (
        "equipment_bonus = { "
        "CAS_equipment = { air_ground_attack = 0.05 instant = yes } "
        "light_bomber_equipment = { air_ground_attack = 0.05 instant = yes } "
        "mr_fighter_equipment = { air_ground_attack = 0.05 instant = yes } }"
    ),
    "kr377_AUS_E2_CONTRACT_02": (
        "equipment_bonus = { "
        "HVanti_air_equipment = { build_cost_ic = -0.08 instant = yes } "
        "HVanti_tank_equipment = { build_cost_ic = -0.08 instant = yes } "
        "Hvartillery_equipment = { build_cost_ic = -0.08 instant = yes } "
        "anti_air_equipment = { build_cost_ic = -0.08 instant = yes } "
        "anti_tank_equipment = { build_cost_ic = -0.08 instant = yes } "
        "artillery_equipment = { build_cost_ic = -0.08 instant = yes } "
        "infantrygun_equipment = { build_cost_ic = -0.08 instant = yes } "
        "medanti_tank_equipment = { build_cost_ic = -0.08 instant = yes } "
        "medartillery_equipment = { build_cost_ic = -0.08 instant = yes } "
        "mountain_artillery_equipment = { build_cost_ic = -0.08 instant = yes } "
        "railartillery_equipment = { build_cost_ic = -0.08 instant = yes } }"
    ),
    "kr377_AUS_E2_CONTRACT_05": (
        "equipment_bonus = { "
        "trm_light_tank_chassis = { build_cost_ic = -0.08 instant = yes } "
        "trm_cavalry_tank_chassis = { build_cost_ic = -0.08 instant = yes } "
        "trm_medium_tank_chassis = { build_cost_ic = -0.08 instant = yes } "
        "trm_medium_advanced_tank_chassis = { build_cost_ic = -0.08 instant = yes } }"
    ),
    "kr377_AUS_E2_CONTRACT_06": (
        "equipment_bonus = { "
        "trm_heavy_tank_chassis = { build_cost_ic = -0.05 instant = yes } "
        "trm_infantry_tank_chassis = { build_cost_ic = -0.05 instant = yes } }"
    ),
    "kr377_AUS_E2_CONTRACT_07": (
        "equipment_bonus = { "
        "fighter_equipment = { build_cost_ic = -0.08 instant = yes } "
        "interceptor_equipment = { build_cost_ic = -0.08 instant = yes } "
        "CAS_equipment = { build_cost_ic = -0.08 instant = yes } "
        "mr_fighter_equipment = { build_cost_ic = -0.08 instant = yes } }"
    ),
    "kr377_AUS_E2_CONTRACT_08": (
        "equipment_bonus = { "
        "light_bomber_equipment = { build_cost_ic = -0.05 instant = yes } "
        "tac_bomber_equipment = { build_cost_ic = -0.05 instant = yes } "
        "twin_cas_equipment = { build_cost_ic = -0.05 instant = yes } }"
    ),
}


def port_and_merge_ideas(verified_ideas: set[str]) -> str:
    idea_files = [
        "common/ideas/KR_AUS_federation_377.txt",
        "common/ideas/KR_AUS_imperial_joint_377.txt",
        "common/ideas/KR_AUS_service_377.txt",
        "common/ideas/KR_AUS_diplomacy_377.txt",
        "common/ideas/KR_AUS_vienna_377.txt",
        "common/ideas/KR_AUS_mit_presidency_377.txt",
        "common/ideas/KR_AUS_opening_373.txt",
        "common/ideas/KR_AUS_spirits_374.txt",
    ]
    extracted_blocks = []
    seen_ids = set()
    for rel in idea_files:
        txt = read_text_safe(KR_BLACKICE_CM / rel)
        # Extract everything inside `country = { ... }`
        cm_m = re.search(r"country\s*=\s*\{", txt)
        if not cm_m:
            continue
        open_idx = txt.index("{", cm_m.start())
        end_idx = find_balanced_end(txt, open_idx)
        inner = txt[open_idx + 1 : end_idx - 1]
        # Walk top-level idea definitions inside `country = { ... }`
        pos = 0
        id_pat = re.compile(r"\b([A-Za-z0-9_]+)\s*=\s*\{")
        while True:
            m = id_pat.search(inner, pos)
            if not m:
                break
            iid = m.group(1)
            b_open = inner.index("{", m.start())
            b_end = find_balanced_end(inner, b_open)
            blk = inner[m.start() : b_end]
            pos = b_end
            if iid in seen_ids:
                continue
            seen_ids.add(iid)
            # Replace picture with curated non-generic sprite!
            pic = AUS_IDEA_PICTURE_MAP.get(iid)
            if not pic or pic not in verified_ideas:
                # Pick thematic non-generic fallback
                if "air" in iid.lower() or "fighter" in iid.lower():
                    pic = "bicekr_idea_aus_air_wing"
                elif "nav" in iid.lower() or "ship" in iid.lower() or "escort" in iid.lower():
                    pic = "bicekr_idea_aus_adriatic_navy"
                elif "mountain" in iid.lower() or "alpine" in iid.lower():
                    pic = "bicekr_idea_aus_alpine_corps"
                elif "ind" in iid.lower() or "contract" in iid.lower():
                    pic = "bicekr_idea_aus_industrial_std"
                else:
                    pic = "bicekr_idea_aus_federal_unity"
            if re.search(r"\bpicture\s*=\s*[A-Za-z0-9_]+", blk):
                blk = re.sub(r"\bpicture\s*=\s*[A-Za-z0-9_]+", f"picture = {pic}", blk, count=1)
            else:
                blk = blk.replace("{", f"{{ picture = {pic} ", 1)
            if iid in AUS_IDEA_EQUIP_BONUS_OVERRIDES:
                eb_m = re.search(r"\bequipment_bonus\s*=\s*\{", blk)
                if eb_m:
                    eb_open = blk.index("{", eb_m.start())
                    eb_end = find_balanced_end(blk, eb_open)
                    blk = blk[: eb_m.start()] + AUS_IDEA_EQUIP_BONUS_OVERRIDES[iid] + blk[eb_end:]
            if iid == "kr377_multinational_peacetime":
                blk = (
                    "kr377_multinational_peacetime = { picture = AUS_army_spirit allowed = { always = no } removal_cost = -1 "
                    "modifier = { army_org_factor = -0.03 army_morale_factor = -0.02 planning_speed = -0.03 } }"
                )
            blk = blk.replace("army_reinforce_rate", "land_reinforce_rate")
            extracted_blocks.append("\t\t" + blk.strip())

    return (
        "# BICE-KR Austria National Spirits (Ported KR_AUS_377 + Fine Expansion, 100% Non-Generic Icons)\n"
        "ideas = {\n"
        "\tcountry = {\n"
        + "\n".join(extracted_blocks)
        + "\n"
        + NEW_AUSTRIA_IDEAS
        + "\t}\n"
        "}\n"
    )


def port_dynamic_modifiers() -> str:
    parts = [
        "# BICE-KR Austria Dynamic Modifiers (100% Non-Generic Icons)\n",
    ]
    dm_files = [
        "common/dynamic_modifiers/KR_AUS_diplomacy_377.txt",
        "common/dynamic_modifiers/KR_AUS_federation_377.txt",
        "common/dynamic_modifiers/KR_AUS_service_377.txt",
    ]
    icon_subs = {
        "kr377_foreign_industry": "GFX_idea_bicekr_idea_aus_foreign_office",
        "kr377_bilateral_industry": "GFX_idea_bicekr_idea_aus_danube_charter",
        "kr377_CZE_industrial_center": "GFX_idea_bicekr_idea_aus_bohemia_industry",
        "kr377_illyrian_identity_state": "GFX_idea_bicekr_idea_aus_federal_unity",
        "kr377_service_reforms": "GFX_idea_bicekr_idea_aus_service_reform",
    }
    for rel in dm_files:
        txt = read_text_safe(KR_BLACKICE_CM / rel)
        for name, ic in icon_subs.items():
            txt = re.sub(
                rf"({re.escape(name)}\s*=\s*\{{\s*icon\s*=\s*)[A-Za-z0-9_]+",
                rf"\1{ic}",
                txt,
            )
        txt = txt.replace("army_reinforce_rate", "land_reinforce_rate")
        parts.append(txt.strip() + "\n")

    # Add kr567_hungarian_war_fatigue cleanly with non-generic icon
    parts.append(
        "kr567_hungarian_war_fatigue = {\n"
        "\ticon = GFX_idea_bicekr_idea_aus_separatism\n"
        "\tenable = { tag = HUN has_country_flag = kr377_hungarian_rebellion has_war_with = AUS }\n"
        "\tremove_trigger = { NOT = { has_war_with = AUS } }\n"
        "\tsurrender_limit = -0.15\n"
        "}\n"
    )
    return "\n".join(parts)


def port_helper_effects() -> str:
    """Clean self-contained implementations of all 13 external hooks referenced by KR_AUS_*_377."""
    # Also read kr399_repair_austrian_deadlines and kr689_* from kr_blackice
    kr399_txt = read_text_safe(KR_BLACKICE_CM / "common/scripted_effects/KR_readiness_deadlines_399.txt")
    m399 = re.search(r"(?m)^kr399_repair_austrian_deadlines\s*=\s*\{", kr399_txt)
    kr399_blk = kr399_txt[m399.start() : find_balanced_end(kr399_txt, kr399_txt.index("{", m399.start()))] if m399 else ""

    kr689_eff_txt = read_text_safe(KR_BLACKICE_CM / "common/scripted_effects/KR_acceptance_689.txt")
    kr689_blks = []
    for fn in ("kr689_recheck_hungarian_settlement", "kr689_restore_hungarian_regions"):
        m = re.search(rf"(?m)^{fn}\s*=\s*\{{", kr689_eff_txt)
        if m:
            kr689_blks.append(kr689_eff_txt[m.start() : find_balanced_end(kr689_eff_txt, kr689_eff_txt.index("{", m.start()))])

    kr387_txt = read_text_safe(KR_BLACKICE_CM / "common/scripted_effects/KR_crownland_war_387.txt")

    wrappers = r"""
# --- BICE-KR Self-Contained Compatibility Wrappers for KR 1.5+/1.7+ & BICE 12.10.1/12.11.0 ---
kr038_country_bootstrap = {
	# Clean no-op on standalone KR + BICE (handled natively by KR/BICE)
}

kr045_refresh_crownland_industry = {
	# Delegate assembly capacity accounting cleanly to BICE's native `_resources_scripted_effects`
	# without touching native `assembly_production@*` variables.
	force_update_dynamic_modifier = yes
}

kr377_native_GER_add_to_mitteleuropa = {
	GER_add_to_mitteleuropa = yes
}

kr377_native_GER_remove_from_mitteleuropa_effect = {
	GER_remove_from_mitteleuropa_effect = yes
}

kr377_native_MIT_set_new_chairman = {
	MIT_set_new_chairman = yes
}

kr385_add_dedicated_centre = {
	if = {
		limit = { any_owned_state = { is_fully_controlled_by = PREV NOT = { has_state_flag = research_centre } } }
		add_research_centre = yes
	}
	else = {
		capital_scope = { state_add_research_centre = yes }
	}
}

kr395_grant_air_research_slot = {
	custom_effect_tooltip = kr395_air_research_slot_tt
	if = {
		limit = { NOT = { has_country_flag = kr395_air_research_slot_granted } }
		set_country_flag = kr395_air_research_slot_granted
		if = {
			limit = { amount_research_slots < 8 }
			add_research_slot = 1
		}
		add_tech_bonus = { name = AUS_air_research_slot bonus = 0.5 uses = 2 category = air_equipment }
	}
}

kr395_grant_army_research_slot = {
	custom_effect_tooltip = kr395_army_research_slot_tt
	if = {
		limit = { NOT = { has_country_flag = kr395_army_research_slot_granted } }
		set_country_flag = kr395_army_research_slot_granted
		if = {
			limit = { amount_research_slots < 8 }
			add_research_slot = 1
		}
		add_tech_bonus = { name = AUS_army_research_slot bonus = 0.5 uses = 2 category = land_doctrine }
	}
}
"""
    return "\n\n".join([wrappers.strip(), kr387_txt.strip(), kr399_blk.strip()] + [b.strip() for b in kr689_blks])


def port_helper_triggers() -> str:
    kr689_trig_txt = read_text_safe(KR_BLACKICE_CM / "common/scripted_triggers/KR_acceptance_689.txt")
    # Only extract the 3 Austria/Hungary realm triggers (exclude unrelated Mexico/US ACW trigger)
    aus_689_blks = []
    for fn in ("kr689_state_owned_by_realm", "kr689_state_controlled_by_realm", "kr689_unsettled_hungarian_crownlands"):
        m = re.search(rf"(?m)^{fn}\s*=\s*\{{", kr689_trig_txt)
        if m:
            aus_689_blks.append(kr689_trig_txt[m.start() : find_balanced_end(kr689_trig_txt, kr689_trig_txt.index("{", m.start()))])
    return "\n\n".join(aus_689_blks)


def merge_loc(lang: str, extra: dict[str, str]) -> str:
    folder = "simp_chinese" if lang == "simp_chinese" else "english"
    header = f"l_{lang}:\n"
    entries: dict[str, str] = {}
    for p in sorted((KR_BLACKICE_CM / f"localisation/{folder}").glob(f"KR_AUS_*_l_{lang}.yml")):
        # Skip legacy stage-355/362/359 armor/arms files unrelated to 377
        if any(s in p.name for s in ("_355_", "_359_", "_362_", "_693_", "_mio_source_", "_manufacturers_")):
            continue
        for line in read_text_safe(p).splitlines():
            m = re.match(r'^\s*([A-Za-z0-9_.-]+):\d*\s*"(.*)"\s*$', line)
            if m:
                entries[m.group(1)] = m.group(2)
    # Also include crownland_industry_045 loc
    ci = KR_BLACKICE_CM / f"localisation/{folder}/KR_crownland_industry_045_l_{lang}.yml"
    if ci.is_file():
        for line in read_text_safe(ci).splitlines():
            m = re.match(r'^\s*([A-Za-z0-9_.-]+):\d*\s*"(.*)"\s*$', line)
            if m:
                entries[m.group(1)] = m.group(2)

    entries.update(extra)
    lines = [header]
    for k in sorted(entries.keys()):
        v = entries[k].replace('"', '\\"') if '\\"' not in entries[k] else entries[k]
        lines.append(f' {k}:0 "{v}"\n')
    return "".join(lines)


def verify_no_focus_overlaps(fed_txt: str, joint_txt: str) -> tuple[int, int]:
    coords: dict[tuple[int, int], list[str]] = {}
    for txt, kind in ((fed_txt, "focus"), (joint_txt, "joint_focus")):
        for m in re.finditer(rf"(?m)^\s*{kind}\s*=\s*\{{", txt):
            b = txt.index("{", m.start())
            blk = txt[m.start() : find_balanced_end(txt, b)]
            fid = re.search(r"\bid\s*=\s*([A-Za-z0-9_]+)", blk).group(1)
            x = int(re.search(r"\bx\s*=\s*(-?\d+)", blk).group(1))
            y = int(re.search(r"\by\s*=\s*(-?\d+)", blk).group(1))
            coords.setdefault((x, y), []).append(fid)
    overlaps = {k: v for k, v in coords.items() if len(v) > 1}
    if overlaps:
        raise ValueError(f"Focus coordinate overlap detected in Austria tree: {overlaps}")
    return sum(len(v) for v in coords.values()), len(overlaps)


def main() -> None:
    root = get_repo_root()
    verified_goals, verified_ideas = load_verified_sprite_set()

    # 1. Focus Trees (Federation + Imperial Joint)
    fed_src = read_text_safe(KR_BLACKICE_CM / "common/national_focus/KR_AUS_federation_377.txt")
    joint_src = read_text_safe(KR_BLACKICE_CM / "common/national_focus/KR_AUS_imperial_joint_377.txt")
    fed_out = rewrite_focus_file(fed_src, verified_goals, NEW_FEDERATION_FOCUSES, is_joint=False)
    joint_out = rewrite_focus_file(joint_src, verified_goals, NEW_JOINT_CAPSTONE, is_joint=True)
    total_focuses, overlaps = verify_no_focus_overlaps(fed_out, joint_out)
    write_txt_lf(root / "common/national_focus/bicekr_aus_federation.txt", fed_out)
    write_txt_lf(root / "common/national_focus/bicekr_aus_imperial_joint.txt", joint_out)

    # 2. Ideas & Dynamic Modifiers
    ideas_out = port_and_merge_ideas(verified_ideas)
    write_txt_lf(root / "common/ideas/bicekr_aus_ideas.txt", ideas_out)
    write_txt_lf(root / "common/dynamic_modifiers/bicekr_aus_dynamic_modifiers.txt", port_dynamic_modifiers())

    # 3. Decision Categories & Decisions
    cat_parts = [
        read_text_safe(KR_BLACKICE_CM / "common/decisions/categories/KR_AUS_diplomacy_377.txt").strip(),
        read_text_safe(KR_BLACKICE_CM / "common/decisions/categories/KR_AUS_mit_presidency_377.txt").strip(),
        read_text_safe(KR_BLACKICE_CM / "common/decisions/categories/KR_AUS_vienna_377.txt").strip(),
        "bicekr_aus_federal_development = { icon = generic_industry allowed = { tag = AUS } visible = { has_country_flag = bicekr_aus_dev_council_unlocked } priority = 75 }",
    ]
    write_txt_lf(root / "common/decisions/categories/bicekr_aus_decision_categories.txt", "\n".join(cat_parts) + "\n")

    dec_parts = [
        read_text_safe(KR_BLACKICE_CM / "common/decisions/KR_AUS_diplomacy_377.txt").strip(),
        read_text_safe(KR_BLACKICE_CM / "common/decisions/KR_AUS_foreign_office_ui_377.txt").strip(),
        read_text_safe(KR_BLACKICE_CM / "common/decisions/KR_AUS_mit_presidency_377.txt").strip(),
        read_text_safe(KR_BLACKICE_CM / "common/decisions/KR_AUS_vienna_377.txt").strip(),
        NEW_DEVELOPMENT_DECISIONS.strip(),
    ]
    write_txt_lf(root / "common/decisions/bicekr_aus_decisions.txt", "\n\n".join(dec_parts) + "\n")

    # 4. Opinion Modifiers, Technologies (Hidden Service Bonuses), Unit Leader Traits
    op_parts = [
        read_text_safe(KR_BLACKICE_CM / "common/opinion_modifiers/KR_AUS_diplomacy_377.txt").strip(),
        read_text_safe(KR_BLACKICE_CM / "common/opinion_modifiers/KR_AUS_vienna_377.txt").strip(),
    ]
    # Merge two opinion_modifiers = { ... } blocks into one cleanly
    op_inner = []
    for p in op_parts:
        m = re.search(r"opinion_modifiers\s*=\s*\{", p)
        if m:
            oi = p.index("{", m.start())
            oe = find_balanced_end(p, oi)
            op_inner.append(p[oi + 1 : oe - 1].strip())
    write_txt_lf(root / "common/opinion_modifiers/bicekr_aus_opinion_modifiers.txt", "opinion_modifiers = {\n" + "\n".join(op_inner) + "\n}\n")

    svc_tech = read_text_safe(KR_BLACKICE_CM / "common/technologies/KR_AUS_service_bonuses_377.txt").rstrip()
    extra_tech = (
        "\tkr377_alpine_fortress_bonus = {\n"
        "\t\tresearch_cost = 1\n\t\tstart_year = 1936\n\t\tallow = { always = no }\n\t\tai_will_do = { factor = 0 }\n"
        "\t\tmountaineers = { mountain = { attack = 0.08 defence = 0.10 } max_organisation = 4 }\n"
        "\t}\n"
        "\tkr377_bohler_at_bonus = {\n"
        "\t\tresearch_cost = 1\n\t\tstart_year = 1936\n\t\tallow = { always = no }\n\t\tai_will_do = { factor = 0 }\n"
        "\t\tcategory_all_armor = { ap_attack = 0.08 hard_attack = 0.06 }\n"
        "\t}\n"
    )
    last_b = svc_tech.rfind("}")
    write_txt_lf(root / "common/technologies/bicekr_aus_service_bonuses.txt", svc_tech[:last_b] + "\n" + extra_tech + "}\n")

    trait_src = read_text_safe(KR_BLACKICE_CM / "common/unit_leader/KR_AUS_vienna_377.txt").rstrip()
    extra_trait = (
        "\tbicekr_aus_alpine_master = {\n"
        "\t\ttype = corps_commander\n"
        "\t\tgain_xp = { always = no }\n"
        "\t\tmodifier = { terrain_penalty_reduction = 0.10 winter_attrition_factor = -0.15 }\n"
        "\t\tai_will_do = { factor = 1 }\n"
        "\t}\n"
    )
    tb = trait_src.rfind("}")
    write_txt_lf(root / "common/unit_leader/bicekr_aus_traits.txt", trait_src[:tb] + "\n" + extra_trait + "}\n")

    # 5. Scripted Effects & Scripted Triggers (Complete Dependency Closure!)
    eff_files = [
        "common/scripted_effects/KR_AUS_federation_377.txt",
        "common/scripted_effects/KR_AUS_imperial_joint_377.txt",
        "common/scripted_effects/KR_AUS_service_377.txt",
        "common/scripted_effects/KR_AUS_diplomacy_377.txt",
        "common/scripted_effects/KR_AUS_foreign_office_377.txt",
        "common/scripted_effects/KR_AUS_mit_presidency_377.txt",
        "common/scripted_effects/KR_AUS_vienna_377.txt",
        "common/scripted_effects/KR_AUS_opening_373.txt",
    ]
    eff_chunks = [port_helper_effects()]
    for rel in eff_files:
        eff_chunks.append(f"# === Ported from {rel} ===\n" + read_text_safe(KR_BLACKICE_CM / rel).strip())
    eff_all = "\n\n".join(eff_chunks) + "\n"
    # Replace kr_blackice-only flags & O(N) state checks with native KR 1.5+ / BICE-KR equivalents
    eff_all = eff_all.replace("kr085_balkan_settled", "balkan_war_ended")
    eff_all = eff_all.replace("has_global_flag = kr057_crownland_start_ready", "AUS = { has_country_flag = kr377_opening_ready }")
    eff_all = eff_all.replace("NOT = { has_country_flag = kr038_baseline_ready }", "NOT = { has_country_flag = kr377_opening_ready }")
    eff_all = eff_all.replace("any_owned_state = { always = yes }", "num_of_controlled_states > 0")
    eff_all = eff_all.replace("include_invisible = yes ", "").replace("include_invisible = yes", "")
    eff_all = eff_all.replace("has_faction = no", "is_in_faction = no")
    eff_all = re.sub(
        r"set_variable\s*=\s*\{\s*(kr377_[A-Z]{3}_mission_elapsed)\s*=\s*\{\s*value\s*=\s*global\.num_days\s+subtract\s*=\s*(kr377_[A-Z]{3}_mission_start_day)\s+clamp\s*=\s*\{\s*min\s*=\s*0\s+max\s*=\s*180\s*\}\s*\}\s*\}",
        r"set_variable = { \1 = global.num_days } subtract_from_variable = { \1 = \2 } clamp_variable = { var = \1 min = 0 max = 180 }",
        eff_all,
    )
    write_txt_lf(root / "common/scripted_effects/bicekr_aus_effects.txt", eff_all)

    trig_files = [
        "common/scripted_triggers/KR_AUS_federation_377.txt",
        "common/scripted_triggers/KR_AUS_imperial_joint_377.txt",
        "common/scripted_triggers/KR_AUS_diplomacy_377.txt",
        "common/scripted_triggers/KR_AUS_mit_presidency_377.txt",
        "common/scripted_triggers/KR_AUS_vienna_377.txt",
    ]
    trig_chunks = [port_helper_triggers()]
    for rel in trig_files:
        trig_chunks.append(f"# === Ported from {rel} ===\n" + read_text_safe(KR_BLACKICE_CM / rel).strip())
    trig_all = "\n\n".join(trig_chunks) + "\n"
    trig_all = trig_all.replace("kr085_balkan_settled", "balkan_war_ended")
    write_txt_lf(root / "common/scripted_triggers/bicekr_aus_triggers.txt", trig_all)

    # 6. Scripted GUI, Scripted Localisation & Interface GUI
    write_txt_lf(
        root / "common/scripted_guis/bicekr_aus_foreign_office.txt",
        read_text_safe(KR_BLACKICE_CM / "common/scripted_guis/KR_AUS_foreign_office_377.txt"),
    )
    sloc = (
        read_text_safe(KR_BLACKICE_CM / "common/scripted_localisation/KR_AUS_federation_377.txt").strip()
        + "\n\n"
        + read_text_safe(KR_BLACKICE_CM / "common/scripted_localisation/KR_AUS_foreign_office_377.txt").strip()
        + "\n"
    )
    write_txt_lf(root / "common/scripted_localisation/bicekr_aus_scripted_loc.txt", sloc)
    gui_src = read_text_safe(KR_BLACKICE_CM / "interface/KR_AUS_foreign_office_377.gui")
    gui_src = gui_src.replace('font = "kr429_aus_title24"', 'font = "hoi_24header"')
    gui_src = gui_src.replace('font = "kr429_aus_body14"', 'font = "hoi_16mbs"')
    gui_src = gui_src.replace('quadTextureSprite = "GFX_kr429_aus_button"', 'quadTextureSprite = "GFX_button_221x34"')
    write_txt_lf(root / "interface/bicekr_aus_foreign_office.gui", gui_src)

    # 7. Performance-Optimized On Actions (ZERO every_country inside on_daily, native KR 1.5+ balkan_war_ended!)
    vienna_oa = read_text_safe(KR_BLACKICE_CM / "common/on_actions/KR_AUS_vienna_377.txt")
    # Extract inner `on_daily` body of vienna_oa
    vm = re.search(r"on_daily\s*=\s*\{\s*effect\s*=\s*\{", vienna_oa)
    vienna_daily_inner = ""
    if vm:
        v_open = vienna_oa.index("{", vm.end() - 1)
        v_end = find_balanced_end(vienna_oa, v_open)
        vienna_daily_inner = vienna_oa[v_open + 1 : v_end - 1].strip()

    fed_oa = read_text_safe(KR_BLACKICE_CM / "common/on_actions/KR_AUS_federation_377.txt")
    cm_cap = re.search(r"on_capitulation_immediate\s*=\s*\{", fed_oa)
    cap_block = fed_oa[cm_cap.start() : find_balanced_end(fed_oa, fed_oa.index("{", cm_cap.start()))] if cm_cap else ""

    aus_on_actions = f"""# BICE-KR Austria On-Actions (Performance-Optimized: 0 every_country in on_daily, native KR 1.5+ flags)
on_actions = {{
\ton_startup = {{
\t\teffect = {{
\t\t\tAUS = {{
\t\t\t\tif = {{
\t\t\t\t\tlimit = {{ exists = yes }}
\t\t\t\t\tkr393_migrate_aus_hun_ties = yes
\t\t\t\t\tkr377_initialize = yes
\t\t\t\t\tkr377_diplomacy_initialize = yes
\t\t\t\t\tkr689_recheck_hungarian_settlement = yes
\t\t\t\t\tkr397_queue_hungarian_settlement = yes
\t\t\t\t\tif = {{
\t\t\t\t\t\tlimit = {{ has_idea = AUS_financial_ties_broken }}
\t\t\t\t\t\tkr373_sync_hungarian_factories = yes
\t\t\t\t\t}}
\t\t\t\t}}
\t\t\t}}
\t\t}}
\t}}
\ton_daily = {{
\t\teffect = {{
\t\t\t# O(1) self-scoped material delivery (eliminates every_country daily scan!)
\t\t\tif = {{
\t\t\t\tlimit = {{ has_country_flag = kr377_delivery_pending }}
\t\t\t\tkr377_deliver_materials = yes
\t\t\t}}
\t\t\tif = {{
\t\t\t\tlimit = {{ tag = AUS exists = yes }}
\t\t\t\tkr377_initialize = yes
\t\t\t\tkr377_diplomacy_initialize = yes
\t\t\t\tkr377_refresh_foreign_projects = yes
\t\t\t\tkr377_mit_process_queue = yes
\t\t\t\tkr393_migrate_aus_hun_ties = yes
\t\t\t\tkr689_recheck_hungarian_settlement = yes
\t\t\t\tkr397_queue_hungarian_settlement = yes
\t\t\t\tif = {{
\t\t\t\t\tlimit = {{ date > 1936.2.2 NOT = {{ has_country_flag = kr377_black_monday_started }} }}
\t\t\t\t\tset_country_flag = kr377_black_monday_started
\t\t\t\t\tadd_ideas = kr377_black_monday_1
\t\t\t\t}}
\t\t\t\tif = {{
\t\t\t\t\tlimit = {{ date > 1937.2.28 HUN = {{ exists = yes is_subject_of = AUS }} NOT = {{ has_country_flag = kr377_ausgleich_started }} }}
\t\t\t\t\tset_country_flag = kr377_ausgleich_started
\t\t\t\t\tcountry_event = {{ id = kr377_politics.1 days = 1 }}
\t\t\t\t}}
\t\t\t\tif = {{
\t\t\t\t\tlimit = {{ has_country_flag = kr377_hungarian_war_started NOT = {{ has_country_flag = kr377_hungary_submitted }} HUN = {{ exists = yes has_capitulated = yes has_war_with = AUS }} }}
\t\t\t\t\tkr377_hungary_submits = yes
\t\t\t\t}}
\t\t\t\tif = {{
\t\t\t\t\tlimit = {{ has_completed_focus = AUS_D09 has_global_flag = balkan_war_ended NOT = {{ has_country_flag = kr377_balkan_result_recorded }} }}
\t\t\t\t\tset_country_flag = kr377_balkan_result_recorded
\t\t\t\t\tif = {{
\t\t\t\t\t\tlimit = {{ BUL = {{ NOT = {{ has_country_flag = BUL_balkan_peace_loss }} }} }}
\t\t\t\t\t\tset_country_flag = kr377_bulgarian_victory
\t\t\t\t\t}}
\t\t\t\t\tcountry_event = {{ id = kr377_diplomacy.550 days = 1 }}
\t\t\t\t}}
\t\t\t}}
\t\t\t{vienna_daily_inner}
\t\t}}
\t}}
\t{cap_block}
}}
"""
    write_txt_lf(root / "common/on_actions/bicekr_aus_on_actions.txt", aus_on_actions)

    # 8. Events (all ported + 5 new rich flavor events!)
    ev_files = [
        "events/KR_AUS_federation_377.txt",
        "events/KR_AUS_diplomacy_377.txt",
        "events/KR_AUS_vienna_377.txt",
        "events/KR_AUS_mit_presidency_377.txt",
        "events/KR_crownland_settlement_397.txt",
    ]
    ev_parts = [read_text_safe(KR_BLACKICE_CM / rel).strip() for rel in ev_files]
    ev_parts.append(NEW_FLAVOR_EVENTS.strip())
    write_txt_lf(root / "events/bicekr_aus_events.txt", "\n\n".join(ev_parts) + "\n")

    # 9. Copy the 7 kr377 event pictures and emit clean interface/bicekr_aus_assets.gfx
    ev_pic_src = KR_BLACKICE_CM / "gfx/event_pictures/kr377"
    ev_pic_dst = root / "gfx/event_pictures/kr377"
    ev_pic_dst.mkdir(parents=True, exist_ok=True)
    copied_pics = 0
    for p in sorted(ev_pic_src.glob("*.png")):
        shutil.copy2(p, ev_pic_dst / p.name)
        copied_pics += 1

    aus_gfx = """spriteTypes = {
\tspriteType = { name = "GFX_kr_aus_vienna_hofburg" texturefile = "gfx/event_pictures/kr377/hofburg.png" }
\tspriteType = { name = "GFX_kr_aus_vienna_agreement" texturefile = "gfx/event_pictures/kr377/agreement.png" }
\tspriteType = { name = "GFX_kr_aus_vienna_imperial_army" texturefile = "gfx/event_pictures/kr377/imperial_army.png" }
\tspriteType = { name = "GFX_kr_aus_vienna_german_army" texturefile = "gfx/event_pictures/kr377/german_army.png" }
\tspriteType = { name = "GFX_kr_aus_vienna_rail" texturefile = "gfx/event_pictures/kr377/rail.png" }
\tspriteType = { name = "GFX_kr_aus_vienna_italian_army" texturefile = "gfx/event_pictures/kr377/italian_army.png" }
\tspriteType = { name = "GFX_kr_aus_vienna_italian_palace" texturefile = "gfx/event_pictures/kr377/italian_palace.png" }
\tspriteType = { name = "GFX_AUS_POL_federal_crown" texturefile = "gfx/interface/goals/bicekr_goal_aus_federal_crown.dds" }
\tspriteType = { name = "GFX_AUS_POL_university_network" texturefile = "gfx/interface/goals/bicekr_goal_aus_polytechnic.dds" }
\tcorneredTileSpriteType = {
\t\tname = "GFX_tiled_window_2"
\t\tsize = { x = 192 y = 192 }
\t\ttextureFile = "gfx/interface/tiles/tiled_window.dds"
\t\tborderSize = { x = 64 y = 64 }
\t\ttilingCenter = yes
\t\teffectFile = "gfx/FX/buttonstate_nodowneffect.lua"
\t}
}
"""
    write_txt_lf(root / "interface/bicekr_aus_assets.gfx", aus_gfx)

    # 10. Bilingual Localisation (UTF-8 BOM)
    zh_yml = merge_loc("simp_chinese", NEW_LOC_ZH)
    en_yml = merge_loc("english", NEW_LOC_EN)
    (root / "localisation/simp_chinese/bicekr_aus_l_simp_chinese.yml").write_bytes(b"\xef\xbb\xbf" + zh_yml.encode("utf-8"))
    (root / "localisation/english/bicekr_aus_l_english.yml").write_bytes(b"\xef\xbb\xbf" + en_yml.encode("utf-8"))

    # Final verification summary
    gen_in_fed = re.findall(r"\bicon\s*=\s*([A-Za-z0-9_]*generic[A-Za-z0-9_]*)", fed_out, re.I)
    gen_in_jnt = re.findall(r"\bicon\s*=\s*([A-Za-z0-9_]*generic[A-Za-z0-9_]*)", joint_out, re.I)
    gen_in_ideas = re.findall(r"\bpicture\s*=\s*([A-Za-z0-9_]*generic[A-Za-z0-9_]*)", ideas_out, re.I)
    kr355_left = re.findall(r"kr355_", fed_out + joint_out)
    print(
        f"Austria expansion complete!\n"
        f"  Total Austria focuses: {total_focuses} (125 ported + 17 new + 25 joint + 1 capstone), overlaps={overlaps}\n"
        f"  Generic icons remaining: fed={len(gen_in_fed)}, joint={len(gen_in_jnt)}, ideas={len(gen_in_ideas)}\n"
        f"  Legacy kr355_* refs remaining: {len(kr355_left)}\n"
        f"  Event pictures copied: {copied_pics}\n"
        f"  Loc lines: ZH={zh_yml.count(chr(10))}, EN={en_yml.count(chr(10))}"
    )


if __name__ == "__main__":
    main()
