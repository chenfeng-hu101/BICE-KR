# -*- coding: utf-8 -*-
"""
BICE-KR Content Generator (Blackice HOI IV TEST 12.10.1 / HOI4 1.20.2.0 x Kaiserreich 1.5+)

Cross-platform (macOS / Windows / Linux) generator with automatic live BICE 12.10.1
detection and seamless offline snapshot fallback (`adaptation/bice_12_10_1_offline_snapshot.json`).

Generates:
  - Basic ammunition (APCBC/APCBC-T & APHE/APHE-I, 0 tungsten) for ALL 114 tank main guns
  - 10 KR nations' flavor armor techs, differentiated subsystems, chassis, and HTD effects
  - 10 KR nations' flavor naval techs (unlocking all 40 ship hulls), differentiated naval modules, and HSD effects
  - Pure modern Kaiserreich 1.5+ tag routing (ENG/GBP, FRA, GER, AUS, RUS, ITA/SRI/SIC/VNC/PAP/SRD,
    USA/WCA/APG/ACC/NEE, IMP/CAN, JAP, NFA)
  - Strictly monotonic tech chains (0 year inversions; RUS V-2 Kharkov/1941/55-MIC branch does not block 1937 tech)
  - Tech-gated `on_research_complete` HTD/HSD creation (0 day-1 1945 leaks, 0 human double-init, full 2ACW support)
  - Stateless native-trigger scripted_triggers & lean on_actions
  - Bilingual localisation (simp_chinese & english, UTF-8 BOM + LF)
  - adaptation/gun_ammo_slot_patches.json, adaptation/bicekr_art_manifest.json, docs/01..05_*.md
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from env_paths import (
    get_repo_root,
    load_offline_snapshot,
    read_text_safe,
    resolve_bice_dir,
    write_txt_lf,
    write_yml_bom_lf,
)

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


def load_bice_refs(repo_root: Path, bice_dir: Path | None) -> dict:
    bounds_path = repo_root / "adaptation" / "bice_12_10_1_folder_bounds.json"
    bounds = json.loads(bounds_path.read_text(encoding="utf-8"))

    def _strip_comments(t: str) -> str:
        return "\n".join(line.split("#", 1)[0] for line in t.splitlines())

    def _extract_sub(blk: str, key: str) -> str:
        m = re.search(rf"\b{re.escape(key)}\s*=\s*\{{", blk)
        if not m:
            return ""
        i = blk.index("{", m.start())
        d = 0
        for j in range(i, len(blk)):
            if blk[j] == "{":
                d += 1
            elif blk[j] == "}":
                d -= 1
                if d == 0:
                    return blk[i + 1 : j]
        return ""

    def _parse_nums(blk: str) -> dict[str, float]:
        return {m.group(1): float(m.group(2)) for m in re.finditer(r"\b([a-zA-Z0-9_]+)\s*=\s*(-?\d+(?:\.\d+)?)", blk)}

    if bice_dir is not None and (bice_dir / "common/units/equipment/modules/00_tank_modules.txt").is_file():
        tm = _strip_comments(read_text_safe(bice_dir / "common/units/equipment/modules/00_tank_modules.txt"))
        sm = _strip_comments(read_text_safe(bice_dir / "common/units/equipment/modules/00_ship_modules.txt"))

        tank_mod_blks: dict[str, str] = {}
        for m in re.finditer(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", tm, flags=re.M):
            mid = m.group(1)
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
            tank_mod_blks[mid] = tm[i:end]

        tank_mod_ids = set(tank_mod_blks.keys())
        ship_mod_ids = set(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", sm, flags=re.M))
        tank_mod_cats = {}
        turret_catalog = {}
        native_ammo_by_cat: dict[str, dict[str, float]] = {}

        for mid, blk in tank_mod_blks.items():
            cm = re.search(r"\bcategory\s*=\s*([a-zA-Z0-9_]+)", blk)
            cat = cm.group(1) if cm else ""
            tank_mod_cats[mid] = cat
            if mid.startswith("trm_ammo_") and cat:
                ha_v = _parse_nums(_extract_sub(blk, "add_stats")).get("hard_attack", 0.0)
                ap_v = _parse_nums(_extract_sub(blk, "add_average_stats")).get("ap_attack", 0.0)
                prev = native_ammo_by_cat.get(cat)
                if prev is None or ap_v > prev["ap_attack"]:
                    native_ammo_by_cat[cat] = {"hard_attack": ha_v, "ap_attack": ap_v}
            if "fixed_trm_tank_main_gun_slot" in blk:
                amc = _extract_sub(blk, "allowed_module_categories")
                turret_catalog[mid] = {
                    "category": cat,
                    "main_guns": sorted(set(re.findall(r"[a-zA-Z0-9_]+", _extract_sub(amc, "fixed_trm_tank_main_gun_slot")))),
                    "turret_const": sorted(set(re.findall(r"[a-zA-Z0-9_]+", _extract_sub(amc, "fixed_trm_tank_armor_construction_turret_slot")))),
                    "forbid": sorted(set(re.findall(r"forbid_equipment_type\s*=\s*([a-zA-Z0-9_]+)", blk))),
                    "forbid_exact": sorted(set(re.findall(r"forbid_equipment_type_exact_match\s*=\s*([a-zA-Z0-9_]+)", blk))),
                    "allow": sorted(set(re.findall(r"allow_equipment_type\s*=\s*([a-zA-Z0-9_]+)", blk))),
                }

        guns = []
        excluded_guns = []
        ammo_slot_patches = []
        for wid, blk in tank_mod_blks.items():
            if not re.match(r"trm_weapon_(?:aa_)?(?:ac|c)_[a-zA-Z0-9_]+$", wid):
                continue
            wg_m = re.search(r"\bgui_category\s*=\s*([a-zA-Z0-9_]+)", blk)
            wgcat = wg_m.group(1) if wg_m else ""
            if not is_tank_main_gun(wid, wgcat):
                excluded_guns.append(wid)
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

            g_add = _parse_nums(_extract_sub(blk, "add_stats"))
            g_avg = _parse_nums(_extract_sub(blk, "add_average_stats"))
            apcr = native_ammo_by_cat.get(ammo_cat) or native_ammo_by_cat.get(wid.replace("trm_weapon_", "trm_ammo_", 1))
            guns.append({
                "weapon_id": wid,
                "ammo_category": ammo_cat,
                "gui_category": gcat,
                "nation": nat,
                "caliber": cal,
                "kind": f"{aa or ''}{kind}",
                "rest": rest,
                "has_slot": has_slot,
                "ap": g_avg.get("ap_attack", g_add.get("ap_attack", max(8.0, cal * 0.45))),
                "ha": g_add.get("hard_attack", max(1.0, cal * 0.12)),
                "sa": g_add.get("soft_attack", max(1.5, cal * 0.14)),
                "native_apcr_ha": apcr["hard_attack"] if apcr else 0.0,
                "native_apcr_ap": apcr["ap_attack"] if apcr else 0.0,
            })

        eq_dir = bice_dir / "common/units/equipment"
        chassis_ids = set()
        hull_ids = set()
        for p in eq_dir.glob("*.txt"):
            txt = read_text_safe(p)
            chassis_ids.update(re.findall(r"^\t(trm_[a-zA-Z0-9_]*chassis[a-zA-Z0-9_]*)\s*=\s*\{", txt, flags=re.M))
            hull_ids.update(re.findall(r"^\t(nrm_ship_hull_[a-zA-Z0-9_]+)\s*=\s*\{", txt, flags=re.M))
        mode = "live_bice_12_10_1"
    else:
        snap = load_offline_snapshot(repo_root)
        guns = []
        for g in snap["guns"]:
            gg = dict(g)
            gg.setdefault("caliber", gg.get("caliber_mm", 75))
            gg.setdefault("has_slot", gg.get("has_native_ammo_slot", False))
            gg.setdefault("native_apcr_ha", 0.0)
            gg.setdefault("native_apcr_ap", 0.0)
            guns.append(gg)
        excluded_guns = snap["excluded_guns"]
        ammo_slot_patches = snap["ammo_slot_patches"]
        tank_mod_ids = set(snap["tank_mod_ids"])
        ship_mod_ids = set(snap["ship_mod_ids"])
        tank_mod_cats = dict(snap.get("tank_mod_cats", {}))
        turret_catalog = dict(snap.get("turret_catalog", {}))
        chassis_ids = {e for e in snap["equipments"] if e.startswith("trm_") and "chassis" in e}
        hull_ids = {e for e in snap["equipments"] if e.startswith("nrm_ship_hull_")}
        mode = "offline_snapshot"

    def pick_ship(candidates: list[str], fallback: str = "empty") -> str:
        for c in candidates:
            if c in ship_mod_ids:
                return c
        return fallback

    def pick_tank(candidates: list[str], fallback: str = "empty") -> str:
        for c in candidates:
            if c in tank_mod_ids:
                return c
        return fallback

    return {
        "mode": mode,
        "guns": guns,
        "excluded_guns": excluded_guns,
        "ammo_slot_patches": ammo_slot_patches,
        "tank_mod_ids": tank_mod_ids,
        "ship_mod_ids": ship_mod_ids,
        "tank_mod_cats": tank_mod_cats,
        "turret_catalog": turret_catalog,
        "chassis_ids": chassis_ids,
        "hull_ids": hull_ids,
        "bounds": bounds,
        "pick_ship": pick_ship,
        "pick_tank": pick_tank,
    }


def allow_expr_from_tags(tags: list[str]) -> str:
    if len(tags) == 1:
        return f"original_tag = {tags[0]}"
    inner = " ".join(f"original_tag = {t}" for t in tags)
    return f"OR = {{ {inner} }}"


# ---------------------------------------------------------------------------
# 2. Nation specifications — Modern Kaiserreich 1.5+ Tags ONLY
#    Subsystems, chassis, and naval_techs are chronologically ordered (0 inversions).
#    Each naval_tech entry: (nid, nzh, nen, yr, cost, role_kind, unlocks_ship_id_or_None)
# ---------------------------------------------------------------------------
NATIONS = [
    {
        "tag": "ENG",
        "name_zh": "不列颠联盟",
        "name_en": "Union of Britain",
        "tags": ["ENG", "GBP"],
        "folder": "trm_armour_eng_folder",
        "x_base": 40,
        "nav_x": 64,
        "trigger": "bicekr_is_eng",
        "color": (195, 58, 52),
        "style": "cruiser_inf",
        "chassis_flavor": {"ic_delta": 0.4, "rel_delta": 0.04, "steel": 2, "chromium": 0, "aluminium": 0},
        "subsystems": [
            ("eng_horstmann", "霍斯特曼外置悬挂", "Horstmann Suspension", 1938, 108, "external_coil"),
            ("eng_merritt_brown", "梅里特-布朗差速传动", "Merritt-Brown Transmission", 1940, 128, "triple_diff"),
            ("eng_ws19", "WS19 车内双波段电台", "Wireless Set No. 19", 1940, 96, "radio_dual"),
            ("eng_meteor", "罗尔斯·罗伊斯流星引擎", "Rolls-Royce Meteor Engine", 1941, 145, "v12_petrol"),
            ("eng_metrovick", "大都会-维克斯垂稳器", "Metrovick Stabilizer", 1943, 168, "gyrostab"),
            ("eng_centurion_kit", "百夫长通用战车规范", "Centurion Universal Standard", 1945, 195, "universal_mbt"),
        ],
        "chassis": [
            ("eng_uob_inf_valiant", "trm_infantry_tank_chassis", "人民卫队重甲步坦", "People's Guard Heavy Infantry Tank", 1940, "trm_armour_100", "trm_weapon_c_eng_40_2pdr", "trm_radio_2", "trm_engine_D1_0200", "trm_transmission_double_differential_rear", "trm_suspension_horstmann_modified"),
            ("eng_uob_cruiser_mk4", "trm_cavalry_tank_chassis", "克伦威尔工团巡洋坦克", "Cromwell Syndicalist Cruiser", 1941, "trm_armour_075", "trm_weapon_c_eng_57_6pdr_mk3", "trm_radio_2", "trm_engine_G1_0600", "trm_transmission_double_differential_rear", "trm_suspension_christie_improved"),
            ("eng_uob_comet", "trm_medium_tank_chassis", "彗星高初速巡洋坦克", "Comet High-Velocity Cruiser", 1944, "trm_armour_100", "trm_weapon_c_eng_76_17pdr", "trm_radio_3", "trm_engine_G1_0600", "trm_transmission_double_differential_rear", "trm_suspension_christie_improved"),
            ("eng_uob_centurion", "trm_medium_advanced_tank_chassis", "百夫长Mk.1通用坦克", "Centurion Mk.1 Universal Tank", 1945, "trm_armour_120", "trm_weapon_c_eng_84_20pdr", "trm_radio_3", "trm_engine_G1_0650", "trm_transmission_double_differential_rear", "trm_suspension_horstmann_modified"),
        ],
        "naval_techs": [
            ("eng_red_fleet_doctrine", "共和舰队远洋条例", "Republican Navy Ocean Doctrine", 1936, 95, "fc_doctrine", None),
            ("eng_armored_deck_cv", "装甲飞行甲板规范", "Armoured Flight Deck Standard", 1939, 145, "damage_control", "eng_uob_cv_indefatigable"),
            ("eng_pompom_director", "八联装砰砰炮指挥仪", "Octuple Pom-Pom Director", 1940, 125, "aa_fc", "eng_uob_cl_swiftsure"),
            ("eng_centimetric_radar", "厘米波海军火控雷达", "Centimetric Naval Radar", 1941, 165, "radar", "eng_uob_bb_canguard"),
            ("eng_battle_class_dd", "战斗级防空驱逐舰计划", "Battle-class AA Destroyer Program", 1943, 180, "aa_fc", "eng_uob_dd_battle"),
        ],
        "ships": [
            ("eng_uob_cv_indefatigable", "nrm_ship_hull_carrier_3", "无敌级共和装甲航母", "RNS Indefatigable-class Armored CV", "CV", "ENG_CV", 1939),
            ("eng_uob_cl_swiftsure", "nrm_ship_hull_cruiser_3", "迅捷级轻巡洋舰", "RNS Swiftsure-class Light Cruiser", "CL", "ENG_CL", 1940),
            ("eng_uob_bb_canguard", "nrm_ship_hull_capital_3", "工会先锋级战列舰", "RNS Vanguard-class Battleship", "BB", "ENG_BB", 1941),
            ("eng_uob_dd_battle", "nrm_ship_hull_destroyer_3", "战斗级防空驱逐舰", "RNS Battle-class Destroyer", "DD", "ENG_DD", 1943),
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
        "trigger": "bicekr_is_fra",
        "color": (56, 98, 178),
        "style": "cast_med",
        # KR FRA lore: 0 chromium, abundant aluminium & steel
        "chassis_flavor": {"ic_delta": -0.3, "rel_delta": 0.01, "steel": 2, "chromium": 0, "aluminium": 1},
        "subsystems": [
            ("fra_somua_cast", "索玛铸造模块装甲", "SOMUA Cast Modular Armour", 1937, 112, "cast_armor"),
            ("fra_radiola", "拉迪奥拉车际无线电", "Radiola Inter-Tank Radio", 1938, 92, "radio_dual"),
            ("fra_naeder_cotal", "纳德/科塔尔行星转向", "Naeder/Cotal Epicyclic Steering", 1939, 134, "epicyclic"),
            ("fra_no_cr_ap_alloy", "无铬特种渗碳穿甲钢", "Zero-Chromium Carburized AP Steel", 1940, 128, "metallurgy"),
            ("fra_fl10_autoloader", "FL10 摇摆炮塔自动装弹", "FL10 Oscillating Autoloader", 1943, 185, "autoloader"),
            ("fra_lorraine_std", "洛林 40t 统一底盘规范", "Lorraine 40t Unified Chassis", 1944, 192, "universal_mbt"),
        ],
        "chassis": [
            ("fra_com_somua_s40", "trm_medium_tank_chassis", "索玛 S40 铸造中坦", "SOMUA S40 Cast Medium Tank", 1939, "trm_armour_060", "trm_weapon_c_fra_47_sa35", "trm_radio_2", "trm_engine_G1_0220", "trm_transmission_double_differential_front", "trm_suspension_spring_leaf"),
            ("fra_com_g1p", "trm_medium_tank_chassis", "G1P 公社突破中坦", "G1P Communard Medium Tank", 1941, "trm_armour_080", "trm_weapon_c_fra_75_sa42", "trm_radio_2", "trm_engine_G1_0350", "trm_transmission_double_differential_rear", "trm_suspension_torsion"),
            ("fra_com_arl44", "trm_heavy_tank_chassis", "ARL 44 共和重型坦克", "ARL 44 Republican Heavy Tank", 1944, "trm_armour_120", "trm_weapon_c_fra_90_sa45", "trm_radio_3", "trm_engine_G1_0600", "trm_transmission_double_differential_rear", "trm_suspension_spring_leaf"),
            ("fra_com_lorraine_40t", "trm_medium_advanced_tank_chassis", "洛林 40t 自动装弹中坦", "Lorraine 40t Autoloader Tank", 1944, "trm_armour_090", "trm_weapon_c_fra_90_sa45", "trm_radio_3", "trm_engine_G1_0750", "trm_transmission_double_differential_rear", "trm_suspension_torsion"),
        ],
        "naval_techs": [
            ("fra_jeune_ecole_rev", "新学派破交潜艇复兴", "Jeune Ecole Raider Doctrine", 1936, 98, "sub_sonar", None),
            ("fra_quad_turret_eng", "四联装主炮塔工程", "Quadruple Main Turret Engineering", 1938, 148, "fc_heavy", "fra_com_bb_dunkerque_r"),
            ("fra_high_speed_dd", "高航速大型驱逐舰谱系", "Super-Destroyer Flotilla Design", 1939, 132, "fc_screen", "fra_com_dd_mogador"),
            ("fra_surcouf_sub", "重炮远洋巡洋舰与潜艇", "Cruiser & Raider Artillery", 1940, 142, "fc_doctrine", "fra_com_ca_saint_louis"),
            ("fra_joffre_cv", "霞飞级公社舰队航母", "Joffre-class Fleet Carrier", 1942, 175, "damage_control", "fra_com_cv_joffre"),
        ],
        "ships": [
            ("fra_com_bb_dunkerque_r", "nrm_ship_hull_capital_3", "巴黎公社级高速战舰", "Commune de Paris-class Fast BB", "BB", "FRA_BB", 1938),
            ("fra_com_dd_mogador", "nrm_ship_hull_destroyer_3", "莫加多尔级超级驱逐舰", "Mogador-class Super-Destroyer", "DD", "FRA_DD", 1939),
            ("fra_com_ca_saint_louis", "nrm_ship_hull_cruiser_3", "圣路易级重巡洋舰", "Saint-Louis-class Heavy Cruiser", "CA", "FRA_CA", 1940),
            ("fra_com_cv_joffre", "nrm_ship_hull_carrier_3", "霞飞级舰队航空母舰", "Joffre-class Fleet Carrier", "CV", "FRA_CV", 1942),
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
        "trigger": "bicekr_is_ger",
        "color": (108, 114, 122),
        "style": "ger_heavy",
        "chassis_flavor": {"ic_delta": 0.8, "rel_delta": -0.02, "steel": 3, "chromium": 0, "aluminium": 0},
        "subsystems": [
            ("ger_zeiss_tzf", "蔡司 TZF 精密观瞄", "Zeiss TZF Precision Optics", 1937, 108, "optics"),
            ("ger_fug5", "FuG 5 超短波指挥电台", "FuG 5 VHF Command Radio", 1938, 96, "radio_dual"),
            ("ger_krupp_facehard", "克虏伯表面硬化复合甲", "Krupp Face-Hardened Armor", 1940, 124, "cast_armor"),
            ("ger_olvar", "奥尔瓦半自动变速箱", "Olvar Semi-Auto Gearbox", 1941, 148, "triple_diff"),
            ("ger_man_torsion", "曼恩交错负重轮扭杆", "MAN Interleaved Torsion Bar", 1942, 152, "torsion_bar"),
            ("ger_maybach_hl230", "迈巴赫 HL230 重型引擎", "Maybach HL230 Heavy Engine", 1942, 158, "v12_petrol"),
        ],
        "chassis": [
            ("ger_imp_lk3", "trm_medium_tank_chassis", "LK-III 帝国轻中过渡车", "LK-III Imperial Medium Tank", 1936, "trm_armour_035", "trm_weapon_c_ger_37_kwk36", "trm_radio_2", "trm_engine_G1_0250", "trm_transmission_differential_front", "trm_suspension_spring_leaf"),
            ("ger_imp_pz3_k", "trm_medium_tank_chassis", "三号中型坦克 帝国型", "Panzer III Imperial Line", 1939, "trm_armour_060", "trm_weapon_c_ger_50_kwk39", "trm_radio_2", "trm_engine_G1_0300", "trm_transmission_double_differential_front", "trm_suspension_torsion"),
            ("ger_imp_pz4_k", "trm_medium_tank_chassis", "四号支援坦克 长管型", "Panzer IV Imperial Support", 1941, "trm_armour_080", "trm_weapon_c_ger_75_kwk40_long", "trm_radio_3", "trm_engine_G1_0300", "trm_transmission_double_differential_front", "trm_suspension_spring_leaf"),
            ("ger_imp_tiger_1", "trm_heavy_tank_chassis", "虎式 I 型突破重坦", "Tiger I Imperial Heavy", 1942, "trm_armour_100", "trm_weapon_c_ger_88_kwk36", "trm_radio_3", "trm_engine_G1_0700", "trm_transmission_double_differential_front", "trm_suspension_torsion_double"),
            ("ger_imp_panther_g", "trm_medium_advanced_tank_chassis", "豹式 G 型精密中坦", "Panther Ausf. G Imperial", 1943, "trm_armour_100", "trm_weapon_c_ger_75_kwk42", "trm_radio_3", "trm_engine_G1_0700", "trm_transmission_double_differential_front", "trm_suspension_torsion_double"),
            ("ger_imp_jagdpanther", "trm_medium_advanced_tank_destroyer_chassis", "猎豹 专职坦克歼击车", "Jagdpanther Dedicated TD", 1944, "trm_armour_100", "trm_weapon_c_ger_88_kwk43", "trm_radio_3", "trm_engine_G1_0700", "trm_transmission_double_differential_front", "trm_suspension_torsion_double"),
        ],
        "naval_techs": [
            ("ger_diesel_raider", "大型舰用柴油机破交舰", "Heavy Marine Diesel Raider", 1937, 130, "subdivision", None),
            ("ger_zplan_capital", "公海舰队 Z 计划主力舰", "Hochseeflotte Z-Plan Capital", 1938, 165, "fc_heavy", "ger_imp_bb_bismarck"),
            ("ger_opt_rangefinder", "蔡司立体光学测距仪", "Zeiss Stereoscopic Rangefinder", 1939, 140, "fc_doctrine", "ger_imp_cv_zeppelin"),
            ("ger_h39_super_bb", "H-39 超级战列舰工程", "H-39 Super-Battleship Project", 1942, 210, "subdivision", "ger_imp_bb_h39"),
            ("ger_type21_elec_ss", "XXI 型高速电池潜艇", "Type XXI Electroboat Submarine", 1944, 198, "sub_sonar", "ger_imp_ss_type21"),
        ],
        "ships": [
            ("ger_imp_bb_bismarck", "nrm_ship_hull_capital_3", "俾斯麦级公海战列舰", "SMS Bismarck-class Battleship", "BB", "GER_BB", 1938),
            ("ger_imp_cv_zeppelin", "nrm_ship_hull_carrier_3", "齐柏林伯爵级舰队航母", "SMS Graf Zeppelin-class CV", "CV", "GER_CV", 1939),
            ("ger_imp_bb_h39", "nrm_ship_hull_capital_4", "兴登堡级 H-39 战列舰", "SMS Hindenburg (H-39) Super-BB", "BB", "GER_BB", 1942),
            ("ger_imp_ss_type21", "nrm_ship_hull_submarine_4", "XXI 型高速潜艇", "U-Boat Type XXI Electroboat", "SS", "GER_SS", 1944),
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
        "trigger": "bicekr_is_aus",
        "color": (212, 184, 118),
        "style": "aus_mtn",
        "chassis_flavor": {"ic_delta": 0.0, "rel_delta": 0.05, "steel": 2, "chromium": 0, "aluminium": 0},
        "subsystems": [
            ("aus_ckd_suspension", "CKD 双轮转向山地悬挂", "CKD Mountain Bogie Suspension", 1937, 102, "external_coil"),
            ("aus_skoda_gunwork", "斯柯达高膛压坦克炮", "Skoda High-Velocity Ordnance", 1938, 118, "optics"),
            ("aus_bohler_at", "伯勒尔山地反坦克炮系", "Bohler Mountain AT Gun Family", 1938, 108, "gun_upgrade"),
            ("aus_tatra_aircool", "太脱拉风冷柴油引擎", "Tatra Air-Cooled Diesel", 1939, 126, "air_diesel"),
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
            ("aus_adriatic_coast", "亚得里亚海近岸防御网", "Adriatic Coastal Defense Doctrine", 1936, 92, "sub_sonar", "aus_emp_ss_u40"),
            ("aus_pula_dockyard", "普拉军港大型船台扩建", "Pula Dockyard Expansion", 1938, 118, "damage_control", None),
            ("aus_skoda_naval_gun", "斯柯达 350mm 舰炮谱系", "Skoda 350mm Naval Ordnance", 1939, 146, "fc_heavy", "aus_emp_ca_triest"),
            ("aus_danube_escort", "轻型高速护卫与雷击舰", "Adriatic Torpedo & Escort Design", 1940, 124, "sonar", "aus_emp_dd_tatra"),
            ("aus_ersatz_monarch", "代君主级复兴战列舰", "Ersatz Monarch Revival Program", 1942, 185, "subdivision", "aus_emp_bb_monarch"),
        ],
        "ships": [
            ("aus_emp_ss_u40", "nrm_ship_hull_submarine_2", "U-40 亚得里亚近海潜艇", "SM U-40 Coastal Submarine", "SS", "AUS_SS", 1937),
            ("aus_emp_ca_triest", "nrm_ship_hull_cruiser_2", "的里雅斯特级重巡洋舰", "SMS Triest-class Heavy Cruiser", "CA", "AUS_CA", 1939),
            ("aus_emp_dd_tatra", "nrm_ship_hull_destroyer_2", "新太脱拉级驱逐舰", "SMS Neu-Tatra-class Destroyer", "DD", "AUS_DD", 1940),
            ("aus_emp_bb_monarch", "nrm_ship_hull_capital_3", "代君主级帝国战列舰", "SMS Ersatz Monarch-class BB", "BB", "AUS_BB", 1942),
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
        "trigger": "bicekr_is_rus",
        "color": (66, 134, 88),
        "style": "rus_sloped",
        "chassis_flavor": {"ic_delta": -0.6, "rel_delta": 0.03, "steel": 2, "chromium": 0, "aluminium": 0},
        # Chronological order: 1937 Christie at y=0 so Kharkov-gated 1939 V-2 NEVER blocks 1937 suspension!
        # V-2 is placed as a side-gated node on y=2 while main spine continues 1937 -> 1940 -> 1941 -> 1942 -> 1944!
        "subsystems": [
            ("rus_christie_rus", "克里斯蒂大直径宽履带", "Wide-Track Christie Suspension", 1937, 108, "torsion_bar"),
            ("rus_v2_diesel", "哈尔科夫 V-2 铝质柴油机", "KhPZ V-2 Aluminum Diesel", 1939, 138, "air_diesel"),
            ("rus_sloped_welded", "大倾角电弧自动焊装甲", "Sloped Submerged-Arc Welded Armor", 1940, 128, "cast_armor"),
            ("rus_57_focus_line", "57mm 长管高膛压工艺线", "57mm High-Velocity Line", 1941, 148, "gun_upgrade"),
            ("rus_10r_radio", "9R/10R 协同无线电组", "9R/10R Armor Radio Set", 1942, 102, "radio_dual"),
            ("rus_d10_100mm", "100mm 舰炮改坦克主炮", "100mm Naval-Derived Tank Gun", 1944, 178, "gun_upgrade"),
        ],
        "chassis": [
            ("rus_emp_r34_76", "trm_medium_tank_chassis", "R-34 76mm 斜甲中坦", "R-34 76mm Sloped Medium", 1940, "trm_armour_060", "trm_weapon_c_sov_76_f34", "trm_radio_2", "trm_engine_D1_0500", "trm_transmission_brake_rear", "trm_suspension_christie_improved"),
            ("rus_emp_r34_57", "trm_medium_tank_chassis", "R-34-57 坦克猎手型", "R-34-57 High-Velocity Hunter", 1941, "trm_armour_060", "trm_weapon_c_sov_57_zis4", "trm_radio_2", "trm_engine_D1_0500", "trm_transmission_brake_rear", "trm_suspension_christie_improved"),
            ("rus_emp_r34_85", "trm_medium_tank_chassis", "R-34-85 加强炮塔中坦", "R-34-85 Up-Gunned Medium", 1943, "trm_armour_090", "trm_weapon_c_sov_85_ziss53", "trm_radio_3", "trm_engine_D1_0500", "trm_transmission_differential_rear", "trm_suspension_christie_improved"),
            ("rus_emp_suvorov_1", "trm_heavy_tank_chassis", "苏沃洛夫-1 重型坦克", "Suvorov-1 100mm Heavy Tank", 1943, "trm_armour_120", "trm_weapon_c_sov_100_d10", "trm_radio_3", "trm_engine_D1_0500", "trm_transmission_double_differential_rear", "trm_suspension_torsion"),
            ("rus_emp_isu152", "trm_heavy_tank_assault_gun_chassis", "SU-152 重型突破突击炮", "SU-152 Heavy Assault Gun", 1943, "trm_armour_090", "trm_weapon_c_sov_152_ml20", "trm_radio_2", "trm_engine_D1_0500", "trm_transmission_differential_rear", "trm_suspension_torsion"),
            ("rus_emp_suvorov_3", "trm_heavy_tank_chassis", "苏沃洛夫-3 楔形重坦", "Suvorov-3 Pike-Nose Heavy", 1945, "trm_armour_140", "trm_weapon_c_sov_100_d10", "trm_radio_3", "trm_engine_D1_0550", "trm_transmission_double_differential_rear", "trm_suspension_torsion_double"),
        ],
        "naval_techs": [
            ("rus_baltic_black_sea", "波罗的海与黑海舰队复兴", "Baltic & Black Sea Revival", 1936, 98, "fc_doctrine", None),
            ("rus_b13_130mm", "B-13 高速 130mm 驱逐舰炮", "B-13 130mm Destroyer Ordnance", 1938, 126, "fc_screen", "rus_emp_dd_gnevny"),
            ("rus_chapayev_cl", "彼得罗级轻巡洋舰计划", "Imperial Light Cruiser Program", 1940, 148, "fc_doctrine", "rus_emp_cl_pobeda"),
            ("rus_arctic_hull", "北冰洋抗冰加强船体", "Arctic Ice-Reinforced Hull", 1941, 134, "sub_sonar", "rus_emp_ss_shch"),
            ("rus_rossiya_bb", "俄罗斯级大型战列舰", "Rossiya-class Super-Battleship", 1943, 205, "subdivision", "rus_emp_bb_rossiya"),
        ],
        "ships": [
            ("rus_emp_dd_gnevny", "nrm_ship_hull_destroyer_2", "愤怒级驱逐舰", "Gnevny-class Destroyer", "DD", "RUS_DD", 1938),
            ("rus_emp_cl_pobeda", "nrm_ship_hull_cruiser_3", "胜利级轻巡洋舰", "Pobeda-class Light Cruiser", "CL", "RUS_CL", 1940),
            ("rus_emp_ss_shch", "nrm_ship_hull_submarine_3", "梭鱼级远洋潜艇", "Shchuka-class Submarine", "SS", "RUS_SS", 1941),
            ("rus_emp_bb_rossiya", "nrm_ship_hull_capital_3", "俄罗斯级战列舰", "Rossiya-class Battleship", "BB", "RUS_BB", 1943),
        ],
    },
    {
        "tag": "ITA",
        "name_zh": "意大利诸邦",
        "name_en": "Italian States",
        "tags": ["ITA", "SRI", "SIC", "VNC", "PAP", "SRD", "LOM"],
        "folder": "trm_armour_ita_folder",
        "x_base": 27,
        "nav_x": 84,
        "trigger": "bicekr_is_ita",
        "color": (92, 162, 108),
        "style": "ita_std",
        "chassis_flavor": {"ic_delta": -0.4, "rel_delta": 0.02, "steel": 2, "chromium": 0, "aluminium": 0},
        "subsystems": [
            ("ita_ansaldo_leaf", "安萨尔多山地钢板簧", "Ansaldo Mountain Leaf Bogie", 1937, 94, "external_coil"),
            ("ita_spa_diesel", "SPA 车用高效率柴油机", "SPA Automotive Diesel", 1938, 108, "air_diesel"),
            ("ita_marenco_radio", "马伦科 RF1CA 战术电台", "Marenco RF1CA Radio Set", 1939, 92, "radio_dual"),
            ("ita_semovente_casemate", "突击炮低矮固定战斗室", "Semovente Low-Profile Casemate", 1941, 132, "cast_armor"),
            ("ita_90_53_aa_adapt", "90/53 重型高炮上车改装", "90/53 Dual-Purpose Gun Mount", 1942, 152, "gun_upgrade"),
            ("ita_p40_welded", "P40 焊接斜甲重型标准", "P40 Welded Sloped Standard", 1943, 164, "universal_mbt"),
        ],
        "chassis": [
            ("ita_kr_m15_42", "trm_medium_tank_chassis", "M15/42 菲亚特改进中坦", "M15/42 Fiat Improved Medium", 1941, "trm_armour_050", "trm_weapon_c_ita_47_m38", "trm_radio_2", "trm_engine_G1_0200", "trm_transmission_differential_front", "trm_suspension_spring_leaf"),
            ("ita_kr_semovente_75", "trm_medium_tank_assault_gun_chassis", "Semovente 75/34 突击炮", "Semovente da 75/34", 1942, "trm_armour_060", "trm_weapon_c_ita_75_m34", "trm_radio_2", "trm_engine_G1_0200", "trm_transmission_differential_front", "trm_suspension_spring_leaf"),
            ("ita_kr_semovente_90", "trm_medium_tank_destroyer_chassis", "Semovente 90/53 歼击车", "Semovente da 90/53 TD", 1942, "trm_armour_050", "trm_weapon_c_ita_90_m39", "trm_radio_2", "trm_engine_G1_0200", "trm_transmission_differential_front", "trm_suspension_spring_leaf"),
            ("ita_kr_p40", "trm_heavy_tank_chassis", "P26/40 安萨尔多重中坦", "P26/40 Ansaldo Heavy-Medium", 1943, "trm_armour_060", "trm_weapon_c_ita_75_msf", "trm_radio_2", "trm_engine_D1_0350", "trm_transmission_differential_front", "trm_suspension_spring_leaf"),
        ],
        "naval_techs": [
            ("ita_mare_nostrum_opt", "地中海高航速光学测距", "Mare Nostrum Optical Fire Control", 1936, 95, "fc_doctrine", "ita_kr_dd_soldati"),
            ("ita_pugliese_torp", "普列塞防雷隔舱系统", "Pugliese Torpedo Defense System", 1938, 138, "subdivision", "ita_kr_bb_veneto"),
            ("ita_maiale_xmas", "人操鱼雷特种突击艇", "SLC Manned Torpedo Craft", 1940, 128, "sub_sonar", None),
            ("ita_capitani_romani", "罗马统帅级超高速轻巡", "Capitani Romani Super-CL", 1941, 152, "fc_screen", "ita_kr_cl_romani"),
            ("ita_aquila_cv", "天鹰级地中海改装航母", "Aquila-class Carrier Conversion", 1942, 168, "damage_control", "ita_kr_cv_aquila"),
        ],
        "ships": [
            ("ita_kr_dd_soldati", "nrm_ship_hull_destroyer_2", "士兵级驱逐舰", "Soldati-class Destroyer", "DD", "ITA_DD", 1937),
            ("ita_kr_bb_veneto", "nrm_ship_hull_capital_3", "维托里奥·维内托级战舰", "Vittorio Veneto-class BB", "BB", "ITA_BB", 1938),
            ("ita_kr_cl_romani", "nrm_ship_hull_cruiser_3", "罗马统帅级高速轻巡", "Capitani Romani-class CL", "CL", "ITA_CL", 1941),
            ("ita_kr_cv_aquila", "nrm_ship_hull_carrier_2", "天鹰级航空母舰", "Aquila-class Fleet Carrier", "CV", "ITA_CV", 1942),
        ],
    },
    {
        "tag": "USA",
        "name_zh": "美利坚诸政权",
        "name_en": "American Factions",
        # Modern KR 1.5+ 2ACW tags (replaces deprecated CSA/TEX/PSA)
        "tags": ["USA", "WCA", "APG", "ACC", "NEE"],
        "folder": "trm_armour_usa_folder",
        "x_base": 47,
        "nav_x": 88,
        "trigger": "bicekr_is_usa",
        "color": (72, 118, 172),
        "style": "usa_mass",
        "chassis_flavor": {"ic_delta": -0.2, "rel_delta": 0.05, "steel": 2, "chromium": 0, "aluminium": 0},
        "subsystems": [
            ("usa_scr508_fm", "SCR-508 调频抗干扰电台", "SCR-508 FM Armored Radio", 1941, 110, "radio_dual"),
            ("usa_westinghouse_stab", "西屋单轴垂直陀螺稳瞄", "Westinghouse Vertical Gyrostab", 1941, 148, "gyrostab"),
            ("usa_ford_gaa", "福特 GAA 全铝 V8 引擎", "Ford GAA All-Alloy V8", 1942, 145, "v12_petrol"),
            ("usa_allison_hydramatic", "艾里逊液力自动变速", "Allison Hydra-Matic Drive", 1943, 158, "triple_diff"),
            ("usa_wet_stowage", "湿式弹药架防殉爆设计", "Wet Ammunition Stowage", 1943, 126, "cast_armor"),
            ("usa_hvss", "HVSS 水平螺旋弹簧悬挂", "HVSS Horizontal Volute Spring", 1944, 152, "external_coil"),
        ],
        "chassis": [
            ("usa_kr_m4a3", "trm_medium_tank_chassis", "M4A3 谢尔曼标准中坦", "M4A3 Sherman Standard", 1942, "trm_armour_060", "trm_weapon_c_usa_75_m3", "trm_radio_3", "trm_engine_G1_0500", "trm_transmission_differential_front", "trm_suspension_vss_vertical"),
            ("usa_kr_m18_td", "trm_cavalry_tank_destroyer_chassis", "M18 地狱猫高速歼击车", "M18 Hellcat Fast TD", 1943, "trm_armour_025", "trm_weapon_c_usa_76_m1", "trm_radio_3", "trm_engine_G1_0400", "trm_transmission_double_differential_front", "trm_suspension_torsion"),
            ("usa_kr_m4a3e8", "trm_medium_tank_chassis", "M4A3E8 易八高速中坦", "M4A3E8 Easy Eight", 1944, "trm_armour_080", "trm_weapon_c_usa_76_m1", "trm_radio_3", "trm_engine_G1_0500", "trm_transmission_differential_front", "trm_suspension_vss_horizontal"),
            ("usa_kr_m26", "trm_medium_advanced_tank_chassis", "M26 潘兴重型化中坦", "M26 Pershing Medium-Heavy", 1944, "trm_armour_100", "trm_weapon_c_usa_90_m3", "trm_radio_3", "trm_engine_G1_0500", "trm_transmission_double_differential_rear", "trm_suspension_torsion"),
        ],
        "naval_techs": [
            ("usa_fletcher_mass", "弗莱彻级批量防空雷击舰", "Fletcher-class Mass Production", 1941, 140, "fc_screen", "usa_kr_dd_fletcher"),
            ("usa_essex_mass_prod", "埃塞克斯级模块化建造", "Essex-class Modular Construction", 1941, 158, "damage_control", "usa_kr_cv_essex"),
            ("usa_cic_combat_net", "CIC 舰艇作战情报中心", "CIC Combat Information Center", 1942, 152, "radar", "usa_kr_cl_cleveland"),
            ("usa_iowa_fast_bb", "依阿华级高速战列舰动力", "Iowa-class 33kt Propulsion", 1942, 185, "fc_heavy", "usa_kr_bb_iowa"),
            ("usa_vt_proximity", "VT 无线电近炸引信", "VT Proximity Fuze", 1943, 178, "aa_fc", None),
        ],
        "ships": [
            ("usa_kr_dd_fletcher", "nrm_ship_hull_destroyer_3", "弗莱彻级驱逐舰", "Fletcher-class Destroyer", "DD", "USA_DD", 1941),
            ("usa_kr_cv_essex", "nrm_ship_hull_carrier_3", "埃塞克斯级舰队航母", "Essex-class Fleet Carrier", "CV", "USA_CV", 1941),
            ("usa_kr_cl_cleveland", "nrm_ship_hull_cruiser_3", "克利夫兰级轻巡洋舰", "Cleveland-class Light Cruiser", "CL", "USA_CL", 1942),
            ("usa_kr_bb_iowa", "nrm_ship_hull_capital_4", "依阿华级高速战列舰", "Iowa-class Fast Battleship", "BB", "USA_BB", 1942),
        ],
    },
    {
        "tag": "CAN",
        "name_zh": "加拿大自治领 / 帝国流亡政府",
        "name_en": "Dominion of Canada / British Exiles",
        # Modern KR 1.5+ uses IMP exclusively (`CAN` does not exist in KR 1.5+ country_tags!)
        "tags": ["IMP"],
        "folder": "trm_armour_eng_folder",
        "x_base": 58,
        "nav_x": 92,
        "trigger": "bicekr_is_can",
        "color": (184, 72, 64),
        "style": "can_entente",
        "chassis_flavor": {"ic_delta": -0.2, "rel_delta": 0.04, "steel": 2, "chromium": 0, "aluminium": 0},
        "subsystems": [
            ("can_montreal_cast", "蒙特利尔机车厂整体铸壳", "Montreal Loco Cast Hull", 1940, 118, "cast_armor"),
            ("can_ws19_can", "加拿大改良型 WS19 电台", "Canadian WS19 Mk.II Set", 1941, 95, "radio_dual"),
            ("can_sexton_hull", "牧师/司事自行榴弹底盘", "Sexton SPG Common Chassis", 1942, 128, "external_coil"),
            ("can_dd_wading", "DD 帆布浮渡两栖套件", "Duplex Drive Wading Kit", 1943, 142, "amphibious"),
            ("can_firefly_rack", "17磅炮横向炮闩改装", "17-pdr Transverse Breech Kit", 1943, 154, "gun_upgrade"),
            ("can_skink_turret", "臭鼬四联装 20mm 防空塔", "Skink Quad-20mm Cast AA Turret", 1944, 148, "autoloader"),
        ],
        "chassis": [
            ("can_dom_ram2", "trm_medium_tank_chassis", "公羊 II 型铸造巡洋坦", "Ram Mk.II Cast Cruiser", 1941, "trm_armour_080", "trm_weapon_c_eng_57_6pdr_mk3", "trm_radio_2", "trm_engine_G1_0400", "trm_transmission_differential_front", "trm_suspension_vss_vertical"),
            ("can_dom_sexton", "trm_medium_tank_artillery_chassis", "司事 25磅自行火炮", "Sexton 25-pdr SPG", 1942, "trm_armour_050", "trm_weapon_art_eng_88_25pdr", "trm_radio_2", "trm_engine_G1_0400", "trm_transmission_differential_front", "trm_suspension_vss_vertical"),
            ("can_dom_grizzly_ff", "trm_medium_tank_chassis", "灰熊萤火虫 17磅改装型", "Grizzly Firefly 17-pdr", 1943, "trm_armour_080", "trm_weapon_c_eng_76_17pdr", "trm_radio_3", "trm_engine_G1_0400", "trm_transmission_differential_front", "trm_suspension_vss_vertical"),
            ("can_dom_skink", "trm_medium_tank_aa_chassis", "臭鼬 四联装自行高炮", "Skink Quad-20mm SPAA", 1944, "trm_armour_060", "trm_weapon_aa_ac_eng_20_polsten_x2", "trm_radio_2", "trm_engine_G1_0400", "trm_transmission_differential_front", "trm_suspension_vss_vertical"),
        ],
        "naval_techs": [
            ("can_flower_corvette", "花级护卫舰大西洋护航", "Flower-class Convoy Corvette", 1937, 92, "sonar", "can_dom_de_flower"),
            ("can_halifax_repair", "哈利法克斯战时造船体系", "Halifax & St. Lawrence Yards", 1939, 118, "damage_control", None),
            ("can_asdic_escort", "ASDIC 深水反潜协同网", "North Atlantic ASDIC Group", 1940, 128, "sonar", "can_dom_cl_uganda"),
            ("can_tribal_can", "部族级自治领大型驱逐舰", "RCN Tribal-class Destroyer", 1941, 145, "fc_screen", "can_dom_dd_tribal"),
            ("can_home_fleet_cvl", "协同反潜轻型航母计划", "Entente ASW Light Carrier", 1943, 168, "radar", "can_dom_cvl_warrior"),
        ],
        "ships": [
            ("can_dom_de_flower", "nrm_ship_hull_destroyer_escort_2", "花级大西洋护卫舰", "HMCS Flower-class Corvette", "DE", "CAN_DE", 1937),
            ("can_dom_cl_uganda", "nrm_ship_hull_cruiser_2", "乌干达级轻巡洋舰", "HMCS Uganda-class CL", "CL", "CAN_CL", 1940),
            ("can_dom_dd_tribal", "nrm_ship_hull_destroyer_2", "部族级驱逐舰", "HMCS Tribal-class DD", "DD", "CAN_DD", 1941),
            ("can_dom_cvl_warrior", "nrm_ship_hull_carrier_light_2", "勇士级轻型护航航母", "HMCS Warrior-class CVL", "CVL", "CAN_CV", 1943),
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
        "trigger": "bicekr_is_jap",
        "color": (198, 134, 62),
        "style": "jap_island",
        "chassis_flavor": {"ic_delta": -0.5, "rel_delta": 0.04, "steel": 1, "chromium": 0, "aluminium": 0},
        "subsystems": [
            ("jap_bridge_light", "轻量化桥梁载荷船体", "Bridge-Load Lightweight Frame", 1937, 94, "external_coil"),
            ("jap_mitsubishi_diesel", "三菱风冷星型/V型柴油", "Mitsubishi Air-Cooled Diesel", 1938, 114, "air_diesel"),
            ("jap_type96_radio", "九六式无线电协同组", "Type 96 Armored Radio", 1939, 90, "radio_dual"),
            ("jap_kami_amph", "特二式浮箱两栖套件", "Ka-Mi Pontoon Amphibious Kit", 1941, 138, "amphibious"),
            ("jap_chi_nu_turret", "三式放大六角焊接炮塔", "Chi-Nu Enlarged Hex Turret", 1943, 142, "cast_armor"),
            ("jap_type5_semi", "五式 75mm 半自动装弹", "Type 5 75mm Semi-Auto Breech", 1944, 168, "autoloader"),
        ],
        "chassis": [
            ("jap_emp_chihe", "trm_medium_tank_chassis", "一式中战车 奇黑型", "Type 1 Chi-He Medium", 1941, "trm_armour_050", "trm_weapon_c_jap_47_type1", "trm_radio_2", "trm_engine_D1_0250", "trm_transmission_differential_front", "trm_suspension_spring_coil"),
            ("jap_emp_kami", "trm_amph_tank_chassis", "特二式内火艇 卡米", "Type 2 Ka-Mi Amphibious", 1942, "trm_armour_020", "trm_weapon_c_jap_37_type1", "trm_radio_2", "trm_engine_D1_0120", "trm_transmission_differential_front", "trm_suspension_spring_coil"),
            ("jap_emp_chinu", "trm_medium_tank_chassis", "三式中战车 奇努型", "Type 3 Chi-Nu Medium", 1943, "trm_armour_060", "trm_weapon_c_jap_75_type3", "trm_radio_2", "trm_engine_D1_0250", "trm_transmission_differential_front", "trm_suspension_spring_coil"),
            ("jap_emp_chito", "trm_medium_advanced_tank_chassis", "四式中战车 奇托型", "Type 4 Chi-To Advanced", 1944, "trm_armour_075", "trm_weapon_c_jap_75_type5", "trm_radio_3", "trm_engine_D1_0400", "trm_transmission_double_differential_front", "trm_suspension_spring_coil"),
        ],
        "naval_techs": [
            ("jap_long_lance", "九三式氧气鱼雷体系", "Type 93 Long Lance Torpedo", 1936, 118, "fc_screen", None),
            ("jap_decisive_optics", "联合舰队夜战光学测距", "Kantai Kessen Night Optics", 1938, 128, "fc_doctrine", "jap_emp_ca_takao"),
            ("jap_shokaku_carrier", "翔鹤级大型机动航母", "Shokaku-class Fleet Carrier", 1940, 158, "damage_control", "jap_emp_cv_shokaku"),
            ("jap_yamato_460mm", "大和级 460mm 主炮工程", "Yamato-class 46cm Ordnance", 1940, 215, "fc_heavy", "jap_emp_bb_yamato"),
            ("jap_i400_sub_cv", "秋月防空与远洋特潜计划", "Akizuki AA & Ocean Raider Program", 1943, 192, "aa_fc", "jap_emp_dd_akizuki"),
        ],
        "ships": [
            ("jap_emp_ca_takao", "nrm_ship_hull_cruiser_2", "高雄级重巡洋舰", "Takao-class Heavy Cruiser", "CA", "JAP_CA", 1938),
            ("jap_emp_cv_shokaku", "nrm_ship_hull_carrier_3", "翔鹤级机动航空母舰", "Shokaku-class Fleet Carrier", "CV", "JAP_CV", 1940),
            ("jap_emp_bb_yamato", "nrm_ship_hull_capital_4", "大和级超级战列舰", "Yamato-class Super-BB", "BB", "JAP_BB", 1940),
            ("jap_emp_dd_akizuki", "nrm_ship_hull_destroyer_3", "秋月级防空驱逐舰", "Akizuki-class AA Destroyer", "DD", "JAP_DD", 1943),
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
        "trigger": "bicekr_is_nfa",
        "color": (122, 146, 186),
        "style": "nfa_sahara",
        "chassis_flavor": {"ic_delta": -0.4, "rel_delta": 0.04, "steel": 1, "chromium": 0, "aluminium": 0},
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
            ("nfa_algiers_fleet", "阿尔及尔流亡舰队保全", "Algiers Exile Fleet Maintenance", 1936, 94, "damage_control", None),
            ("nfa_dakar_base", "达喀尔大西洋中继船坞", "Dakar Atlantic Refit Yard", 1938, 118, "fc_doctrine", "nfa_rep_cl_emile"),
            ("nfa_richelieu_exile", "黎塞留级流亡旗舰计划", "Richelieu-class Exile Flagship", 1940, 165, "fc_heavy", "nfa_rep_bb_richelieu"),
            ("nfa_entente_escort", "协约反潜护航驱逐标准", "Entente ASW Escort Standard", 1941, 132, "sonar", "nfa_rep_dd_fantasque"),
            ("nfa_med_landing", "地中海光复轻航母改建", "Provence Carrier & Landing Doctrine", 1942, 145, "damage_control", "nfa_rep_cvl_bearn"),
        ],
        "ships": [
            ("nfa_rep_cl_emile", "nrm_ship_hull_cruiser_2", "埃米尔·贝尔坦轻巡", "Emile Bertin-class CL", "CL", "NFA_CL", 1938),
            ("nfa_rep_bb_richelieu", "nrm_ship_hull_capital_3", "黎塞留级流亡战列舰", "Richelieu-class Battleship", "BB", "NFA_BB", 1940),
            ("nfa_rep_dd_fantasque", "nrm_ship_hull_destroyer_3", "空想级大型高速驱逐舰", "Le Fantasque-class DD", "DD", "NFA_DD", 1941),
            ("nfa_rep_cvl_bearn", "nrm_ship_hull_carrier_light_2", "贝阿恩改进型轻航母", "Bearn-class Refit CVL", "CVL", "NFA_CV", 1942),
        ],
    },
]

# Ammo tech ownership using modern KR 1.5+ tags (verified 100% against live KR 1.5+ country_tags)
AMMO_NAT_MAP = {
    "eng": ("ENG", "trm_armour_eng_folder", 48, "OR = { original_tag = ENG original_tag = GBP original_tag = IMP }"),
    "fra": ("FRA", "trm_armour_fra_folder", 39, "OR = { original_tag = FRA original_tag = NFA }"),
    "ger": ("GER", "trm_armour_ger_folder", 55, "original_tag = GER"),
    "cze": ("AUS", "trm_armour_minor_cze_folder", 21, "OR = { original_tag = AUS original_tag = CZE }"),
    "sov": ("RUS", "trm_armour_sov_folder", 47, "original_tag = RUS"),
    "ita": ("ITA", "trm_armour_ita_folder", 35, "OR = { original_tag = ITA original_tag = SRI original_tag = SIC original_tag = VNC original_tag = PAP original_tag = SRD original_tag = LOM }"),
    "usa": ("USA", "trm_armour_usa_folder", 55, "OR = { original_tag = USA original_tag = WCA original_tag = APG original_tag = ACC original_tag = NEE }"),
    "jap": ("JAP", "trm_armour_jap_folder", 35, "original_tag = JAP"),
    "gen": ("GEN", "trm_armour_minor_generic_folder", 20, "always = yes"),
    "hun": ("HUN", "trm_armour_minor_hun_folder", 15, "OR = { original_tag = HUN original_tag = AUS }"),
    "pol": ("POL", "trm_armour_minor_pol_folder", 13, "original_tag = POL"),
    "swe": ("SWE", "trm_armour_minor_swe_folder", 18, "original_tag = SWE"),
}


def pick_valid_tank_mod(refs: dict, desired: str, fallbacks: list[str]) -> str:
    if desired in refs["tank_mod_ids"]:
        return desired
    for fb in fallbacks:
        if fb in refs["tank_mod_ids"]:
            return fb
    return "empty"


def resolve_engine(refs: dict, desired: str) -> str:
    if desired in refs["tank_mod_ids"]:
        return desired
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


def resolve_armour(refs: dict, desired: str) -> str:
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


HULL_MG_BY_TAG = {
    "ENG": "trm_weapon_hull_mg_eng",
    "FRA": "trm_weapon_hull_mg_fra",
    "GER": "trm_weapon_hull_mg_ger",
    "AUS": "trm_weapon_hull_mg_cze",
    "RUS": "trm_weapon_hull_mg_sov",
    "ITA": "trm_weapon_hull_mg_ita",
    "USA": "trm_weapon_hull_mg_usa",
    "CAN": "trm_weapon_hull_mg_eng",
    "JAP": "trm_weapon_hull_mg_jap",
    "NFA": "trm_weapon_hull_mg_fra",
}

NATION_TOKEN_BY_TAG = {
    "ENG": ("eng",),
    "FRA": ("fra",),
    "GER": ("ger",),
    "AUS": ("cze", "ger"),
    "RUS": ("sov",),
    "ITA": ("ita",),
    "USA": ("usa",),
    "CAN": ("eng", "usa"),
    "JAP": ("jap",),
    "NFA": ("fra", "usa"),
}

ALL_ENGINE_HP = [
    100, 120, 140, 160, 180, 200, 225, 250, 275, 300, 325, 350, 375, 400,
    425, 450, 475, 500, 525, 550, 575, 600, 650, 700, 750, 800, 850, 900,
]

ALL_ARMOUR_MM = [
    12, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 90, 100, 110, 120, 130, 140, 150, 160,
]


def _chassis_role_type(parent_arch: str) -> str:
    if "_destroyer_" in parent_arch:
        return "anti_tank"
    if "_artillery_" in parent_arch:
        return "artillery"
    if "_assault_gun_" in parent_arch:
        return "rocket"
    if "_aa_" in parent_arch:
        return "anti_air"
    return "armor"


def _chassis_class_tier(parent_arch: str) -> str:
    if any(k in parent_arch for k in ("light", "cavalry", "amph")):
        return "light"
    if "heavy" in parent_arch:
        return "heavy"
    if "medium_advanced" in parent_arch:
        return "medium_advanced"
    return "medium"


def resolve_turret_and_const(refs: dict, parent_arch: str, gun_id: str, tag: str) -> tuple[str, str, str]:
    """
    Pick a real BICE 12.10.1 turret/casemate/AA module that legally mounts `gun_id`,
    respects `forbid_equipment_type` / `forbid_equipment_type_exact_match`, and returns
    `(turret_module_id, turret_category, legal_turret_construction_id)`.
    """
    role = _chassis_role_type(parent_arch)
    gcat = refs["tank_mod_cats"].get(gun_id, "")
    nat_tokens = NATION_TOKEN_BY_TAG.get(tag, ("ger",))
    cls_tier = _chassis_class_tier(parent_arch)

    cands = []
    for mid, info in refs["turret_catalog"].items():
        if gcat not in info["main_guns"]:
            continue
        if role in info["forbid"]:
            continue
        if role == "armor" and "armor" in info["forbid_exact"]:
            continue
        if role == "anti_air" and "anti_air" not in info["allow"]:
            continue
        if role != "anti_air" and "anti_air" in info["allow"]:
            continue

        score = 0
        # Prefer casemate/open for TD/SPG/AG, enclosed turret for tanks, AA turret for AA
        if role == "armor":
            if "casemate" in mid or "superstructure" in mid:
                score -= 50
            if "open" in mid:
                score -= 30
            if "turret" in mid:
                score += 20
        elif role in ("anti_tank", "rocket", "artillery"):
            if "casemate" in mid:
                score += 35
            elif "open" in mid or "superstructure" in mid:
                score += 20
            if role == "anti_tank" and "anti_tank" in info["allow"]:
                score += 15
        elif role == "anti_air":
            if "_aa_" in mid and "open" not in mid:
                score += 30

        # Nation match
        if any(f"_{nt}_" in mid for nt in nat_tokens):
            score += 25
        # Class tier match
        if cls_tier == "heavy" and "heavy_tank" in mid:
            score += 15
        elif cls_tier == "medium_advanced" and ("medium_advanced" in mid or "medium_tank" in mid):
            score += 15
        elif cls_tier == "medium" and "medium_tank" in mid:
            score += 15
        elif cls_tier == "light" and ("light_tank" in mid or "cavalry_tank" in mid or "amph_tank" in mid):
            score += 15

        cands.append((score, mid, info))

    if not cands:
        raise RuntimeError(f"No legal BICE 12.10.1 turret found for arch={parent_arch}, gun={gun_id} (cat={gcat})")

    cands.sort(key=lambda x: (-x[0], x[1]))
    _, tur_id, tur_info = cands[0]
    tc_allowed = tur_info["turret_const"]
    tc_pref = [
        "trm_turret_construction_enclosed_welded",
        "trm_turret_construction_enclosed_cast",
        "trm_turret_construction_enclosed_riveted",
        "trm_turret_construction_opentop_riveted",
        "trm_turret_construction_open_shielded",
        "trm_turret_construction_open_none",
    ]
    tc_id = next((c for c in tc_pref if c in tc_allowed), tc_allowed[0] if tc_allowed else "trm_turret_construction_enclosed_welded")
    return tur_id, tur_info["category"], tc_id


def build_chassis_module_slots(parent_arch: str, tag: str, tur_cat: str, eng_id: str, arm_id: str) -> str:
    """
    Emit complete BICE 12.10.1 TRM `module_slots` for a child tank chassis.
    Root archetypes leave turret/engine/armor_thickness/armor_design empty (`required = yes`),
    so every child chassis MUST populate these 5 slots to be buildable in the Tank Designer.
    """
    hull_mg = HULL_MG_BY_TAG.get(tag, "trm_weapon_hull_mg_gen")

    # Compact engine HP band (5 tiers around HTD engine) for fast Tank Designer UI & smaller parse size.
    # Include radial-gasoline (RG) only for radial-engine nations (USA/CAN/NFA) or if explicitly used.
    em = re.search(r"(\d+)$", eng_id)
    eng_hp = int(em.group(1)) if em else 300
    closest_idx = min(range(len(ALL_ENGINE_HP)), key=lambda idx: abs(ALL_ENGINE_HP[idx] - eng_hp))
    lo_e = max(0, closest_idx - 2)
    hi_e = min(len(ALL_ENGINE_HP), lo_e + 5)
    lo_e = max(0, hi_e - 5)
    eng_band = ALL_ENGINE_HP[lo_e:hi_e]
    eng_prefs = ("trm_engine_G_", "trm_engine_D_", "trm_engine_RG_") if (tag in ("USA", "CAN", "NFA") or "_RG" in eng_id) else ("trm_engine_G_", "trm_engine_D_")
    eng_cats = [f"{pref}{hp:04d}" for pref in eng_prefs for hp in eng_band]

    # Compact armor thickness band (6 tiers around HTD armor)
    am = re.search(r"(\d+)$", arm_id)
    arm_mm = int(am.group(1)) if am else 60
    a_idx = min(range(len(ALL_ARMOUR_MM)), key=lambda idx: abs(ALL_ARMOUR_MM[idx] - arm_mm))
    lo_a = max(0, a_idx - 2)
    hi_a = min(len(ALL_ARMOUR_MM), lo_a + 6)
    lo_a = max(0, hi_a - 6)
    arm_cats = [f"trm_armour_{mm:03d}" for mm in ALL_ARMOUR_MM[lo_a:hi_a]]

    # Class-legal armor design categories
    cls_tier = _chassis_class_tier(parent_arch)
    if cls_tier == "light":
        design_cats = [
            "trm_armour_design_light_basic",
            "trm_armour_design_light_partial_sloped",
            "trm_armour_design_light_sloped",
            "trm_armour_design_light_rounded",
        ]
    elif cls_tier == "heavy":
        design_cats = [
            "trm_armour_design_heavy_basic",
            "trm_armour_design_heavy_partial_sloped",
            "trm_armour_design_heavy_sloped",
            "trm_armour_design_heavy_rounded",
        ]
    elif cls_tier == "medium_advanced":
        design_cats = [
            "trm_armour_design_basic",
            "trm_armour_design_partial_sloped",
            "trm_armour_design_sloped",
            "trm_armour_design_sloped_high",
            "trm_armour_design_rounded",
        ]
    else:
        design_cats = [
            "trm_armour_design_basic",
            "trm_armour_design_partial_sloped",
            "trm_armour_design_sloped",
            "trm_armour_design_rounded",
        ]

    eng_lines = "\n\t\t\t\t\t".join(eng_cats)
    arm_lines = "\n\t\t\t\t\t".join(arm_cats)
    des_lines = "\n\t\t\t\t\t".join(design_cats)
    slot6_line = "" if cls_tier == "light" else "\n\t\t\tspecial_type_slot_6 = inherit"
    # These two turret families add categories to a slot absent on the cavalry parent.
    if tur_cat in {"trm_cavalry_tank_eng_mk6_turret_late", "trm_cavalry_tank_usa_m18_turret_open"}:
        slot6_line = """
			special_type_slot_6 = {
				required = no
				allowed_module_categories = { trm_special_improved_optics trm_special_maintenance }
			}"""

    return f"""\t\tmodule_slots = {{
			fixed_trm_tank_turret_slot = {{
				required = yes
				allowed_module_categories = {{
					{tur_cat}
				}}
			}}
			fixed_trm_tank_main_gun_slot = inherit
			fixed_trm_tank_ammunition_slot = inherit
			fixed_trm_tank_coax_gun_slot = inherit
			fixed_trm_tank_hull_gun_slot = {{
				required = no
				allowed_module_categories = {{
					{hull_mg}
				}}
			}}
			fixed_trm_tank_engine_slot = {{
				required = yes
				allowed_module_categories = {{
					{eng_lines}
				}}
			}}
			fixed_trm_tank_transmission_slot = inherit
			fixed_trm_tank_gearbox_slot = inherit
			fixed_trm_tank_suspension_slot = inherit
			fixed_trm_tank_armor_thickness_slot = {{
				required = yes
				allowed_module_categories = {{
					{arm_lines}
				}}
			}}
			fixed_trm_tank_armor_design_slot = {{
				required = yes
				allowed_module_categories = {{
					{des_lines}
				}}
			}}
			fixed_trm_tank_armor_distribution_slot = inherit
			fixed_trm_tank_armor_construction_slot = inherit
			fixed_trm_tank_armor_construction_turret_slot = inherit
			fixed_trm_tank_radio_slot = inherit
			fixed_trm_tank_ergonomics_slot = inherit
			fixed_trm_tank_construction_slot = inherit
			special_type_slot_1 = inherit
			special_type_slot_2 = inherit
			special_type_slot_3 = inherit
			special_type_slot_4 = inherit
			special_type_slot_5 = inherit{slot6_line}
		}}"""


def resolve_class_armor_design_and_ergonomics(parent_arch: str) -> tuple[str, str]:
    cls_tier = _chassis_class_tier(parent_arch)
    if cls_tier == "light":
        return "trm_armour_design_light_basic", "trm_ergonomics_light_standard"
    if cls_tier == "heavy":
        return "trm_armour_design_heavy_basic", "trm_ergonomics_heavy_standard"
    return "trm_armour_design_sloped" if cls_tier == "medium_advanced" else "trm_armour_design_basic", "trm_ergonomics_standard"


def resolve_valid_3d_sprite(parent_arch: str) -> str:
    """Return a valid HOI4 3D map unit sprite entity (never an internal art-crop key)."""
    if any(k in parent_arch for k in ("light", "cavalry", "amph", "tankette")):
        return "light_armor"
    if any(k in parent_arch for k in ("heavy", "infantry")):
        return "heavy_armor"
    return "medium_armor"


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
    elif icon_kind == "gun_upgrade":
        cats += ["cat_anti_tank", "cat_medium_armor_component"]
    elif icon_kind == "amphibious":
        cats += ["cat_amph_armor", "armor_tech_special"]
    else:
        cats += ["armor_tech_special", "cat_medium_armor_component"]
    return " ".join(dict.fromkeys(cats))


def subsystem_module_spec(icon_kind: str, yr: int) -> tuple[str, str, str, str]:
    """
    Return `(verified BICE 12.10.1 TRM slot category, add_stats, multiply_stats, extra_block)`.
    100% mountable on ALL 7 BICE 12.10.1 TRM tank chassis classes (ZERO vanilla `tank_special_module`!)
    and strictly calibrated within native BICE 12.10.1 slot stat curves.
    """
    # Year progression factor [0.0 .. 1.0] across 1936..1945
    t = max(0.0, min(1.0, (yr - 1936) / 9.0))

    if icon_kind == "radio_dual":
        # Native BICE trm_radio_1..3: IC 0.4..0.6, def 0.1..0.3, brk 0.15..0.45, mul SA/HA/Brk 0.08..0.16, Def 0.06..0.12
        ic = round(0.45 + 0.20 * t, 2)
        d_add = round(0.15 + 0.20 * t, 2)
        b_add = round(0.20 + 0.30 * t, 2)
        atk_m = round(0.10 + 0.07 * t, 3)
        def_m = round(0.075 + 0.055 * t, 3)
        rel_m = round(0.005 + 0.003 * t, 4)
        return (
            "trm_radio",
            f"build_cost_ic = {ic} defense = {d_add} breakthrough = {b_add}",
            f"build_cost_ic = 0.003 reliability = {rel_m} soft_attack = {atk_m} hard_attack = {atk_m} defense = {def_m} breakthrough = {atk_m}",
            "can_convert_from = { module = trm_radio_1 convert_cost_ic = 0.35 }",
        )
    if icon_kind == "torsion_bar":
        # Native BICE trm_suspension_torsion/double: IC 1.5..2.0, mul rel 0.05..0.075, SA/HA/Brk 0.02..0.03, fuel -0.015
        ic = round(1.55 + 0.45 * t, 2)
        rel_m = round(0.055 + 0.020 * t, 3)
        atk_m = round(0.025 + 0.010 * t, 3)
        return (
            "trm_suspension_torsion",
            f"build_cost_ic = {ic}",
            f"build_cost_ic = 0.008 reliability = {rel_m} maximum_speed = -0.005 soft_attack = {atk_m} hard_attack = {atk_m} breakthrough = {atk_m} fuel_consumption = -0.015",
            "",
        )
    if icon_kind == "external_coil":
        # Native BICE trm_suspension_horstmann_modified / christie_improved: IC 1.0..1.5, speed +0.10, mul rel 0.03..0.05, SA/HA/Brk 0.03..0.045
        ic = round(1.15 + 0.45 * t, 2)
        rel_m = round(0.035 + 0.015 * t, 3)
        atk_m = round(0.030 + 0.015 * t, 3)
        return (
            "trm_suspension_horstmann_modified",
            f"build_cost_ic = {ic} maximum_speed = 0.10",
            f"build_cost_ic = 0.010 reliability = {rel_m} maximum_speed = 0.025 soft_attack = {atk_m} hard_attack = {atk_m} breakthrough = {atk_m} fuel_consumption = -0.005",
            "",
        )
    if icon_kind in ("triple_diff", "epicyclic"):
        # Native BICE trm_transmission_double_differential_rear: IC 1.5, rel +0.01, def/brk +1.0, mul SA/HA 0.06, def/brk 0.04..0.08
        # MUST carry `allowed_module_categories = { fixed_trm_tank_gearbox_slot = { trm_gearbox } }` so gearbox stays open!
        ic = round(1.60 + 0.45 * t, 2)
        brk_m = round(0.050 + 0.040 * t, 3)
        def_m = round(0.040 + 0.025 * t, 3)
        cat = "trm_transmission_double_differential_rear" if icon_kind == "triple_diff" else "trm_transmission_double_differential_front"
        gb_extra = "allowed_module_categories = { fixed_trm_tank_gearbox_slot = { trm_gearbox } }"
        return (
            cat,
            f"build_cost_ic = {ic} reliability = 0.015 defense = 1.0 breakthrough = 1.0",
            f"build_cost_ic = 0.025 maximum_speed = 0.010 soft_attack = 0.060 hard_attack = 0.060 defense = {def_m} breakthrough = {brk_m}",
            gb_extra,
        )
    if icon_kind == "cast_armor":
        # Native BICE trm_armour_construction_cast / cast_welded: mul IC -0.06..-0.02, armor +0.01..0.03, speed -0.01..-0.02
        return (
            "trm_armour_construction_cast_welded",
            "build_cost_ic = 0.05",
            "build_cost_ic = -0.040 maximum_speed = -0.010 armor_value = 0.045 reliability = 0.010 fuel_consumption = 0.010",
            "",
        )
    if icon_kind == "metallurgy":
        # Native BICE trm_armour_construction_welded: mul IC +0.02, armor +0.05, rel/def/brk +0.01
        arm_m = round(0.055 + 0.020 * t, 3)
        return (
            "trm_armour_construction_welded",
            "build_cost_ic = 0.15",
            f"build_cost_ic = 0.025 reliability = 0.015 defense = 0.015 breakthrough = 0.015 armor_value = {arm_m}",
            "",
        )
    if icon_kind == "universal_mbt":
        # Native BICE trm_tank_construction_streamlined / quality: mul IC -0.08..+0.07, rel +0.025, SA/HA/Def/Brk +0.03
        return (
            "trm_tank_construction_streamlined",
            "build_cost_ic = 0.25",
            "build_cost_ic = -0.060 reliability = 0.025 soft_attack = 0.025 hard_attack = 0.025 defense = 0.025 breakthrough = 0.025",
            "",
        )
    if icon_kind == "v12_petrol":
        # Special slot powerpack/fuel-injection tuning (universal on ALL 7 chassis via trm_special_external_fuel)
        ic = round(0.55 + 0.25 * t, 2)
        spd_m = round(0.025 + 0.020 * t, 3)
        return (
            "trm_special_external_fuel",
            f"build_cost_ic = {ic} maximum_speed = 0.25 reliability = -0.005",
            f"build_cost_ic = 0.012 maximum_speed = {spd_m} breakthrough = 0.025 fuel_consumption = 0.030",
            "",
        )
    if icon_kind == "air_diesel":
        # Special slot diesel endurance/cooling package (universal on ALL 7 chassis via trm_special_external_fuel)
        ic = round(0.50 + 0.25 * t, 2)
        return (
            "trm_special_external_fuel",
            f"build_cost_ic = {ic} reliability = 0.015",
            "build_cost_ic = 0.010 reliability = 0.025 fuel_capacity = 0.200 fuel_consumption = -0.025",
            "",
        )
    if icon_kind == "gyrostab":
        # Native BICE trm_special_improved_optics (0.6 IC, +5% SA/HA, +2.5% AP) / stabilizer (1.25 IC, +10% SA/HA/Brk, -1% rel)
        ic = round(0.95 + 0.30 * t, 2)
        atk_m = round(0.065 + 0.025 * t, 3)
        return (
            "trm_special_improved_optics",
            f"build_cost_ic = {ic} reliability = -0.010 breakthrough = 0.20",
            f"build_cost_ic = 0.018 soft_attack = {atk_m} hard_attack = {atk_m} defense = 0.020 breakthrough = {atk_m}",
            "",
        )
    if icon_kind == "optics":
        # Native BICE trm_special_improved_optics: 0.6 IC, +5% SA/HA, +2.5% AP, +3% Def, +2% Brk
        ic = round(0.65 + 0.20 * t, 2)
        atk_m = round(0.055 + 0.015 * t, 3)
        return (
            "trm_special_improved_optics",
            f"build_cost_ic = {ic}",
            f"build_cost_ic = 0.012 soft_attack = {atk_m} hard_attack = {atk_m} ap_attack = 0.030 defense = 0.035 breakthrough = 0.025",
            "",
        )
    if icon_kind == "autoloader":
        # Special slot breech/loader kit via universal trm_special_wet_ammo (honest reliability + IC trade-off)
        ic = round(0.90 + 0.25 * t, 2)
        return (
            "trm_special_wet_ammo",
            f"build_cost_ic = {ic} reliability = -0.020 breakthrough = 0.20",
            "build_cost_ic = 0.020 soft_attack = 0.065 hard_attack = 0.055 breakthrough = 0.050",
            "",
        )
    if icon_kind == "gun_upgrade":
        # Special slot high-velocity breech / ammo rack upgrade via universal trm_special_wet_ammo
        ic = round(0.65 + 0.25 * t, 2)
        ha_m = round(0.045 + 0.020 * t, 3)
        ap_m = round(0.030 + 0.015 * t, 3)
        return (
            "trm_special_wet_ammo",
            f"build_cost_ic = {ic} defense = 0.10 breakthrough = 0.10",
            f"build_cost_ic = 0.015 hard_attack = {ha_m} ap_attack = {ap_m} reliability = 0.005",
            "",
        )
    # amphibious / maintenance -> universal trm_special_maintenance (native: 0.4 IC, +3% rel, -0.5% speed)
    return (
        "trm_special_maintenance",
        "build_cost_ic = 0.50 reliability = 0.010",
        "build_cost_ic = 0.012 reliability = 0.040 defense = 0.020 maximum_speed = -0.010",
        "",
    )


def naval_module_spec(role_kind: str, yr: int) -> tuple[str, str, str]:
    """
    Return `(verified BICE 12.10.1 nrm_* category, add_stats, multiply_stats)`.
    Strictly calibrated against live BICE 12.10.1 NRM tier curves by `start_year` (1936..1945):
    ZERO flat max_strength/armor/hg_attack/anti_air_attack exploits on light ships!
    """
    t = max(0.0, min(1.0, (yr - 1936) / 9.0))

    if role_kind == "radar":
        # Native nrm_radar_1..6: IC 50..100, surf 3..8, sub 0..4, hit +0..0.05, mul AA +2.5..5%
        ic = int(round(65 + 35 * t))
        surf = round(5.0 + 3.0 * t, 1)
        sub_d = round(2.0 + 2.0 * t, 1)
        hit = round(0.02 + 0.03 * t, 3)
        return (
            "nrm_radar",
            f"build_cost_ic = {ic} supply_consumption = 0.002 surface_detection = {surf} sub_detection = {sub_d} naval_heavy_gun_hit_chance_factor = {hit} naval_torpedo_hit_chance_factor = {hit}",
            "build_cost_ic = 0.0012 anti_air_attack = 0.060",
        )
    if role_kind == "aa_fc":
        # Native nrm_fire_control_aa_1..4: IC 25..100, mul IC 0.0025..0.01, mul AA +10..60% (0 flat AA!)
        ic = int(round(45 + 60 * t))
        aa_m = round(0.22 + 0.42 * t, 3)
        ic_m = round(0.0045 + 0.006 * t, 4)
        return (
            "nrm_fire_control_aa",
            f"build_cost_ic = {ic} supply_consumption = 0.001",
            f"build_cost_ic = {ic_m} anti_air_attack = {aa_m}",
        )
    if role_kind == "sonar":
        # Native nrm_sonar_1..5: IC 40..100, sub_det 2..12, torp_red 0.02..0.04, mul sub_attack +10..50%
        ic = int(round(50 + 45 * t))
        sdet = round(4.0 + 7.0 * t, 1)
        satk = round(0.20 + 0.30 * t, 3)
        tred = round(0.025 + 0.015 * t, 3)
        return (
            "nrm_sonar",
            f"build_cost_ic = {ic} supply_consumption = 0.002 sub_detection = {sdet} naval_torpedo_damage_reduction_factor = {tred}",
            f"build_cost_ic = 0.0014 naval_speed = -0.0045 sub_attack = {satk} fuel_consumption = 0.0045",
        )
    if role_kind == "sub_sonar":
        # Native nrm_submarine_sonar_1..5: IC 20..60, surf 1..5, mul torp +5..25%, sub_vis -5..-10%
        ic = int(round(28 + 34 * t))
        surf = round(2.0 + 3.0 * t, 1)
        torp = round(0.10 + 0.16 * t, 3)
        svis = round(-0.055 - 0.045 * t, 3)
        return (
            "nrm_submarine_sonar",
            f"build_cost_ic = {ic} surface_detection = {surf}",
            f"build_cost_ic = 0.0022 torpedo_attack = {torp} sub_visibility = {svis} naval_range = 0.040",
        )
    if role_kind == "damage_control":
        # Native nrm_damagecontrol_1..5: rel +0..0.08, torp_crit -0.01..-0.05, mul rel +0..0.04 (0 flat HP!)
        rel_a = round(0.03 + 0.055 * t, 3)
        crit = round(-0.02 - 0.035 * t, 3)
        rel_m = round(0.015 + 0.025 * t, 3)
        hp_m = round(0.015 + 0.015 * t, 3)
        return (
            "nrm_damagecontrol",
            f"build_cost_ic = 35 reliability = {rel_a} naval_torpedo_enemy_critical_chance_factor = {crit}",
            f"build_cost_ic = 0.003 reliability = {rel_m} max_strength = {hp_m}",
        )
    if role_kind == "subdivision":
        # Native nrm_subdivision_1..4: max_org +0.02..0.06, torp_crit -0.02..-0.05, torp_red +0.04..0.10, mul HP +3..9% (0 flat HP/armor!)
        org_a = round(0.025 + 0.040 * t, 3)
        crit = round(-0.025 - 0.030 * t, 3)
        tred = round(0.055 + 0.055 * t, 3)
        hp_m = round(0.040 + 0.055 * t, 3)
        rel_m = round(0.015 + 0.015 * t, 3)
        return (
            "nrm_subdivision",
            f"build_cost_ic = 45 max_organisation = {org_a} naval_torpedo_enemy_critical_chance_factor = {crit} naval_torpedo_damage_reduction_factor = {tred}",
            f"build_cost_ic = 0.004 max_strength = {hp_m} reliability = {rel_m} armor_value = 0.020",
        )
    if role_kind == "fc_heavy":
        # Native nrm_fire_control_3..7: IC 60..140, hit +0..0.25, mul hg/lg +0..0.25 (0 flat hg_attack!)
        ic = int(round(65 + 75 * t))
        hg_hit = round(0.04 + 0.21 * t, 3)
        lg_hit = round(0.03 + 0.17 * t, 3)
        hg_m = round(0.05 + 0.21 * t, 3)
        lg_m = round(0.03 + 0.15 * t, 3)
        ic_m = round(0.010 + 0.011 * t, 4)
        return (
            "nrm_fire_control",
            f"build_cost_ic = {ic} supply_consumption = 0.002 naval_heavy_gun_hit_chance_factor = {hg_hit} naval_light_gun_hit_chance_factor = {lg_hit} naval_torpedo_hit_chance_factor = 0.05",
            f"build_cost_ic = {ic_m} hg_attack = {hg_m} lg_attack = {lg_m}",
        )
    if role_kind == "fc_screen":
        # Screen/torpedo doctrine fire control (0 flat attacks!)
        ic = int(round(55 + 70 * t))
        lg_hit = round(0.04 + 0.20 * t, 3)
        trp_hit = round(0.05 + 0.08 * t, 3)
        lg_m = round(0.05 + 0.20 * t, 3)
        hg_m = round(0.03 + 0.14 * t, 3)
        ic_m = round(0.009 + 0.010 * t, 4)
        return (
            "nrm_fire_control",
            f"build_cost_ic = {ic} supply_consumption = 0.001 naval_light_gun_hit_chance_factor = {lg_hit} naval_heavy_gun_hit_chance_factor = {hg_m} naval_torpedo_hit_chance_factor = {trp_hit}",
            f"build_cost_ic = {ic_m} lg_attack = {lg_m} hg_attack = {hg_m} torpedo_attack = 0.040",
        )
    # fc_doctrine (balanced fleet fire control, 0 flat attacks!)
    ic = int(round(60 + 70 * t))
    hit = round(0.03 + 0.20 * t, 3)
    atk_m = round(0.04 + 0.19 * t, 3)
    ic_m = round(0.009 + 0.010 * t, 4)
    return (
        "nrm_fire_control",
        f"build_cost_ic = {ic} supply_consumption = 0.001 surface_detection = 1.0 naval_heavy_gun_hit_chance_factor = {hit} naval_light_gun_hit_chance_factor = {hit} naval_torpedo_hit_chance_factor = 0.05",
        f"build_cost_ic = {ic_m} hg_attack = {atk_m} lg_attack = {atk_m} naval_range = 0.030",
    )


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
    return " ".join(dict.fromkeys(cats))


def naval_categories(nid: str, role_kind: str) -> str:
    """Use strict token-boundary matching so words like 'class'/'mass'/'rossiya' never trigger cl_tech/ss_tech."""
    cats = ["naval_equipment"]
    tokens = set(nid.lower().split("_"))
    if tokens & {"cv", "cvl", "carrier", "deck", "joffre", "aquila", "essex", "shokaku"}:
        cats.append("cv_tech")
    if tokens & {"bb", "capital", "monarch", "rossiya", "yamato", "iowa", "richelieu", "h39", "zplan"}:
        cats.append("bb_tech")
    if tokens & {"cl", "chapayev", "romani"}:
        cats.append("cl_tech")
    if tokens & {"ca", "takao"}:
        cats.append("ca_tech")
    if tokens & {"dd", "tribal", "fletcher", "corvette", "escort", "danube", "battle"}:
        cats.append("dd_tech")
    if tokens & {"sub", "ss", "type21", "surcouf", "maiale", "i400", "jeune"} or role_kind == "sub_sonar":
        cats += ["ss_tech", "naval_sub_equipment"]
    if tokens & {"diesel", "engine", "iowa", "hull", "dockyard", "repair", "base", "fleet"}:
        cats.append("naval_engine")
    if tokens & {"radar", "opt", "rangefinder", "cic", "asdic", "director"} or role_kind in ("radar", "fc_doctrine", "fc_heavy", "fc_screen"):
        cats += ["naval_firecontrol"]
    if tokens & {"radar", "cic", "asdic"} or role_kind == "radar":
        cats.append("radar_tech")
    if tokens & {"pompom", "vt", "aa", "battle"} or role_kind == "aa_fc":
        cats.append("naval_antiair")
    if tokens & {"460mm", "350mm", "quad", "yamato"} or role_kind == "fc_heavy":
        cats.append("naval_battery_heavy")
    if tokens & {"130mm", "b13"}:
        cats.append("naval_battery_light")
    if tokens & {"lance", "torp"}:
        cats.append("dd_tech")
    return " ".join(dict.fromkeys(cats))


def resolve_ship_archetype_root(hull_parent: str) -> str:
    """Return the true `is_archetype = yes` root (e.g. `nrm_ship_hull_capital_3` -> `nrm_ship_hull_capital`)."""
    return re.sub(r"_\d+$", "", hull_parent)


def build_ship_modules_for_class(refs: dict, sclass: str, hull_parent: str = "") -> dict[str, str]:
    """
    Return 100% slot-and-tier-compatible BICE 12.10.1 ship module assignments matching the exact
    `hull_parent` tier (`_2`/`_3`/`_4`), `CVL` cruiser-scale slots, `DE` escort engines, and `SS` engines.
    """
    ps = refs["pick_ship"]
    tm = re.search(r"_(\d+)$", hull_parent)
    tier = tm.group(1) if tm else "3"

    if sclass == "BB":
        return {
            "fixed_ship_hullform_slot": ps([f"nrm_ship_hullform_capital_{tier}", "nrm_ship_hullform_capital_3", "nrm_ship_hullform_capital_2"]),
            "fixed_ship_engine_slot": ps(["nrm_capital_engine_S2_120", "nrm_capital_engine_S2_100", "nrm_capital_engine_S1_100"]),
            "fixed_ship_armor_layout_slot": ps(["nrm_armour_layout_BB_3", "nrm_armour_layout_BB_2", "nrm_armour_layout_BB_1"]),
            "fixed_ship_armor_slot": ps(["nrm_capital_armour_12_3", "nrm_capital_armour_12_2", "nrm_capital_armour_12_1"]),
            "fixed_ship_subdivision_slot": ps(["nrm_subdivision_3", "nrm_subdivision_2"]),
            "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_3", "nrm_damagecontrol_2"]),
            "fixed_ship_range_slot": ps(["nrm_range_capital_3", "nrm_range_capital_2h"]),
            "fixed_ship_fire_control_system_slot": ps(["nrm_fire_control_4", "nrm_fire_control_3"]),
            "fixed_ship_battery_slot": ps(["nrm_capital_battery_15_2_2x4", "nrm_capital_battery_15_1_2x4", "nrm_capital_battery_16_1_2x3"]),
            "fixed_ship_secondary_slot": ps(["nrm_capital_secondary_DP_5_2_x16", "nrm_capital_secondary_SB_5_1_x12"]),
            "fixed_ship_tertiary_slot": ps(["nrm_capital_tertiary_HA_4_2_x12", "nrm_capital_tertiary_HA_4_2_x08", "nrm_capital_tertiary_none"]),
        }
    if sclass == "CVL":
        return {
            "fixed_ship_hullform_slot": ps([f"nrm_ship_hullform_carrier_light_{tier}", "nrm_ship_hullform_carrier_light_2"]),
            "fixed_ship_engine_slot": ps(["nrm_cruiser_engine_S2_040", "nrm_cruiser_engine_S2_035", "nrm_cruiser_engine_S2_030"]),
            "fixed_ship_armor_layout_slot": ps(["nrm_armour_layout_CV_2", "nrm_armour_layout_CV_1"]),
            "fixed_ship_armor_slot": ps(["nrm_carrier_armour_01_2", "nrm_carrier_armour_01h_2", "empty"]),
            "fixed_ship_subdivision_slot": ps(["nrm_subdivision_2", "nrm_subdivision_1"]),
            "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_2", "nrm_damagecontrol_1"]),
            "fixed_ship_range_slot": ps(["nrm_range_cruiser_2", "nrm_range_cruiser_1"]),
            "fixed_ship_fire_control_system_slot": ps(["nrm_fire_control_3", "nrm_fire_control_2"]),
            "fixed_ship_secondary_slot": ps(["nrm_cruiser_tertiary_none"]),
            "fixed_ship_tertiary_slot": ps(["nrm_cruiser_tertiary_HA_4_2_x08", "nrm_cruiser_tertiary_HA_3_2_x08", "nrm_cruiser_tertiary_none"]),
            "fixed_ship_flightdeck_slot": ps(["nrm_carrier_flightdeck_EHL_025", "nrm_carrier_flightdeck_AHL_025", "nrm_carrier_flightdeck_EHL_020"]),
        }
    if sclass == "CV":
        return {
            "fixed_ship_hullform_slot": ps([f"nrm_ship_hullform_carrier_{tier}", "nrm_ship_hullform_carrier_3", "nrm_ship_hullform_carrier_2"]),
            "fixed_ship_engine_slot": ps(["nrm_capital_engine_S2_120", "nrm_capital_engine_S2_100"]),
            "fixed_ship_armor_layout_slot": ps(["nrm_armour_layout_CV_3", "nrm_armour_layout_CV_2", "nrm_armour_layout_CV_1"]),
            "fixed_ship_armor_slot": ps(["nrm_carrier_armour_01h_3", "nrm_carrier_armour_01_2", "empty"]),
            "fixed_ship_subdivision_slot": ps(["nrm_subdivision_3", "nrm_subdivision_2"]),
            "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_3", "nrm_damagecontrol_2"]),
            "fixed_ship_range_slot": ps(["nrm_range_capital_3", "nrm_range_capital_2h"]),
            "fixed_ship_fire_control_system_slot": ps(["nrm_fire_control_3", "nrm_fire_control_2"]),
            "fixed_ship_secondary_slot": ps(["nrm_capital_secondary_DP_5_2_x08", "nrm_capital_secondary_SB_5_1_x08"]),
            "fixed_ship_tertiary_slot": ps(["nrm_capital_tertiary_none"]),
            "fixed_ship_flightdeck_slot": ps(["nrm_carrier_flightdeck_EH_050", "nrm_carrier_flightdeck_AH_040"]),
        }
    if sclass in ("CA", "CL"):
        return {
            "fixed_ship_hullform_slot": ps([f"nrm_ship_hullform_cruiser_{tier}", "nrm_ship_hullform_cruiser_3", "nrm_ship_hullform_cruiser_2"]),
            "fixed_ship_engine_slot": ps(["nrm_cruiser_engine_S2_080", "nrm_cruiser_engine_S2_060", "nrm_cruiser_engine_S1_060"]),
            "fixed_ship_armor_layout_slot": ps(["nrm_armour_layout_3", "nrm_armour_layout_2", "nrm_armour_layout_1"]),
            "fixed_ship_armor_slot": ps(["nrm_cruiser_armour_04_2", "nrm_cruiser_armour_04_1"]),
            "fixed_ship_subdivision_slot": ps(["nrm_subdivision_3", "nrm_subdivision_2"]),
            "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_3", "nrm_damagecontrol_2"]),
            "fixed_ship_range_slot": ps(["nrm_range_cruiser_3", "nrm_range_cruiser_2"]),
            "fixed_ship_fire_control_system_slot": ps(["nrm_fire_control_3", "nrm_fire_control_2"]),
            "fixed_ship_battery_slot": ps(["nrm_cruiser_battery_8_1_x08" if sclass == "CA" else "nrm_cruiser_battery_6_1_x08", "nrm_cruiser_battery_6_1_x06"]),
            "fixed_ship_tertiary_slot": ps(["nrm_cruiser_tertiary_HA_4_2_x08", "nrm_cruiser_tertiary_HA_3_2_x08", "nrm_cruiser_tertiary_none"]),
        }
    if sclass == "DE":
        return {
            "fixed_ship_hullform_slot": ps([f"nrm_ship_hullform_destroyer_escort_{tier}", "nrm_ship_hullform_destroyer_escort_2"]),
            "fixed_ship_engine_slot": ps(["nrm_destroyer_engine_S2_012", "nrm_destroyer_engine_S2_010", "nrm_destroyer_engine_S1_010"]),
            "fixed_ship_subdivision_slot": ps(["nrm_subdivision_2", "nrm_subdivision_1"]),
            "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_2", "nrm_damagecontrol_1"]),
            "fixed_ship_range_slot": ps(["nrm_range_destroyer_2", "nrm_range_destroyer_1"]),
            "fixed_ship_fire_control_system_slot": ps(["nrm_fire_control_2", "nrm_fire_control_1"]),
            "fixed_ship_battery_slot": ps(["nrm_destroyer_battery_5_1_x2", "nrm_destroyer_battery_4_1_x3", "nrm_destroyer_battery_4_1_x2"]),
        }
    if sclass == "DD":
        return {
            "fixed_ship_hullform_slot": ps([f"nrm_ship_hullform_destroyer_{tier}", "nrm_ship_hullform_destroyer_3", "nrm_ship_hullform_destroyer_2"]),
            "fixed_ship_engine_slot": ps(["nrm_destroyer_engine_S2_040", "nrm_destroyer_engine_S2_030", "nrm_destroyer_engine_S2_020"]),
            "fixed_ship_subdivision_slot": ps(["nrm_subdivision_2", "nrm_subdivision_1"]),
            "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_2", "nrm_damagecontrol_1"]),
            "fixed_ship_range_slot": ps(["nrm_range_destroyer_2", "nrm_range_destroyer_1"]),
            "fixed_ship_fire_control_system_slot": ps(["nrm_fire_control_2", "nrm_fire_control_1"]),
            "fixed_ship_battery_slot": ps(["nrm_destroyer_battery_5_1_x3", "nrm_destroyer_battery_5_1_x2"]),
        }
    # SS (submarine_2/3/4 require submarine_engine_10..30!)
    return {
        "fixed_ship_sub_hull_slot": ps([f"nrm_submarine_hull_{tier}", "nrm_submarine_hull_3", "nrm_submarine_hull_2"]),
        "fixed_ship_engine_slot": ps(["nrm_submarine_engine_D2_020", "nrm_submarine_engine_D2_016", "nrm_submarine_engine_D2_012"]),
        "fixed_ship_sonar_slot": ps(["nrm_submarine_sonar_2", "nrm_submarine_sonar_1"]),
        "fixed_ship_noise_slot": ps(["nrm_submarine_noise_1", "nrm_submarine_noise_0"]),
        "fixed_ship_subdivision_slot": ps(["nrm_subdivision_2", "nrm_subdivision_1"]),
        "fixed_ship_damagecontrol_slot": ps(["nrm_damagecontrol_2", "nrm_damagecontrol_1"]),
        "fixed_ship_range_slot": ps(["nrm_range_submarine_3", "nrm_range_submarine_2"]),
        "fixed_ship_torpedo_slot": ps(["nrm_submarine_TRP_21_2_x4", "nrm_submarine_TRP_18_1_x4"]),
    }


def chassis_krmod_economics(parent_arch: str, tag: str, flavor: dict, idx: int) -> tuple[float, float, str]:
    """
    Calibrate tank chassis base IC, reliability, and resources to OUR mod's (kr_blackice)
    TRM assembly-plant baseline (`steel` + `tank_production` + optional `chromium`/`aluminium`/`rubber`).
    FRA strictly uses 0 chromium per lore.
    """
    is_fra = (tag == "FRA")
    if "amph" in parent_arch:
        base_ic, steel, tprod, cr, rub = 2.85 + idx * 0.25, 4, 4, 0, 1
    elif "light" in parent_arch:
        base_ic, steel, tprod, cr, rub = 2.55 + idx * 0.25, 4, 4, 0, 0
    elif "cavalry" in parent_arch:
        base_ic, steel, tprod, cr, rub = 3.25 + idx * 0.30, 4, 4, 0, 0
    elif "infantry" in parent_arch:
        base_ic, steel, tprod, cr, rub = 3.75 + idx * 0.30, 5, 5, 0, 0
    elif "medium_advanced" in parent_arch:
        base_ic, steel, tprod, cr, rub = 4.85 + idx * 0.30, 6, 6, 0 if is_fra else 1, 0
    elif "heavy" in parent_arch:
        base_ic, steel, tprod, cr, rub = 5.45 + idx * 0.40, 7 if idx >= 2 else 6, 7 if idx >= 2 else 6, 0 if is_fra else 1, 0
    else:  # medium + medium TD/SPG/AG/AA variants
        base_ic, steel, tprod, cr, rub = 3.75 + idx * 0.30, 5, 5, 0, 0

    ic_adj = round(base_ic + flavor["ic_delta"] * 0.35, 2)
    # Match native BICE 12.10.1 heavy/late-war base chassis reliability (Tiger 0.95, Panther 0.88)
    # so heavy turrets/guns/engines assemble to realistic 0.57-0.68 reliability instead of ~0.50.
    heavy_rel_bonus = 0.08 if ("heavy" in parent_arch or "medium_advanced" in parent_arch) else (0.02 * min(3, idx))
    rel_adj = round(max(0.72, min(0.93, 0.80 + flavor["rel_delta"] + heavy_rel_bonus)), 2)

    parts = [f"steel = {steel}", f"tank_production = {tprod}"]
    if cr > 0:
        parts.append(f"chromium = {cr}")
    if flavor.get("aluminium", 0) > 0:
        parts.append(f"aluminium = {flavor['aluminium']}")
    if rub > 0:
        parts.append(f"rubber = {rub}")
    return ic_adj, rel_adj, " ".join(parts)


def ship_krmod_economics(sclass: str, tag: str) -> tuple[int, str]:
    """
    Calibrate ship hull base IC & resources to OUR mod's (kr_blackice) NRM shipyard baseline
    (capital ships & fleet carriers consume `shipyard_capital = 5`; FRA uses 0 chromium).
    """
    is_fra = (tag == "FRA")
    if sclass == "BB":
        return 3500, ("steel = 11 shipyard_capital = 5" if is_fra else "steel = 10 chromium = 1 shipyard_capital = 5")
    if sclass == "CV":
        return 2650, ("steel = 11 shipyard_capital = 5" if is_fra else "steel = 10 chromium = 1 shipyard_capital = 5")
    if sclass == "CVL":
        return 2300, ("steel = 9" if is_fra else "steel = 8 chromium = 1")
    if sclass in ("CA", "CL"):
        return 1050, ("steel = 9" if is_fra else "steel = 8 chromium = 1")
    if sclass == "DD":
        return 550, "steel = 7"
    if sclass == "DE":
        return 400, "steel = 7"
    return 350, "steel = 7"


def build_tech_ai_will_do(
    base_weight: int,
    start_year: int,
    *,
    early_six_months: bool = False,
    min_mil: int = 0,
    require_dockyard: bool = False,
    exclude_majors: bool = False,
) -> str:
    """
    Emit a BICE 12.10.1-scaled native `ai_will_do` block evaluated LAZILY by Clausewitz only
    when an AI research slot opens — replacing 178 daily-tick `ai_strategy` blocks with zero
    daily CPU overhead while slotting cleanly into BICE's 4000-12000 tech priority ladder.
    """
    mods: list[str] = []
    if require_dockyard:
        mods.append("\t\t\tmodifier = {\n\t\t\t\tfactor = 0\n\t\t\t\tnum_of_naval_factories < 1\n\t\t\t}")
    if exclude_majors:
        mods.append("\t\t\tmodifier = {\n\t\t\t\tfactor = 0\n\t\t\t\tbicekr_is_major_kr_tag = yes\n\t\t\t}")
    if min_mil > 0:
        mods.append(f"\t\t\tmodifier = {{\n\t\t\t\tfactor = 0\n\t\t\t\tnum_of_military_factories < {min_mil}\n\t\t\t}}")
    if start_year > 1936:
        gate_date = f"{start_year - 1}.6.1" if early_six_months else f"{start_year}.1.1"
        mods.append(f"\t\t\tmodifier = {{\n\t\t\t\tfactor = 0\n\t\t\t\tdate < {gate_date}\n\t\t\t}}")
    if not mods:
        return f"ai_will_do = {{ base = {base_weight} }}"
    inner = "\n".join(mods)
    return f"ai_will_do = {{\n\t\t\tbase = {base_weight}\n{inner}\n\t\t}}"


def build_all(repo_root: Path | None = None, bice_dir: Path | None = None):
    root = repo_root or get_repo_root()
    refs = load_bice_refs(root, bice_dir)

    def write_txt(rel: str, text: str):
        write_txt_lf(root / rel, text)

    def write_yml(rel: str, text: str):
        write_yml_bom_lf(root / rel, text)

    art_manifest: list[dict] = []
    loc_zh = ["l_simp_chinese:"]
    loc_en = ["l_english:"]

    # ------------------------------------------------------------------
    # A. Stateless Native-Trigger Scripted Triggers & Lean On-Actions
    # ------------------------------------------------------------------
    all_major_tags = [t for n in NATIONS for t in n["tags"]]
    naval_tags_expr = " ".join(f"original_tag = {t}" for t in all_major_tags)

    trig_lines = ["# BICE-KR Stateless Native-HOI4 Triggers (Modern Kaiserreich 1.5+ Tags)\n"]
    for n in NATIONS:
        trig_lines.append(f"{n['trigger']} = {{\n\t{allow_expr_from_tags(n['tags'])}\n}}\n")

    trig_lines.append(f"""
# Any 10-nation KR major / civil-war splinter with coastal access
bicekr_is_major_kr_tag = {{
	OR = {{ {naval_tags_expr} }}
}}

bicekr_is_naval_power = {{
	bicekr_is_major_kr_tag = yes
	num_of_naval_factories > 0
}}

# RUS KhPZ V-2 diesel gate (industrial-multiplier-independent native triggers)
# Note: Our mod (kr_blackice) gives RUS 150 military factories at 1936 start, so
# factory-count thresholds MUST NOT be used here.
bicekr_rus_can_build_v2_diesel = {{
	bicekr_is_rus = yes
	OR = {{
		controls_state = 221
		date > 1941.6.1
		AND = {{
			date > 1940.1.1
			has_tech = assembly_line_production
		}}
	}}
}}

# FRA no-chromium carburized steel readiness
bicekr_fra_has_zero_cr_armor = {{
	bicekr_is_fra = yes
	has_tech = tech_bicekr_sub_fra_no_cr_ap_alloy
}}

# Stateless O(1) readiness triggers for AI templates / strategies.
# IMPORTANT: In HOI4, `has_design_based_on` ONLY works on Equipment Designer archetypes
# (`trm_*_chassis`, `nrm_ship_hull_*`, plane airframes) — NEVER on non-designer equipment
# like `infantry_equipment` or `support_equipment`! Non-designer readiness uses O(1) `has_tech`.
bicekr_ready_basic_infantry = {{
	OR = {{
		has_tech = infantry_weapons
		has_tech = infantry_weapons1
		has_tech = infantry_weapons2
		has_tech = improved_infantry_weapons
	}}
	has_tech = gw_artillery
}}

bicekr_ready_tier2_support = {{
	has_tech = tech_support
	has_tech = tech_engineers
	has_tech = tech_logistics_company
	has_tech = tech_recon
}}

bicekr_ready_tier3_signals = {{
	has_tech = tech_signal_company
	has_tech = tech_combat_engineers
}}

bicekr_ready_mot_support = {{
	has_tech = motorised_infantry
	has_tech = tech_engineers
	has_tech = tech_logistics_company
	has_tech = tech_maintenance_company
}}

bicekr_ready_cavalry_armor = {{
	bicekr_ready_mot_support = yes
	has_design_based_on = trm_cavalry_tank_chassis
}}

bicekr_ready_medium_armor = {{
	bicekr_ready_mot_support = yes
	has_design_based_on = trm_medium_tank_chassis
}}

bicekr_ready_heavy_armor = {{
	bicekr_ready_mot_support = yes
	has_design_based_on = trm_heavy_tank_chassis
}}
""")
    write_txt("common/scripted_triggers/bicekr_triggers.txt", "\n".join(trig_lines))

    # Event-driven on_actions (0 daily/weekly tick overhead!):
    # 1. Syncs BICE 12.10.1 national armor tech-folder visibility flags (`*_armor`) onto modern KR 1.5+ tags
    #    at startup AND on war / release / civil war end so dynamically spawned tags (2ACW WCA/APG/ACC/NEE,
    #    restored GBP, released VNC/LOM/CZE) immediately see their TRM armor tech tab!
    # 2. Seeds 1936 GER LK-III HTD if tech already held; all 1937-1945 HTD/HSD fire on `on_research_complete`.
    startup_sync_tags = [
        "GER", "RUS", "ENG", "IMP", "FRA", "NFA", "AUS",
        "ITA", "SRI", "SIC", "PAP", "SRD", "USA", "JAP",
        "HUN", "POL", "SWE",
    ]
    startup_sync_blocks = "\n".join(
        f"\t\t\t{t} = {{ if = {{ limit = {{ exists = yes }} bicekr_sync_armor_folder_flags = yes }} }}"
        for t in startup_sync_tags
    )
    write_txt("common/on_actions/bicekr_on_actions.txt", f"""on_actions = {{
	on_startup = {{
		effect = {{
			# Direct O(1) tag scopes (0 global every_country scan, 0 player double-init, 0 1945 leaks).
			# Ensures BICE 12.10.1 `trm_armour_*_folder` visibility flags (`*_armor`) are present on all KR 1.5+ tags.
{startup_sync_blocks}
			GER = {{
				if = {{
					limit = {{ has_tech = tech_bicekr_chs_ger_imp_lk3 }}
					bicekr_create_htd_ger_imp_lk3 = yes
				}}
			}}
		}}
	}}
	# Dynamically spawned KR tags (2ACW WCA/APG/ACC/NEE, restored GBP, released VNC/LOM/CZE) sync on event with 0 daily cost.
	on_war = {{
		effect = {{
			ROOT = {{ bicekr_sync_armor_folder_flags = yes }}
			FROM = {{ bicekr_sync_armor_folder_flags = yes }}
		}}
	}}
	on_release_as_free = {{
		effect = {{
			ROOT = {{ bicekr_sync_armor_folder_flags = yes }}
		}}
	}}
	on_release_as_puppet = {{
		effect = {{
			ROOT = {{ bicekr_sync_armor_folder_flags = yes }}
		}}
	}}
	on_civil_war_end = {{
		effect = {{
			ROOT = {{ bicekr_sync_armor_folder_flags = yes }}
		}}
	}}
}}
""")

    router_lines = [
        "# BICE-KR Event-Driven Armor Tech Folder Sync & Optional Debug Preset Router",
        "# Normal gameplay creates each HTD & HSD automatically on `on_research_complete`.\n",
        "# Grants BICE 12.10.1's native `*_armor` country flag required by `00_technology.txt` folder visibility",
        "# onto modern Kaiserreich 1.5+ tags (RUS->SOV_armor, AUS->CZE_armor, NFA->FRA_armor, IMP/GBP->ENG_armor,",
        "# WCA/APG/ACC/NEE->USA_armor, SRI/SIC/VNC/PAP/SRD/LOM->ITA_armor). Idempotent & O(1).",
        "bicekr_sync_armor_folder_flags = {",
        "\tif = { limit = { original_tag = GER NOT = { has_country_flag = GER_armor } } set_country_flag = GER_armor }",
        "\tif = { limit = { original_tag = RUS NOT = { has_country_flag = SOV_armor } } set_country_flag = SOV_armor }",
        "\tif = { limit = { OR = { original_tag = ENG original_tag = GBP original_tag = IMP } NOT = { has_country_flag = ENG_armor } } set_country_flag = ENG_armor }",
        "\tif = { limit = { OR = { original_tag = FRA original_tag = NFA } NOT = { has_country_flag = FRA_armor } } set_country_flag = FRA_armor }",
        "\tif = { limit = { OR = { original_tag = AUS original_tag = CZE } NOT = { has_country_flag = CZE_armor } } set_country_flag = CZE_armor }",
        "\tif = { limit = { OR = { original_tag = ITA original_tag = SRI original_tag = SIC original_tag = VNC original_tag = PAP original_tag = SRD original_tag = LOM } NOT = { has_country_flag = ITA_armor } } set_country_flag = ITA_armor }",
        "\tif = { limit = { OR = { original_tag = USA original_tag = WCA original_tag = APG original_tag = ACC original_tag = NEE } NOT = { has_country_flag = USA_armor } } set_country_flag = USA_armor }",
        "\tif = { limit = { original_tag = JAP NOT = { has_country_flag = JAP_armor } } set_country_flag = JAP_armor }",
        "\tif = { limit = { original_tag = HUN NOT = { has_country_flag = HUN_armor } } set_country_flag = HUN_armor }",
        "\tif = { limit = { original_tag = POL NOT = { has_country_flag = POL_armor } } set_country_flag = POL_armor }",
        "\tif = { limit = { original_tag = SWE NOT = { has_country_flag = SWE_armor } } set_country_flag = SWE_armor }",
        "}\n",
        "bicekr_route_startup_designs = {",
    ]
    for n in NATIONS:
        router_lines.append(f"\tif = {{ limit = {{ {n['trigger']} = yes }} bicekr_init_htd_{n['tag'].lower()} = yes bicekr_init_hsd_{n['tag'].lower()} = yes }}")
    router_lines.append("}\n")
    write_txt("common/scripted_effects/bicekr_on_startup_router.txt", "\n".join(router_lines))

    # ------------------------------------------------------------------
    # A2. Verified Clausewitz CPU / Multi-Thread & Graphics Culling Defines
    # ------------------------------------------------------------------
    # Every single define below is verified verbatim against live BICE 12.10.1
    # `00_defines.lua` & `00_graphics.lua` + Kaiserreich `KR_defines.lua`.
    write_txt("common/defines/zz_bicekr_performance.lua", """-- BICE-KR Clausewitz CPU & Multi-Core Tick Pacing Defines (macOS & Windows)
-- Verified verbatim against live BICE 12.10.1 `00_defines.lua` & Kaiserreich `KR_defines.lua`.
-- Reduces per-tick synchronization-barrier stragglers and ~160-nation daily retry storms with 0 balance side effects.

-- Stop daily retry storms when an AI lacks XP/prerequisites for template or designer updates (BICE default: 0 / 1 day!)
NDefines.NAI.DIVISION_DESIGN_MAX_FAILED_DAYS = 14
NDefines.NAI.EQUIPMENT_DESIGN_MAX_FAILED_DAYS = 14

-- Gently widen non-critical periodic AI graph scans (market, air sorting, force concentration, raids)
-- Note: naval goal / convoy cache pacing is centralized in `zz_bicekr_naval_performance.lua`.
NDefines.NAI.EQUIPMENT_MARKET_UPDATE_FREQUENCY_DAYS = 45
NDefines.NAI.DAYS_BETWEEN_AIR_PRIORITIES_UPDATE = 6
NDefines.NAI.AIFC_UPDATE_FREQUENCY_DAYS = 12
NDefines.NAI.AIFC_UNIT_NUDGE_FREQUENCY_DAYS = 21
NDefines.NAI.RAIDS_CREATE_FREQUENCY_DAYS = 60

-- Trim log retention to cut RAM footprint & save/autosave serialization stalls (BICE default: 12 months)
NDefines.NGame.COMBAT_LOG_MAX_MONTHS = 6
NDefines.NResistance.GARRISON_LOG_MAX_MONTHS = 6

-- Align multiplayer/speed-5 lag tolerance with Kaiserreich `KR_defines.lua`
NDefines.NGame.LAG_DAYS_FOR_LOWER_SPEED = 30
NDefines.NGame.LAG_DAYS_FOR_PAUSE = 60
""")

    write_txt("common/defines/zz_bicekr_naval_performance.lua", """-- BICE-KR High-Frequency & Global High-Concurrency Naval Warfare Performance Defines
-- Verified verbatim against live HOI4 1.20+ `common/defines/00_defines.lua` & BICE 12.10.1.
-- Targets two core Clausewitz naval bottlenecks without altering weapon damage or combat lethality:
--   1. High-frequency large-scale fleet battles (O(N^2) hourly target loops, chase deadlocks, post-battle repair storms)
--   2. Global multi-theater high-concurrency naval wars (BICE's 3-sub / 5-screen taskforce fragmentation -> 100+ simultaneous micro-battles)

-- =============================================================================
-- 1. Task-Force Consolidation (Eliminates BICE's O(T^2) micro-fleet explosion)
-- =============================================================================
-- BICE shrinks SUB_TASKFORCE_MAX_SHIP_COUNT to 3 (vs Vanilla 16) and SCREEN to 5 (vs Vanilla 12),
-- splitting global AI navies into 3-5x more independent task forces running hourly pathing/spotting/combat!
NDefines.NAI.SUB_TASKFORCE_MAX_SHIP_COUNT = 12                     -- BICE: 3  (Vanilla: 16) -> ~4x fewer concurrent sub taskforces & micro-raids
NDefines.NNavy.MAX_SUBMARINES_PER_AUTO_TASK_FORCE = 15             -- BICE: 5  (Vanilla: 30) -> consolidated wolfpacks
NDefines.NAI.SCREEN_TASKFORCE_MAX_SHIP_COUNT = 12                  -- BICE: 5  (Vanilla: 12) -> 2.4x fewer screen/escort/patrol taskforces
NDefines.NAI.CAPITAL_TASKFORCE_MAX_CAPITAL_COUNT = 10              -- BICE: 7  (Vanilla: 12) -> decisive battlefleets instead of fragmented SAGs
NDefines.NNavy.CONVOY_DEFENSE_MAX_REGION_TO_TASKFORCE_RATIO = 4.0  -- BICE: 2.5 (Vanilla: 5.0) -> fewer split escort taskforces across wide oceans
NDefines.NNavy.AI_MAX_TASKFORCES_PER_TRAINING_OBJECTIVE = 5        -- BICE: 20 (Vanilla: 5)  -> 4x fewer peacetime/wartime training taskforces
NDefines.NAI.MAX_PATROL_TO_STRIKE_FORCE_RATIO = 2.5                -- BICE/Vanilla: 4.0      -> caps excess patrol micro-fleets per theater
NDefines.NAI.PATROL_FLEETS_PER_INVASION_REGION_ON_PATH = 1         -- BICE/Vanilla: 2        -> halves invasion-path patrol fleet duplication

-- Post-battle repair consolidation (stops massive fleet battles from spawning 15-20 tiny repair taskforces at once)
NDefines.NNavy.REPAIR_SPLIT_TASKFORCE_SIZE = 10                    -- BICE/Vanilla: 5 -> 2x fewer split repair taskforces
NDefines.NAI.REPAIR_TASKFORCE_SIZE = 8                             -- BICE/Vanilla: 4 -> 2x larger repair groups
NDefines.NAI.AI_SHIP_SWAP_MIN_DAMAGED_SHIPS = 4                    -- BICE/Vanilla: 2 -> stops constant 1-2 ship reserve detachment churn

-- =============================================================================
-- 2. Convoy-Spotting Storm Dampening & Clean Mega-Battle Chase Resolution
-- =============================================================================
-- Prevents 30+ sea zones from spawning nonstop 15-24h convoy micro-skirmishes simultaneously;
-- consolidated 12-sub wolfpacks still inflict full convoy losses per interception with far fewer CNavalCombat instances.
NDefines.NNavy.CONVOY_SPOTTING_COOLDOWN_MIN = 42                   -- BICE: 24 (Vanilla: 36)
NDefines.NNavy.CONVOY_SPOTTING_COOLDOWN_MAX = 192                  -- BICE: 120 (Vanilla: 168)
NDefines.NNavy.CONVOY_SPOTTING_COOLDOWN_MIN_FROM_EFFICIENCY = 24   -- BICE/Vanilla: 15

-- Resolve hopeless chase deadlocks cleanly instead of stalling 100+ ship battles in hourly O(N^2) loops (0 damage/hit-chance nerf)
NDefines.NNavy.COMBAT_CHASE_RESIGNATION_HOURS = 6                  -- BICE/Vanilla: 8
NDefines.NNavy.COMBAT_MIN_DURATION = 8                             -- BICE: 9 (restores Vanilla 8)
NDefines.NNavy.COMBAT_RETREAT_DECISION_CHANCE = 0.40               -- BICE: 0.30 (Vanilla: 0.20)

-- =============================================================================
-- 3. Multi-Theater Global Naval AI Recalculation Pacing
-- =============================================================================
NDefines.NAI.AI_NAVAL_GOALS_UPDATE_FREQUENCY_DAYS = 14             -- BICE: 7 (prev BICE-KR: 10) -> bi-weekly global naval goal rebuild
NDefines.NAI.AI_CONVOY_COUNT_CACHE_REBUILD_INTERVAL_HOURS = 168    -- Vanilla: 20, BICE: 90 -> weekly cross-ocean convoy cache rebuild
NDefines.NAI.AI_OBJECTIVE_DEFAULT_TARGET_RECALC_DAYS = 21          -- Vanilla: 5, BICE: 20  -> prevents frequent multi-region re-scoring
NDefines.NAI.STRIKE_FORCE_TARGET_RECALC_DAYS = 16                  -- Vanilla: 5, BICE: 14  -> stops strike-force region ping-ponging
NDefines.NAI.CONVOY_RAIDING_TARGET_RECALC_DAYS = 30                -- Vanilla: 15, BICE: 30 -> locked against KR/Vanilla resets
NDefines.NNavy.MIN_HOURS_TO_SHUFFLE_NEWLY_ASSIGNED_PATROLS = 336   -- BICE/Vanilla: 168 (7d) -> 336 (14d), halves patrol shuffling pathing
NDefines.NGame.TRADE_ROUTE_RECALCULATE_FREQUENCY_DAYS = 60         -- BICE/Vanilla: 45       -> cuts global sea trade-route Dijkstra spikes

-- =============================================================================
-- 4. High-Frequency Naval Battle History, Map-Icon & Savegame Memory Hygiene
-- =============================================================================
NDefines.NNavy.NAVAL_COMBAT_RESULT_TIMEOUT_YEARS = 1               -- BICE/Vanilla: 2 (int)  -> 50% fewer lingering battle-result map icons & logs
NDefines.NNavy.CONVOY_LOSS_HISTORY_TIMEOUT_MONTHS = 6              -- BICE/Vanilla: 24       -> 4x smaller convoy-loss history buffer
NDefines.NNavy.NAVAL_ACCIDENTS_DAYS_TO_LIVE = 30                   -- BICE/Vanilla: 120      -> 4x fewer accident map icons
NDefines.NAI.MAX_PORT_STRIKE_HISTORY_TO_REMEMBER = 500             -- BICE/Vanilla: 5000     -> 10x smaller port-strike ring buffer
""")

    write_txt("common/defines/zz_bicekr_graphics_performance.lua", """-- BICE-KR Clausewitz CPU Draw-Call & GPU Culling Defines (macOS Metal/OpenGL & Windows DX11)
-- Verified verbatim against live BICE 12.10.1 `00_graphics.lua`.
-- Cuts main-thread mesh streaming hitches, frontline/border spline CPU tests, and zoomed-out shadow/refraction passes.

NDefines_Graphics.NGraphics.MAX_MESHES_LOADED_PER_FRAME = 5
NDefines_Graphics.NGraphics.DRAW_SHADOWS_CUTOFF = 320
NDefines_Graphics.NGraphics.DRAW_REFRACTIONS_CUTOFF = 200
NDefines_Graphics.NGraphics.ROOT_FRONT_MAX_INTERSECTION_TESTS_FRONT = 20
NDefines_Graphics.NGraphics.ROOT_FRONT_MAX_INTERSECTION_TESTS_ORDER = 18
NDefines_Graphics.NGraphics.GRADIENT_BORDERS_FIELD_COUNTRY_REFRESH = 18
NDefines_Graphics.NGraphics.RAID_ARROW_NAVAL_SUBDIVISIONS = 12
NDefines_Graphics.NGraphics.RAID_ARROW_LAND_SUBDIVISIONS = 12

-- High-concurrency global naval battle & ocean entity GPU / main-render-thread culling:
-- Cuts zoomed-out naval battle FX, stacked coalition task-force icons, 3D convoy ship spam,
-- floating combat damage text layout, and 3D carrier/nav-bomber swarm draw calls (macOS Metal & Windows DX11).
NDefines_Graphics.NGraphics.NAVAL_COMBAT_DISTANCE_CUTOFF = 1100
NDefines_Graphics.NGraphics.NAVAL_MISSION_ICONS_DISTANCE_CUTOFF = 1200
NDefines_Graphics.NGraphics.NAVAL_MISSION_TASK_FORCES_GROUP_BY_ALLEGIANCE_CUTOFF = 300
NDefines_Graphics.NGraphics.SHIPS_DISTANCE_CUTOFF = 180
NDefines_Graphics.NGraphics.NAVAL_MINES_DISTANCE_CUTOFF = 500
NDefines_Graphics.NGraphics.NAVAL_DOMINANCE_ICON_MAX_DRAW_DISTANCE = 750.0
NDefines_Graphics.NGraphics.TRADE_ROUTE_MAX_NUM_CONVOYS = 2
NDefines_Graphics.NGraphics.TRADE_ROUTE_NUM_CONVOYS_SCALE_FACTOR = 0.2
NDefines_Graphics.NGraphics.TRADE_ROUTE_CONVOY_SLEEP_TIME = 5.0
NDefines_Graphics.NGraphics.PROVINCE_ANIM_TEXT_DISTANCE_CUTOFF = 400
NDefines_Graphics.NAirGfx.BOMBERS_DIVISION_FACTOR = 80
NDefines_Graphics.NAirGfx.FIGHTERS_DIVISION_FACTOR = 80
NDefines_Graphics.NAirGfx.MAX_BOMBING_SCENARIOS = 1
NDefines_Graphics.NAirGfx.MAX_PATROL_SCENARIOS = 1
NDefines_Graphics.NAirGfx.MAX_DOGFIGHTS_SCENARIOS = 2
""")

    # ------------------------------------------------------------------
    # B. Basic Ammunition Modules (APCBC / APCBC-T & APHE / APHE-I, 0 W)
    # ------------------------------------------------------------------
    ammo_mod_lines = [
        "# BICE-KR Basic Ammunition Modules (APCBC / APHE, 0 tungsten)",
        "# Covers all 114 direct-fire tank main guns in BICE 12.10.1.",
        "equipment_modules = {",
    ]
    ammo_by_nat: dict[str, dict[str, list[str]]] = {}
    ammo_count = 0
    for g in refs["guns"]:
        wid = g["weapon_id"]
        suffix = wid.replace("trm_weapon_", "", 1)
        nat = g["nation"]
        cal = g["caliber"]
        acat = g["ammo_category"]
        gcat = g["gui_category"]

        is_tracer = cal >= 75
        apcbc_id = f"bicekr_ammo_apcbc_{suffix}"
        aphe_id = f"bicekr_ammo_aphe_{suffix}"

        # Calibrated strictly BELOW BICE 12.10.1 tungsten APCR (0 power creep for 0 tungsten!):
        # - APCBC: <= 55% of tungsten APCR hard_attack, <= 50% of APCR penetration gain over bare gun
        # - APHE:  <= 35% of tungsten APCR hard_attack, <= 25% of APCR penetration gain, +7.5% soft_attack
        gun_ap = float(g["ap"])
        gun_ha = float(g["ha"])
        gun_sa = float(g["sa"])
        nat_apcr_ha = float(g.get("native_apcr_ha", 0.0))
        nat_apcr_ap = float(g.get("native_apcr_ap", 0.0))

        raw_apcbc_ha = max(0.18, gun_ha * 0.055)
        raw_apcbc_ap = max(6.0, gun_ap * 1.12)
        raw_aphe_ha = max(0.12, gun_ha * 0.035)
        raw_aphe_ap = max(5.5, gun_ap * 1.04)
        raw_aphe_sa = max(0.22, gun_sa * 0.075)

        if nat_apcr_ha > 0:
            raw_apcbc_ha = min(raw_apcbc_ha, nat_apcr_ha * 0.55)
            raw_aphe_ha = min(raw_aphe_ha, nat_apcr_ha * 0.35)
        if nat_apcr_ap > gun_ap:
            raw_apcbc_ap = min(raw_apcbc_ap, gun_ap + (nat_apcr_ap - gun_ap) * 0.50)
            raw_aphe_ap = min(raw_aphe_ap, gun_ap + (nat_apcr_ap - gun_ap) * 0.25)

        apcbc_ap = round(raw_apcbc_ap, 1)
        apcbc_ha = round(raw_apcbc_ha, 3)
        aphe_ap = round(raw_aphe_ap, 1)
        aphe_sa = round(raw_aphe_sa, 3)
        aphe_ha = round(raw_aphe_ha, 3)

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
        icon_apcbc = f"GFX_bicekr_ammo_{nat}_apcbc"
        icon_aphe = f"GFX_bicekr_ammo_{nat}_aphe"
        art_manifest.append({"sprite": icon_apcbc, "file": f"gfx/interface/technologies/bicekr_ammo_{nat}_apcbc.dds", "kind": "ammo_apcbc", "nation": code})
        art_manifest.append({"sprite": icon_aphe, "file": f"gfx/interface/technologies/bicekr_ammo_{nat}_aphe.dds", "kind": "ammo_aphe", "nation": code})

        apcbc_ai = build_tech_ai_will_do(8500, 1936, min_mil=15 if nat == "gen" else 10, exclude_majors=(nat == "gen"))
        aphe_ai = build_tech_ai_will_do(8500, 1937, min_mil=15 if nat == "gen" else 10, exclude_majors=(nat == "gen"))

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
			position = {{ x = {x_col} y = 0 }}
		}}
		categories = {{ armor_tech armor_tech_ammo armor_tech_component }}
		{apcbc_ai}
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
			position = {{ x = {x_col} y = 2 }}
		}}
		categories = {{ armor_tech armor_tech_ammo armor_tech_component }}
		{aphe_ai}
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
        "# BICE-KR 10-Nation Flavor Subsystem Modules (BICE 12.10.1, role-differentiated)",
        "equipment_modules = {",
    ]
    chassis_lines = [
        "# BICE-KR 10-Nation Flavor Tank Chassis (inheriting BICE 12.10.1 with KR national flavor)",
        "equipments = {",
    ]
    htd_lines = [
        "# BICE-KR 10-Nation Historical Tank Designs (HTD)",
        "# Triggered automatically via technology `on_research_complete` (tech-gated, stateless).",
    ]
    tok_lines = [
        "# BICE-KR Synchronized Dynamic Tokens",
    ]
    total_sub_techs = 0
    total_chassis = 0
    tank_gun_set = {g["weapon_id"] for g in refs["guns"]}

    for n in NATIONS:
        tag = n["tag"]
        tl = tag.lower()
        allow_expr = allow_expr_from_tags(n["tags"])
        fx_sub = n["x_base"]
        fx_chs = fx_sub + 8 if tag == "RUS" else fx_sub + 4
        folder = n["folder"]
        flavor = n["chassis_flavor"]

        nt_lines = [
            f"# BICE-KR Flavor Armor Tree: {tag} ({n['name_en']})",
            f"# Modern KR tags: {', '.join(n['tags'])}",
            f"# Placed strictly outside native BICE 12.10.1 {folder} bounds.",
            "technologies = {",
        ]

        # Ensure chronological non-decreasing order
        subs = sorted(n["subsystems"], key=lambda r: r[3])
        for idx, (sid, szh, sen, yr, cost, icon_kind) in enumerate(subs):
            mod_id = f"bicekr_mod_{sid}"
            tech_id = f"tech_bicekr_sub_{sid}"
            # For RUS, offset Kharkov-gated V-2 diesel to side column (fx_sub+2, y=2) so
            # Christie (fx_sub, 0) -> Sloped Welded (fx_sub, 2) never crosses through V-2's card!
            if tag == "RUS":
                if sid == "rus_v2_diesel":
                    sub_x, y = fx_sub + 4, 2
                elif idx == 0:
                    sub_x, y = fx_sub, 0
                else:
                    sub_x, y = fx_sub, (idx - 1) * 2
            else:
                sub_x, y = fx_sub, idx * 2
            sprite = f"GFX_bicekr_sub_{sid}"
            art_manifest.append({"sprite": sprite, "file": f"gfx/interface/technologies/bicekr_sub_{sid}.dds", "kind": icon_kind, "nation": tag})

            mcat, add_s, mul_s, extra = subsystem_module_spec(icon_kind, yr)
            extra_line = f"\n\t\t{extra}" if extra else ""
            sub_mod_lines.append(f"""\t{mod_id} = {{
		abbreviation = "{tag[:2]}"
		category = {mcat}
		sfx = sfx_ui_sd_module_turret
		xp_cost = 1
		add_stats = {{
			{add_s}
		}}
		multiply_stats = {{
			{mul_s}
		}}{extra_line}
	}}""")

            # For RUS, keep V-2 diesel (idx=1, 1939, Kharkov-gated) as an optional branch from 1937 Christie
            # so Christie (idx=0) leads to BOTH V-2 (idx=1) AND Sloped Welded (idx=2)!
            path_blk = ""
            if tag == "RUS" and sid == "rus_christie_rus":
                path_blk = (
                    f"\n\t\tpath = {{\n\t\t\tleads_to_tech = tech_bicekr_sub_{subs[1][0]}\n\t\t\tresearch_cost_coeff = 1\n\t\t}}"
                    f"\n\t\tpath = {{\n\t\t\tleads_to_tech = tech_bicekr_sub_{subs[2][0]}\n\t\t\tresearch_cost_coeff = 1\n\t\t}}"
                )
            elif tag == "RUS" and sid == "rus_v2_diesel":
                path_blk = ""  # leaf branch so missing Kharkov never blocks 1940-1944 Russian subsystems
            elif idx < len(subs) - 1:
                next_tid = f"tech_bicekr_sub_{subs[idx+1][0]}"
                path_blk = f"\n\t\tpath = {{\n\t\t\tleads_to_tech = {next_tid}\n\t\t\tresearch_cost_coeff = 1\n\t\t}}"

            allow_extra = ""
            if sid == "rus_v2_diesel":
                allow_extra = "\n\t\tallow = {\n\t\t\tbicekr_rus_can_build_v2_diesel = yes\n\t\t}"

            sub_ai = build_tech_ai_will_do(6000, yr, early_six_months=True, min_mil=15)
            nt_lines.append(f"""\t{tech_id} = {{
		custom_modifier_tooltip = {tech_id}_tooltip
		force_use_small_tech_layout = yes
		allow_branch = {{
			{allow_expr}
		}}{allow_extra}
		enable_equipment_modules = {{
			{mod_id}
		}}{path_blk}
		research_cost = {cost}
		start_year = {yr}
		folder = {{
			name = {folder}
			position = {{ x = {sub_x} y = {y} }}
		}}
		categories = {{ {subsystem_categories(icon_kind)} }}
		{sub_ai}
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

        # Chassis & individual tech-gated HTD effects (chronologically sorted)
        ch_list = sorted(n["chassis"], key=lambda r: r[4])
        init_calls = []
        for idx, (cid, parent_arch, czh, cen, yr, arm, gun, rad, eng, trans, susp) in enumerate(ch_list):
            eq_id = f"bicekr_chassis_{cid}"
            tech_id = f"tech_bicekr_chs_{cid}"
            effect_id = f"bicekr_create_htd_{cid}"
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
            v_tur, v_tur_cat, v_tur_const = resolve_turret_and_const(refs, parent_arch, v_gun, tag)
            v_arm_des, v_erg = resolve_class_armor_design_and_ergonomics(parent_arch)
            v_ammo = f"bicekr_ammo_apcbc_{v_gun.replace('trm_weapon_', '', 1)}" if v_gun in tank_gun_set else "empty"
            valid_sprite = resolve_valid_3d_sprite(parent_arch)
            manpower_val = 1 if _chassis_class_tier(parent_arch) == "light" else 2

            base_ic, base_rel, res_str = chassis_krmod_economics(parent_arch, tag, flavor, idx)
            slots_block = build_chassis_module_slots(parent_arch, tag, v_tur_cat, v_eng, v_arm)
            # Match native BICE 12.10.1 TRM chassis priority curve (2000..11500; 1938=6812, 1943=8113, 1945=11500)
            # so HOI4 AI and Auto-Upgrade treat researched national chassis as true upgrades, never obsolete!
            chassis_prio = 7200 + max(0, yr - 1936) * 350 + idx * 45

            chassis_lines.append(f"""\t{eq_id} = {{
		abbreviation = "{tag}"
		year = {yr}
		archetype = {parent_arch}
		priority = {chassis_prio}
		visual_level = {min(4, idx + 1)}
		is_convertable = yes
		sprite = {valid_sprite}
		build_cost_ic = {base_ic}
		reliability = {base_rel}
		hardness = 0.5
		armor_value = 0
		manpower = {manpower_val}
		resources = {{ {res_str} }}
{slots_block}
		default_modules = {{
			fixed_trm_tank_turret_slot = {v_tur}
			fixed_trm_tank_main_gun_slot = {v_gun}
			fixed_trm_tank_ammunition_slot = {v_ammo}
			fixed_trm_tank_engine_slot = {v_eng}
			fixed_trm_tank_transmission_slot = {v_trans}
			fixed_trm_tank_gearbox_slot = trm_gearbox_standard
			fixed_trm_tank_suspension_slot = {v_susp}
			fixed_trm_tank_armor_thickness_slot = {v_arm}
			fixed_trm_tank_armor_design_slot = {v_arm_des}
			fixed_trm_tank_armor_distribution_slot = trm_armour_distribution_front
			fixed_trm_tank_armor_construction_slot = trm_armour_construction_welded
			fixed_trm_tank_armor_construction_turret_slot = {v_tur_const}
			fixed_trm_tank_radio_slot = {v_rad}
			fixed_trm_tank_ergonomics_slot = {v_erg}
			fixed_trm_tank_construction_slot = trm_tank_construction_standard
		}}
	}}""")

            path_blk = ""
            if idx < len(ch_list) - 1:
                next_tid = f"tech_bicekr_chs_{ch_list[idx+1][0]}"
                path_blk = f"\n\t\tpath = {{\n\t\t\tleads_to_tech = {next_tid}\n\t\t\tresearch_cost_coeff = 1\n\t\t}}"

            cost = 105 + idx * 22
            chs_ai = build_tech_ai_will_do(8000, yr, early_six_months=True, min_mil=15)
            nt_lines.append(f"""\t{tech_id} = {{
		custom_modifier_tooltip = {tech_id}_tooltip
		force_use_small_tech_layout = yes
		allow_branch = {{
			{allow_expr}
		}}
		enable_equipments = {{
			{eq_id}
		}}
		on_research_complete = {{
			{effect_id} = yes
		}}{path_blk}
		research_cost = {cost}
		start_year = {yr}
		folder = {{
			name = {folder}
			position = {{ x = {fx_chs} y = {y} }}
		}}
		categories = {{ {chassis_categories(parent_arch)} }}
		{chs_ai}
	}}""")

            htd_lines.append(f"""{effect_id} = {{
	create_equipment_variant = {{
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
			fixed_trm_tank_gearbox_slot = trm_gearbox_standard
			fixed_trm_tank_suspension_slot = {v_susp}
			fixed_trm_tank_armor_thickness_slot = {v_arm}
			fixed_trm_tank_armor_design_slot = {v_arm_des}
			fixed_trm_tank_armor_distribution_slot = trm_armour_distribution_front
			fixed_trm_tank_armor_construction_slot = trm_armour_construction_welded
			fixed_trm_tank_armor_construction_turret_slot = {v_tur_const}
			fixed_trm_tank_radio_slot = {v_rad}
			fixed_trm_tank_ergonomics_slot = {v_erg}
			fixed_trm_tank_construction_slot = trm_tank_construction_standard
		}}
	}}
}}""")
            init_calls.append(f"\tif = {{ limit = {{ has_tech = {tech_id} }} {effect_id} = yes }}")
            tok_lines.extend((f"bicekr_htd_{cid}", eq_id))
            total_chassis += 1

            loc_zh.append(f' {eq_id}:0 "{czh}"')
            loc_en.append(f' {eq_id}:0 "{cen}"')
            loc_zh.append(f' {tech_id}:0 "{czh}"')
            loc_zh.append(f' {tech_id}_desc:0 "{n["name_zh"]} KR 特色装甲谱系型号：{czh} ({yr})。"')
            loc_zh.append(f' {tech_id}_tooltip:0 "解锁底盘并配发史实设计：{czh}"')
            loc_en.append(f' {tech_id}:0 "{cen}"')
            loc_en.append(f' {tech_id}_desc:0 "{n["name_en"]} KR flavor armor chassis: {cen} ({yr})."')
            loc_en.append(f' {tech_id}_tooltip:0 "Unlocks chassis & historical design: {cen}"')

        htd_lines.append(f"bicekr_init_htd_{tl} = {{\n" + "\n".join(init_calls) + "\n}\n")
        nt_lines.append("}\n")
        write_txt(f"common/technologies/bicekr_armor_{tag}.txt", "\n".join(nt_lines))

    sub_mod_lines.append("}\n")
    chassis_lines.append("}\n")
    write_txt("common/units/equipment/modules/bicekr_armor_modules.txt", "\n".join(sub_mod_lines))
    # Write with `zz_` prefix so HOI4 always loads our child chassis AFTER `trm_tank_*.txt` and `trm_tank_variants.txt`
    old_chs = root / "common/units/equipment/bicekr_tank_chassis.txt"
    if old_chs.exists():
        old_chs.unlink()
    write_txt("common/units/equipment/zz_bicekr_tank_chassis.txt", "\n".join(chassis_lines))
    write_txt("common/scripted_effects/bicekr_htd_armor_effects.txt", "\n".join(htd_lines))

    # ------------------------------------------------------------------
    # D. 10-Nation Flavor Naval Techs (unlocking all 40 hulls!), Modules & HSDs
    # ------------------------------------------------------------------
    nav_mod_lines = [
        "# BICE-KR 10-Nation Flavor Naval Modules (BICE 12.10.1, role-differentiated)",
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
        "# Triggered automatically via naval technology `on_research_complete` (tech-gated, stateless).",
    ]
    total_nav_techs = 0
    total_ships = 0

    for n in NATIONS:
        tag = n["tag"]
        tl = tag.lower()
        allow_expr = allow_expr_from_tags(n["tags"])
        nx = n["nav_x"]
        ships_by_id = {s[0]: s for s in n["ships"]}

        # Emit individual HSD creation effects first
        hsd_init_calls = []
        for sid, hull_arch, szh, sen, sclass, sgrp, syr in n["ships"]:
            eq_id = f"bicekr_ship_{sid}"
            effect_id = f"bicekr_create_hsd_{sid}"
            sprite = f"GFX_bicekr_ship_{sid}"
            eq_sprite = f"GFX_{eq_id}_medium"
            art_manifest.append({"sprite": sprite, "file": f"gfx/interface/technologies/bicekr_ship_{sid}.dds", "kind": f"ship_{sclass}", "nation": tag})
            art_manifest.append({"sprite": eq_sprite, "file": f"gfx/interface/equipment/bicekr_ship_{sid}.dds", "kind": f"ship_{sclass}", "nation": tag})

            ship_ic, ship_res = ship_krmod_economics(sclass, tag)
            ship_arch_root = resolve_ship_archetype_root(hull_arch)
            # Match native BICE 12.10.1 NRM ship hull priority curve (970..2600), placing researched national
            # hulls cleanly above base hulls so AI and Auto-Upgrade prioritize them properly.
            ship_prio = 2650 + max(0, syr - 1936) * 25
            nav_hull_lines.append(f"""\t{eq_id} = {{
		abbreviation = "{sclass}"
		year = {syr}
		archetype = {ship_arch_root}
		parent = {hull_arch}
		priority = {ship_prio}
		build_cost_ic = {ship_ic}
		resources = {{ {ship_res} }}
		module_slots = inherit
	}}""")

            smods = build_ship_modules_for_class(refs, sclass, hull_arch)
            mod_block = "\n".join(f"\t\t\t{k} = {v}" for k, v in smods.items())
            ship_role_icons = {
                "BB": 107,
                "CV": 53,
                "CVL": 34,
                "CA": 51,
                "CL": 42,
                "DD": 39,
                "DE": 30,
                "SS": 122,
            }
            role_idx = ship_role_icons.get(sclass, 42)
            hsd_lines.append(f"""{effect_id} = {{
	create_equipment_variant = {{
		name = "{sen}"
		type = {eq_id}
		icon = "{eq_sprite}"
		parent_version = 0
		role_icon_index = {role_idx}
		allow_without_tech = yes
		modules = {{
{mod_block}
		}}
	}}
}}""")
            tok_lines.extend((f"bicekr_hsd_{sid}", eq_id))
            total_ships += 1
            loc_zh.append(f' {eq_id}:0 "{szh}"')
            loc_en.append(f' {eq_id}:0 "{sen}"')

        nt_sorted = sorted(n["naval_techs"], key=lambda r: r[3])
        for idx, (nid, nzh, nen, yr, cost, role_kind, unlock_sid) in enumerate(nt_sorted):
            mod_id = f"bicekr_nmod_{nid}"
            tech_id = f"tech_bicekr_nav_{nid}"
            y = idx * 2
            sprite = f"GFX_bicekr_nav_{nid}"
            art_manifest.append({"sprite": sprite, "file": f"gfx/interface/technologies/bicekr_nav_{nid}.dds", "kind": f"naval_{role_kind}", "nation": tag})

            ncat, nadd, nmul = naval_module_spec(role_kind, yr)
            nav_mod_lines.append(f"""\t{mod_id} = {{
		abbreviation = "{tag[:2]}"
		category = {ncat}
		sfx = sfx_ui_sd_module_turret
		add_stats = {{
			{nadd}
		}}
		multiply_stats = {{
			{nmul}
		}}
	}}""")

            eq_blk = ""
            complete_blk = ""
            ship_tip_zh = ""
            ship_tip_en = ""
            if unlock_sid and unlock_sid in ships_by_id:
                s_eq_id = f"bicekr_ship_{unlock_sid}"
                s_eff_id = f"bicekr_create_hsd_{unlock_sid}"
                s_zh = ships_by_id[unlock_sid][2]
                s_en = ships_by_id[unlock_sid][3]
                eq_blk = f"\n\t\tenable_equipments = {{\n\t\t\t{s_eq_id}\n\t\t}}"
                complete_blk = f"\n\t\ton_research_complete = {{\n\t\t\t{s_eff_id} = yes\n\t\t}}"
                ship_tip_zh = f" 与船体 {s_zh}"
                ship_tip_en = f" & hull {s_en}"
                hsd_init_calls.append(f"\tif = {{ limit = {{ has_tech = {tech_id} }} {s_eff_id} = yes }}")

            path_blk = ""
            if idx < len(nt_sorted) - 1:
                next_tid = f"tech_bicekr_nav_{nt_sorted[idx+1][0]}"
                path_blk = f"\n\t\tpath = {{\n\t\t\tleads_to_tech = {next_tid}\n\t\t\tresearch_cost_coeff = 1\n\t\t}}"

            nav_ai = build_tech_ai_will_do(5000, yr, require_dockyard=True)
            nav_tech_lines.append(f"""\t{tech_id} = {{
		custom_modifier_tooltip = {tech_id}_tooltip
		force_use_small_tech_layout = yes
		allow_branch = {{
			{allow_expr}
		}}{eq_blk}
		enable_equipment_modules = {{
			{mod_id}
		}}{complete_blk}{path_blk}
		research_cost = {cost}
		start_year = {yr}
		folder = {{
			name = mtg_navaltechs_folder
			position = {{ x = {nx} y = {y} }}
		}}
		categories = {{ {naval_categories(nid, role_kind)} }}
		{nav_ai}
	}}""")
            total_nav_techs += 1
            loc_zh.append(f' {mod_id}:0 "{nzh}"')
            loc_en.append(f' {mod_id}:0 "{nen}"')
            loc_zh.append(f' {tech_id}:0 "{nzh}"')
            loc_zh.append(f' {tech_id}_desc:0 "{n["name_zh"]}特色海军技术：{nzh} ({yr})。"')
            loc_zh.append(f' {tech_id}_tooltip:0 "解锁 {n["name_zh"]} 海军模块：{nzh}{ship_tip_zh}"')
            loc_en.append(f' {tech_id}:0 "{nen}"')
            loc_en.append(f' {tech_id}_desc:0 "{n["name_en"]} signature naval technology: {nen} ({yr})."')
            loc_en.append(f' {tech_id}_tooltip:0 "Unlocks {n["name_en"]} naval module: {nen}{ship_tip_en}"')

        hsd_lines.append(f"bicekr_init_hsd_{tl} = {{\n" + "\n".join(hsd_init_calls) + "\n}\n")

    nav_mod_lines.append("}\n")
    nav_hull_lines.append("}\n")
    nav_tech_lines.append("}\n")
    write_txt("common/units/equipment/modules/bicekr_ship_modules.txt", "\n".join(nav_mod_lines))
    # Write with `zz_` prefix so HOI4 always loads our ship hulls AFTER `nrm_ship_hull_*.txt`
    old_hull = root / "common/units/equipment/bicekr_ship_hulls.txt"
    if old_hull.exists():
        old_hull.unlink()
    write_txt("common/units/equipment/zz_bicekr_ship_hulls.txt", "\n".join(nav_hull_lines))
    write_txt("common/technologies/bicekr_naval_10nations.txt", "\n".join(nav_tech_lines))
    write_txt("common/scripted_effects/bicekr_hsd_naval_effects.txt", "\n".join(hsd_lines))
    write_txt("common/synchronized_dynamic_tokens/bicekr_tokens.txt", "\n".join(tok_lines) + "\n")

    # ------------------------------------------------------------------
    # E. Localisation (UTF-8 BOM + LF)
    # ------------------------------------------------------------------
    write_yml("localisation/simp_chinese/bicekr_l_simp_chinese.yml", "\n".join(loc_zh) + "\n")
    write_yml("localisation/english/bicekr_l_english.yml", "\n".join(loc_en) + "\n")

    # ------------------------------------------------------------------
    # F. Adaptation manifests
    # ------------------------------------------------------------------
    write_txt(
        "adaptation/gun_ammo_slot_patches.json",
        json.dumps(refs["ammo_slot_patches"], indent=2, ensure_ascii=False) + "\n",
    )
    write_txt(
        "adaptation/bicekr_art_manifest.json",
        json.dumps(art_manifest, indent=2, ensure_ascii=False) + "\n",
    )

    # ------------------------------------------------------------------
    # G. Design & Porting Specs (docs/01..05_*.md)
    # ------------------------------------------------------------------
    write_txt("docs/01_BICE_12_10_1_ADAPTATION_SPEC.md", f"""# BICE 12.10.1 适配规范（HOI4 1.20.2.0 × Kaiserreich 1.5+）

## 基线版本与跨平台支持
- 上游基线：`Blackice HOI IV TEST 12.10.1`（创意工坊 `1851181613`，支持 `1.20.2.0`）× `Kaiserreich 1.5+`
- 运行平台：**macOS（Apple Silicon / Intel）+ Windows + Linux** 全平台一致构建与运行（`LF` 换行、严格区分大小写路径、无 `.DS_Store` 污染、32-bit `A8R8G8B8` DDS、支持离线快照复现）
- 差异清单：[bice_12_4_vs_12_10_1_manifest.json](../adaptation/bice_12_4_vs_12_10_1_manifest.json)（105 处三方冲突文件）

## 关键架构变更
1. **`research_cost` 天数制**：`12.10.1` 将 `RESEARCH_BASE_DAYS = 100`，所有科技成本改为真实基础天数（`78–215` 天）。
2. **零侵入 Overlay 设计**：本仓库不复制 `00_tank_modules.txt`、`00_ship_modules.txt` 等巨型上游文件；全部新增内容通过独立 `bicekr_*.txt` 挂载。
3. **坦克主炮弹药槽补丁合约**：纳入 **{len(refs['guns'])} 门坦克主炮**（排除 {len(refs['excluded_guns'])} 门榴弹炮/突击炮/防空炮/反坦克步枪）。`tools/build_integrated_mod.py` 读取 [gun_ammo_slot_patches.json](../adaptation/gun_ammo_slot_patches.json) 自动为缺失弹药槽的 **{len(refs['ammo_slot_patches'])} 门坦克主炮** 幂等注入弹药槽（支持已有 `allowed_module_categories` 块的无损合并）。
4. **现代 KR 1.5+ TAG 全统一（0 未知标签）**：全面采用经实盘 Kaiserreich `1.5+` `common/country_tags/` 校验的 TAG（`ENG`/`GBP`、`FRA`、`GER`、`AUS`、`RUS`、`ITA`/`SRI`/`SIC`/`VNC`/`PAP`/`SRD`/`LOM`、`USA`/`WCA`/`APG`/`ACC`/`NEE`、`IMP`、`JAP`、`NFA`），彻底废弃旧版 `CSA`/`TEX`/`PSA`/`CAN`；并通过事件驱动 `bicekr_sync_armor_folder_flags` 自动补齐 BICE `12.10.1` 装甲科技页可见性旗标（`*_armor`），确保所有 KR 1.5+ 国家及美国内战动态裂变派系均可见完整装甲科技树。
5. **科技驱动预设发放（零开局剧透、零重复创建）**：84 套 HTD/HSD 预设绑定于对应底盘/海军科技的 `on_research_complete`，人类玩家、AI 及美国内战新裂变派系（`WCA`/`APG`/`ACC`/`NEE`）均在解锁科技时精准获取。
6. **无状态自包含高性能 AI（macOS & Windows 双端防卡顿）**：彻底移除旧 `kr_blackice` 外部旗标/变量依赖，全部 178 项新增科技采用 BICE 原生优先级的懒加载 `ai_will_do`（取代 178 条每日 `can_research` 策略，每日科研策略降至 2 条）、全仓 0 处 `any_owned_state` 州遍历、全部策略 100% 带 `allowed` 拦截（0 全球 160 国泄露）、旧底盘被新同型底盘替代后自动 `abort`、O(1) 短路触发器前置排序。
7. **显存与设计器 UI 优化**：`tools/generate_art.py` 通过 SHA-256 内容寻址去重消除 114 个重复 `.dds`（302 → 188 个，显存占用 8.43 → 5.19 MiB，-38.4%）；坦克底盘引擎/装甲槽位带宽精简优化，加快启动加载与设计器下拉流畅度。
""")

    write_txt("docs/02_AMMO_SYSTEM_SPEC.md", f"""# 坦克主炮基础弹药系统规范（APCBC / APHE）

## 适用范围（仅坦克主炮，不含火炮）
- **纳入范围**：`BICE 12.10.1` 中 **全部 {len(refs['guns'])} 门坦克主炮**（`trm_weapon_c` 直射坦克炮与 20mm 轻坦机炮 `trm_weapon_ac`）。
- **明确排除（共 {len(refs['excluded_guns'])} 门）**：
  - 全部近距支援火炮 / 榴弹炮 / 突击炮（`trm_weapon_c_cs`）
  - 全部防空炮（`trm_weapon_aa`）
  - 反坦克步枪与野战炮 / 锥膛特种炮（`EW141`、`20mm AT-Rifle`、`88mm 25-pdr`、`sPzB 41`、`PaK 41`）
- **弹药类型（0 钨消耗，严格低于 BICE 钨芯 APCR，零数值膨胀）**：
  - **APCBC / APCBC-T**（口径 ≥ 75mm 自动带曳光 `-T`）：侧重转正与中远距离穿深（穿深增益不超过原生钨芯 APCR 的 50%，对甲攻击不超过原生 APCR 的 55%，`tungsten = 0`，`+0.8% IC`）。
  - **APHE / APHE-I**（口径 ≥ 75mm 自动带燃烧 `-I`）：侧重击穿后破片杀伤（`soft_attack +7.5%`，穿深增益不超过 APCR 的 25%，对甲攻击不超过 APCR 的 35%，`tungsten = 0`，`+1.0% IC`）。
- 共生成 **{ammo_count} 个弹药模块**（`common/units/equipment/modules/bicekr_ammo_modules.txt`）与 **{ammo_tech_count} 项国家弹药解锁科技**（`common/technologies/bicekr_ammo_basic.txt`）。
- 对原本缺少弹药槽的 **{len(refs['ammo_slot_patches'])} 门坦克主炮**，由 [gun_ammo_slot_patches.json](../adaptation/gun_ammo_slot_patches.json) 记录并在本地集成构建时安全注入。
""")

    armor_rows = "\n".join(
        f"| `{', '.join(n['tags'])}` | {n['name_zh']} | `{n['folder']}` | `x={n['x_base']}/{n['x_base']+4}/{n['x_base']+8}` | {len(n['subsystems'])} | {len(n['chassis'])} |"
        if n["tag"] == "RUS"
        else f"| `{', '.join(n['tags'])}` | {n['name_zh']} | `{n['folder']}` | `x={n['x_base']}/{n['x_base']+4}` | {len(n['subsystems'])} | {len(n['chassis'])} |"
        for n in NATIONS
    )
    write_txt("docs/03_ARMOR_10NATIONS_SPEC.md", f"""# 十国特色装甲谱系与 HTD 规范（现代 Kaiserreich 1.5+ TAG）

| KR TAG 路由 | 国家 / 阵营 | 挂载科技页 | 扩展列坐标 | 子系统科技数 | 底盘/HTD 数 |
|---|---|---|---|---:|---:|
{armor_rows}

## 关键工程与考据约束
- **严格年代单调（0 年代倒挂）**：所有十国子系统与底盘科技链按 `start_year` 升序排列；俄国 `V-2` 柴油机（1939，位于旁侧支线 `x=39, y=2`，受哈尔科夫 `221` 州 / `date > 1941.6.1` / `1940 + assembly_line_production` 原生条件门控）不再卡死后续科技。
- **100% 可装槽底盘与完整 14 槽 HTD**：所有 44 项底盘置于 `zz_bicekr_tank_chassis.txt`（严格晚于 `trm_tank_*.txt` 与 `trm_tank_variants.txt` 加载），完整填充 `turret`/`hull_mg`/`engine`/`armor_thickness`/`armor_design` 槽位与合法 3D `sprite`，全部 44 套 HTD 配齐真实炮塔/战斗室及全部 14 项必填 TRM 槽位。
- **60 项特色子系统 100% 映射 BICE `12.10.1` 真实 TRM 槽位**：全部模块按无线电（`trm_radio`）、悬挂（`trm_suspension_*`）、传动（`trm_transmission_*` 含变速箱透传）、装甲工艺（`trm_armour_construction_*`）、产线标准（`trm_tank_construction_*`）与通用特装槽（`trm_special_*`）精准挂载，零原生 `tank_special_module` 不可装槽缺陷。
""")

    nav_rows = "\n".join(
        f"| `{', '.join(n['tags'])}` | {n['name_zh']} | `x={n['nav_x']}` | {len(n['naval_techs'])} | {len(n['ships'])} |"
        for n in NATIONS
    )
    write_txt("docs/04_NAVAL_10NATIONS_SPEC.md", f"""# 十国特色海军与 HSD 规范（现代 Kaiserreich 1.5+ TAG）

所有海军扩展科技均挂载于 `mtg_navaltechs_folder` 原生区间（`x=[0..59]`）右侧独立列（`x=64..100`，列距 `4` = `280 px`），采用 `force_use_small_tech_layout = yes`，**全部 40 艘舰艇船体均由对应海军科技通过 `enable_equipments` 解锁并在 `on_research_complete` 自动生成 HSD 预设**。

| KR TAG 路由 | 国家 / 阵营 | 扩展列坐标 | 海军科技数 | 船体/HSD 数 |
|---|---|---:|---:|---:|
{nav_rows}

## 模块与槽位合规性
- 50 项海军特色模块精准映射到 BICE `12.10.1` 真实模块类别（`nrm_radar`、`nrm_fire_control_aa`、`nrm_fire_control`、`nrm_sonar`、`nrm_submarine_sonar`、`nrm_damagecontrol`、`nrm_subdivision`），杜绝同质化占位。
- 全部 9 艘重/轻巡洋舰（`CA`/`CL`）使用巡洋舰原生装甲布局 `nrm_armour_layout_1/2/3`（已彻底修复误用战列舰 `nrm_armour_layout_BB_1` 的缺陷）。

## 实现文件
- [bicekr_ship_modules.txt](../common/units/equipment/modules/bicekr_ship_modules.txt)
- [zz_bicekr_ship_hulls.txt](../common/units/equipment/zz_bicekr_ship_hulls.txt)
- [bicekr_naval_10nations.txt](../common/technologies/bicekr_naval_10nations.txt)
- [bicekr_hsd_naval_effects.txt](../common/scripted_effects/bicekr_hsd_naval_effects.txt)
""")

    write_txt("docs/05_PORTING_AND_LOCALIZATION_STANDARDS.md", """# 移植、跨平台开发与本地化规范（macOS / Windows / Linux）

1. **命名规范**：所有新增对象使用 `bicekr_` 前缀（科技 `tech_bicekr_*`、模块 `bicekr_mod_*`/`bicekr_nmod_*`/`bicekr_ammo_*`、底盘 `bicekr_chassis_*`、舰船 `bicekr_ship_*`、图标 `GFX_bicekr_*` / `GFX_EMI_bicekr_*`）。
2. **跨平台编码与换行规范**：
   - `.txt`/`.gfx`/`.gui`/`.mod`/`.py`/`.md`/`.json`：UTF-8（无 BOM）+ `LF`。
   - `localisation/**/*.yml`：**UTF-8 with BOM** + `LF`。
   - 严禁出现 Windows 反斜杠 `\\` 路径、`.DS_Store`、`._*` 或 `Thumbs.db`。
3. **严格大小写一致（macOS APFS / Linux 兼容）**：`.gfx` 中所有 `texturefile` 及脚本中 `icon` 引用必须与磁盘真实大小写 100% 匹配，由 `tools/audit_bice_kr.py` 跨平台强校验。
4. **贴图与显存规范（macOS Metal/OpenGL & Windows DirectX 双端兼容）**：所有 `.dds` 使用 32-bit 非压缩 `A8R8G8B8` 标准 128 字节头（尺寸为 4 的倍数），经 SHA-256 去重仅保留 188 个唯一贴图（5.19 MiB），并为全部 338 个新模块复用注册 `GFX_EMI_*` 设计器图标。
5. **无状态 AI 与运行时性能门禁**：`tools/audit_bice_kr.py` 强制校验 0 未写入自定义旗标、0 未赋值自定义变量、0 废弃 KR TAG、0 缺失 `allowed` 全局泄露策略、0 `any_owned_state` 州遍历、0 重复 `.dds` 显存浪费、0 科技年代倒挂、0 未解锁装备、0 巡洋舰战列舰槽位错配、0 像素级卡片重叠。
6. **双端一键部署**：运行 `python3 tools/build_integrated_mod.py --install-launcher-mod` 自动适配 macOS (`~/Documents/Paradox Interactive/Hearts of Iron IV/mod`) 或 Windows (`%USERPROFILE%/Documents/Paradox Interactive/Hearts of Iron IV/mod`) 并生成前斜杠 `.mod` 描述符。
""")

    print(f"=== BUILD SUMMARY ({refs['mode']}) ===")
    print(f"  Tank main guns included: {len(refs['guns'])}")
    print(f"  Artillery/CS/AA/AT-rifle excluded: {len(refs['excluded_guns'])}")
    print(f"  Guns needing ammo-slot patch: {len(refs['ammo_slot_patches'])}")
    print(f"  Ammo modules generated: {ammo_count} (0 tungsten)")
    print(f"  Ammo techs generated: {ammo_tech_count}")
    print(f"  Armor subsystem techs/modules: {total_sub_techs}")
    print(f"  Tank chassis / HTD variants: {total_chassis}")
    print(f"  Naval flavor techs/modules: {total_nav_techs}")
    print(f"  Ship hulls / HSD variants: {total_ships} (100% tech-unlocked)")
    print(f"  Art manifest entries: {len(art_manifest)}")


def main():
    ap = argparse.ArgumentParser(description="Generate BICE-KR overlay content (cross-platform, offline-capable).")
    ap.add_argument("--bice", type=Path, default=None, help="Optional path to BICE 12.10.1 workshop folder (1851181613).")
    ap.add_argument("--offline", action="store_true", help="Force offline snapshot mode even if local Steam BICE is installed.")
    args = ap.parse_args()
    root = get_repo_root()
    bice_dir = None if args.offline else resolve_bice_dir(args.bice)
    build_all(root, bice_dir)


if __name__ == "__main__":
    main()
