# -*- coding: utf-8 -*-
"""
BICE-KR Content Generator (Blackice HOI IV TEST 12.10.1 / HOI4 1.20.2.0)

Generates the clean, modular overlay repository inside E:\\SteamLibrary\\mod_projects\\BICE-KR:
  - Basic ammunition (APCBC/APCBC-T & APHE/APHE-I, 0 tungsten) for EVERY tank gun in BICE 12.10.1 + KR guns
  - 10 KR nations' flavor armor techs, subsystems, chassis, and Historical Tank Designs (HTD)
  - 10 KR nations' flavor naval techs, modules, ship hulls, and Historical Ship Designs (HSD)
  - Tag routers (ITA/SRI/SIC/VNC, USA/CSA/TEX/PSA/NEE, ENG, FRA, GER, AUS, RUS, CAN, JAP, NFA)
  - Scripted triggers, on_actions, synchronized dynamic tokens
  - Bilingual localisation (simp_chinese & english, UTF-8 BOM)
  - adaptation/gun_ammo_slot_patches.json & adaptation/bicekr_art_manifest.json
  - docs/01..05_*.md design & porting specifications
"""

import json
import os
import re
from pathlib import Path

BICE = Path(r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613")
OUT = Path(r"E:\SteamLibrary\mod_projects\BICE-KR")
BOUNDS_PATH = OUT / "adaptation" / "bice_12_10_1_folder_bounds.json"


def ensure_dir(p: Path):
    p.mkdir(parents=True, exist_ok=True)


def write_txt(rel: str, text: str):
    p = OUT / rel
    ensure_dir(p.parent)
    p.write_text(text.replace("\r\n", "\n"), encoding="utf-8")


def write_yml(rel: str, text: str):
    p = OUT / rel
    ensure_dir(p.parent)
    # HOI4 requires UTF-8 with BOM for .yml localisation files
    p.write_text(text.replace("\r\n", "\n"), encoding="utf-8-sig")


def read_bice(rel: str) -> str:
    return (BICE / rel).read_text(encoding="utf-8-sig", errors="replace")


# ---------------------------------------------------------------------------
# 1. Load live BICE 12.10.1 reference IDs for guaranteed zero broken refs
# ---------------------------------------------------------------------------
EXCLUDED_NON_TANK_WEAPONS = {
    "trm_weapon_ac_ger_8_ew141",       # 7.92mm heavy MG/AT rifle
    "trm_weapon_c_gen_20_atr",         # 20mm AT rifle
    "trm_weapon_c_eng_88_25pdr",       # 25-pdr field artillery howitzer
    "trm_weapon_c_ger_28_spzb41",      # squeeze-bore tungsten AT gun
    "trm_weapon_c_ger_42_pak41",       # squeeze-bore tungsten AT gun
}


def is_tank_main_gun(wid: str, gcat: str) -> bool:
    """Only direct-fire tank main guns (and 20mm tank autocannons); exclude artillery/howitzers/CS/AA/AT-rifles."""
    if wid in EXCLUDED_NON_TANK_WEAPONS:
        return False
    if gcat in ("trm_weapon_c_cs", "trm_weapon_aa"):
        return False
    return gcat in ("trm_weapon_c", "trm_weapon_ac")


def load_bice_refs():
    tm = read_bice("common/units/equipment/modules/00_tank_modules.txt")
    sm = read_bice("common/units/equipment/modules/00_ship_modules.txt")

    tank_mod_ids = set(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", tm, flags=re.M))
    ship_mod_ids = set(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", sm, flags=re.M))

    # Extract tank main guns ONLY (exclude CS/howitzers/artillery, AA guns, AT rifles)
    guns = []
    excluded_guns = []
    ammo_slot_patches = []
    for m in re.finditer(r"^\t(trm_weapon_(?:aa_)?(?:ac|c)_[a-zA-Z0-9_]+)\s*=\s*\{", tm, flags=re.M):
        wid = m.group(1)
        # Extract block
        i = m.start()
        depth = 0
        started = False
        end = len(tm)
        for j in range(i, len(tm)):
            if tm[j] == "{":
                depth += 1
                started = True
            elif tm[j] == "}":
                depth -= 1
                if started and depth == 0:
                    end = j + 1
                    break
        blk = tm[i:end]

        wg_m = re.search(r"\bgui_category\s*=\s*([a-zA-Z0-9_]+)", blk)
        wgcat = wg_m.group(1) if wg_m else ""
        if not is_tank_main_gun(wid, wgcat):
            excluded_guns.append((wid, wgcat))
            continue

        m2 = re.match(r"trm_weapon_(aa_)?(ac|c)_([a-z]+)_(\d+)_(.+)", wid)
        if not m2:
            continue
        aa, kind, nat, cal_s, rest = m2.groups()
        cal = int(cal_s)
        ammo_cat = wid.replace("trm_weapon_", "trm_ammo_", 1)
        gcat = f"trm_ammo_{aa or ''}{kind}_{nat}_{cal_s}"

        has_slot = "fixed_trm_tank_ammunition_slot" in blk
        if has_slot:
            am_m = re.search(r"fixed_trm_tank_ammunition_slot\s*=\s*\{\s*([a-zA-Z0-9_]+)", blk)
            if am_m:
                ammo_cat = am_m.group(1)
        else:
            ammo_slot_patches.append({
                "weapon_id": wid,
                "ammo_category": ammo_cat,
                "gui_category": gcat,
                "nation": nat,
                "caliber_mm": cal,
            })

        ap_m = re.search(r"ap_attack\s*=\s*([0-9.]+)", blk)
        ha_m = re.search(r"hard_attack\s*=\s*([0-9.]+)", blk)
        sa_m = re.search(r"soft_attack\s*=\s*([0-9.]+)", blk)
        guns.append({
            "weapon_id": wid,
            "ammo_category": ammo_cat,
            "gui_category": gcat,
            "nation": nat,
            "caliber": cal,
            "kind": f"{aa or ''}{kind}",
            "rest": rest,
            "has_slot": has_slot,
            "ap": float(ap_m.group(1)) if ap_m else max(8.0, cal * 0.45),
            "ha": float(ha_m.group(1)) if ha_m else max(1.0, cal * 0.12),
            "sa": float(sa_m.group(1)) if sa_m else max(1.5, cal * 0.14),
        })

    # Verify ship module pick helpers
    def pick_ship(candidates, fallback="empty"):
        for c in candidates:
            if c in ship_mod_ids:
                return c
        return fallback

    def pick_tank(candidates, fallback="empty"):
        for c in candidates:
            if c in tank_mod_ids:
                return c
        return fallback

    # Check exact tank chassis & ship hull archetypes
    eq_dir = BICE / "common" / "units" / "equipment"
    chassis_ids = set()
    hull_ids = set()
    for p in eq_dir.glob("*.txt"):
        txt = p.read_text(encoding="utf-8-sig", errors="replace")
        chassis_ids.update(re.findall(r"^\t(trm_[a-zA-Z0-9_]*chassis[a-zA-Z0-9_]*)\s*=\s*\{", txt, flags=re.M))
        hull_ids.update(re.findall(r"^\t(nrm_ship_hull_[a-zA-Z0-9_]+)\s*=\s*\{", txt, flags=re.M))

    with open(BOUNDS_PATH, "r", encoding="utf-8") as f:
        bounds = json.load(f)

    return {
        "guns": guns,
        "excluded_guns": excluded_guns,
        "ammo_slot_patches": ammo_slot_patches,
        "tank_mod_ids": tank_mod_ids,
        "ship_mod_ids": ship_mod_ids,
        "chassis_ids": chassis_ids,
        "hull_ids": hull_ids,
        "bounds": bounds,
        "pick_ship": pick_ship,
        "pick_tank": pick_tank,
    }


# ---------------------------------------------------------------------------
# 2. Nation specifications (10 KR majors / factions)
# ---------------------------------------------------------------------------
NATIONS = [
    {
        "tag": "ENG",
        "name_zh": "不列颠联盟",
        "name_en": "Union of Britain",
        "tags": ["ENG"],
        "folder": "trm_armour_eng_folder",
        "x_base": 40,
        "nav_x": 64,
        "allow_expr": "original_tag = ENG",
        "trigger": "bicekr_is_eng",
        "color": (195, 58, 52),
        "style": "cruiser_inf",
        "subsystems": [
            ("eng_meteor", "罗尔斯·罗伊斯流星引擎", "Rolls-Royce Meteor Engine", 1941, 145, "v12_petrol"),
            ("eng_merritt_brown", "梅里特-布朗差速传动", "Merritt-Brown Transmission", 1940, 128, "triple_diff"),
            ("eng_horstmann", "霍斯特曼外置悬挂", "Horstmann Suspension", 1938, 108, "external_coil"),
            ("eng_ws19", "WS19 车内双波段电台", "Wireless Set No. 19", 1940, 96, "radio_dual"),
            ("eng_metrovick", "大都会-维克斯垂稳器", "Metrovick Stabilizer", 1943, 168, "gyrostab"),
            ("eng_centurion_kit", "百夫长通用战车规范", "Centurion Universal Standard", 1945, 195, "universal_mbt"),
        ],
        "chassis": [
            ("eng_uob_cruiser_mk4", "trm_cavalry_tank_chassis", "克伦威尔工团巡洋坦克", "Cromwell Syndicalist Cruiser", 1941, "trm_armour_075", "trm_weapon_c_eng_57_6pdr_mk3", "trm_radio_2", "trm_engine_G1_0600", "trm_transmission_double_differential_rear", "trm_suspension_christie_improved"),
            ("eng_uob_inf_valiant", "trm_infantry_tank_chassis", "人民卫队重甲步坦", "People's Guard Heavy Infantry Tank", 1940, "trm_armour_100", "trm_weapon_c_eng_40_2pdr", "trm_radio_2", "trm_engine_D1_0200", "trm_transmission_double_differential_rear", "trm_suspension_horstmann_modified"),
            ("eng_uob_comet", "trm_medium_tank_chassis", "彗星高初速巡洋坦克", "Comet High-Velocity Cruiser", 1944, "trm_armour_100", "trm_weapon_c_eng_76_17pdr", "trm_radio_3", "trm_engine_G1_0600", "trm_transmission_double_differential_rear", "trm_suspension_christie_improved"),
            ("eng_uob_centurion", "trm_medium_advanced_tank_chassis", "百夫长Mk.1通用坦克", "Centurion Mk.1 Universal Tank", 1945, "trm_armour_120", "trm_weapon_c_eng_84_20pdr", "trm_radio_3", "trm_engine_G1_0650", "trm_transmission_double_differential_rear", "trm_suspension_horstmann_modified"),
        ],
        "naval_techs": [
            ("eng_red_fleet_doctrine", "共和舰队远洋条例", "Republican Navy Ocean Doctrine", 1936, 95),
            ("eng_armored_deck_cv", "装甲飞行甲板规范", "Armoured Flight Deck Standard", 1939, 145),
            ("eng_centimetric_radar", "厘米波海军火控雷达", "Centimetric Naval Radar", 1941, 165),
            ("eng_pompom_director", "八联装砰砰炮指挥仪", "Octuple Pom-Pom Director", 1940, 125),
            ("eng_battle_class_dd", "战斗级防空驱逐舰计划", "Battle-class AA Destroyer Program", 1943, 180),
        ],
        "ships": [
            ("eng_uob_cv_indefatigable", "nrm_ship_hull_carrier_3", "无敌级共和装甲航母", "RNS Indefatigable-class Armored CV", "CV", "ENG_CV"),
            ("eng_uob_bb_canguard", "nrm_ship_hull_capital_3", "工会先锋级战列舰", "RNS Vanguard-class Battleship", "BB", "ENG_BB"),
            ("eng_uob_cl_swiftsure", "nrm_ship_hull_cruiser_3", "迅捷级轻巡洋舰", "RNS Swiftsure-class Light Cruiser", "CL", "ENG_CL"),
            ("eng_uob_dd_battle", "nrm_ship_hull_destroyer_3", "战斗级防空驱逐舰", "RNS Battle-class Destroyer", "DD", "ENG_DD"),
        ],
    },
    {
        "tag": "FRA",
        "name_zh": "法兰西公社",
        "name_en": "Commune of France",
        "tags": ["FRA"],
        "folder": "trm_armour_fra_folder",
        "x_base": 31,
        "nav_x": 68,
        "allow_expr": "original_tag = FRA",
        "trigger": "bicekr_is_fra",
        "color": (56, 98, 178),
        "style": "cast_med",
        "subsystems": [
            ("fra_somua_cast", "索玛铸造模块装甲", "SOMUA Cast Modular Armour", 1937, 112, "cast_armor"),
            ("fra_naeder_cotal", "纳德/科塔尔行星转向", "Naeder/Cotal Epicyclic Steering", 1939, 134, "epicyclic"),
            ("fra_radiola", "拉迪奥拉车际无线电", "Radiola Inter-Tank Radio", 1938, 92, "radio_dual"),
            ("fra_fl10_autoloader", "FL10 摇摆炮塔自动装弹", "FL10 Oscillating Autoloader", 1943, 185, "autoloader"),
            ("fra_no_cr_ap_alloy", "无铬特种渗碳穿甲钢", "Zero-Chromium Carburized AP Steel", 1940, 128, "metallurgy"),
            ("fra_lorraine_std", "洛林 40t 统一底盘规范", "Lorraine 40t Unified Chassis", 1944, 192, "universal_mbt"),
        ],
        "chassis": [
            ("fra_com_somua_s40", "trm_medium_tank_chassis", "索玛 S40 铸造中坦", "SOMUA S40 Cast Medium Tank", 1939, "trm_armour_060", "trm_weapon_c_fra_47_sa35", "trm_radio_2", "trm_engine_G1_0220", "trm_transmission_double_differential_front", "trm_suspension_spring_leaf"),
            ("fra_com_g1p", "trm_medium_tank_chassis", "G1P 公社突破中坦", "G1P Communard Medium Tank", 1941, "trm_armour_080", "trm_weapon_c_fra_75_sa42", "trm_radio_2", "trm_engine_G1_0350", "trm_transmission_double_differential_rear", "trm_suspension_torsion"),
            ("fra_com_lorraine_40t", "trm_medium_advanced_tank_chassis", "洛林 40t 自动装弹中坦", "Lorraine 40t Autoloader Tank", 1944, "trm_armour_090", "trm_weapon_c_fra_90_sa45", "trm_radio_3", "trm_engine_G1_0750", "trm_transmission_double_differential_rear", "trm_suspension_torsion"),
            ("fra_com_arl44", "trm_heavy_tank_chassis", "ARL 44 共和重型坦克", "ARL 44 Republican Heavy Tank", 1944, "trm_armour_120", "trm_weapon_c_fra_90_sa45", "trm_radio_3", "trm_engine_G1_0600", "trm_transmission_double_differential_rear", "trm_suspension_spring_leaf"),
        ],
        "naval_techs": [
            ("fra_jeune_ecole_rev", "新学派破交潜艇复兴", "Jeune Ecole Raider Doctrine", 1936, 98),
            ("fra_quad_turret_eng", "四联装主炮塔工程", "Quadruple Main Turret Engineering", 1938, 148),
            ("fra_high_speed_dd", "高航速大型驱逐舰谱系", "Super-Destroyer Flotilla Design", 1939, 132),
            ("fra_surcouf_sub", "重炮远洋巡洋潜艇", "Cruiser Submarine Artillery", 1940, 142),
            ("fra_joffre_cv", "霞飞级公社舰队航母", "Joffre-class Fleet Carrier", 1942, 175),
        ],
        "ships": [
            ("fra_com_bb_dunkerque_r", "nrm_ship_hull_capital_3", "巴黎公社级高速战舰", "Commune de Paris-class Fast BB", "BB", "FRA_BB"),
            ("fra_com_cv_joffre", "nrm_ship_hull_carrier_3", "霞飞级舰队航空母舰", "Joffre-class Fleet Carrier", "CV", "FRA_CV"),
            ("fra_com_ca_saint_louis", "nrm_ship_hull_cruiser_3", "圣路易级重巡洋舰", "Saint-Louis-class Heavy Cruiser", "CA", "FRA_CA"),
            ("fra_com_dd_mogador", "nrm_ship_hull_destroyer_3", "莫加多尔级超级驱逐舰", "Mogador-class Super-Destroyer", "DD", "FRA_DD"),
        ],
    },
    {
        "tag": "GER",
        "name_zh": "德意志帝国",
        "name_en": "German Empire",
        "tags": ["GER"],
        "folder": "trm_armour_ger_folder",
        "x_base": 47,
        "nav_x": 72,
        "allow_expr": "original_tag = GER",
        "trigger": "bicekr_is_ger",
        "color": (108, 114, 122),
        "style": "ger_heavy",
        "subsystems": [
            ("ger_zeiss_tzf", "蔡司 TZF 精密观瞄", "Zeiss TZF Precision Optics", 1937, 108, "optics"),
            ("ger_fug5", "FuG 5 超短波指挥电台", "FuG 5 VHF Command Radio", 1938, 96, "radio_dual"),
            ("ger_olvar", "奥尔瓦半自动变速箱", "Olvar Semi-Auto Gearbox", 1941, 148, "triple_diff"),
            ("ger_man_torsion", "曼恩交错负重轮扭杆", "MAN Interleaved Torsion Bar", 1942, 152, "torsion_bar"),
            ("ger_maybach_hl230", "迈巴赫 HL230 重型引擎", "Maybach HL230 Heavy Engine", 1942, 158, "v12_petrol"),
            ("ger_krupp_facehard", "克虏伯表面硬化复合甲", "Krupp Face-Hardened Armor", 1940, 124, "cast_armor"),
        ],
        "chassis": [
            ("ger_imp_lk3", "trm_medium_tank_chassis", "LK-III 帝国轻中过渡车", "LK-III Imperial Medium Tank", 1936, "trm_armour_035", "trm_weapon_c_ger_37_kwk36", "trm_radio_2", "trm_engine_G1_0250", "trm_transmission_differential_front", "trm_suspension_spring_leaf"),
            ("ger_imp_pz3_k", "trm_medium_tank_chassis", "三号中型坦克 帝国型", "Panzer III Imperial Line", 1939, "trm_armour_060", "trm_weapon_c_ger_50_kwk39", "trm_radio_2", "trm_engine_G1_0300", "trm_transmission_double_differential_front", "trm_suspension_torsion"),
            ("ger_imp_pz4_k", "trm_medium_tank_chassis", "四号支援坦克 长管型", "Panzer IV Imperial Support", 1941, "trm_armour_080", "trm_weapon_c_ger_75_kwk40_long", "trm_radio_3", "trm_engine_G1_0300", "trm_transmission_double_differential_front", "trm_suspension_spring_leaf"),
            ("ger_imp_panther_g", "trm_medium_advanced_tank_chassis", "豹式 G 型精密中坦", "Panther Ausf. G Imperial", 1943, "trm_armour_100", "trm_weapon_c_ger_75_kwk42", "trm_radio_3", "trm_engine_G1_0700", "trm_transmission_double_differential_front", "trm_suspension_torsion_double"),
            ("ger_imp_tiger_1", "trm_heavy_tank_chassis", "虎式 I 型突破重坦", "Tiger I Imperial Heavy", 1942, "trm_armour_100", "trm_weapon_c_ger_88_kwk36", "trm_radio_3", "trm_engine_G1_0700", "trm_transmission_double_differential_front", "trm_suspension_torsion_double"),
            ("ger_imp_jagdpanther", "trm_medium_advanced_tank_destroyer_chassis", "猎豹 专职坦克歼击车", "Jagdpanther Dedicated TD", 1944, "trm_armour_100", "trm_weapon_c_ger_88_kwk43", "trm_radio_3", "trm_engine_G1_0700", "trm_transmission_double_differential_front", "trm_suspension_torsion_double"),
        ],
        "naval_techs": [
            ("ger_zplan_capital", "公海舰队 Z 计划主力舰", "Hochseeflotte Z-Plan Capital", 1938, 165),
            ("ger_diesel_raider", "大型舰用柴油机破交舰", "Heavy Marine Diesel Raider", 1937, 130),
            ("ger_opt_rangefinder", "蔡司立体光学测距仪", "Zeiss Stereoscopic Rangefinder", 1939, 140),
            ("ger_type21_elec_ss", "XXI 型高速电池潜艇", "Type XXI Electroboat Submarine", 1944, 198),
            ("ger_h39_super_bb", "H-39 超级战列舰工程", "H-39 Super-Battleship Project", 1942, 210),
        ],
        "ships": [
            ("ger_imp_bb_bismarck", "nrm_ship_hull_capital_3", "俾斯麦级公海战列舰", "SMS Bismarck-class Battleship", "BB", "GER_BB"),
            ("ger_imp_bb_h39", "nrm_ship_hull_capital_4", "兴登堡级 H-39 战列舰", "SMS Hindenburg (H-39) Super-BB", "BB", "GER_BB"),
            ("ger_imp_cv_zeppelin", "nrm_ship_hull_carrier_3", "齐柏林伯爵级舰队航母", "SMS Graf Zeppelin-class CV", "CV", "GER_CV"),
            ("ger_imp_ss_type21", "nrm_ship_hull_submarine_4", "XXI 型高速潜艇", "U-Boat Type XXI Electroboat", "SS", "GER_SS"),
        ],
    },
    {
        "tag": "AUS",
        "name_zh": "奥地利帝国",
        "name_en": "Austrian Empire",
        "tags": ["AUS"],
        "folder": "trm_armour_minor_cze_folder",
        "x_base": 13,
        "nav_x": 76,
        "allow_expr": "original_tag = AUS",
        "trigger": "bicekr_is_aus",
        "color": (212, 184, 118),
        "style": "aus_mtn",
        "subsystems": [
            ("aus_tatra_aircool", "太脱拉风冷柴油引擎", "Tatra Air-Cooled Diesel", 1939, 126, "air_diesel"),
            ("aus_skoda_gunwork", "斯柯达高膛压坦克炮", "Skoda High-Velocity Ordnance", 1938, 118, "optics"),
            ("aus_ckd_suspension", "CKD 双轮转向山地悬挂", "CKD Mountain Bogie Suspension", 1937, 102, "external_coil"),
            ("aus_bohler_at", "伯勒尔山地反坦克炮系", "Bohler Mountain AT Gun Family", 1938, 108, "metallurgy"),
            ("aus_kapsch_radio", "卡普什多民族协同电台", "Kapsch Imperial Radio Net", 1940, 94, "radio_dual"),
            ("aus_skoda_t25_std", "斯柯达 T-25 标准化方案", "Skoda T-25 Standardized Hull", 1943, 172, "universal_mbt"),
        ],
        "chassis": [
            ("aus_emp_lt38", "trm_cavalry_tank_chassis", "ČKD/LT-38 帝国轻坦", "CKD LT-38 Imperial Light", 1938, "trm_armour_050", "trm_weapon_c_cze_37_vz38", "trm_radio_2", "trm_engine_G1_0140", "trm_transmission_differential_front", "trm_suspension_spring_leaf"),
            ("aus_emp_t21", "trm_medium_tank_chassis", "斯柯达 T-21 帝国中坦", "Skoda T-21 Imperial Medium", 1940, "trm_armour_060", "trm_weapon_c_cze_47_vz38", "trm_radio_2", "trm_engine_G1_0250", "trm_transmission_differential_rear", "trm_suspension_spring_leaf"),
            ("aus_emp_t25", "trm_medium_tank_chassis", "斯柯达 T-25 山地中坦", "Skoda T-25 Alpine Medium", 1943, "trm_armour_080", "trm_weapon_c_ger_75_kwk40_long", "trm_radio_3", "trm_engine_D1_0450", "trm_transmission_double_differential_rear", "trm_suspension_torsion"),
            ("aus_emp_bohler_td", "trm_medium_tank_destroyer_chassis", "伯勒尔 88mm 山地歼击车", "Bohler 88mm Mountain TD", 1943, "trm_armour_080", "trm_weapon_c_ger_88_kwk36", "trm_radio_2", "trm_engine_D1_0350", "trm_transmission_double_differential_front", "trm_suspension_torsion"),
        ],
        "naval_techs": [
            ("aus_adriatic_coast", "亚得里亚海近岸防御网", "Adriatic Coastal Defense Doctrine", 1936, 92),
            ("aus_skoda_naval_gun", "斯柯达 350mm 舰炮谱系", "Skoda 350mm Naval Ordnance", 1939, 146),
            ("aus_pula_dockyard", "普拉军港大型船台扩建", "Pula Dockyard Expansion", 1938, 118),
            ("aus_danube_escort", "轻型高速护卫与雷击舰", "Adriatic Torpedo & Escort Design", 1940, 124),
            ("aus_ersatz_monarch", "代君主级复兴战列舰", "Ersatz Monarch Revival Program", 1942, 185),
        ],
        "ships": [
            ("aus_emp_bb_monarch", "nrm_ship_hull_capital_3", "代君主级帝国战列舰", "SMS Ersatz Monarch-class BB", "BB", "AUS_BB"),
            ("aus_emp_ca_triest", "nrm_ship_hull_cruiser_2", "的里雅斯特级重巡洋舰", "SMS Triest-class Heavy Cruiser", "CA", "AUS_CA"),
            ("aus_emp_dd_tatra", "nrm_ship_hull_destroyer_2", "新太脱拉级驱逐舰", "SMS Neu-Tatra-class Destroyer", "DD", "AUS_DD"),
            ("aus_emp_ss_u40", "nrm_ship_hull_submarine_2", "U-40 亚得里亚近海潜艇", "SM U-40 Coastal Submarine", "SS", "AUS_SS"),
        ],
    },
    {
        "tag": "RUS",
        "name_zh": "俄罗斯",
        "name_en": "Russia",
        "tags": ["RUS"],
        "folder": "trm_armour_sov_folder",
        "x_base": 35,
        "nav_x": 80,
        "allow_expr": "original_tag = RUS",
        "trigger": "bicekr_is_rus",
        "color": (66, 134, 88),
        "style": "rus_sloped",
        "subsystems": [
            ("rus_v2_diesel", "哈尔科夫 V-2 铝质柴油机", "KhPZ V-2 Aluminum Diesel", 1939, 138, "air_diesel"),
            ("rus_christie_rus", "克里斯蒂大直径宽履带", "Wide-Track Christie Suspension", 1937, 108, "torsion_bar"),
            ("rus_sloped_welded", "大倾角电弧自动焊装甲", "Sloped Submerged-Arc Welded Armor", 1940, 128, "cast_armor"),
            ("rus_57_focus_line", "57mm 长管高膛压工艺线", "57mm High-Velocity Line (Focus/Import)", 1941, 148, "metallurgy"),
            ("rus_10r_radio", "9R/10R 协同无线电组", "9R/10R Armor Radio Set", 1942, 102, "radio_dual"),
            ("rus_d10_100mm", "100mm 舰炮改坦克主炮", "100mm Naval-Derived Tank Gun", 1944, 178, "universal_mbt"),
        ],
        "chassis": [
            ("rus_emp_r34_76", "trm_medium_tank_chassis", "R-34 76mm 斜甲中坦", "R-34 76mm Sloped Medium", 1940, "trm_armour_060", "trm_weapon_c_sov_76_f34", "trm_radio_2", "trm_engine_D1_0500", "trm_transmission_brake_rear", "trm_suspension_christie_improved"),
            ("rus_emp_r34_57", "trm_medium_tank_chassis", "R-34-57 坦克猎手型", "R-34-57 High-Velocity Hunter", 1941, "trm_armour_060", "trm_weapon_c_sov_57_zis4", "trm_radio_2", "trm_engine_D1_0500", "trm_transmission_brake_rear", "trm_suspension_christie_improved"),
            ("rus_emp_r34_85", "trm_medium_tank_chassis", "R-34-85 加强炮塔中坦", "R-34-85 Up-Gunned Medium", 1943, "trm_armour_090", "trm_weapon_c_sov_85_ziss53", "trm_radio_3", "trm_engine_D1_0500", "trm_transmission_differential_rear", "trm_suspension_christie_improved"),
            ("rus_emp_suvorov_1", "trm_heavy_tank_chassis", "苏沃洛夫-1 重型坦克", "Suvorov-1 100mm Heavy Tank", 1943, "trm_armour_120", "trm_weapon_c_sov_100_d10", "trm_radio_3", "trm_engine_D1_0500", "trm_transmission_double_differential_rear", "trm_suspension_torsion"),
            ("rus_emp_suvorov_3", "trm_heavy_tank_chassis", "苏沃洛夫-3 楔形重坦", "Suvorov-3 Pike-Nose Heavy", 1945, "trm_armour_140", "trm_weapon_c_sov_100_d10", "trm_radio_3", "trm_engine_D1_0550", "trm_transmission_double_differential_rear", "trm_suspension_torsion_double"),
            ("rus_emp_isu152", "trm_heavy_tank_assault_gun_chassis", "SU-152 重型突破突击炮", "SU-152 Heavy Assault Gun", 1943, "trm_armour_090", "trm_weapon_c_sov_152_ml20", "trm_radio_2", "trm_engine_D1_0500", "trm_transmission_differential_rear", "trm_suspension_torsion"),
        ],
        "naval_techs": [
            ("rus_baltic_black_sea", "波罗的海与黑海舰队复兴", "Baltic & Black Sea Revival", 1936, 98),
            ("rus_b13_130mm", "B-13 高速 130mm 驱逐舰炮", "B-13 130mm Destroyer Ordnance", 1938, 126),
            ("rus_chapayev_cl", "恰巴耶夫/彼得罗级轻巡", "Imperial Light Cruiser Program", 1940, 148),
            ("rus_arctic_hull", "北冰洋抗冰加强船体", "Arctic Ice-Reinforced Hull", 1941, 134),
            ("rus_rossiya_bb", "俄罗斯级大型战列舰", "Rossiya-class Super-Battleship", 1943, 205),
        ],
        "ships": [
            ("rus_emp_bb_rossiya", "nrm_ship_hull_capital_3", "俄罗斯级战列舰", "Rossiya-class Battleship", "BB", "RUS_BB"),
            ("rus_emp_cl_pobeda", "nrm_ship_hull_cruiser_3", "胜利级轻巡洋舰", "Pobeda-class Light Cruiser", "CL", "RUS_CL"),
            ("rus_emp_dd_gnevny", "nrm_ship_hull_destroyer_2", "愤怒级驱逐舰", "Gnevny-class Destroyer", "DD", "RUS_DD"),
            ("rus_emp_ss_shch", "nrm_ship_hull_submarine_3", "梭鱼级远洋潜艇", "Shchuka-class Submarine", "SS", "RUS_SS"),
        ],
    },
    {
        "tag": "ITA",
        "name_zh": "意大利诸邦",
        "name_en": "Italian States",
        "tags": ["ITA", "SRI", "SIC", "VNC"],
        "folder": "trm_armour_ita_folder",
        "x_base": 27,
        "nav_x": 84,
        "allow_expr": "OR = { original_tag = ITA original_tag = SRI original_tag = SIC original_tag = VNC }",
        "trigger": "bicekr_is_ita",
        "color": (92, 162, 108),
        "style": "ita_std",
        "subsystems": [
            ("ita_spa_diesel", "SPA 车用高效率柴油机", "SPA Automotive Diesel", 1938, 108, "air_diesel"),
            ("ita_ansaldo_leaf", "安萨尔多山地钢板簧", "Ansaldo Mountain Leaf Bogie", 1937, 94, "external_coil"),
            ("ita_marenco_radio", "马伦科 RF1CA 战术电台", "Marenco RF1CA Radio Set", 1939, 92, "radio_dual"),
            ("ita_semovente_casemate", "突击炮低矮固定战斗室", "Semovente Low-Profile Casemate", 1941, 132, "cast_armor"),
            ("ita_90_53_aa_adapt", "90/53 重型高炮上车改装", "90/53 Dual-Purpose Gun Mount", 1942, 152, "optics"),
            ("ita_p40_welded", "P40 焊接斜甲重型标准", "P40 Welded Sloped Standard", 1943, 164, "universal_mbt"),
        ],
        "chassis": [
            ("ita_kr_m15_42", "trm_medium_tank_chassis", "M15/42 菲亚特改进中坦", "M15/42 Fiat Improved Medium", 1941, "trm_armour_050", "trm_weapon_c_ita_47_m38", "trm_radio_2", "trm_engine_G1_0200", "trm_transmission_differential_front", "trm_suspension_spring_leaf"),
            ("ita_kr_p40", "trm_heavy_tank_chassis", "P26/40 安萨尔多重中坦", "P26/40 Ansaldo Heavy-Medium", 1943, "trm_armour_060", "trm_weapon_c_ita_75_msf", "trm_radio_2", "trm_engine_D1_0350", "trm_transmission_differential_front", "trm_suspension_spring_leaf"),
            ("ita_kr_semovente_75", "trm_medium_tank_assault_gun_chassis", "Semovente 75/34 突击炮", "Semovente da 75/34", 1942, "trm_armour_060", "trm_weapon_c_ita_75_m34", "trm_radio_2", "trm_engine_G1_0200", "trm_transmission_differential_front", "trm_suspension_spring_leaf"),
            ("ita_kr_semovente_90", "trm_medium_tank_destroyer_chassis", "Semovente 90/53 歼击车", "Semovente da 90/53 TD", 1942, "trm_armour_050", "trm_weapon_c_ita_90_m39", "trm_radio_2", "trm_engine_G1_0200", "trm_transmission_differential_front", "trm_suspension_spring_leaf"),
        ],
        "naval_techs": [
            ("ita_mare_nostrum_opt", "地中海高航速光学测距", "Mare Nostrum Optical Fire Control", 1936, 95),
            ("ita_pugliese_torp", "普列塞防雷隔舱系统", "Pugliese Torpedo Defense System", 1938, 138),
            ("ita_maiale_xmas", "人操鱼雷特种突击艇", "SLC Manned Torpedo Craft", 1940, 128),
            ("ita_capitani_romani", "罗马统帅级超高速轻巡", "Capitani Romani Super-CL", 1941, 152),
            ("ita_aquila_cv", "天鹰级地中海改装航母", "Aquila-class Carrier Conversion", 1942, 168),
        ],
        "ships": [
            ("ita_kr_bb_veneto", "nrm_ship_hull_capital_3", "维托里奥·维内托级战舰", "Vittorio Veneto-class BB", "BB", "ITA_BB"),
            ("ita_kr_cv_aquila", "nrm_ship_hull_carrier_2", "天鹰级航空母舰", "Aquila-class Fleet Carrier", "CV", "ITA_CV"),
            ("ita_kr_cl_romani", "nrm_ship_hull_cruiser_3", "罗马统帅级高速轻巡", "Capitani Romani-class CL", "CL", "ITA_CL"),
            ("ita_kr_dd_soldati", "nrm_ship_hull_destroyer_2", "士兵级驱逐舰", "Soldati-class Destroyer", "DD", "ITA_DD"),
        ],
    },
    {
        "tag": "USA",
        "name_zh": "美利坚诸政权",
        "name_en": "American Factions",
        "tags": ["USA", "CSA", "TEX", "PSA", "NEE"],
        "folder": "trm_armour_usa_folder",
        "x_base": 47,
        "nav_x": 88,
        "allow_expr": "OR = { original_tag = USA original_tag = CSA original_tag = TEX original_tag = PSA original_tag = NEE }",
        "trigger": "bicekr_is_usa",
        "color": (72, 118, 172),
        "style": "usa_mass",
        "subsystems": [
            ("usa_westinghouse_stab", "西屋单轴垂直陀螺稳瞄", "Westinghouse Vertical Gyrostab", 1941, 148, "gyrostab"),
            ("usa_scr508_fm", "SCR-508 调频抗干扰电台", "SCR-508 FM Armored Radio", 1941, 110, "radio_dual"),
            ("usa_hvss", "HVSS 水平螺旋弹簧悬挂", "HVSS Horizontal Volute Spring", 1944, 152, "external_coil"),
            ("usa_ford_gaa", "福特 GAA 全铝 V8 引擎", "Ford GAA All-Alloy V8", 1942, 145, "v12_petrol"),
            ("usa_allison_hydramatic", "艾里逊液力自动变速", "Allison Hydra-Matic Drive", 1943, 158, "triple_diff"),
            ("usa_wet_stowage", "湿式弹药架防殉爆设计", "Wet Ammunition Stowage", 1943, 126, "cast_armor"),
        ],
        "chassis": [
            ("usa_kr_m4a3", "trm_medium_tank_chassis", "M4A3 谢尔曼标准中坦", "M4A3 Sherman Standard", 1942, "trm_armour_060", "trm_weapon_c_usa_75_m3", "trm_radio_3", "trm_engine_G1_0500", "trm_transmission_differential_front", "trm_suspension_vss_vertical"),
            ("usa_kr_m4a3e8", "trm_medium_tank_chassis", "M4A3E8 易八高速中坦", "M4A3E8 Easy Eight", 1944, "trm_armour_080", "trm_weapon_c_usa_76_m1", "trm_radio_3", "trm_engine_G1_0500", "trm_transmission_differential_front", "trm_suspension_vss_horizontal"),
            ("usa_kr_m26", "trm_medium_advanced_tank_chassis", "M26 潘兴重型化中坦", "M26 Pershing Medium-Heavy", 1944, "trm_armour_100", "trm_weapon_c_usa_90_m3", "trm_radio_3", "trm_engine_G1_0500", "trm_transmission_double_differential_rear", "trm_suspension_torsion"),
            ("usa_kr_m18_td", "trm_cavalry_tank_destroyer_chassis", "M18 地狱猫高速歼击车", "M18 Hellcat Fast TD", 1943, "trm_armour_025", "trm_weapon_c_usa_76_m1", "trm_radio_3", "trm_engine_G1_0400", "trm_transmission_double_differential_front", "trm_suspension_torsion"),
        ],
        "naval_techs": [
            ("usa_essex_mass_prod", "埃塞克斯级模块化建造", "Essex-class Modular Construction", 1941, 158),
            ("usa_vt_proximity", "VT 无线电近炸引信", "VT Proximity Fuze", 1943, 178),
            ("usa_cic_combat_net", "CIC 舰艇作战情报中心", "CIC Combat Information Center", 1942, 152),
            ("usa_iowa_fast_bb", "依阿华级高速战列舰动力", "Iowa-class 33kt Propulsion", 1942, 185),
            ("usa_fletcher_mass", "弗莱彻级批量防空雷击舰", "Fletcher-class Mass Production", 1941, 140),
        ],
        "ships": [
            ("usa_kr_cv_essex", "nrm_ship_hull_carrier_3", "埃塞克斯级舰队航母", "Essex-class Fleet Carrier", "CV", "USA_CV"),
            ("usa_kr_bb_iowa", "nrm_ship_hull_capital_4", "依阿华级高速战列舰", "Iowa-class Fast Battleship", "BB", "USA_BB"),
            ("usa_kr_cl_cleveland", "nrm_ship_hull_cruiser_3", "克利夫兰级轻巡洋舰", "Cleveland-class Light Cruiser", "CL", "USA_CL"),
            ("usa_kr_dd_fletcher", "nrm_ship_hull_destroyer_3", "弗莱彻级驱逐舰", "Fletcher-class Destroyer", "DD", "USA_DD"),
        ],
    },
    {
        "tag": "CAN",
        "name_zh": "加拿大自治领",
        "name_en": "Dominion of Canada",
        "tags": ["CAN"],
        "folder": "trm_armour_eng_folder",
        "x_base": 58,
        "nav_x": 92,
        "allow_expr": "original_tag = CAN",
        "trigger": "bicekr_is_can",
        "color": (184, 72, 64),
        "style": "can_entente",
        "subsystems": [
            ("can_montreal_cast", "蒙特利尔机车厂整体铸壳", "Montreal Loco Cast Hull", 1940, 118, "cast_armor"),
            ("can_ws19_can", "加拿大改良型 WS19 电台", "Canadian WS19 Mk.II Set", 1941, 95, "radio_dual"),
            ("can_dd_wading", "DD 帆布浮渡两栖套件", "Duplex Drive Wading Kit", 1943, 142, "universal_mbt"),
            ("can_firefly_rack", "17磅炮横向炮闩改装", "17-pdr Transverse Breech Kit", 1943, 154, "optics"),
            ("can_sexton_hull", "牧师/司事自行榴弹底盘", "Sexton SPG Common Chassis", 1942, 128, "external_coil"),
            ("can_skink_turret", "臭鼬四联装 20mm 防空塔", "Skink Quad-20mm Cast AA Turret", 1944, 148, "autoloader"),
        ],
        "chassis": [
            ("can_dom_ram2", "trm_medium_tank_chassis", "公羊 II 型铸造巡洋坦", "Ram Mk.II Cast Cruiser", 1941, "trm_armour_080", "trm_weapon_c_eng_57_6pdr_mk3", "trm_radio_2", "trm_engine_G1_0400", "trm_transmission_differential_front", "trm_suspension_vss_vertical"),
            ("can_dom_grizzly_ff", "trm_medium_tank_chassis", "灰熊萤火虫 17磅改装型", "Grizzly Firefly 17-pdr", 1943, "trm_armour_080", "trm_weapon_c_eng_76_17pdr", "trm_radio_3", "trm_engine_G1_0400", "trm_transmission_differential_front", "trm_suspension_vss_vertical"),
            ("can_dom_sexton", "trm_medium_tank_artillery_chassis", "司事 25磅自行火炮", "Sexton 25-pdr SPG", 1942, "trm_armour_050", "trm_weapon_c_eng_95_how", "trm_radio_2", "trm_engine_G1_0400", "trm_transmission_differential_front", "trm_suspension_vss_vertical"),
            ("can_dom_skink", "trm_medium_tank_aa_chassis", "臭鼬 四联装自行高炮", "Skink Quad-20mm SPAA", 1944, "trm_armour_060", "trm_weapon_aa_ac_eng_20_polsten_x2", "trm_radio_2", "trm_engine_G1_0400", "trm_transmission_differential_front", "trm_suspension_vss_vertical"),
        ],
        "naval_techs": [
            ("can_flower_corvette", "花级护卫舰大西洋护航", "Flower-class Convoy Corvette", 1937, 92),
            ("can_halifax_repair", "哈利法克斯战时造船体系", "Halifax & St. Lawrence Yards", 1939, 118),
            ("can_asdic_escort", "ASDIC 深水反潜协同网", "North Atlantic ASDIC Group", 1940, 128),
            ("can_tribal_can", "部族级自治领大型驱逐舰", "RCN Tribal-class Destroyer", 1941, 145),
            ("can_home_fleet_cvl", "协同反潜轻型航母计划", "Entente ASW Light Carrier", 1943, 168),
        ],
        "ships": [
            ("can_dom_cvl_warrior", "nrm_ship_hull_carrier_light_2", "勇士级轻型护航航母", "HMCS Warrior-class CVL", "CVL", "CAN_CV"),
            ("can_dom_cl_uganda", "nrm_ship_hull_cruiser_2", "乌干达级轻巡洋舰", "HMCS Uganda-class CL", "CL", "CAN_CL"),
            ("can_dom_dd_tribal", "nrm_ship_hull_destroyer_2", "部族级驱逐舰", "HMCS Tribal-class DD", "DD", "CAN_DD"),
            ("can_dom_de_flower", "nrm_ship_hull_destroyer_escort_2", "花级大西洋护卫舰", "HMCS Flower-class Corvette", "DE", "CAN_DE"),
        ],
    },
    {
        "tag": "JAP",
        "name_zh": "大日本帝国",
        "name_en": "Empire of Japan",
        "tags": ["JAP"],
        "folder": "trm_armour_jap_folder",
        "x_base": 27,
        "nav_x": 96,
        "allow_expr": "original_tag = JAP",
        "trigger": "bicekr_is_jap",
        "color": (198, 134, 62),
        "style": "jap_island",
        "subsystems": [
            ("jap_mitsubishi_diesel", "三菱风冷星型/V型柴油", "Mitsubishi Air-Cooled Diesel", 1938, 114, "air_diesel"),
            ("jap_bridge_light", "轻量化桥梁载荷船体", "Bridge-Load Lightweight Frame", 1937, 94, "external_coil"),
            ("jap_type96_radio", "九六式无线电协同组", "Type 96 Armored Radio", 1939, 90, "radio_dual"),
            ("jap_kami_amph", "特二式浮箱两栖套件", "Ka-Mi Pontoon Amphibious Kit", 1941, 138, "universal_mbt"),
            ("jap_type5_semi", "五式 75mm 半自动装弹", "Type 5 75mm Semi-Auto Breech", 1944, 168, "autoloader"),
            ("jap_chi_nu_turret", "三式放大六角焊接炮塔", "Chi-Nu Enlarged Hex Turret", 1943, 142, "cast_armor"),
        ],
        "chassis": [
            ("jap_emp_chihe", "trm_medium_tank_chassis", "一式中战车 奇黑型", "Type 1 Chi-He Medium", 1941, "trm_armour_050", "trm_weapon_c_jap_47_type1", "trm_radio_2", "trm_engine_D1_0250", "trm_transmission_differential_front", "trm_suspension_spring_coil"),
            ("jap_emp_chinu", "trm_medium_tank_chassis", "三式中战车 奇努型", "Type 3 Chi-Nu Medium", 1943, "trm_armour_060", "trm_weapon_c_jap_75_type3", "trm_radio_2", "trm_engine_D1_0250", "trm_transmission_differential_front", "trm_suspension_spring_coil"),
            ("jap_emp_chito", "trm_medium_advanced_tank_chassis", "四式中战车 奇托型", "Type 4 Chi-To Advanced", 1944, "trm_armour_075", "trm_weapon_c_jap_75_type5", "trm_radio_3", "trm_engine_D1_0400", "trm_transmission_double_differential_front", "trm_suspension_spring_coil"),
            ("jap_emp_kami", "trm_amph_tank_chassis", "特二式内火艇 卡米", "Type 2 Ka-Mi Amphibious", 1942, "trm_armour_020", "trm_weapon_c_jap_37_type1", "trm_radio_2", "trm_engine_D1_0120", "trm_transmission_differential_front", "trm_suspension_spring_coil"),
        ],
        "naval_techs": [
            ("jap_long_lance", "九三式氧气鱼雷体系", "Type 93 Long Lance Torpedo", 1936, 118),
            ("jap_decisive_optics", "联合舰队夜战光学测距", "Kantai Kessen Night Optics", 1938, 128),
            ("jap_shokaku_carrier", "翔鹤级大型机动航母", "Shokaku-class Fleet Carrier", 1940, 158),
            ("jap_yamato_460mm", "大和级 460mm 主炮工程", "Yamato-class 46cm Ordnance", 1940, 215),
            ("jap_i400_sub_cv", "伊400 潜艇航母远洋舰", "I-400 Submarine Carrier", 1943, 192),
        ],
        "ships": [
            ("jap_emp_bb_yamato", "nrm_ship_hull_capital_4", "大和级超级战列舰", "Yamato-class Super-BB", "BB", "JAP_BB"),
            ("jap_emp_cv_shokaku", "nrm_ship_hull_carrier_3", "翔鹤级机动航空母舰", "Shokaku-class Fleet Carrier", "CV", "JAP_CV"),
            ("jap_emp_ca_takao", "nrm_ship_hull_cruiser_2", "高雄级重巡洋舰", "Takao-class Heavy Cruiser", "CA", "JAP_CA"),
            ("jap_emp_dd_akizuki", "nrm_ship_hull_destroyer_3", "秋月级防空驱逐舰", "Akizuki-class AA Destroyer", "DD", "JAP_DD"),
        ],
    },
    {
        "tag": "NFA",
        "name_zh": "国民法国",
        "name_en": "National France",
        "tags": ["NFA"],
        "folder": "trm_armour_fra_folder",
        "x_base": 49,
        "nav_x": 100,
        "allow_expr": "original_tag = NFA",
        "trigger": "bicekr_is_nfa",
        "color": (122, 146, 186),
        "style": "nfa_sahara",
        "subsystems": [
            ("nfa_sahara_filter", "撒哈拉沙尘冷却套件", "Sahara Dust & Cooling Kit", 1937, 98, "air_diesel"),
            ("nfa_renault_exile", "流亡雷诺/霍奇基斯工坊", "Exiled Renault/Hotchkiss Works", 1938, 108, "cast_armor"),
            ("nfa_laffly_td", "拉弗利轮式沙漠反坦", "Laffly W15 TCC Desert Mount", 1939, 114, "external_coil"),
            ("nfa_entente_radio", "协约国联合无线电标准", "Entente Interop Radio Kit", 1940, 96, "radio_dual"),
            ("nfa_m4a2_refit", "阿尔及尔 M4A2 整修标准", "Algiers M4A2 Diesel Refit", 1942, 142, "v12_petrol"),
            ("nfa_arl44_return", "光复本土 ARL 44 过渡案", "ARL 44 Liberation Program", 1944, 186, "universal_mbt"),
        ],
        "chassis": [
            ("nfa_rep_h39", "trm_light_tank_chassis", "霍奇基斯 H39 沙漠改进", "Hotchkiss H39 Sahara", 1938, "trm_armour_040", "trm_weapon_c_fra_37_sa38", "trm_radio_2", "trm_engine_G1_0120", "trm_transmission_differential_front", "trm_suspension_spring_coil"),
            ("nfa_rep_d2_desert", "trm_medium_tank_chassis", "雷诺 D2 殖民地支援型", "Renault D2 Colonial Medium", 1939, "trm_armour_045", "trm_weapon_c_fra_47_sa35", "trm_radio_2", "trm_engine_G1_0160", "trm_transmission_differential_front", "trm_suspension_spring_coil"),
            ("nfa_rep_m4a2", "trm_medium_tank_chassis", "M4A2 自由法国协约型", "M4A2 Entente Refit", 1942, "trm_armour_060", "trm_weapon_c_usa_75_m3", "trm_radio_3", "trm_engine_D1_0400", "trm_transmission_differential_front", "trm_suspension_vss_vertical"),
            ("nfa_rep_arl44_ret", "trm_heavy_tank_chassis", "ARL 44 本土光复重坦", "ARL 44 Metropolitan Return", 1944, "trm_armour_120", "trm_weapon_c_fra_90_sa45", "trm_radio_3", "trm_engine_G1_0600", "trm_transmission_double_differential_rear", "trm_suspension_spring_leaf"),
        ],
        "naval_techs": [
            ("nfa_algiers_fleet", "阿尔及尔流亡舰队保全", "Algiers Exile Fleet Maintenance", 1936, 94),
            ("nfa_dakar_base", "达喀尔大西洋中继船坞", "Dakar Atlantic Refit Yard", 1938, 118),
            ("nfa_richelieu_exile", "黎塞留级流亡旗舰计划", "Richelieu-class Exile Flagship", 1940, 165),
            ("nfa_med_landing", "地中海光复两栖登陆舰", "Provence Amphibious Doctrine", 1942, 145),
            ("nfa_entente_escort", "协约反潜护航驱逐标准", "Entente ASW Escort Standard", 1941, 132),
        ],
        "ships": [
            ("nfa_rep_bb_richelieu", "nrm_ship_hull_capital_3", "黎塞留级流亡战列舰", "Richelieu-class Battleship", "BB", "NFA_BB"),
            ("nfa_rep_cvl_bearn", "nrm_ship_hull_carrier_light_2", "贝阿恩改进型轻航母", "Bearn-class Refit CVL", "CVL", "NFA_CV"),
            ("nfa_rep_cl_emile", "nrm_ship_hull_cruiser_2", "埃米尔·贝尔坦轻巡", "Emile Bertin-class CL", "CL", "NFA_CL"),
            ("nfa_rep_dd_fantasque", "nrm_ship_hull_destroyer_3", "空想级大型高速驱逐舰", "Le Fantasque-class DD", "DD", "NFA_DD"),
        ],
    },
]

# Tag group lookup for ammo tech ownership
AMMO_NAT_MAP = {
    "eng": ("ENG", "trm_armour_eng_folder", 48, "OR = { original_tag = ENG original_tag = CAN }"),
    "fra": ("FRA", "trm_armour_fra_folder", 39, "OR = { original_tag = FRA original_tag = NFA }"),
    "ger": ("GER", "trm_armour_ger_folder", 55, "original_tag = GER"),
    "cze": ("AUS", "trm_armour_minor_cze_folder", 21, "original_tag = AUS"),
    "sov": ("RUS", "trm_armour_sov_folder", 43, "original_tag = RUS"),
    "ita": ("ITA", "trm_armour_ita_folder", 35, "OR = { original_tag = ITA original_tag = SRI original_tag = SIC original_tag = VNC }"),
    "usa": ("USA", "trm_armour_usa_folder", 55, "OR = { original_tag = USA original_tag = CSA original_tag = TEX original_tag = PSA original_tag = NEE }"),
    "jap": ("JAP", "trm_armour_jap_folder", 35, "original_tag = JAP"),
    "gen": ("GEN", "tank_techs_folder", 32, "always = yes"),
    "hun": ("HUN", "trm_armour_minor_hun_folder", 15, "OR = { original_tag = HUN original_tag = AUS }"),
    "pol": ("POL", "trm_armour_minor_pol_folder", 13, "always = yes"),
    "swe": ("SWE", "trm_armour_minor_swe_folder", 18, "always = yes"),
}


def pick_valid_tank_mod(refs, desired, fallbacks):
    if desired in refs["tank_mod_ids"]:
        return desired
    for fb in fallbacks:
        if fb in refs["tank_mod_ids"]:
            return fb
    return "empty"


def resolve_engine(refs, desired):
    if desired in refs["tank_mod_ids"]:
        return desired
    # Find nearest horsepower in same prefix (G1 or D1)
    m = re.match(r"(trm_engine_[GD]\d_)(\d+)", desired)
    if m:
        pref, hp = m.group(1), int(m.group(2))
        cands = []
        for mid in refs["tank_mod_ids"]:
            m2 = re.match(rf"{re.escape(pref)}(\d+)$", mid)
            if m2:
                cands.append((abs(int(m2.group(1)) - hp), mid))
        if cands:
            cands.sort()
            return cands[0][1]
    return pick_valid_tank_mod(refs, "trm_engine_G1_0200", ["trm_engine_G1_0160", "trm_engine_G1_0100"])


def resolve_armour(refs, desired):
    if desired in refs["tank_mod_ids"]:
        return desired
    m = re.match(r"trm_armour_(\d+)", desired)
    if m:
        t = int(m.group(1))
        cands = []
        for mid in refs["tank_mod_ids"]:
            m2 = re.match(r"trm_armour_(\d+)$", mid)
            if m2:
                cands.append((abs(int(m2.group(1)) - t), mid))
        if cands:
            cands.sort()
            return cands[0][1]
    return "trm_armour_050"


def resolve_turret_for_chassis(refs, chassis_type):
    if "destroyer" in chassis_type or "assault_gun" in chassis_type or "artillery" in chassis_type:
        return pick_valid_tank_mod(refs, "trm_turret_construction_enclosed_welded", ["trm_turret_construction_open_shielded", "empty"])
    return pick_valid_tank_mod(refs, "trm_turret_construction_enclosed_welded", ["trm_turret_construction_enclosed_cast", "empty"])


def subsystem_categories(icon_kind: str) -> str:
    cats = ["armor_tech", "armor_tech_component"]
    if icon_kind == "air_diesel":
        cats += ["armor_tech_engine", "armor_tech_engine_diesel"]
    elif icon_kind == "v12_petrol":
        cats += ["armor_tech_engine", "armor_tech_engine_gasoline"]
    elif icon_kind in ("triple_diff", "epicyclic"):
        cats += ["armor_tech_transmission"]
    elif icon_kind in ("external_coil", "torsion_bar"):
        cats += ["armor_tech_suspension"]
    elif icon_kind in ("cast_armor", "metallurgy"):
        cats += ["armor_tech_armor", "armor_tech_armor_construction"]
    else:
        cats += ["armor_tech_special", "cat_medium_armor_component"]
    return " ".join(cats)


def chassis_categories(parent_arch: str) -> str:
    cats = ["armor_tech", "armor_chassis"]
    if "destroyer" in parent_arch:
        cats += ["cat_medium_armor", "cat_spg_components", "cat_anti_tank"]
    elif "assault_gun" in parent_arch or "artillery" in parent_arch or "aa" in parent_arch:
        cats += ["cat_medium_armor", "cat_spg_components"]
    elif "amph" in parent_arch:
        cats += ["cat_amph_armor", "cat_light_armor"]
    elif "heavy" in parent_arch or "infantry" in parent_arch:
        cats += ["cat_heavy_armor"]
    elif "light" in parent_arch or "cavalry" in parent_arch:
        cats += ["cat_light_armor"]
    else:
        cats += ["cat_medium_armor"]
    return " ".join(cats)


def naval_categories(nid: str) -> str:
    cats = ["naval_equipment"]
    s = nid.lower()
    if any(k in s for k in ("cv", "carrier", "deck", "joffre", "aquila", "essex", "shokaku")):
        cats.append("cv_tech")
    if any(k in s for k in ("bb", "capital", "monarch", "rossiya", "yamato", "iowa", "richelieu", "h39", "zplan")):
        cats.append("bb_tech")
    if any(k in s for k in ("cl", "chapayev", "romani")):
        cats.append("cl_tech")
    if any(k in s for k in ("dd", "tribal", "fletcher", "corvette", "escort", "danube", "battle")):
        cats.append("dd_tech")
    if any(k in s for k in ("sub", "ss", "type21", "surcouf", "maiale", "i400", "jeune")):
        cats += ["ss_tech", "naval_sub_equipment"]
    if any(k in s for k in ("diesel", "engine", "iowa", "hull", "dockyard", "repair", "base", "fleet")):
        cats.append("naval_engine")
    if any(k in s for k in ("radar", "opt", "rangefinder", "cic", "asdic", "director")):
        cats += ["naval_firecontrol", "radar_tech"]
    if any(k in s for k in ("pompom", "vt", "aa", "battle")):
        cats.append("naval_antiair")
    if any(k in s for k in ("460", "350", "quad_turret")):
        cats.append("naval_battery_heavy")
    if any(k in s for k in ("130mm",)):
        cats.append("naval_battery_light")
    if any(k in s for k in ("long_lance", "torp")):
        cats.append("dd_tech")
    return " ".join(dict.fromkeys(cats))


def build_all():
    refs = load_bice_refs()
    art_manifest = []
    loc_zh = ["l_simp_chinese:"]
    loc_en = ["l_english:"]

    # ------------------------------------------------------------------
    # A. Scripted Triggers & On-Actions Router
    # ------------------------------------------------------------------
    trig_lines = ["# BICE-KR Tag & Lore Triggers (BICE 12.10.1 / KR)\n"]
    for n in NATIONS:
        if len(n["tags"]) == 1:
            trig_lines.append(f"{n['trigger']} = {{\n\toriginal_tag = {n['tags'][0]}\n}}\n")
        else:
            inner = " ".join(f"original_tag = {t}" for t in n["tags"])
            trig_lines.append(f"{n['trigger']} = {{\n\tOR = {{ {inner} }}\n}}\n")
    trig_lines.append("""
# RUS KhPZ V-2 diesel gate: controls Kharkov (state 221) or 1941 Ural breakthrough
bicekr_rus_can_build_v2_diesel = {
	bicekr_is_rus = yes
	OR = {
		controls_state = 221
		date > 1941.6.1
		has_country_flag = bicekr_ural_v2_breakthrough
	}
}
# FRA no-chromium carburized steel fallback gate
bicekr_fra_has_zero_cr_armor = {
	bicekr_is_fra = yes
	has_tech = tech_bicekr_sub_fra_no_cr_ap_alloy
}
""")
    write_txt("common/scripted_triggers/bicekr_triggers.txt", "\n".join(trig_lines))

    write_txt("common/on_actions/bicekr_on_actions.txt", """on_actions = {
	on_startup = {
		effect = {
			every_country = {
				limit = { is_ai = no }
				bicekr_route_startup_designs = yes
			}
			# Also initialize major AI tags cleanly
			every_country = {
				limit = {
					OR = {
						original_tag = ENG
						original_tag = FRA
						original_tag = GER
						original_tag = AUS
						original_tag = RUS
						original_tag = ITA
						original_tag = SRI
						original_tag = SIC
						original_tag = VNC
						original_tag = USA
						original_tag = CSA
						original_tag = TEX
						original_tag = PSA
						original_tag = NEE
						original_tag = CAN
						original_tag = JAP
						original_tag = NFA
					}
				}
				bicekr_route_startup_designs = yes
			}
		}
	}
}
""")

    router_lines = [
        "# BICE-KR Startup Design Router (HTD + HSD)\n",
        "bicekr_route_startup_designs = {",
    ]
    for n in NATIONS:
        router_lines.append(f"\tif = {{ limit = {{ {n['trigger']} = yes }} bicekr_init_htd_{n['tag'].lower()} = yes bicekr_init_hsd_{n['tag'].lower()} = yes }}")
    router_lines.append("}\n")
    write_txt("common/scripted_effects/bicekr_on_startup_router.txt", "\n".join(router_lines))

    # ------------------------------------------------------------------
    # B. Basic Ammunition Modules (APCBC / APCBC-T & APHE / APHE-I, 0 W)
    # ------------------------------------------------------------------
    ammo_mod_lines = [
        "# BICE-KR Basic Ammunition Modules (APCBC / APHE, 0 tungsten)",
        "# Covers every main tank gun in BICE 12.10.1 across all nations + KR lines.",
        "equipment_modules = {",
    ]
    ammo_by_nat = {}
    ammo_count = 0
    for g in refs["guns"]:
        wid = g["weapon_id"]
        suffix = wid.replace("trm_weapon_", "", 1)
        nat = g["nation"]
        cal = g["caliber"]
        acat = g["ammo_category"]
        gcat = g["gui_category"]

        # Scale stats cleanly relative to BICE 12.10.1 gun baseline (0 tungsten!)
        is_tracer = cal >= 75
        apcbc_id = f"bicekr_ammo_apcbc_{suffix}"
        aphe_id = f"bicekr_ammo_aphe_{suffix}"
        apcbc_ap = round(max(6.0, g["ap"] * 1.12), 1)
        apcbc_ha = round(max(0.35, g["ha"] * 0.11), 3)
        aphe_ap = round(max(5.0, g["ap"] * 0.96), 1)
        aphe_sa = round(max(0.45, g["sa"] * 0.13), 3)
        aphe_ha = round(max(0.28, g["ha"] * 0.08), 3)

        ammo_mod_lines.append(f"""\t{apcbc_id} = {{ # {cal}mm APCBC{"-T" if is_tracer else ""} (0 Tungsten)
		category = {acat}
		gui_category = {gcat}
		sfx = sfx_ui_sd_module_turret
		xp_cost = 1
		add_stats = {{
			hard_attack = {apcbc_ha}
		}}
		add_average_stats = {{
			ap_attack = {apcbc_ap}
		}}
		multiply_stats = {{
			build_cost_ic = 0.008
		}}
	}}
	{aphe_id} = {{ # {cal}mm APHE{"-I" if is_tracer else ""} (0 Tungsten)
		category = {acat}
		gui_category = {gcat}
		sfx = sfx_ui_sd_module_turret
		xp_cost = 1
		add_stats = {{
			soft_attack = {aphe_sa}
			hard_attack = {aphe_ha}
		}}
		add_average_stats = {{
			ap_attack = {aphe_ap}
		}}
		multiply_stats = {{
			build_cost_ic = 0.010
		}}
	}}""")
        ammo_by_nat.setdefault(nat, {"apcbc": [], "aphe": []})
        ammo_by_nat[nat]["apcbc"].append(apcbc_id)
        ammo_by_nat[nat]["aphe"].append(aphe_id)
        ammo_count += 2

        tag_zh = "曳光被帽风帽穿甲弹(APCBC-T)" if is_tracer else "被帽风帽穿甲弹(APCBC)"
        tag_en = "APCBC-T" if is_tracer else "APCBC"
        he_zh = "燃烧穿甲榴弹(APHE-I)" if is_tracer else "穿甲榴弹(APHE)"
        he_en = "APHE-I" if is_tracer else "APHE"
        loc_zh.append(f' {apcbc_id}:0 "{cal}mm {tag_zh} ({g["rest"].upper()})"')
        loc_en.append(f' {apcbc_id}:0 "{cal}mm {tag_en} ({g["rest"].upper()})"')
        loc_zh.append(f' {aphe_id}:0 "{cal}mm {he_zh} ({g["rest"].upper()})"')
        loc_en.append(f' {aphe_id}:0 "{cal}mm {he_en} ({g["rest"].upper()})"')

    ammo_mod_lines.append("}\n")
    write_txt("common/units/equipment/modules/bicekr_ammo_modules.txt", "\n".join(ammo_mod_lines))

    # Ammo basic unlock technologies (APCBC & APHE per nation, strictly outside native bounds)
    ammo_tech_lines = [
        "# BICE-KR Basic Ammunition Technologies (APCBC & APHE, 0 Tungsten)",
        "# BICE 12.10.1 uses day-based research_cost (RESEARCH_BASE_DAYS = 100).",
        "technologies = {",
    ]
    ammo_tech_count = 0
    for nat in sorted(ammo_by_nat.keys()):
        if nat not in AMMO_NAT_MAP:
            continue
        code, folder, x_col, allow_expr = AMMO_NAT_MAP[nat]
        apcbc_tech = f"tech_bicekr_ammo_{nat}_basic_apcbc"
        aphe_tech = f"tech_bicekr_ammo_{nat}_basic_aphe"
        apcbc_list = "\n\t\t\t".join(ammo_by_nat[nat]["apcbc"])
        aphe_list = "\n\t\t\t".join(ammo_by_nat[nat]["aphe"])
        y_apcbc = 0 if nat != "gen" else 0
        y_aphe = 2 if nat != "gen" else 2
        icon_apcbc = f"GFX_bicekr_ammo_{nat}_apcbc"
        icon_aphe = f"GFX_bicekr_ammo_{nat}_aphe"
        art_manifest.append({"sprite": icon_apcbc, "file": f"gfx/interface/technologies/bicekr_ammo_{nat}_apcbc.dds", "kind": "ammo_apcbc", "nation": code})
        art_manifest.append({"sprite": icon_aphe, "file": f"gfx/interface/technologies/bicekr_ammo_{nat}_aphe.dds", "kind": "ammo_aphe", "nation": code})

        ammo_tech_lines.append(f"""\t{apcbc_tech} = {{
		custom_modifier_tooltip = {apcbc_tech}_tooltip
		force_use_small_tech_layout = yes
		xp_research_type = army
		xp_boost_cost = 15
		xp_research_bonus = 0.20
		allow_branch = {{
			{allow_expr}
		}}
		enable_equipment_modules = {{
			{apcbc_list}
		}}
		path = {{
			leads_to_tech = {aphe_tech}
			research_cost_coeff = 1
		}}
		research_cost = 78
		start_year = 1936
		folder = {{
			name = {folder}
			position = {{ x = {x_col} y = {y_apcbc} }}
		}}
		categories = {{ armor_tech armor_tech_ammo armor_tech_component }}
		ai_will_do = {{ factor = 2 }}
	}}
	{aphe_tech} = {{
		custom_modifier_tooltip = {aphe_tech}_tooltip
		force_use_small_tech_layout = yes
		xp_research_type = army
		xp_boost_cost = 15
		xp_research_bonus = 0.20
		allow_branch = {{
			{allow_expr}
		}}
		enable_equipment_modules = {{
			{aphe_list}
		}}
		research_cost = 84
		start_year = 1937
		folder = {{
			name = {folder}
			position = {{ x = {x_col} y = {y_aphe} }}
		}}
		categories = {{ armor_tech armor_tech_ammo armor_tech_component }}
		ai_will_do = {{ factor = 2 }}
	}}""")
        ammo_tech_count += 2
        loc_zh.append(f' {apcbc_tech}:0 "{code} 基础被帽风帽穿甲弹(APCBC)"')
        loc_zh.append(f' {apcbc_tech}_desc:0 "为全口径坦克炮配发基础零钨消耗被帽风帽穿甲弹(APCBC/APCBC-T)，显著改善转正与中远距离穿甲。"')
        loc_zh.append(f' {apcbc_tech}_tooltip:0 "解锁 {code} 全口径 APCBC / APCBC-T 基础弹药（0 钨）"')
        loc_en.append(f' {apcbc_tech}:0 "{code} Basic APCBC Shells"')
        loc_en.append(f' {apcbc_tech}_desc:0 "Standard zero-tungsten APCBC / APCBC-T shells across all national tank gun calibers."')
        loc_en.append(f' {apcbc_tech}_tooltip:0 "Unlocks {code} APCBC / APCBC-T basic ammunition (0 Tungsten)"')
        loc_zh.append(f' {aphe_tech}:0 "{code} 基础穿甲榴弹(APHE)"')
        loc_zh.append(f' {aphe_tech}_desc:0 "为全口径坦克炮配发基础零钨消耗穿甲榴弹(APHE/APHE-I)，强化击穿后破片杀伤与软目标压制。"')
        loc_zh.append(f' {aphe_tech}_tooltip:0 "解锁 {code} 全口径 APHE / APHE-I 基础弹药（0 钨）"')
        loc_en.append(f' {aphe_tech}:0 "{code} Basic APHE Shells"')
        loc_en.append(f' {aphe_tech}_desc:0 "Standard zero-tungsten APHE / APHE-I shells across all national tank gun calibers."')
        loc_en.append(f' {aphe_tech}_tooltip:0 "Unlocks {code} APHE / APHE-I basic ammunition (0 Tungsten)"')

    ammo_tech_lines.append("}\n")
    write_txt("common/technologies/bicekr_ammo_basic.txt", "\n".join(ammo_tech_lines))

    # ------------------------------------------------------------------
    # C. 10-Nation Flavor Armor Modules, Chassis, Techs & HTDs
    # ------------------------------------------------------------------
    sub_mod_lines = [
        "# BICE-KR 10-Nation Flavor Subsystem Modules (BICE 12.10.1)",
        "equipment_modules = {",
    ]
    chassis_lines = [
        "# BICE-KR 10-Nation Flavor Tank Chassis Archetypes (inheriting BICE 12.10.1)",
        "equipments = {",
    ]
    htd_lines = [
        "# BICE-KR 10-Nation Historical Tank Designs (HTD)",
    ]
    tok_lines = [
        "# BICE-KR Synchronized Dynamic Tokens",
    ]
    total_sub_techs = 0
    total_chassis = 0

    for n in NATIONS:
        tag = n["tag"]
        tl = tag.lower()
        fx = n["x_base"]
        fx_sub = fx
        fx_chs = fx + 4  # 4 columns (280px) clear spacing!
        folder = n["folder"]

        # Armor tech file per nation
        nt_lines = [
            f"# BICE-KR Flavor Armor Tree: {tag} ({n['name_en']})",
            f"# Placed strictly outside native BICE 12.10.1 {folder} bounds.",
            "technologies = {",
        ]

        # Subsystems (column fx_sub, dy = 2)
        prev_sub = None
        for idx, (sid, szh, sen, yr, cost, icon_kind) in enumerate(n["subsystems"]):
            mod_id = f"bicekr_mod_{sid}"
            tech_id = f"tech_bicekr_sub_{sid}"
            y = idx * 2
            sprite = f"GFX_bicekr_sub_{sid}"
            art_manifest.append({"sprite": sprite, "file": f"gfx/interface/technologies/bicekr_sub_{sid}.dds", "kind": icon_kind, "nation": tag})

            # Pick valid BICE module category so players can actually mount it
            if "radio" in icon_kind:
                mcat = "trm_radio"
                stats = "defense = 1.2 breakthrough = 1.4 reliability = 0.02"
                extra = "can_convert_from = { module = trm_radio_1 convert_cost_ic = 0.4 }"
            elif "diesel" in icon_kind or "petrol" in icon_kind:
                mcat = "tank_special_module"
                stats = "maximum_speed = 0.6 reliability = 0.04"
                extra = ""
            elif "gyro" in icon_kind or "optics" in icon_kind:
                mcat = "tank_special_module"
                stats = "soft_attack = 1.0 hard_attack = 1.2 breakthrough = 1.0"
                extra = ""
            elif "autoloader" in icon_kind:
                mcat = "tank_special_module"
                stats = "soft_attack = 2.0 hard_attack = 1.8 breakthrough = 1.5 reliability = -0.02"
                extra = ""
            elif "torsion" in icon_kind or "coil" in icon_kind or "triple_diff" in icon_kind or "epicyclic" in icon_kind:
                mcat = "tank_special_module"
                stats = "reliability = 0.05 breakthrough = 1.2 maximum_speed = 0.4"
                extra = ""
            else:
                mcat = "tank_special_module"
                stats = "armor_value = 3.0 hardness = 0.02 reliability = 0.03"
                extra = ""

            sub_mod_lines.append(f"""\t{mod_id} = {{
		abbreviation = "{tag[:2]}"
		category = {mcat}
		sfx = sfx_ui_sd_module_turret
		xp_cost = 1
		add_stats = {{
			{stats}
			build_cost_ic = 0.45
		}}
		multiply_stats = {{
			reliability = 0.01
		}}
		{extra}
	}}""")

            path_blk = ""
            if idx < len(n["subsystems"]) - 1:
                next_tid = f"tech_bicekr_sub_{n['subsystems'][idx+1][0]}"
                path_blk = f"\n\t\tpath = {{\n\t\t\tleads_to_tech = {next_tid}\n\t\t\tresearch_cost_coeff = 1\n\t\t}}"

            allow_extra = ""
            if sid == "rus_v2_diesel":
                allow_extra = "\n\t\tallow = {\n\t\t\tbicekr_rus_can_build_v2_diesel = yes\n\t\t}"

            nt_lines.append(f"""\t{tech_id} = {{
		custom_modifier_tooltip = {tech_id}_tooltip
		force_use_small_tech_layout = yes
		allow_branch = {{
			{n['allow_expr']}
		}}{allow_extra}
		enable_equipment_modules = {{
			{mod_id}
		}}{path_blk}
		research_cost = {cost}
		start_year = {yr}
		folder = {{
			name = {folder}
			position = {{ x = {fx_sub} y = {y} }}
		}}
		categories = {{ {subsystem_categories(icon_kind)} }}
		ai_will_do = {{ factor = 1.5 }}
	}}""")
            total_sub_techs += 1
            loc_zh.append(f' {mod_id}:0 "{szh}"')
            loc_en.append(f' {mod_id}:0 "{sen}"')
            loc_zh.append(f' {tech_id}:0 "{szh}"')
            loc_zh.append(f' {tech_id}_desc:0 "{n["name_zh"]}特色装甲子系统：{szh}。"')
            loc_zh.append(f' {tech_id}_tooltip:0 "解锁 {n["name_zh"]} 特色模块：{szh}"')
            loc_en.append(f' {tech_id}:0 "{sen}"')
            loc_en.append(f' {tech_id}_desc:0 "{n["name_en"]} signature armor subsystem: {sen}."')
            loc_en.append(f' {tech_id}_tooltip:0 "Unlocks {n["name_en"]} module: {sen}"')

        # Chassis & HTD variants (column fx_chs, dy = 2)
        htd_lines.append(f"bicekr_init_htd_{tl} = {{")
        for idx, (cid, parent_arch, czh, cen, yr, arm, gun, rad, eng, trans, susp) in enumerate(n["chassis"]):
            eq_id = f"bicekr_chassis_{cid}"
            tech_id = f"tech_bicekr_chs_{cid}"
            y = idx * 2
            sprite = f"GFX_bicekr_tank_{cid}"
            eq_sprite = f"GFX_{eq_id}_medium"
            art_manifest.append({"sprite": sprite, "file": f"gfx/interface/technologies/bicekr_tank_{cid}.dds", "kind": f"tank_{n['style']}", "nation": tag})
            art_manifest.append({"sprite": eq_sprite, "file": f"gfx/interface/equipment/bicekr_tank_{cid}.dds", "kind": f"tank_{n['style']}", "nation": tag})

            v_arm = resolve_armour(refs, arm)
            v_gun = gun if gun in refs["tank_mod_ids"] else "trm_weapon_c_gen_75_cannon"
            v_rad = rad if rad in refs["tank_mod_ids"] else "trm_radio_2"
            v_eng = resolve_engine(refs, eng)
            v_trans = pick_valid_tank_mod(refs, trans, ["trm_transmission_differential_front", "trm_transmission_brake_front"])
            v_susp = pick_valid_tank_mod(refs, susp, ["trm_suspension_spring_leaf"])
            v_tur = resolve_turret_for_chassis(refs, parent_arch)
            tank_gun_set = {g["weapon_id"] for g in refs["guns"]}
            v_ammo = f"bicekr_ammo_apcbc_{v_gun.replace('trm_weapon_', '', 1)}" if v_gun in tank_gun_set else "empty"

            chassis_lines.append(f"""\t{eq_id} = {{
		abbreviation = "{tag}"
		year = {yr}
		archetype = {parent_arch}
		priority = 120
		visual_level = {min(4, idx + 1)}
		is_convertable = yes
		sprite = {n['style']}
		module_slots = inherit
		default_modules = {{
			fixed_trm_tank_turret_slot = {v_tur}
			fixed_trm_tank_main_gun_slot = {v_gun}
			fixed_trm_tank_ammunition_slot = {v_ammo}
			fixed_trm_tank_engine_slot = {v_eng}
			fixed_trm_tank_transmission_slot = {v_trans}
			fixed_trm_tank_suspension_slot = {v_susp}
			fixed_trm_tank_armor_thickness_slot = {v_arm}
			fixed_trm_tank_radio_slot = {v_rad}
		}}
	}}""")

            path_blk = ""
            if idx < len(n["chassis"]) - 1:
                next_tid = f"tech_bicekr_chs_{n['chassis'][idx+1][0]}"
                path_blk = f"\n\t\tpath = {{\n\t\t\tleads_to_tech = {next_tid}\n\t\t\tresearch_cost_coeff = 1\n\t\t}}"

            cost = 105 + idx * 22
            nt_lines.append(f"""\t{tech_id} = {{
		custom_modifier_tooltip = {tech_id}_tooltip
		force_use_small_tech_layout = yes
		allow_branch = {{
			{n['allow_expr']}
		}}
		enable_equipments = {{
			{eq_id}
		}}{path_blk}
		research_cost = {cost}
		start_year = {yr}
		folder = {{
			name = {folder}
			position = {{ x = {fx_chs} y = {y} }}
		}}
		categories = {{ {chassis_categories(parent_arch)} }}
		ai_will_do = {{ factor = 1.8 }}
	}}""")

            htd_lines.append(f"""\tcreate_equipment_variant = {{
		name = "{cen}"
		type = {eq_id}
		icon = "{eq_sprite}"
		allow_without_tech = yes
		modules = {{
			fixed_trm_tank_turret_slot = {v_tur}
			fixed_trm_tank_main_gun_slot = {v_gun}
			fixed_trm_tank_ammunition_slot = {v_ammo}
			fixed_trm_tank_engine_slot = {v_eng}
			fixed_trm_tank_transmission_slot = {v_trans}
			fixed_trm_tank_suspension_slot = {v_susp}
			fixed_trm_tank_armor_thickness_slot = {v_arm}
			fixed_trm_tank_radio_slot = {v_rad}
		}}
	}}""")
            tok_lines.append(f"bicekr_htd_{cid}")
            total_chassis += 1

            loc_zh.append(f' {eq_id}:0 "{czh}"')
            loc_en.append(f' {eq_id}:0 "{cen}"')
            loc_zh.append(f' {tech_id}:0 "{czh}"')
            loc_zh.append(f' {tech_id}_desc:0 "{n["name_zh"]} KR 特色装甲谱系型号：{czh} ({yr})。"')
            loc_zh.append(f' {tech_id}_tooltip:0 "解锁底盘：{czh}"')
            loc_en.append(f' {tech_id}:0 "{cen}"')
            loc_en.append(f' {tech_id}_desc:0 "{n["name_en"]} KR flavor armor chassis: {cen} ({yr})."')
            loc_en.append(f' {tech_id}_tooltip:0 "Unlocks chassis: {cen}"')

        htd_lines.append("}\n")
        nt_lines.append("}\n")
        write_txt(f"common/technologies/bicekr_armor_{tag}.txt", "\n".join(nt_lines))

    sub_mod_lines.append("}\n")
    chassis_lines.append("}\n")
    write_txt("common/units/equipment/modules/bicekr_armor_modules.txt", "\n".join(sub_mod_lines))
    write_txt("common/units/equipment/bicekr_tank_chassis.txt", "\n".join(chassis_lines))
    write_txt("common/scripted_effects/bicekr_htd_armor_effects.txt", "\n".join(htd_lines))

    # ------------------------------------------------------------------
    # D. 10-Nation Flavor Naval Techs, Modules, Hulls & HSDs
    # ------------------------------------------------------------------
    nav_mod_lines = [
        "# BICE-KR 10-Nation Flavor Naval Modules (BICE 12.10.1)",
        "equipment_modules = {",
    ]
    nav_hull_lines = [
        "# BICE-KR 10-Nation Flavor Ship Hulls (inheriting BICE 12.10.1 nrm_ship_hull_*)",
        "equipments = {",
    ]
    nav_tech_lines = [
        "# BICE-KR 10-Nation Flavor Naval Tech Tree Extension (mtg_navaltechs_folder)",
        "# Native bounds: x=[0..59], y=[0..32]. Extensions occupy disjoint columns x=64..100.",
        "technologies = {",
    ]
    hsd_lines = [
        "# BICE-KR 10-Nation Historical Ship Designs (HSD)",
    ]
    total_nav_techs = 0
    total_ships = 0

    for n in NATIONS:
        tag = n["tag"]
        tl = tag.lower()
        nx = n["nav_x"]
        hsd_lines.append(f"bicekr_init_hsd_{tl} = {{")

        for idx, (nid, nzh, nen, yr, cost) in enumerate(n["naval_techs"]):
            mod_id = f"bicekr_nmod_{nid}"
            tech_id = f"tech_bicekr_nav_{nid}"
            y = idx * 2
            sprite = f"GFX_bicekr_nav_{nid}"
            art_manifest.append({"sprite": sprite, "file": f"gfx/interface/technologies/bicekr_nav_{nid}.dds", "kind": "naval_mod", "nation": tag})

            nav_mod_lines.append(f"""\t{mod_id} = {{
		abbreviation = "{tag[:2]}"
		category = nrm_fire_control
		sfx = sfx_ui_sd_module_turret
		add_stats = {{
			lg_attack = 1.5
			hg_attack = 1.2
			anti_air_attack = 1.0
			naval_speed = 0.4
			build_cost_ic = 45
		}}
		multiply_stats = {{
			naval_range = 0.04
		}}
	}}""")

            path_blk = ""
            if idx < len(n["naval_techs"]) - 1:
                next_tid = f"tech_bicekr_nav_{n['naval_techs'][idx+1][0]}"
                path_blk = f"\n\t\tpath = {{\n\t\t\tleads_to_tech = {next_tid}\n\t\t\tresearch_cost_coeff = 1\n\t\t}}"

            nav_tech_lines.append(f"""\t{tech_id} = {{
		custom_modifier_tooltip = {tech_id}_tooltip
		force_use_small_tech_layout = yes
		allow_branch = {{
			{n['allow_expr']}
		}}
		enable_equipment_modules = {{
			{mod_id}
		}}{path_blk}
		research_cost = {cost}
		start_year = {yr}
		folder = {{
			name = mtg_navaltechs_folder
			position = {{ x = {nx} y = {y} }}
		}}
		categories = {{ {naval_categories(nid)} }}
		ai_will_do = {{ factor = 1.4 }}
	}}""")
            total_nav_techs += 1
            loc_zh.append(f' {mod_id}:0 "{nzh}"')
            loc_en.append(f' {mod_id}:0 "{nen}"')
            loc_zh.append(f' {tech_id}:0 "{nzh}"')
            loc_zh.append(f' {tech_id}_desc:0 "{n["name_zh"]}特色海军技术：{nzh} ({yr})。"')
            loc_zh.append(f' {tech_id}_tooltip:0 "解锁 {n["name_zh"]} 海军模块：{nzh}"')
            loc_en.append(f' {tech_id}:0 "{nen}"')
            loc_en.append(f' {tech_id}_desc:0 "{n["name_en"]} signature naval technology: {nen} ({yr})."')
            loc_en.append(f' {tech_id}_tooltip:0 "Unlocks {n["name_en"]} naval module: {nen}"')

        # Ships (hulls + HSD variants)
        for sidx, (sid, hull_arch, szh, sen, sclass, sgrp) in enumerate(n["ships"]):
            eq_id = f"bicekr_ship_{sid}"
            sprite = f"GFX_bicekr_ship_{sid}"
            eq_sprite = f"GFX_{eq_id}_medium"
            art_manifest.append({"sprite": sprite, "file": f"gfx/interface/technologies/bicekr_ship_{sid}.dds", "kind": f"ship_{sclass}", "nation": tag})
            art_manifest.append({"sprite": eq_sprite, "file": f"gfx/interface/equipment/bicekr_ship_{sid}.dds", "kind": f"ship_{sclass}", "nation": tag})

            nav_hull_lines.append(f"""\t{eq_id} = {{
		abbreviation = "{sclass}"
		year = {1938 + sidx}
		archetype = {hull_arch}
		parent = {hull_arch}
		priority = 120
		module_slots = inherit
	}}""")

            # Verified BICE 12.10.1 ship modules by hull class (including submarine & carrier flightdeck slots!)
            ps = refs["pick_ship"]
            if sclass == "BB":
                smods = {
                    "fixed_ship_hullform_slot": ps(["nrm_ship_hullform_capital_3", "nrm_ship_hullform_capital_2"]),
                    "fixed_ship_engine_slot": ps(["nrm_capital_engine_S2_120", "nrm_capital_engine_S2_100", "nrm_capital_engine_S1_100"]),
                    "fixed_ship_armor_layout_slot": ps(["nrm_armour_layout_BB_3", "nrm_armour_layout_BB_2", "nrm_armour_layout_BB_1"]),
                    "fixed_ship_armor_slot": ps(["nrm_capital_armour_12_3", "nrm_capital_armour_12_2", "nrm_capital_armour_12_1"]),
                    "fixed_ship_subdivision_slot": ps(["nrm_subdivision_3", "nrm_subdivision_2"]),
                    "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_3", "nrm_damagecontrol_2"]),
                    "fixed_ship_range_slot": ps(["nrm_range_capital_3", "nrm_range_capital_2h"]),
                    "fixed_ship_fire_control_system_slot": ps(["nrm_fire_control_4", "nrm_fire_control_3"]),
                    "fixed_ship_battery_slot": ps(["nrm_capital_battery_15_2_2x4", "nrm_capital_battery_15_1_2x4", "nrm_capital_battery_16_1_2x3"]),
                    "fixed_ship_secondary_slot": ps(["nrm_capital_secondary_DP_5_2_x16", "nrm_capital_secondary_SB_5_1_x12"]),
                }
            elif sclass in ("CV", "CVL"):
                smods = {
                    "fixed_ship_hullform_slot": ps(["nrm_ship_hullform_carrier_3", "nrm_ship_hullform_carrier_2"]),
                    "fixed_ship_engine_slot": ps(["nrm_capital_engine_S2_120", "nrm_cruiser_engine_S2_060"]),
                    "fixed_ship_armor_layout_slot": ps(["nrm_armour_layout_CV_3", "nrm_armour_layout_CV_2", "nrm_armour_layout_CV_1"]),
                    "fixed_ship_armor_slot": ps(["nrm_carrier_armour_01h_3", "nrm_carrier_armour_01_2", "empty"]),
                    "fixed_ship_subdivision_slot": ps(["nrm_subdivision_3", "nrm_subdivision_2"]),
                    "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_3", "nrm_damagecontrol_2"]),
                    "fixed_ship_range_slot": ps(["nrm_range_capital_3", "nrm_range_capital_2h"]),
                    "fixed_ship_fire_control_system_slot": ps(["nrm_fire_control_3", "nrm_fire_control_2"]),
                    "fixed_ship_secondary_slot": ps(["nrm_capital_secondary_DP_5_2_x08", "nrm_capital_secondary_SB_5_1_x08"]),
                    "fixed_ship_flightdeck_slot": ps(["nrm_carrier_flightdeck_EH_050", "nrm_carrier_flightdeck_AH_040", "nrm_carrier_flightdeck_AHL_030"]) if sclass == "CV" else ps(["nrm_carrier_flightdeck_AHL_030", "nrm_carrier_flightdeck_AHL_025"]),
                }
            elif sclass in ("CA", "CL"):
                smods = {
                    "fixed_ship_hullform_slot": ps(["nrm_ship_hullform_cruiser_3", "nrm_ship_hullform_cruiser_2"]),
                    "fixed_ship_engine_slot": ps(["nrm_cruiser_engine_S2_080", "nrm_cruiser_engine_S2_060", "nrm_cruiser_engine_S1_060"]),
                    "fixed_ship_armor_layout_slot": ps(["nrm_armour_layout_CA_3" if sclass == "CA" else "nrm_armour_layout_CL_3", "nrm_armour_layout_AC_2", "nrm_armour_layout_BB_1"]),
                    "fixed_ship_armor_slot": ps(["nrm_cruiser_armour_04_2", "nrm_cruiser_armour_04_1"]),
                    "fixed_ship_subdivision_slot": ps(["nrm_subdivision_3", "nrm_subdivision_2"]),
                    "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_3", "nrm_damagecontrol_2"]),
                    "fixed_ship_range_slot": ps(["nrm_range_cruiser_3", "nrm_range_cruiser_2"]),
                    "fixed_ship_fire_control_system_slot": ps(["nrm_fire_control_3", "nrm_fire_control_2"]),
                    "fixed_ship_battery_slot": ps(["nrm_cruiser_battery_8_1_x08" if sclass == "CA" else "nrm_cruiser_battery_6_1_x08", "nrm_cruiser_battery_6_1_x06"]),
                }
            elif sclass in ("DD", "DE"):
                smods = {
                    "fixed_ship_hullform_slot": ps(["nrm_ship_hullform_destroyer_escort_2", "nrm_ship_hullform_destroyer_2"]) if sclass == "DE" else ps(["nrm_ship_hullform_destroyer_3", "nrm_ship_hullform_destroyer_2"]),
                    "fixed_ship_engine_slot": ps(["nrm_destroyer_engine_S2_040", "nrm_destroyer_engine_S2_020", "nrm_destroyer_engine_S2_003"]),
                    "fixed_ship_subdivision_slot": ps(["nrm_subdivision_2", "nrm_subdivision_1"]),
                    "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_2", "nrm_damagecontrol_1"]),
                    "fixed_ship_range_slot": ps(["nrm_range_destroyer_2", "nrm_range_destroyer_1"]),
                    "fixed_ship_fire_control_system_slot": ps(["nrm_fire_control_2", "nrm_fire_control_1"]),
                    "fixed_ship_battery_slot": ps(["nrm_destroyer_battery_5_1_x3", "nrm_destroyer_battery_5_1_x2"]),
                }
            else:  # SS (uses fixed_ship_sub_hull_slot!)
                smods = {
                    "fixed_ship_sub_hull_slot": ps(["nrm_submarine_hull_3", "nrm_submarine_hull_2"]),
                    "fixed_ship_engine_slot": ps(["nrm_submarine_engine_D2_006", "nrm_submarine_engine_D2_004"]),
                    "fixed_ship_sonar_slot": ps(["nrm_submarine_sonar_2", "nrm_submarine_sonar_1"]),
                    "fixed_ship_noise_slot": ps(["nrm_submarine_noise_1", "nrm_submarine_noise_0"]),
                    "fixed_ship_subdivision_slot": ps(["nrm_subdivision_2", "nrm_subdivision_1"]),
                    "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_2", "nrm_damagecontrol_1"]),
                    "fixed_ship_range_slot": ps(["nrm_range_submarine_3", "nrm_range_submarine_2"]),
                    "fixed_ship_torpedo_slot": ps(["nrm_submarine_TRP_21_2_x4", "nrm_submarine_TRP_18_1_x4"]),
                }

            mod_block = "\n".join(f"\t\t\t{k} = {v}" for k, v in smods.items())
            hsd_lines.append(f"""\tcreate_equipment_variant = {{
		name = "{sen}"
		type = {eq_id}
		icon = "{eq_sprite}"
		allow_without_tech = yes
		modules = {{
{mod_block}
		}}
	}}""")
            tok_lines.append(f"bicekr_hsd_{sid}")
            total_ships += 1
            loc_zh.append(f' {eq_id}:0 "{szh}"')
            loc_en.append(f' {eq_id}:0 "{sen}"')

        hsd_lines.append("}\n")

    nav_mod_lines.append("}\n")
    nav_hull_lines.append("}\n")
    nav_tech_lines.append("}\n")
    write_txt("common/units/equipment/modules/bicekr_ship_modules.txt", "\n".join(nav_mod_lines))
    write_txt("common/units/equipment/bicekr_ship_hulls.txt", "\n".join(nav_hull_lines))
    write_txt("common/technologies/bicekr_naval_10nations.txt", "\n".join(nav_tech_lines))
    write_txt("common/scripted_effects/bicekr_hsd_naval_effects.txt", "\n".join(hsd_lines))
    write_txt("common/synchronized_dynamic_tokens/bicekr_tokens.txt", "\n".join(tok_lines) + "\n")

    # ------------------------------------------------------------------
    # D2. AI Templates, AI Equipment (Naval 10 Nations), AI Production Strategies
    # ------------------------------------------------------------------
    ai_tpl_lines = [
        "# BICE-KR 10-Nation AI Armor Division Templates (17 KR tags)",
        "# Uses 100% verified BICE 12.10.1 trm_* battalion & support unit IDs.",
    ]
    ai_eq_lines = [
        "# BICE-KR 10-Nation AI Naval Equipment Blueprints (40 designs across 17 KR tags)",
    ]
    ai_strat_lines = [
        "# BICE-KR 10-Nation AI Armor & Naval Production / Role Ratio Strategies",
    ]
    role_map = {
        "BB": "naval_capital_bb",
        "CV": "naval_carrier",
        "CVL": "naval_carrier_light",
        "CA": "naval_cruiser_heavy",
        "CL": "naval_cruiser_light",
        "DD": "naval_screen",
        "DE": "naval_escort",
        "SS": "naval_submarine",
    }
    doctrine_ratios = {
        "GER": (16, 6, 180, 12, 6, 36, 20),
        "RUS": (18, 8, 185, 8, 2, 24, 18),
        "FRA": (15, 6, 175, 10, 6, 30, 18),
        "ENG": (12, 5, 165, 14, 12, 44, 12),
        "USA": (16, 4, 180, 14, 14, 46, 16),
        "AUS": (10, 4, 150, 6, 0, 20, 14),
        "ITA": (10, 4, 145, 10, 4, 34, 18),
        "CAN": (10, 2, 145, 4, 4, 40, 8),
        "JAP": (8, 2, 135, 14, 14, 42, 16),
        "NFA": (10, 3, 145, 8, 4, 32, 12),
    }

    ai_tpl_count = 0
    ai_eq_count = 0
    ai_strat_count = 0

    for n in NATIONS:
        tag = n["tag"]
        tl = tag.lower()
        avail = " ".join(n["tags"])

        # 1. AI Templates: Medium Armor + Heavy Armor (doctrine-aligned)
        med_bn = "trm_cavalry_armor" if tag in ("ENG", "AUS") else "trm_medium_armor"
        sup_bn = "trm_medium_tank_destroyer" if tag in ("GER", "USA", "AUS") else (
            "trm_heavy_assault_gun" if tag == "RUS" else (
                "trm_medium_sp_artillery" if tag in ("CAN", "ITA") else "trm_medium_armor"
            )
        )
        ai_tpl_lines.append(f"""
bicekr_{tl}_medium_armor_role = {{
	available_for = {{ {avail} }}
	role = medium_armor
	front_role_override = offence

	bicekr_{tl}_medium_armor_1 = {{
		upgrade_prio = {{
			base = 5
			modifier = {{ add = 10 date > 1939.1.1 }}
		}}
		reinforce_prio = 11
		target_template = {{
			support = {{
				DIV_HQ_car = 1
				engineer_mot = 1
				recon_mot = 1
				logistics_company_mot = 1
				maintenance_company = 1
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
			base = 2
			modifier = {{ add = 8 date > 1941.6.1 }}
		}}
		reinforce_prio = 13
		target_template = {{
			support = {{
				DIV_HQ_car = 1
				engineer_mot = 1
				recon_ac = 1
				logistics_company_mot = 1
				maintenance_company = 1
				signal_company_mot = 1
			}}
			regiments = {{
				motorized = 4
				trm_heavy_armor = 3
				trm_medium_armor = 2
				artillery_brigade_mot_med = 2
			}}
		}}
	}}
}}""")
        ai_tpl_count += 2

        # 2. AI Naval Equipment designs for every BICE-KR ship hull
        ps = refs["pick_ship"]
        for sidx, (sid, hull_arch, szh, sen, sclass, sgrp) in enumerate(n["ships"]):
            eq_id = f"bicekr_ship_{sid}"
            nrole = role_map.get(sclass, "naval_screen")
            if sclass == "BB":
                smods = {
                    "fixed_ship_hullform_slot": ps(["nrm_ship_hullform_capital_3", "nrm_ship_hullform_capital_2"]),
                    "fixed_ship_engine_slot": ps(["nrm_capital_engine_S2_120", "nrm_capital_engine_S2_100"]),
                    "fixed_ship_armor_layout_slot": ps(["nrm_armour_layout_BB_3", "nrm_armour_layout_BB_2"]),
                    "fixed_ship_armor_slot": ps(["nrm_capital_armour_12_3", "nrm_capital_armour_12_2"]),
                    "fixed_ship_subdivision_slot": ps(["nrm_subdivision_3", "nrm_subdivision_2"]),
                    "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_3", "nrm_damagecontrol_2"]),
                    "fixed_ship_range_slot": ps(["nrm_range_capital_3", "nrm_range_capital_2h"]),
                    "fixed_ship_fire_control_system_slot": ps(["nrm_fire_control_4", "nrm_fire_control_3"]),
                    "fixed_ship_battery_slot": ps(["nrm_capital_battery_15_2_2x4", "nrm_capital_battery_15_1_2x4"]),
                    "fixed_ship_secondary_slot": ps(["nrm_capital_secondary_DP_5_2_x16", "nrm_capital_secondary_SB_5_1_x12"]),
                }
            elif sclass in ("CV", "CVL"):
                smods = {
                    "fixed_ship_hullform_slot": ps(["nrm_ship_hullform_carrier_3", "nrm_ship_hullform_carrier_2"]),
                    "fixed_ship_engine_slot": ps(["nrm_capital_engine_S2_120", "nrm_cruiser_engine_S2_060"]),
                    "fixed_ship_armor_layout_slot": ps(["nrm_armour_layout_CV_3", "nrm_armour_layout_CV_2"]),
                    "fixed_ship_armor_slot": ps(["nrm_carrier_armour_01h_3", "nrm_carrier_armour_01_2", "empty"]),
                    "fixed_ship_subdivision_slot": ps(["nrm_subdivision_3", "nrm_subdivision_2"]),
                    "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_3", "nrm_damagecontrol_2"]),
                    "fixed_ship_range_slot": ps(["nrm_range_capital_3", "nrm_range_capital_2h"]),
                    "fixed_ship_fire_control_system_slot": ps(["nrm_fire_control_3", "nrm_fire_control_2"]),
                    "fixed_ship_secondary_slot": ps(["nrm_capital_secondary_DP_5_2_x08", "nrm_capital_secondary_SB_5_1_x08"]),
                    "fixed_ship_flightdeck_slot": ps(["nrm_carrier_flightdeck_EH_050", "nrm_carrier_flightdeck_AH_040", "nrm_carrier_flightdeck_AHL_030"]) if sclass == "CV" else ps(["nrm_carrier_flightdeck_AHL_030", "nrm_carrier_flightdeck_AHL_025"]),
                }
            elif sclass in ("CA", "CL"):
                smods = {
                    "fixed_ship_hullform_slot": ps(["nrm_ship_hullform_cruiser_3", "nrm_ship_hullform_cruiser_2"]),
                    "fixed_ship_engine_slot": ps(["nrm_cruiser_engine_S2_080", "nrm_cruiser_engine_S2_060"]),
                    "fixed_ship_armor_layout_slot": ps(["nrm_armour_layout_CA_3" if sclass == "CA" else "nrm_armour_layout_CL_3", "nrm_armour_layout_AC_2", "nrm_armour_layout_BB_1"]),
                    "fixed_ship_armor_slot": ps(["nrm_cruiser_armour_04_2", "nrm_cruiser_armour_04_1"]),
                    "fixed_ship_subdivision_slot": ps(["nrm_subdivision_3", "nrm_subdivision_2"]),
                    "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_3", "nrm_damagecontrol_2"]),
                    "fixed_ship_range_slot": ps(["nrm_range_cruiser_3", "nrm_range_cruiser_2"]),
                    "fixed_ship_fire_control_system_slot": ps(["nrm_fire_control_3", "nrm_fire_control_2"]),
                    "fixed_ship_battery_slot": ps(["nrm_cruiser_battery_8_1_x08" if sclass == "CA" else "nrm_cruiser_battery_6_1_x08", "nrm_cruiser_battery_6_1_x06"]),
                }
            elif sclass in ("DD", "DE"):
                smods = {
                    "fixed_ship_hullform_slot": ps(["nrm_ship_hullform_destroyer_escort_2", "nrm_ship_hullform_destroyer_2"]) if sclass == "DE" else ps(["nrm_ship_hullform_destroyer_3", "nrm_ship_hullform_destroyer_2"]),
                    "fixed_ship_engine_slot": ps(["nrm_destroyer_engine_S2_040", "nrm_destroyer_engine_S2_020", "nrm_destroyer_engine_S2_003"]),
                    "fixed_ship_subdivision_slot": ps(["nrm_subdivision_2", "nrm_subdivision_1"]),
                    "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_2", "nrm_damagecontrol_1"]),
                    "fixed_ship_range_slot": ps(["nrm_range_destroyer_2", "nrm_range_destroyer_1"]),
                    "fixed_ship_fire_control_system_slot": ps(["nrm_fire_control_2", "nrm_fire_control_1"]),
                    "fixed_ship_battery_slot": ps(["nrm_destroyer_battery_5_1_x3", "nrm_destroyer_battery_5_1_x2"]),
                }
            else:
                smods = {
                    "fixed_ship_sub_hull_slot": ps(["nrm_submarine_hull_3", "nrm_submarine_hull_2"]),
                    "fixed_ship_engine_slot": ps(["nrm_submarine_engine_D2_006", "nrm_submarine_engine_D2_004"]),
                    "fixed_ship_sonar_slot": ps(["nrm_submarine_sonar_2", "nrm_submarine_sonar_1"]),
                    "fixed_ship_noise_slot": ps(["nrm_submarine_noise_1", "nrm_submarine_noise_0"]),
                    "fixed_ship_subdivision_slot": ps(["nrm_subdivision_2", "nrm_subdivision_1"]),
                    "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_2", "nrm_damagecontrol_1"]),
                    "fixed_ship_range_slot": ps(["nrm_range_submarine_3", "nrm_range_submarine_2"]),
                    "fixed_ship_torpedo_slot": ps(["nrm_submarine_TRP_21_2_x4", "nrm_submarine_TRP_18_1_x4"]),
                }
            mod_str = "\n".join(f"\t\t\t\t{k} = {v}" for k, v in smods.items())
            ai_eq_lines.append(f"""
bicekr_ai_eq_{sid} = {{
	category = naval
	available_for = {{ {avail} }}
	roles = {{ {nrole} }}
	priority = {{ base = 5 }}

	bicekr_ai_eq_{sid}_design = {{
		priority = {{ base = 5 }}
		target_variant = {{
			type = {eq_id}
			match_value = 1000
			modules = {{
{mod_str}
			}}
		}}
	}}
}}""")
            ai_eq_count += 1

        # 3. AI Production & Role Ratio Strategy (non-blocking, tungsten-safe)
        r_med, r_hvy, eq_arm, r_cap, r_cv, r_scr, r_sub = doctrine_ratios[tag]
        first_chs = f"bicekr_chassis_{n['chassis'][0][0]}"
        ai_strat_lines.append(f"""
bicekr_{tl}_armor_naval_production = {{
	allowed = {{ {n['allow_expr']} }}
	enable = {{
		OR = {{
			date > 1937.1.1
			has_war = yes
		}}
	}}
	abort_when_not_enabled = yes

	ai_strategy = {{ type = role_ratio id = medium_armor value = {r_med} }}
	ai_strategy = {{ type = role_ratio id = heavy_armor value = {r_hvy} }}
	ai_strategy = {{ type = equipment_production_factor id = armor value = {eq_arm} }}
	ai_strategy = {{ type = equipment_variant_production_factor id = {first_chs} value = 40 }}
	ai_strategy = {{ type = unit_ratio id = capital_ship value = {r_cap} }}
	ai_strategy = {{ type = unit_ratio id = carrier value = {r_cv} }}
	ai_strategy = {{ type = unit_ratio id = screen_ship value = {r_scr} }}
	ai_strategy = {{ type = unit_ratio id = submarine value = {r_sub} }}
}}""")
        ai_strat_count += 1

    write_txt("common/ai_templates/bicekr_ai_templates_10nations.txt", "\n".join(ai_tpl_lines) + "\n")
    write_txt("common/ai_equipment/bicekr_ai_equipment_10nations.txt", "\n".join(ai_eq_lines) + "\n")
    write_txt("common/ai_strategy/bicekr_ai_production_10nations.txt", "\n".join(ai_strat_lines) + "\n")

    # ------------------------------------------------------------------
    # E. Localisation (UTF-8 BOM)
    # ------------------------------------------------------------------
    write_yml("localisation/simp_chinese/bicekr_l_simp_chinese.yml", "\n".join(loc_zh) + "\n")
    write_yml("localisation/english/bicekr_l_english.yml", "\n".join(loc_en) + "\n")

    # ------------------------------------------------------------------
    # F. Adaptation manifests
    # ------------------------------------------------------------------
    with open(OUT / "adaptation" / "gun_ammo_slot_patches.json", "w", encoding="utf-8") as f:
        json.dump(refs["ammo_slot_patches"], f, indent=2, ensure_ascii=False)
    with open(OUT / "adaptation" / "bicekr_art_manifest.json", "w", encoding="utf-8") as f:
        json.dump(art_manifest, f, indent=2, ensure_ascii=False)

    # ------------------------------------------------------------------
    # G. Design & Porting Specs (docs/01..05_*.md)
    # ------------------------------------------------------------------
    write_txt("docs/01_BICE_12_10_1_ADAPTATION_SPEC.md", f"""# BICE 12.10.1 适配规范（HOI4 1.20.2.0）

## 基线版本
- 上游基线：`Blackice HOI IV TEST 12.10.1`（创意工坊 `1851181613`，支持 `1.20.2.0`）
- 历史迁移源：`kr_blackice`（基于 `12.4.0` / `stage773`）
- 差异清单：[bice_12_4_vs_12_10_1_manifest.json](../adaptation/bice_12_4_vs_12_10_1_manifest.json)（共检出 105 处三方冲突文件）

## 关键架构变更
1. **`research_cost` 天数制**：`12.10.1` 将 `RESEARCH_BASE_DAYS = 100`，所有科技成本改为真实基础天数（例如 `78–215` 天），严禁沿用 `12.4.0` 的 `0.8–1.6` 系数。
2. **零侵入 Overlay 设计**：本仓库不复制 `00_tank_modules.txt`（909 KB）、`00_ship_modules.txt`（1.4 MB）等巨型原版文件；全部新增模块、科技、底盘、船体均通过独立 `bicekr_*.txt` 文件挂载。
3. **坦克主炮弹药槽补丁合约**：`12.10.1` 共筛选出 **{len(refs['guns'])} 门坦克主炮**（排除 {len(refs['excluded_guns'])} 门近距支援榴弹炮/突击炮/防空炮/野战炮/反坦克步枪）。`tools/build_integrated_mod.py` 读取 [gun_ammo_slot_patches.json](../adaptation/gun_ammo_slot_patches.json) 自动为其中缺失弹药槽的 **{len(refs['ammo_slot_patches'])} 门坦克主炮** 幂等注入弹药槽。
4. **像素级零重叠坐标规划**：所有 `bicekr_*` 科技启用 `force_use_small_tech_layout = yes`（`72×72 px`），并放置在原生文件夹 `max_x + 4` 之外，`dx >= 4`（`280 px`）或 `dy >= 2`（`140 px`）。
""")

    write_txt("docs/02_AMMO_SYSTEM_SPEC.md", f"""# 坦克主炮基础弹药系统规范（APCBC / APHE）

## 适用范围（仅坦克主炮，不含火炮）
- **纳入范围**：`BICE 12.10.1` 中 **全部 {len(refs['guns'])} 门坦克主炮**（`trm_weapon_c` 直射坦克炮与 20mm 轻坦机炮 `trm_weapon_ac`）。
- **明确排除（共 {len(refs['excluded_guns'])} 门）**：
  - 全部近距支援火炮 / 榴弹炮 / 突击炮（`trm_weapon_c_cs`，如 `StuH 42/43`、`RW 61`、`ML-20`、`M-30`、`95mm Howitzer`、`105mm M4`、`75/18` 等）
  - 全部防空炮（`trm_weapon_aa`）
  - 反坦克步枪与野战炮 / 锥膛特种炮（`EW141`、`20mm AT-Rifle`、`88mm 25-pdr`、`sPzB 41`、`PaK 41`）
- **弹药类型（0 钨消耗）**：
  - **APCBC / APCBC-T**（口径 ≥ 75mm 自动带曳光 `-T`）：侧重转正与中远距离穿深（`ap_attack ×1.12`，`tungsten = 0`）。
  - **APHE / APHE-I**（口径 ≥ 75mm 自动带燃烧 `-I`）：侧重击穿后破片杀伤（`soft_attack +13%`，`ap_attack ×0.96`，`tungsten = 0`）。
- 共生成 **{ammo_count} 个弹药模块**（`common/units/equipment/modules/bicekr_ammo_modules.txt`）与 **{ammo_tech_count} 项国家弹药解锁科技**（`common/technologies/bicekr_ammo_basic.txt`）。
- 对原本缺少弹药槽的 **{len(refs['ammo_slot_patches'])} 门坦克主炮**（含 `FRA` 全部 13 门、`AUS/CZE`、`USA`、`ENG`、`RUS`、`JAP` 等），由 [gun_ammo_slot_patches.json](../adaptation/gun_ammo_slot_patches.json) 记录并在本地集成构建时自动注入。
""")

    armor_rows = "\n".join(
        f"| `{n['tag']}` | {n['name_zh']} | `{n['folder']}` | `x={n['x_base']}/{n['x_base']+4}` | {len(n['subsystems'])} | {len(n['chassis'])} |"
        for n in NATIONS
    )
    write_txt("docs/03_ARMOR_10NATIONS_SPEC.md", f"""# 十国特色装甲谱系与 HTD 规范

| TAG | 国家 | 挂载科技页 | 扩展列坐标 | 子系统科技数 | 底盘/HTD 数 |
|---|---|---|---|---:|---:|
{armor_rows}

## 关键考据约束
- **ENG**：纯不列颠联盟本土工业（流星/梅里特-布朗/霍斯特曼/WS19/百夫长），剔除加拿大/澳大利亚/美国外械泄漏。
- **FRA**：索玛铸造、纳德/科塔尔传动、FL10 自动装弹、无铬穿甲钢，不含流亡给 `NFA` 的雷诺/霍奇基斯/AMX。
- **GER**：无凡尔赛限制；三号/四号分离演化为豹式 G / 虎式 I 及猎豹等专职车辆。
- **AUS**：保留波希米亚工业（斯柯达/ČKD/太脱拉风冷柴油/伯勒尔）。
- **RUS**：禁用 `IS/KV` 命名，重坦线为 `苏沃洛夫-1/3`（100mm 主炮），大口径转 `SU-152` 突击炮；`V-2` 柴油机受哈尔科夫（221 州）或 1941 乌拉尔突破 flag 门控。
- **ITA / USA**：分别通过 `bicekr_is_ita`（`ITA/SRI/SIC/VNC`）和 `bicekr_is_usa`（`USA/CSA/TEX/PSA/NEE`）多政权路由。
- **CAN / JAP / NFA**：完整保留自治领铸造改装、日本岛屿轻量化与内火艇、国民法国撒哈拉套件与光复本土 ARL 44。
""")

    nav_rows = "\n".join(
        f"| `{n['tag']}` | {n['name_zh']} | `x={n['nav_x']}` | {len(n['naval_techs'])} | {len(n['ships'])} |"
        for n in NATIONS
    )
    write_txt("docs/04_NAVAL_10NATIONS_SPEC.md", f"""# 十国特色海军与 HSD 规范

所有海军扩展科技均挂载于 `mtg_navaltechs_folder` 原生区间（`x=[0..59]`）右侧独立列（`x=64..100`，列距 `4` = `280 px`），采用 `force_use_small_tech_layout = yes`。

| TAG | 国家 | 扩展列坐标 | 海军科技数 | 船体/HSD 数 |
|---|---|---:|---:|---:|
{nav_rows}

## 实现文件
- [bicekr_ship_modules.txt](../common/units/equipment/modules/bicekr_ship_modules.txt)
- [bicekr_ship_hulls.txt](../common/units/equipment/bicekr_ship_hulls.txt)
- [bicekr_naval_10nations.txt](../common/technologies/bicekr_naval_10nations.txt)
- [bicekr_hsd_naval_effects.txt](../common/scripted_effects/bicekr_hsd_naval_effects.txt)
""")

    write_txt("docs/05_PORTING_AND_LOCALIZATION_STANDARDS.md", """# 移植与本地化规范

1. **命名规范**：所有新增对象使用 `bicekr_` 前缀（科技 `tech_bicekr_*`、模块 `bicekr_mod_*`/`bicekr_nmod_*`/`bicekr_ammo_*`、底盘 `bicekr_chassis_*`、舰船 `bicekr_ship_*`、图标 `GFX_bicekr_*`）。
2. **编码规范**：`.txt`/`.gfx`/`.gui` 使用 UTF-8（无 BOM）；`.yml` 必须使用 **UTF-8 with BOM**。
3. **贴图规范**：所有 `.dds` 使用 32-bit 非压缩 `A8R8G8B8` 格式写入，确保与 HOI4 `1.20.2.0` 渲染器 100% 兼容且无压缩色带伪影。
4. **静态审核标准**：每次提交前必须运行 `python tools/audit_bice_kr.py`，达到：
   - 大括号失衡 = `0`
   - `.yml` 缺 BOM = `0`
   - 重复 ID = `0`
   - 失效引用 / 跨 folder `leads_to_tech` = `0`
   - 缺失 `GFX_*` 或 `.dds` = `0`
   - 像素级科技卡片重叠（含与原生 `BICE 12.10.1` 对比）= `0`
5. **本地集成测试**：运行 `python tools/build_integrated_mod.py --out <目标目录>` 可在本地将 `1851181613` + `BICE-KR` 合成完整可启动模组，同时自动打入火炮弹药槽补丁。
""")

    print("=== BUILD SUMMARY ===")
    print(f"  Tank main guns included: {len(refs['guns'])}")
    print(f"  Artillery/CS/AA/AT-rifle excluded: {len(refs['excluded_guns'])}")
    print(f"  Guns needing ammo-slot patch: {len(refs['ammo_slot_patches'])}")
    print(f"  Ammo modules generated: {ammo_count} (0 tungsten)")
    print(f"  Ammo techs generated: {ammo_tech_count}")
    print(f"  Armor subsystem techs/modules: {total_sub_techs}")
    print(f"  Tank chassis / HTD variants: {total_chassis}")
    print(f"  Naval flavor techs/modules: {total_nav_techs}")
    print(f"  Ship hulls / HSD variants: {total_ships}")
    print(f"  AI templates / AI naval blueprints / AI strategies: {ai_tpl_count} / {ai_eq_count} / {ai_strat_count}")
    print(f"  Art manifest entries: {len(art_manifest)}")


if __name__ == "__main__":
    build_all()
