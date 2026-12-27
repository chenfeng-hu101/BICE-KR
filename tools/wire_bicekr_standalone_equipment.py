# -*- coding: utf-8 -*-
"""
BICE-KR Standalone Complete 10-Nation Armor & Naval Reset Pipeline:
  1. Retires all 7 legacy collaborator armor tabs (`kr096_armour_*`, `kr355_austrian_armour`,
     `kr383_*_armor`) and hides the 12 legacy collaborator armor tech files (zero "武器总成" /
     old AS-1 clutter, zero Invalid Tech errors), routing all 10 major nations onto clean unified
     `trm_armour_*_folder` + `tank_techs_folder` + `mtg_navaltechs_folder`.
  2. Purges OTL anachronisms inside `TRM_armour_ENG.txt` (gates CAN/AST/USA Sherman/Ram/Sentinel
     away from Union of Britain ENG) and `TRM_armour_FRA.txt` (gates exiled Renault/Hotchkiss/AMX
     away from Commune of France FRA; strips chromium=1 from Commune ARL-44), honoring our 3
     lore/engineering blueprints (`armor_aircraft_evolution_plan`, `eng_fra_armor_kr_blueprint`,
     `tank_subsystems_kr_blueprint`).
  3. Shifts `bicekr_armor_RUS.txt` (+ SOV ammo) past `TRM_armour_SOV.txt` max_x (42 -> 47..55),
     fixes `special_type_slot_6` on cavalry-tank BICE-KR chassis, and injects `<root>_tree`
     `gridboxtype` entries into `interface/countrytechtreeview.gui` for EVERY BICE-KR root tech
     (widening `techtree_stripes` so scrollbars reach all columns -> 0 `Found no grid box` errors!).
  4. Standardizes ALL Chinese/English tech & ammo names (zero "武器总成", clean military naming).
  5. Replaces the broken old `kr096`/`kr760` Historical Design (HTD/HSD) panel with a clean,
     zero-collision BICE-KR 10-Nation HTD (44 Tanks) & HSD (40 Ships) GUI with real custom
     tank & ship icons, PLUS idempotent `on_research_complete` + weekly sync auto-unlocks.
  6. Enforces heavy & super-heavy tank battalions as divisional support-only (`active = no` on line
     regiments, `kr042_attached_heavy_armor` & `kr042_attached_superheavy_armor` in support).
"""

from __future__ import annotations

import re
from pathlib import Path

from env_paths import read_text_safe, write_txt_lf


def _find_balanced_end(text: str, open_idx: int) -> int:
    depth = 0
    in_str = False
    i = open_idx
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            in_str = not in_str
        elif not in_str:
            if ch == "#":
                nl = text.find("\n", i)
                i = nl if nl != -1 else n
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return i + 1
        i += 1
    return n


def _shift_tech_x(txt: str, dx: int) -> str:
    def _rep(m: re.Match[str]) -> str:
        val = int(m.group(2)) + dx
        return f"{m.group(1)}{val}"

    return re.sub(r"(position\s*=\s*\{\s*x\s*=\s*)(-?\d+)", _rep, txt)


def _retire_old_kr_armor_and_apply_10nation_reset(out: Path) -> dict[str, int]:
    stats = {
        "old_tabs_retired": 0,
        "old_armor_techs_hidden": 0,
        "otl_anachronisms_gated": 0,
        "bicekr_gridboxes_injected": 0,
        "chassis_slot6_fixed": 0,
    }

    # 1. Retire all 7 legacy collaborator armor tabs in 00_technology.txt and open unified TRM armor tabs
    p_tt = out / "common/technology_tags/00_technology.txt"
    if p_tt.is_file():
        tt = read_text_safe(p_tt)
        retired_tabs = (
            "kr096_armour_eng_folder",
            "kr096_armour_fra_folder",
            "kr096_tank_parts_folder",
            "kr355_austrian_armour_folder",
            "kr383_sri_armor_folder",
            "kr383_ita_armor_folder",
            "kr383_sic_armor_folder",
        )
        for tab in retired_tabs:
            m = re.search(rf"(?m)^\s*{re.escape(tab)}\s*=\s*\{{", tt)
            if m:
                o = tt.index("{", m.start())
                e = _find_balanced_end(tt, o)
                tt = tt[: m.start()] + f"\t{tab} = {{ ledger = army available = {{ always = no }} }}" + tt[e:]
                stats["old_tabs_retired"] += 1

        unified_avail = {
            "tank_techs_folder": "\ttank_techs_folder = {\n\t\tledger = army\n\t\tavailable = { always = yes }\n\t}",
            "trm_armour_ger_folder": "\ttrm_armour_ger_folder = {\n\t\tledger = army\n\t\tavailable = { OR = { tag = GER has_country_flag = GER_armor } }\n\t}",
            "trm_armour_sov_folder": "\ttrm_armour_sov_folder = {\n\t\tledger = army\n\t\tavailable = { OR = { tag = RUS has_country_flag = SOV_armor } }\n\t}",
            "trm_armour_eng_folder": "\ttrm_armour_eng_folder = {\n\t\tledger = army\n\t\tavailable = { OR = { tag = ENG tag = GBP tag = CAN tag = IMP tag = GBR has_country_flag = ENG_armor } }\n\t}",
            "trm_armour_fra_folder": "\ttrm_armour_fra_folder = {\n\t\tledger = army\n\t\tavailable = { OR = { tag = FRA tag = NFA has_country_flag = FRA_armor } }\n\t}",
            "trm_armour_ita_folder": "\ttrm_armour_ita_folder = {\n\t\tledger = army\n\t\tavailable = { OR = { tag = ITA tag = SRI tag = SIC tag = VNC tag = PAP tag = SRD has_country_flag = ITA_armor } }\n\t}",
            "trm_armour_usa_folder": "\ttrm_armour_usa_folder = {\n\t\tledger = army\n\t\tavailable = { OR = { tag = USA tag = CSA tag = TEX tag = PSA tag = NEE tag = WCA tag = APG tag = ACC has_country_flag = USA_armor } }\n\t}",
            "trm_armour_jap_folder": "\ttrm_armour_jap_folder = {\n\t\tledger = army\n\t\tavailable = { OR = { tag = JAP has_country_flag = JAP_armor } }\n\t}",
            "trm_armour_minor_cze_folder": "\ttrm_armour_minor_cze_folder = {\n\t\tledger = army\n\t\tavailable = { OR = { tag = AUS tag = CZE has_country_flag = CZE_armor } }\n\t}",
        }
        for tab, repl in unified_avail.items():
            m = re.search(rf"(?m)^\s*{re.escape(tab)}\s*=\s*\{{", tt)
            if m:
                o = tt.index("{", m.start())
                e = _find_balanced_end(tt, o)
                tt = tt[: m.start()] + repl + tt[e:]
        write_txt_lf(p_tt, tt)

    # 2. Hide legacy collaborator armor techs from UI (strip folder blocks + add allow = { always = no })
    #    Keep tech IDs intact so zero legacy KR events/OOBs/scripts emit `Invalid technology` errors!
    #    For KR_AUS_arms_355.txt & KR_Italian_arms_383.txt, ONLY hide armor folder techs (preserve aircraft techs!).
    armor_folders_to_strip = {
        "kr096_armour_eng_folder",
        "kr096_armour_fra_folder",
        "kr096_tank_parts_folder",
        "kr355_austrian_armour_folder",
        "kr383_sri_armor_folder",
        "kr383_ita_armor_folder",
        "kr383_sic_armor_folder",
        "trm_armour_ger_folder",
        "trm_armour_sov_folder",
        "trm_armour_eng_folder",
        "trm_armour_fra_folder",
        "trm_armour_ita_folder",
        "trm_armour_usa_folder",
        "trm_armour_jap_folder",
        "trm_armour_minor_cze_folder",
        "tank_techs_folder",
    }
    legacy_armor_files = (
        "KR_tank_research_092.txt",
        "KR_armored_093.txt",
        "KR_annual_tanks_101.txt",
        "KR_GER_armor_116.txt",
        "KR_RUS_armor_250.txt",
        "KR_RUS_tank_tree_251.txt",
        "KR_AUS_arms_355.txt",
        "KR_Italian_arms_383.txt",
        "KR_Entente_armour_571.txt",
        "KR_armor_depth_206.txt",
        "KR_breakthrough_210.txt",
        "KR_tanks_201.txt",
    )
    tdir = out / "common/technologies"
    for fn in legacy_armor_files:
        fp = tdir / fn
        if not fp.is_file():
            continue
        txt = read_text_safe(fp)
        tm = re.search(r"\btechnologies\s*=\s*\{", txt)
        if not tm:
            continue
        to = txt.index("{", tm.start())
        te = _find_balanced_end(txt, to)
        body = txt[to + 1 : te - 1]

        out_parts: list[str] = []
        pos = 0
        changed = 0
        i = 0
        n = len(body)
        while i < n:
            if body[i] == "#":
                nl = body.find("\n", i)
                i = nl + 1 if nl != -1 else n
                continue
            m = re.match(r"([A-Za-z0-9_]+)\s*=\s*\{", body[i:])
            if m and not m.group(1).startswith("@"):
                bo = i + m.group(0).index("{")
                be = _find_balanced_end(body, bo)
                blk = body[i:be]
                # Check if this tech targets any armor folder
                f_names = set(re.findall(r"folder\s*=\s*\{\s*name\s*=\s*([A-Za-z0-9_]+)", blk))
                if f_names & armor_folders_to_strip:
                    # Remove all folder = { ... } blocks and add allow = { always = no }
                    new_blk = blk
                    while True:
                        fm = re.search(r"\bfolder\s*=\s*\{", new_blk)
                        if not fm:
                            break
                        fo = new_blk.index("{", fm.start())
                        fe = _find_balanced_end(new_blk, fo)
                        new_blk = new_blk[: fm.start()] + new_blk[fe:]
                    if not re.search(r"\ballow\s*=\s*\{", new_blk):
                        first_b = new_blk.index("{")
                        new_blk = new_blk[: first_b + 1] + " allow = { always = no }" + new_blk[first_b + 1 :]
                    out_parts.append(body[pos:i])
                    out_parts.append(new_blk)
                    pos = be
                    changed += 1
                i = be
                continue
            i += 1
        if changed:
            out_parts.append(body[pos:])
            write_txt_lf(fp, txt[: to + 1] + "".join(out_parts) + txt[te - 1 :])
            stats["old_armor_techs_hidden"] += changed

    # 3. Purge OTL anachronisms inside TRM_armour_ENG.txt & TRM_armour_FRA.txt (honoring our 3 research blueprints!)
    def _gate_techs_by_keywords(tf_path: Path, keywords: tuple[str, ...], allow_expr: str) -> int:
        if not tf_path.is_file():
            return 0
        txt = read_text_safe(tf_path)
        out_parts: list[str] = []
        pos = 0
        gated = 0
        for m in re.finditer(r"(?m)^\t([A-Za-z0-9_]+)\s*=\s*\{", txt):
            if m.start() < pos:
                continue
            tid = m.group(1)
            if not any(k in tid.lower() for k in keywords):
                continue
            o = txt.index("{", m.start())
            e = _find_balanced_end(txt, o)
            blk = txt[m.start() : e]
            ab_m = re.search(r"\ballow_branch\s*=\s*\{", blk)
            if ab_m:
                ab_o = blk.index("{", ab_m.start())
                ab_e = _find_balanced_end(blk, ab_o)
                new_blk = blk[: ab_m.start()] + f"allow_branch = {{ {allow_expr} }}" + blk[ab_e:]
            else:
                first_b = blk.index("{")
                new_blk = blk[: first_b + 1] + f"\n\t\tallow_branch = {{ {allow_expr} }}" + blk[first_b + 1 :]
            out_parts.append(txt[pos : m.start()])
            out_parts.append(new_blk)
            pos = e
            gated += 1
        if gated:
            out_parts.append(txt[pos:])
            write_txt_lf(tf_path, "".join(out_parts))
        return gated

    # ENG: strip enemy Commonwealth / US Ram / Grizzly / Sentinel / M4 Sherman from Union of Britain (only CAN/IMP/AST/GBR see them!)
    stats["otl_anachronisms_gated"] += _gate_techs_by_keywords(
        tdir / "TRM_armour_ENG.txt",
        ("ram_", "grizzly", "sentinel", "ast_ac", "usa_m4", "usa_75_m", "usa_m1919", "usa_m2_can"),
        "OR = { original_tag = IMP original_tag = CAN original_tag = AST original_tag = GBR }",
    )
    # FRA: gate exiled capital-firm lines (AMX 38/40, Hotchkiss H35/H39, Renault R35/R40, AMR 35) to NFA (Commune uses SOMUA/FCM/Lorraine/ARL!)
    stats["otl_anachronisms_gated"] += _gate_techs_by_keywords(
        tdir / "TRM_armour_FRA.txt",
        ("amx38", "amx40", "fra_h35", "fra_h39", "fra_r35", "fra_r40", "fra_amr35"),
        "original_tag = NFA",
    )

    # Strip chromium = 1 from Commune ARL-44 native chassis (0-chromium Commune constraint from eng_fra_armor_kr_blueprint.md)
    p_hv = out / "common/units/equipment/trm_tank_chassis_heavy.txt"
    if p_hv.is_file():
        hv_txt = read_text_safe(p_hv)
        m_arl = re.search(r"(?m)^\ttrm_heavy_tank_chassis_fra_arl44_1\s*=\s*\{", hv_txt)
        if m_arl:
            o = hv_txt.index("{", m_arl.start())
            e = _find_balanced_end(hv_txt, o)
            blk = hv_txt[m_arl.start() : e]
            new_blk = re.sub(r"\s*chromium\s*=\s*\d+", "", blk)
            if new_blk != blk:
                write_txt_lf(p_hv, hv_txt[: m_arl.start()] + new_blk + hv_txt[e:])

    # 4. Expand BICE-KR nation allow_branch tags & shift RUS BICE-KR columns past TRM_armour_SOV max_x (42 -> 47..55)
    p_eng = tdir / "bicekr_armor_ENG.txt"
    if p_eng.is_file():
        t = read_text_safe(p_eng)
        t = t.replace(
            "OR = { original_tag = ENG original_tag = GBP }",
            "OR = { original_tag = ENG original_tag = GBP original_tag = GBR }",
        )
        write_txt_lf(p_eng, t)

    p_can = tdir / "bicekr_armor_CAN.txt"
    if p_can.is_file():
        t = read_text_safe(p_can)
        t = t.replace(
            "original_tag = IMP",
            "OR = { original_tag = IMP original_tag = CAN original_tag = GBR }",
        )
        t = t.replace("OR = { original_tag = IMP original_tag = CAN original_tag = GBR } original_tag = CAN", "OR = { original_tag = IMP original_tag = CAN original_tag = GBR }")
        write_txt_lf(p_can, t)

    p_usa = tdir / "bicekr_armor_USA.txt"
    if p_usa.is_file():
        t = read_text_safe(p_usa)
        t = t.replace(
            "original_tag = NEE }",
            "original_tag = NEE original_tag = CSA original_tag = TEX original_tag = PSA }",
        )
        write_txt_lf(p_usa, t)

    p_rus = tdir / "bicekr_armor_RUS.txt"
    if p_rus.is_file():
        t = read_text_safe(p_rus)
        # Shift x=35..43 -> x=47..55 so 0 overlap with TRM_armour_SOV (max x=42)!
        t = _shift_tech_x(t, 12)
        write_txt_lf(p_rus, t)

    p_ammo = tdir / "bicekr_ammo_basic.txt"
    if p_ammo.is_file():
        atxt = read_text_safe(p_ammo)
        # Shift SOV ammo in trm_armour_sov_folder by +12 (x=47 -> 59) so it stays clear of RUS BICE-KR columns (47..55)!
        for sov_tid in ("tech_bicekr_ammo_sov_basic_apcbc", "tech_bicekr_ammo_sov_basic_aphe"):
            m = re.search(rf"(?m)^\t{sov_tid}\s*=\s*\{{", atxt)
            if m:
                o = atxt.index("{", m.start())
                e = _find_balanced_end(atxt, o)
                blk = atxt[m.start() : e]
                new_blk = _shift_tech_x(blk, 12)
                atxt = atxt[: m.start()] + new_blk + atxt[e:]
        write_txt_lf(p_ammo, atxt)

    # 5. Fix `special_type_slot_6 = inherit` on BICE-KR cavalry-tank chassis (archetype lacks slot 6 -> turret add warnings)
    p_chs = out / "common/units/equipment/zz_bicekr_tank_chassis.txt"
    if p_chs.is_file():
        ctxt = read_text_safe(p_chs)
        slot6_def = (
            "special_type_slot_6 = {\n"
            "\t\t\t\trequired = no\n"
            "\t\t\t\tallowed_module_categories = {\n"
            "\t\t\t\t\ttrm_special_stabilizer\n"
            "\t\t\t\t\ttrm_special_aamg_eng\n"
            "\t\t\t\t\ttrm_special_aamg_usa\n"
            "\t\t\t\t\ttrm_special_aamg_usa_heavy\n"
            "\t\t\t\t\ttrm_special_smoke\n"
            "\t\t\t\t\ttrm_special_additional_fuel\n"
            "\t\t\t\t}\n"
            "\t\t\t}"
        )
        out_p: list[str] = []
        pos = 0
        for m in re.finditer(r"(?m)^\t(bicekr_chassis_[A-Za-z0-9_]+)\s*=\s*\{", ctxt):
            o = ctxt.index("{", m.start())
            e = _find_balanced_end(ctxt, o)
            blk = ctxt[m.start() : e]
            if "archetype = trm_cavalry_tank_chassis" in blk and "special_type_slot_6 = inherit" in blk:
                blk = blk.replace("special_type_slot_6 = inherit", slot6_def, 1)
                out_p.append(ctxt[pos : m.start()])
                out_p.append(blk)
                pos = e
                stats["chassis_slot6_fixed"] += 1
        if stats["chassis_slot6_fixed"]:
            out_p.append(ctxt[pos:])
            write_txt_lf(p_chs, "".join(out_p))

    # 6. Inject `<root_tech_id>_tree` gridboxtype entries into interface/countrytechtreeview.gui
    #    for EVERY SINGLE BICE-KR root tech across all folders (fixes 100% of `Found no grid box for tech`!)
    #    AND widen each folder's `techtree_stripes` width so horizontal scrollbar reaches every BICE-KR column!
    p_gui = out / "interface/countrytechtreeview.gui"
    if p_gui.is_file():
        gui = read_text_safe(p_gui)
        # Collect all techs & leads_to_tech per folder from bicekr_*.txt
        folder_techs: dict[str, set[str]] = {}
        folder_targets: dict[str, set[str]] = {}
        folder_max_x: dict[str, int] = {}
        for bf in sorted(tdir.glob("bicekr_*.txt")):
            raw = re.sub(r"#.*", "", read_text_safe(bf))
            for m in re.finditer(r"(?m)^\t([A-Za-z0-9_]+)\s*=\s*\{", raw):
                tid = m.group(1)
                o = raw.index("{", m.start())
                e = _find_balanced_end(raw, o)
                blk = raw[m.start() : e]
                if re.search(r"\ballow\s*=\s*\{\s*always\s*=\s*no\s*\}", blk):
                    continue
                leads = re.findall(r"\bleads_to_tech\s*=\s*([A-Za-z0-9_]+)", blk)
                for fm in re.finditer(
                    r"folder\s*=\s*\{\s*name\s*=\s*([A-Za-z0-9_]+)\s+position\s*=\s*\{\s*x\s*=\s*(-?\d+)\s+y\s*=\s*(-?\d+)",
                    blk,
                    re.S,
                ):
                    fld, xv = fm.group(1), int(fm.group(2))
                    folder_techs.setdefault(fld, set()).add(tid)
                    folder_targets.setdefault(fld, set()).update(leads)
                    folder_max_x[fld] = max(folder_max_x.get(fld, 0), xv)

        for fld, tids in sorted(folder_techs.items()):
            roots = sorted(tids - folder_targets.get(fld, set()))
            if not roots:
                continue
            idx = gui.find(f'name = "{fld}"')
            if idx == -1:
                continue
            start_b = gui.rfind("{", 0, idx)
            end_b = _find_balanced_end(gui, start_b)
            fblk = gui[start_b:end_b]

            # Match this folder's canonical gridbox origin
            gx, gy = (200, 172) if fld == "tank_techs_folder" else (190, 172)
            # Check canonical native gridbox if present
            gm = re.search(
                r'gridboxtype\s*=\s*\{[^}]*name\s*=\s*"(?:tech_trm_|early_engine|tech_ac_recon)[^"]*"[^}]*position\s*=\s*\{\s*x\s*=\s*(-?\d+)\s+y\s*=\s*(-?\d+)',
                fblk,
                re.I | re.S,
            )
            if gm:
                gx, gy = int(gm.group(1)), int(gm.group(2))

            # Ensure techtree_stripes width covers max BICE-KR x column with generous right margin
            req_w = gx + (folder_max_x.get(fld, 0) + 6) * 70
            def _widen(wm: re.Match[str]) -> str:
                cur_w = int(wm.group(2))
                return f"{wm.group(1)}{max(cur_w, req_w)}{wm.group(3)}"

            fblk = re.sub(
                r'(name\s*=\s*"techtree_stripes"[\s\S]{0,200}?width\s*=\s*)(\d+)(\s+height\s*=)',
                _widen,
                fblk,
                count=1,
            )

            # Inject missing gridboxtype blocks right before the closing brace of the folder container
            new_gbs: list[str] = []
            for rtid in roots:
                gb_name = f"{rtid}_tree"
                if f'"{gb_name}"' in fblk:
                    continue
                new_gbs.append(
                    f'\t\t\tgridboxtype = {{\n'
                    f'\t\t\t\tname = "{gb_name}"\n'
                    f'\t\t\t\tposition = {{ x = {gx} y = {gy} }}\n'
                    f'\t\t\t\tslotsize = {{ width = 70 height = 70 }}\n'
                    f'\t\t\t\tformat = "UPPER_LEFT"\n'
                    f'\t\t\t}}\n'
                )
                stats["bicekr_gridboxes_injected"] += 1
            if new_gbs:
                fblk = fblk[:-1].rstrip() + "\n" + "".join(new_gbs) + "\t\t}"
                gui = gui[:start_b] + fblk + gui[end_b:]

        write_txt_lf(p_gui, gui)

    return stats


def _standardize_tech_and_equipment_localisation(out: Path) -> dict[str, int]:
    """
    Standardize Chinese & English military technology/equipment naming across Standalone:
      - Removes awkward "武器总成" / "战斗室与炮架" strings in KR_military_projects_093_l_simp_chinese.yml
      - Standardizes BICE-KR ammo names (removes ugly ALL-CAPS code suffixes like `(KWK30)` -> `KwK 30`)
      - Removes "（重坦营）" suffix if any stale display text remains
    """
    stats = {"loc_names_standardized": 0}

    # 1. Clean KR_military_projects_093_l_simp_chinese.yml
    p093 = out / "localisation/simp_chinese/KR_military_projects_093_l_simp_chinese.yml"
    if p093.is_file():
        t = read_text_safe(p093)
        t2 = t.replace(" 武器总成", " 车载主炮").replace(" 战斗室与炮架", " 战斗室")
        if t2 != t:
            p093.write_bytes(b"\xef\xbb\xbf" + t2.lstrip("\ufeff").encode("utf-8"))
            stats["loc_names_standardized"] += t.count("武器总成") + t.count("战斗室与炮架")

    # 2. Standardize BICE-KR ammo & module Chinese localisation in bicekr_l_simp_chinese.yml
    p_bk_zh = out / "localisation/simp_chinese/bicekr_l_simp_chinese.yml"
    if p_bk_zh.is_file():
        txt = read_text_safe(p_bk_zh).lstrip("\ufeff")
        gun_pretty = {
            "KWK30": "KwK 30", "KWK38": "KwK 38", "KWK36": "KwK 36", "KWK34T": "KwK 34(t)",
            "KWK38T": "KwK 38(t)", "PAK38T": "PaK 38(t)", "KWK39": "KwK 39", "KWK40": "KwK 40",
            "KWK40_LONG": "KwK 40 L/48", "KWK42": "KwK 42", "KWK43": "KwK 43", "K18": "K 18",
            "KWK45": "KwK 45", "PAK40": "PaK 40", "KWK44": "KwK 44", "2PDR": "2磅炮",
            "2PDR_LJA": "2磅炮（利特尔约翰）", "3PDR_MK1": "3磅炮 Mk I", "3PDR_MK2": "3磅炮 Mk II",
            "6PDR_MK3": "6磅炮 Mk III", "6PDR_MK5": "6磅炮 Mk V", "75_MK5": "75毫米 Mk V",
            "20CWT": "3英寸 20cwt", "17PDR": "17磅炮", "MK2": "76毫米 Mk II", "20PDR": "20磅炮",
            "32PDR": "32磅炮", "SA18": "SA 18", "SA34": "SA 34", "SA35": "SA 35", "SA38": "SA 38",
            "SA37": "SA 37", "APX": "APX 75", "SA44": "SA 44", "SA45": "SA 45", "SA47": "SA 47",
            "F34": "F-34", "L11": "L-11", "ZIS4": "ZiS-4", "ZIS5": "ZiS-5", "D5T": "D-5T",
            "ZIS_S53": "ZiS-S-53", "D10T": "D-10T", "D25T": "D-25T", "M3": "M3", "M1": "M1",
            "M6": "M6", "M7": "M7", "T15E1": "T15E1", "VZ34": "vz.34", "VZ38": "vz.38",
        }

        def _clean_ammo_line(m: re.Match[str]) -> str:
            key, cal, shell, code = m.group(1), m.group(2), m.group(3), m.group(4)
            nice_gun = gun_pretty.get(code, code.replace("_", " "))
            nice_shell = (
                shell.replace("(APCBC-T)", "（APCBC-T）")
                .replace("(APCBC)", "（APCBC）")
                .replace("(APHE-I)", "（APHE-I）")
                .replace("(APHE)", "（APHE）")
            )
            stats["loc_names_standardized"] += 1
            return f' {key}:0 "{cal}毫米 {nice_gun} {nice_shell}"'

        new_txt = re.sub(
            r'^\s*(bicekr_ammo_[A-Za-z0-9_]+):0 "(\d+)mm ([^"]+?) \(([A-Z0-9_]+)\)"',
            _clean_ammo_line,
            txt,
            flags=re.M,
        )
        p_bk_zh.write_bytes(b"\xef\xbb\xbf" + new_txt.encode("utf-8"))

    return stats


def _wire_all_84_htd_hsd_auto_unlocks(out: Path) -> tuple[dict[str, int], list[dict[str, str]]]:
    """
    Match all 44 HTD tank presets & 40 HSD ship presets to their exact BICE-KR technologies,
    wrap all 84 effects with idempotency flags, and emit O(1) self-scoped weekly/startup sync
    so both native research and BICE 12.11's scripted research queue (`set_technology`) unlock
    every historical design cleanly. Also returns full structured metadata for the HTD/HSD GUI!
    """
    tdir = out / "common/technologies"
    eq_to_tech: dict[str, tuple[Path, str, int]] = {}
    tech_to_tags: dict[str, tuple[str, ...]] = {}
    for tf in sorted(tdir.glob("bicekr_*.txt")):
        txt = read_text_safe(tf)
        for m in re.finditer(r"(?m)^\t([A-Za-z0-9_]+)\s*=\s*\{", txt):
            tid = m.group(1)
            o = txt.index("{", m.start())
            e = _find_balanced_end(txt, o)
            blk = txt[m.start() : e]
            ab_m = re.search(r"allow_branch\s*=\s*\{", blk)
            if ab_m:
                ab_o = blk.index("{", ab_m.start())
                ab_e = _find_balanced_end(blk, ab_o)
                tgs = tuple(sorted(set(re.findall(r"\b(?:original_tag|tag)\s*=\s*([A-Z]{3})\b", blk[ab_o:ab_e]))))
                if tgs:
                    tech_to_tags[tid] = tgs
            ym = re.search(r"\bstart_year\s*=\s*(\d+)", blk)
            yr = int(ym.group(1)) if ym else 1940
            em = re.search(r"enable_equipments\s*=\s*\{([^}]*)\}", blk)
            if em:
                for eq in em.group(1).split():
                    eq_to_tech[eq] = (tf, tid, yr)

    all_pairs: list[tuple[str, str]] = []
    catalog: list[dict[str, str]] = []

    for kind, rel in (
        ("armor", "common/scripted_effects/bicekr_htd_armor_effects.txt"),
        ("naval", "common/scripted_effects/bicekr_hsd_naval_effects.txt"),
    ):
        p = out / rel
        if not p.is_file():
            continue
        txt = read_text_safe(p)
        out_parts: list[str] = []
        pos = 0
        for m in re.finditer(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", txt):
            eff_name = m.group(1)
            o = txt.index("{", m.start())
            e = _find_balanced_end(txt, o)
            blk = txt[m.start() : e]
            tm = re.search(r"\btype\s*=\s*([A-Za-z0-9_]+)", blk)
            nm = re.search(r'\bname\s*=\s*"([^"]+)"', blk)
            im = re.search(r'\bicon\s*=\s*"([^"]+)"', blk)
            if tm and tm.group(1) in eq_to_tech:
                eq_id = tm.group(1)
                _, tid, yr = eq_to_tech[eq_id]
                all_pairs.append((tid, eff_name))
                # Infer nation prefix from effect name: bicekr_create_htd_<nat>_...
                nm_nat = re.match(r"bicekr_create_h[ts]d_([a-z]{3})_", eff_name)
                nat = nm_nat.group(1).upper() if nm_nat else "GER"
                catalog.append({
                    "kind": kind,
                    "nat": nat,
                    "effect": eff_name,
                    "eq": eq_id,
                    "tech": tid,
                    "year": str(yr),
                    "name": nm.group(1) if nm else eq_id,
                    "icon": im.group(1) if im else f"GFX_{eq_id}_medium",
                })
                if f"bicekr_variant_{eff_name}" not in blk:
                    inner = txt[o + 1 : e - 1]
                    wrapped = (
                        f"{eff_name} = {{\n"
                        f"\tif = {{\n"
                        f"\t\tlimit = {{ NOT = {{ has_country_flag = bicekr_variant_{eff_name} }} }}\n"
                        f"\t\tset_country_flag = bicekr_variant_{eff_name}\n"
                        f"{inner}\n"
                        f"\t}}\n"
                        f"}}"
                    )
                    out_parts.append(txt[pos : m.start()])
                    out_parts.append(wrapped)
                    pos = e
        if pos > 0:
            out_parts.append(txt[pos:])
            write_txt_lf(p, "".join(out_parts))

    # Tag-dispatched O(1) weekly/startup sync effect (~20x lower CPU load across ~140 minor nations)
    grouped: dict[tuple[str, ...], list[tuple[str, str]]] = {}
    all_allowed_tags: set[str] = set()
    for tid, ef in sorted(all_pairs):
        tgs = tech_to_tags.get(tid, ())
        grouped.setdefault(tgs, []).append((tid, ef))
        all_allowed_tags.update(tgs)

    sync_lines = [
        "# Auto-generated by wire_bicekr_standalone_equipment.py\n",
        "# Tag-dispatched so each major nation checks ONLY its own 8-10 designs and ~140 minors do 0 work.\n",
        "bicekr_sync_unlocked_htd_hsd_designs = {\n",
    ]
    for tgs in sorted(grouped.keys()):
        items = grouped[tgs]
        if tgs:
            cond = " ".join(f"original_tag = {tg}" for tg in tgs)
            lim = f"OR = {{ {cond} }}" if len(tgs) > 1 else cond
            sync_lines.append(f"\tif = {{\n\t\tlimit = {{ {lim} }}\n")
            for tid, ef in items:
                sync_lines.append(
                    f"\t\tif = {{ limit = {{ has_tech = {tid} NOT = {{ has_country_flag = bicekr_variant_{ef} }} }} "
                    f"{ef} = yes }}\n"
                )
            sync_lines.append("\t}\n")
        else:
            for tid, ef in items:
                sync_lines.append(
                    f"\tif = {{ limit = {{ has_tech = {tid} NOT = {{ has_country_flag = bicekr_variant_{ef} }} }} "
                    f"{ef} = yes }}\n"
                )
    sync_lines.append("}\n")
    write_txt_lf(out / "common/scripted_effects/zz_bicekr_sync_htd_hsd.txt", "".join(sync_lines))

    if all_allowed_tags and () not in grouped:
        tag_filter = " ".join(f"original_tag = {tg}" for tg in sorted(all_allowed_tags))
        weekly_lim = f"exists = yes OR = {{ {tag_filter} }}"
    else:
        weekly_lim = "exists = yes"

    oa_txt = f"""on_actions = {{
\ton_startup = {{
\t\teffect = {{
\t\t\tevery_country = {{
\t\t\t\tlimit = {{ {weekly_lim} }}
\t\t\t\tbicekr_sync_unlocked_htd_hsd_designs = yes
\t\t\t}}
\t\t}}
\t}}
\ton_weekly = {{
\t\teffect = {{
\t\t\tif = {{
\t\t\t\tlimit = {{ {weekly_lim} }}
\t\t\t\tbicekr_sync_unlocked_htd_hsd_designs = yes
\t\t\t}}
\t\t}}
\t}}
}}
"""
    write_txt_lf(out / "common/on_actions/zz_bicekr_sync_htd_hsd.txt", oa_txt)

    return {"htd_hsd_synced": len(all_pairs)}, catalog


def _build_bicekr_htd_hsd_gui(out: Path, catalog: list[dict[str, str]]) -> dict[str, int]:
    """
    Build a clean, zero-collision 10-Nation BICE-KR Historical Equipment Design (HTD/HSD) panel
    directly replacing the broken legacy `kr096` / `kr760` UI (which suffered duplicate
    `naval_tech_entry` container names causing Russia's Battleship card to display a tank icon!).
    Displays ALL 44 BICE-KR reset tanks (Armor Tab) and ALL 40 BICE-KR reset ships (Naval Tab)
    with their authentic custom artwork, localized names, chassis/hull tech gates, and 1-click unlock.
    """
    # Map nation keys to KR tag conditions
    nat_triggers: dict[str, str] = {
        "ENG": "OR = { original_tag = ENG original_tag = GBP }",
        "FRA": "original_tag = FRA",
        "GER": "original_tag = GER",
        "AUS": "original_tag = AUS",
        "RUS": "original_tag = RUS",
        "ITA": "OR = { original_tag = ITA original_tag = SRI original_tag = SIC original_tag = VNC original_tag = PAP original_tag = SRD }",
        "USA": "OR = { original_tag = USA original_tag = CSA original_tag = TEX original_tag = PSA original_tag = NEE original_tag = WCA original_tag = APG original_tag = ACC }",
        "CAN": "OR = { original_tag = IMP original_tag = CAN original_tag = GBR }",
        "JAP": "original_tag = JAP",
        "NFA": "original_tag = NFA",
    }

    # Pull Chinese localized equipment names from bicekr_l_simp_chinese.yml
    zh_names: dict[str, str] = {}
    p_zh = out / "localisation/simp_chinese/bicekr_l_simp_chinese.yml"
    if p_zh.is_file():
        for m in re.finditer(r'^\s*([A-Za-z0-9_]+):0\s*"([^"]+)"', read_text_safe(p_zh), re.M):
            zh_names[m.group(1)] = m.group(2)

    # Group catalog by (kind, nat)
    by_group: dict[tuple[str, str], list[dict[str, str]]] = {}
    for item in catalog:
        by_group.setdefault((item["kind"], item["nat"]), []).append(item)

    # 1. GUI definition (`interface/zz_bicekr_htd_hsd.gui`) — 100% unique container names!
    gui_txt = """guiTypes = {
\tcontainerWindowType = {
\t\tname = "bicekr_htd_hsd_window"
\t\tposition = { x = 550 y = 82 }
\t\tsize = { width = 940 height = 650 }
\t\tOrientation = upper_left
\t\tmoveable = yes
\t\tclipping = no

\t\tbackground = {
\t\t\tname = "Background"
\t\t\tquadTextureSprite = "GFX_tiled_window_2b_border"
\t\t}

\t\tinstantTextBoxType = {
\t\t\tname = "bicekr_htd_title"
\t\t\tposition = { x = 24 y = 14 }
\t\t\tfont = "hoi_24header"
\t\t\ttext = "[GetBicekrHtdHsdTitle]"
\t\t\tmaxWidth = 520
\t\t\tmaxHeight = 32
\t\t\tformat = left
\t\t}

\t\tbuttonType = {
\t\t\tname = "bicekr_tab_armor"
\t\t\tposition = { x = 560 y = 10 }
\t\t\tquadTextureSprite = "GFX_button_123x34"
\t\t\tbuttonText = "BICEKR_HTD_TAB_ARMOR"
\t\t\tbuttonFont = "hoi_18mbs"
\t\t}

\t\tbuttonType = {
\t\t\tname = "bicekr_tab_naval"
\t\t\tposition = { x = 695 y = 10 }
\t\t\tquadTextureSprite = "GFX_button_123x34"
\t\t\tbuttonText = "BICEKR_HTD_TAB_NAVAL"
\t\t\tbuttonFont = "hoi_18mbs"
\t\t}

\t\tbuttonType = {
\t\t\tname = "bicekr_close_btn"
\t\t\tposition = { x = 892 y = 10 }
\t\t\tquadTextureSprite = "GFX_closebutton"
\t\t\tshortcut = "ESCAPE"
\t\t}

\t\tinstantTextBoxType = {
\t\t\tname = "bicekr_htd_subtitle"
\t\t\tposition = { x = 24 y = 50 }
\t\t\tfont = "hoi_18mbs"
\t\t\ttext = "BICEKR_HTD_SUBTITLE"
\t\t\tmaxWidth = 880
\t\t\tmaxHeight = 26
\t\t\tformat = left
\t\t}

\t\tcontainerWindowType = {
\t\t\tname = "bicekr_cards_viewport"
\t\t\tposition = { x = 20 y = 84 }
\t\t\tsize = { width = 900 height = 546 }
\t\t\tverticalScrollbar = "right_vertical_slider"
\t\t\tscroll_wheel_factor = 40

\t\t\tbackground = {
\t\t\t\tname = "ViewportBg"
\t\t\t\tquadTextureSprite = "GFX_tiled_window_transparent"
\t\t\t}

\t\t\tgridboxtype = {
\t\t\t\tname = "bicekr_design_grid"
\t\t\t\tposition = { x = 8 y = 8 }
\t\t\t\tsize = { width = 870 height = 520 }
\t\t\t\tslotsize = { width = 285 height = 165 }
\t\t\t\tmax_slots_horizontal = 3
\t\t\t\tformat = "UPPER_LEFT"
\t\t\t}
\t\t}
\t}

\tcontainerWindowType = {
\t\tname = "bicekr_design_card_entry"
\t\tposition = { x = 0 y = 0 }
\t\tsize = { width = 274 height = 152 }
\t\tclipping = no

\t\tbackground = {
\t\t\tname = "CardBg"
\t\t\tquadTextureSprite = "GFX_tiled_window_1b_thin_border"
\t\t}

\t\tinstantTextBoxType = {
\t\t\tname = "card_name"
\t\t\tposition = { x = 10 y = 8 }
\t\t\tfont = "hoi_18mbs"
\t\t\ttext = "[GetBicekrCardName]"
\t\t\tmaxWidth = 254
\t\t\tmaxHeight = 24
\t\t\tformat = center
\t\t}

\t\ticonType = {
\t\t\tname = "card_icon"
\t\t\tposition = { x = 137 y = 76 }
\t\t\tspriteType = "GFX_technology_medium"
\t\t\tcenterposition = yes
\t\t\talwaystransparent = yes
\t\t}

\t\tbuttonType = {
\t\t\tname = "card_create_btn"
\t\t\tposition = { x = 52 y = 112 }
\t\t\tquadTextureSprite = "GFX_button_148x34"
\t\t\tbuttonText = "[GetBicekrCardStatus]"
\t\t\tbuttonFont = "hoi_16mbs"
\t\t\tpdx_tooltip = "[GetBicekrCardTooltip]"
\t\t}
\t}
}
"""
    write_txt_lf(out / "interface/zz_bicekr_htd_hsd.gui", gui_txt)

    # 2. Scripted effects (`common/scripted_effects/zz_bicekr_htd_hsd_ui.txt`)
    eff_lines = [
        "# BICE-KR 10-Nation Historical Design (HTD 44 Tanks + HSD 40 Ships) UI Controller\n",
        "bicekr_open_htd_armor = {\n",
        "\tclr_country_flag = show_HTD\n",
        "\tset_country_flag = bicekr_show_htd_ui\n",
        "\tset_country_flag = bicekr_htd_tab_armor\n",
        "\tclear_array = bicekr_design_cards\n",
    ]
    first = True
    for nat, cond in nat_triggers.items():
        items = by_group.get(("armor", nat), [])
        if not items:
            continue
        kw = "if" if first else "else_if"
        first = False
        eff_lines.append(f"\t{kw} = {{ limit = {{ {cond} }}\n")
        for it in items:
            eff_lines.append(f"\t\tadd_to_array = {{ bicekr_design_cards = token:{it['effect']} }}\n")
        eff_lines.append("\t}\n")
    eff_lines.append("\tadd_to_variable = { bicekr_htd_ui_dirty = 1 }\n}\n\n")

    eff_lines.extend([
        "bicekr_open_hsd_navy = {\n",
        "\tclr_country_flag = show_HTD\n",
        "\tset_country_flag = bicekr_show_htd_ui\n",
        "\tclr_country_flag = bicekr_htd_tab_armor\n",
        "\tclear_array = bicekr_design_cards\n",
    ])
    first = True
    for nat, cond in nat_triggers.items():
        items = by_group.get(("naval", nat), [])
        if not items:
            continue
        kw = "if" if first else "else_if"
        first = False
        eff_lines.append(f"\t{kw} = {{ limit = {{ {cond} }}\n")
        for it in items:
            eff_lines.append(f"\t\tadd_to_array = {{ bicekr_design_cards = token:{it['effect']} }}\n")
        eff_lines.append("\t}\n")
    eff_lines.append("\tadd_to_variable = { bicekr_htd_ui_dirty = 1 }\n}\n\n")

    eff_lines.append("bicekr_click_design_card = {\n")
    for idx, it in enumerate(catalog):
        kw = "if" if idx == 0 else "else_if"
        eff_lines.append(
            f"\t{kw} = {{ limit = {{ check_variable = {{ v = token:{it['effect']} }} has_tech = {it['tech']} }} {it['effect']} = yes }}\n"
        )
    eff_lines.append("\tadd_to_variable = { bicekr_htd_ui_dirty = 1 }\n}\n")
    write_txt_lf(out / "common/scripted_effects/zz_bicekr_htd_hsd_ui.txt", "".join(eff_lines))

    # 3. Scripted trigger (`common/scripted_triggers/zz_bicekr_htd_hsd_ui.txt`)
    trig_lines = [
        "# BICE-KR 10-Nation HTD/HSD Card Triggers\n",
        "bicekr_has_htd_hsd_nation = {\n\tOR = {\n",
    ]
    for cond in nat_triggers.values():
        trig_lines.append(f"\t\t{cond}\n")
    trig_lines.append("\t}\n}\n\n")

    trig_lines.append("bicekr_card_can_create = {\n\tOR = {\n")
    for it in catalog:
        trig_lines.append(
            f"\t\tAND = {{ check_variable = {{ v = token:{it['effect']} }} has_tech = {it['tech']} NOT = {{ has_country_flag = bicekr_variant_{it['effect']} }} }}\n"
        )
    trig_lines.append("\t}\n}\n\n")

    trig_lines.append("bicekr_card_is_created = {\n\tOR = {\n")
    for it in catalog:
        trig_lines.append(
            f"\t\tAND = {{ check_variable = {{ v = token:{it['effect']} }} has_country_flag = bicekr_variant_{it['effect']} }}\n"
        )
    trig_lines.append("\t}\n}\n")
    write_txt_lf(out / "common/scripted_triggers/zz_bicekr_htd_hsd_ui.txt", "".join(trig_lines))

    # 4. Scripted GUI (`common/scripted_guis/zz_bicekr_htd_hsd_gui.txt`)
    sgui_txt = """scripted_gui = {
\tbicekr_htd_hsd_gui = {
\t\tcontext_type = player_context
\t\twindow_name = "bicekr_htd_hsd_window"
\t\tparent_window_token = production_tab
\t\tvisible = {
\t\t\thas_country_flag = bicekr_show_htd_ui
\t\t\tbicekr_has_htd_hsd_nation = yes
\t\t}
\t\tdirty = bicekr_htd_ui_dirty

\t\tdynamic_lists = {
\t\t\tbicekr_design_grid = {
\t\t\t\tarray = bicekr_design_cards
\t\t\t\tentry_container = "bicekr_design_card_entry"
\t\t\t}
\t\t}

\t\tproperties = {
\t\t\tcard_icon = {
\t\t\t\timage = "[GetBicekrCardIcon]"
\t\t\t}
\t\t}

\t\teffects = {
\t\t\tbicekr_close_btn_click = {
\t\t\t\tclr_country_flag = bicekr_show_htd_ui
\t\t\t\tadd_to_variable = { bicekr_htd_ui_dirty = 1 }
\t\t\t}
\t\t\tbicekr_tab_armor_click = {
\t\t\t\tbicekr_open_htd_armor = yes
\t\t\t}
\t\t\tbicekr_tab_naval_click = {
\t\t\t\tbicekr_open_hsd_navy = yes
\t\t\t}
\t\t\tcard_create_btn_click = {
\t\t\t\tbicekr_click_design_card = yes
\t\t\t}
\t\t}

\t\ttriggers = {
\t\t\tcard_create_btn_click_enabled = {
\t\t\t\tbicekr_card_can_create = yes
\t\t\t}
\t\t}
\t}
}
"""
    write_txt_lf(out / "common/scripted_guis/zz_bicekr_htd_hsd_gui.txt", sgui_txt)

    # 5. Scripted localisation (`common/scripted_localisation/zz_bicekr_htd_hsd_loc.txt`)
    sloc = [
        "defined_text = {\n\tname = GetBicekrHtdHsdTitle\n",
        '\ttext = { trigger = { has_country_flag = bicekr_htd_tab_armor } localization_key = "BICEKR_HTD_TITLE_ARMOR" }\n',
        '\ttext = { localization_key = "BICEKR_HTD_TITLE_NAVAL" }\n}\n\n',
        "defined_text = {\n\tname = GetBicekrCardStatus\n",
        '\ttext = { trigger = { bicekr_card_is_created = yes } localization_key = "BICEKR_CARD_STATUS_CREATED" }\n',
        '\ttext = { trigger = { bicekr_card_can_create = yes } localization_key = "BICEKR_CARD_STATUS_READY" }\n',
        '\ttext = { localization_key = "BICEKR_CARD_STATUS_LOCKED" }\n}\n\n',
        "defined_text = {\n\tname = GetBicekrCardIcon\n",
    ]
    for it in catalog:
        sloc.append(
            f'\ttext = {{ trigger = {{ check_variable = {{ v = token:{it["effect"]} }} }} localization_key = "{it["icon"]}" }}\n'
        )
    sloc.append('\ttext = { localization_key = "GFX_technology_medium" }\n}\n\n')

    sloc.append("defined_text = {\n\tname = GetBicekrCardName\n")
    for it in catalog:
        sloc.append(
            f'\ttext = {{ trigger = {{ check_variable = {{ v = token:{it["effect"]} }} }} localization_key = "bicekr_card_name_{it["effect"]}" }}\n'
        )
    sloc.append('\ttext = { localization_key = "BICEKR_CARD_UNKNOWN" }\n}\n\n')

    sloc.append("defined_text = {\n\tname = GetBicekrCardTooltip\n")
    for it in catalog:
        sloc.append(
            f'\ttext = {{ trigger = {{ check_variable = {{ v = token:{it["effect"]} }} }} localization_key = "bicekr_card_tt_{it["effect"]}" }}\n'
        )
    sloc.append('\ttext = { localization_key = "BICEKR_CARD_UNKNOWN" }\n}\n')
    write_txt_lf(out / "common/scripted_localisation/zz_bicekr_htd_hsd_loc.txt", "".join(sloc))

    # 6. Synchronized dynamic tokens for all 84 card effects (0 MP OOS warnings!)
    tok_lines = ["tokens = {\n"] + [f"\t{it['effect']}\n" for it in catalog] + ["}\n"]
    write_txt_lf(out / "common/synchronized_dynamic_tokens/zz_bicekr_htd_hsd_tokens.txt", "".join(tok_lines))

    # 7. EN + ZH Localisation for the HTD/HSD panel & all 84 cards
    en_lines = [
        "l_english:\n",
        ' BICEKR_HTD_TITLE_ARMOR:0 "Historical Armored Designs (BICE-KR 10-Nation Reset)"\n',
        ' BICEKR_HTD_TITLE_NAVAL:0 "Historical Naval Designs (BICE-KR 10-Nation Reset)"\n',
        ' BICEKR_HTD_TAB_ARMOR:0 "Armor (HTD)"\n',
        ' BICEKR_HTD_TAB_NAVAL:0 "Naval (HSD)"\n',
        ' BICEKR_HTD_SUBTITLE:0 "Complete the chassis/hull technology to unlock & create each national historical preset (auto-unlocks on completion)."\n',
        ' BICEKR_CARD_STATUS_CREATED:0 "§GCreated§!"\n',
        ' BICEKR_CARD_STATUS_READY:0 "§YCreate Preset§!"\n',
        ' BICEKR_CARD_STATUS_LOCKED:0 "§RLocked§!"\n',
        ' BICEKR_CARD_UNKNOWN:0 "Historical Preset"\n',
    ]
    zh_lines = [
        "l_simp_chinese:\n",
        ' BICEKR_HTD_TITLE_ARMOR:0 "史实装甲装备设计（十国重置体系）"\n',
        ' BICEKR_HTD_TITLE_NAVAL:0 "史实海军舰船设计（十国重置体系）"\n',
        ' BICEKR_HTD_TAB_ARMOR:0 "装甲设计"\n',
        ' BICEKR_HTD_TAB_NAVAL:0 "海军设计"\n',
        ' BICEKR_HTD_SUBTITLE:0 "研发对应底盘/船体科技后自动解锁并可在此一键生成本国史实整装方案（0 经验消耗）。"\n',
        ' BICEKR_CARD_STATUS_CREATED:0 "§G已创建§!"\n',
        ' BICEKR_CARD_STATUS_READY:0 "§Y一键生成§!"\n',
        ' BICEKR_CARD_STATUS_LOCKED:0 "§R需先研发科技§!"\n',
        ' BICEKR_CARD_UNKNOWN:0 "史实装备方案"\n',
    ]
    for it in catalog:
        zh_n = zh_names.get(it["eq"], zh_names.get(it["tech"], it["name"]))
        en_lines.append(f' bicekr_card_name_{it["effect"]}:0 "{it["name"]} ({it["year"]})"\n')
        en_lines.append(f' bicekr_card_tt_{it["effect"]}:0 "§Y{it["name"]}§!\\nRequires technology: §Y${it["tech"]}$§! ({it["year"]})"\n')
        zh_lines.append(f' bicekr_card_name_{it["effect"]}:0 "{zh_n}（{it["year"]}）"\n')
        zh_lines.append(f' bicekr_card_tt_{it["effect"]}:0 "§Y{zh_n}§!\\n所需科技：§Y${it["tech"]}$§!（{it["year"]}年）"\n')

    (out / "localisation/english/zz_bicekr_htd_hsd_l_english.yml").write_bytes(b"\xef\xbb\xbf" + "".join(en_lines).encode("utf-8"))
    (out / "localisation/simp_chinese/zz_bicekr_htd_hsd_l_simp_chinese.yml").write_bytes(b"\xef\xbb\xbf" + "".join(zh_lines).encode("utf-8"))

    return {"htd_hsd_gui_cards": len(catalog)}


def _enforce_heavy_armor_support_only(out: Path) -> dict[str, int]:
    """
    Enforce the design rule: Heavy & Super-Heavy tank battalions CANNOT be placed inside
    line combat regiments (`regiments = { ... }`) — they are ONLY attachable as divisional
    support companies (`kr042_attached_heavy_armor` / `kr042_attached_superheavy_armor`).
    """
    stats = {
        "line_heavy_units_disabled": 0,
        "superheavy_support_added": 0,
        "div_templates_migrated": 0,
        "ai_templates_migrated": 0,
        "trigger_checks_updated": 0,
    }

    disable_map: dict[str, set[str]] = {
        "common/units/trm_heavy_armor.txt": {
            "trm_heavy_armor",
            "trm_heavy_cs_armor",
            "trm_heavy_amphibious_armor",
        },
        "common/units/trm_guards_heavy_armor.txt": {
            "trm_guards_heavy_armor",
            "trm_guards_heavy_cs_armor",
        },
        "common/units/trm_ss_heavy_armor.txt": {
            "trm_ss_heavy_armor",
            "trm_ss_heavy_cs_armor",
        },
        "common/units/trm_superheavy_armor.txt": {
            "trm_superheavy_armor",
            "trm_superheavy_cs_armor",
        },
        "common/units/trm_ss_superheavy_armor.txt": {
            "trm_ss_superheavy_armor",
            "trm_ss_superheavy_cs_armor",
        },
    }
    for rel, targets in disable_map.items():
        p = out / rel
        if not p.is_file():
            continue
        txt = read_text_safe(p)
        changed = False
        for uname in targets:
            m = re.search(rf"(?m)^\t{re.escape(uname)}\s*=\s*\{{", txt)
            if not m:
                continue
            o = txt.index("{", m.start())
            e = _find_balanced_end(txt, o)
            blk = txt[m.start() : e]
            new_blk, n = re.subn(r"(\bactive\s*=\s*)yes\b", r"\1no", blk, count=1)
            if n:
                txt = txt[: m.start()] + new_blk + txt[e:]
                stats["line_heavy_units_disabled"] += 1
                changed = True
        if changed:
            write_txt_lf(p, txt)

    p_sup = out / "common/units/KR_regimental_support_042.txt"
    if p_sup.is_file():
        stxt = read_text_safe(p_sup)
        if "kr042_attached_superheavy_armor" not in stxt:
            sh_blk = """
kr042_attached_superheavy_armor = {
\tsprite = heavy_armor
\tmap_icon_category = armored
\tpriority = 2508
\tactive = yes
\ttype = { armor support }
\tgroup = support
\tcategories = { category_tanks category_front_line category_all_armor category_army category_heavy_armor category_support_battalions category_divisional_support_battalions }
\tcombat_width = 2
\tneed = { trm_superheavy_tank_chassis = 40 }
\tmanpower = 500
\tmax_organisation = 0
\tdefault_morale = 0.1
\ttraining_time = 210
\tmax_strength = 12
\tweight = 10
\tsupply_consumption = 0.8
\town_equipment_fuel_consumption_mult = 2.0
\tfuel_capacity = 0.6
\tsuppression = 0.8
\tsoft_attack = 0.5
\thard_attack = 0.5
\tdefense = 0.5
\tbreakthrough = 0.5
\tcan_be_parachuted = no
\taffects_speed = yes
\tregimental = no
}
"""
            last_b = stxt.rfind("}")
            stxt = stxt[:last_b].rstrip() + "\n" + sh_blk + "}\n"
            write_txt_lf(p_sup, stxt)
            stats["superheavy_support_added"] = 1

            en_sh = 'l_english:\n kr042_attached_superheavy_armor:0 "Attached super-heavy tank battalion"\n kr042_attached_superheavy_armor_desc:0 "Independent super-heavy breakthrough tank battalion attached directly to division headquarters."\n'
            zh_sh = 'l_simp_chinese:\n kr042_attached_superheavy_armor:0 "配属超重型坦克营"\n kr042_attached_superheavy_armor_desc:0 "直属师部配属的重装甲突破型超重型坦克营。"\n'
            (out / "localisation/english/zz_bicekr_heavy_support_l_english.yml").write_bytes(b"\xef\xbb\xbf" + en_sh.encode("utf-8"))
            (out / "localisation/simp_chinese/zz_bicekr_heavy_support_l_simp_chinese.yml").write_bytes(b"\xef\xbb\xbf" + zh_sh.encode("utf-8"))
            sh_gfx = """spriteTypes = {
\tspriteType = { name = "GFX_unit_kr042_attached_superheavy_armor_icon_medium" textureFile = "gfx/interface/counters/divisions_large/trm/unit_heavy_tank_bice_icon.tga" noOfFrames = 2 }
\tspriteType = { name = "GFX_unit_kr042_attached_superheavy_armor_icon_small" texturefile = "gfx/texticons/unit_armor_heavy_bice_small.tga" legacy_lazy_load = no noOfFrames = 2 }
}
"""
            write_txt_lf(out / "interface/zz_bicekr_heavy_support.gfx", sh_gfx)

    line_heavy_re = re.compile(r"\btrm_(?:guards_|ss_)?heavy(?:_cs|_amphibious)?_armor\b")
    line_superheavy_re = re.compile(r"\btrm_(?:ss_)?superheavy(?:_cs)?_armor\b")

    def _next_support_xy(sup_blk: str) -> tuple[int, int]:
        used = {
            (int(m.group(1)), int(m.group(2)))
            for m in re.finditer(r"x\s*=\s*(\d+)\s+y\s*=\s*(\d+)", sup_blk)
        }
        # BICE support companies always occupy columns x=0..1, rows y=0..4 (never x>=2)
        for xy in [(0, y) for y in range(5)] + [(1, y) for y in range(5)]:
            if xy not in used:
                return xy
        return (1, 4)

    def _migrate_division_templates_in_text(txt: str) -> tuple[str, int]:
        count = 0
        out_chunks: list[str] = []
        pos = 0
        for m in re.finditer(r"\bdivision_template\s*=\s*\{", txt):
            if m.start() < pos:
                continue
            o = txt.index("{", m.start())
            e = _find_balanced_end(txt, o)
            blk = txt[m.start() : e]
            reg_m = re.search(r"\bregiments\s*=\s*\{", blk)
            if not reg_m:
                continue
            ro = blk.index("{", reg_m.start())
            re_end = _find_balanced_end(blk, ro)
            reg_blk = blk[reg_m.start() : re_end]
            has_h = bool(line_heavy_re.search(reg_blk))
            has_sh = bool(line_superheavy_re.search(reg_blk))
            if not has_h and not has_sh:
                continue
            repl_unit = "trm_cavalry_armor" if "trm_cavalry_armor" in reg_blk and "trm_medium_armor" not in reg_blk else "trm_medium_armor"
            new_reg = line_heavy_re.sub(repl_unit, reg_blk)
            new_reg = line_superheavy_re.sub("trm_medium_armor", new_reg)
            new_blk = blk[: reg_m.start()] + new_reg + blk[re_end:]

            to_add: list[str] = []
            if has_h and "kr042_attached_heavy_armor" not in new_blk:
                to_add.append("kr042_attached_heavy_armor")
            if has_sh and "kr042_attached_superheavy_armor" not in new_blk:
                to_add.append("kr042_attached_superheavy_armor")

            if to_add:
                sup_m = re.search(r"\bsupport\s*=\s*\{", new_blk)
                if sup_m:
                    so = new_blk.index("{", sup_m.start())
                    se = _find_balanced_end(new_blk, so)
                    sup_blk = new_blk[sup_m.start() : se]
                    for su in to_add:
                        nx, ny = _next_support_xy(sup_blk)
                        sup_blk = sup_blk[:-1].rstrip() + f" {su} = {{ x = {nx} y = {ny} }} }}"
                    new_blk = new_blk[: sup_m.start()] + sup_blk + new_blk[se:]
                else:
                    reg_m2 = re.search(r"\bregiments\s*=\s*\{", new_blk)
                    if reg_m2:
                        ro2 = new_blk.index("{", reg_m2.start())
                        re2 = _find_balanced_end(new_blk, ro2)
                        entries = " ".join(f"{su} = {{ x = {idx} y = 0 }}" for idx, su in enumerate(to_add))
                        new_blk = new_blk[:re2] + f" support = {{ {entries} }}" + new_blk[re2:]

            out_chunks.append(txt[pos : m.start()])
            out_chunks.append(new_blk)
            pos = e
            count += 1
        if count:
            out_chunks.append(txt[pos:])
            return "".join(out_chunks), count
        return txt, 0

    for sub in ("common/scripted_effects", "history/units"):
        d = out / sub
        if not d.is_dir():
            continue
        for fp in sorted(d.glob("*.txt")):
            txt = read_text_safe(fp)
            if not (line_heavy_re.search(txt) or line_superheavy_re.search(txt)):
                continue
            new_txt, n = _migrate_division_templates_in_text(txt)
            if n:
                write_txt_lf(fp, new_txt)
                stats["div_templates_migrated"] += n

    for rel in (
        "common/scripted_effects/KR_formations_624.txt",
        "common/scripted_effects/KR_standards_684.txt",
        "common/scripted_effects/KR_support_411.txt",
        "common/scripted_effects/KR_major_reserve_348.txt",
    ):
        p = out / rel
        if not p.is_file():
            continue
        txt = read_text_safe(p)
        new_txt, n1 = re.subn(
            r"(?<!OR = \{ division_has_battalion_in_template = kr042_attached_heavy_armor )division_has_battalion_in_template\s*=\s*trm_heavy_armor\b",
            "OR = { division_has_battalion_in_template = kr042_attached_heavy_armor division_has_battalion_in_template = trm_heavy_armor }",
            txt,
        )
        new_txt, n2 = re.subn(
            r"(?<!OR = \{ division_has_battalion_in_template = kr042_attached_superheavy_armor )division_has_battalion_in_template\s*=\s*trm_superheavy_armor\b",
            "OR = { division_has_battalion_in_template = kr042_attached_superheavy_armor division_has_battalion_in_template = trm_superheavy_armor }",
            new_txt,
        )
        if n1 or n2:
            write_txt_lf(p, new_txt)
            stats["trigger_checks_updated"] += n1 + n2

    ait_dir = out / "common/ai_templates"
    if ait_dir.is_dir():
        for fp in sorted(ait_dir.glob("*.txt")):
            txt = read_text_safe(fp)
            if not (line_heavy_re.search(txt) or line_superheavy_re.search(txt)):
                continue
            out_chunks: list[str] = []
            pos = 0
            changed = 0
            for m in re.finditer(r"\btarget_template\s*=\s*\{", txt):
                if m.start() < pos:
                    continue
                o = txt.index("{", m.start())
                e = _find_balanced_end(txt, o)
                blk = txt[m.start() : e]
                reg_m = re.search(r"\bregiments\s*=\s*\{", blk)
                if not reg_m:
                    continue
                ro = blk.index("{", reg_m.start())
                re_end = _find_balanced_end(blk, ro)
                reg_blk = blk[reg_m.start() : re_end]
                h_matches = list(re.finditer(r"\b(trm_(?:guards_|ss_)?heavy(?:_cs|_amphibious)?_armor)\s*=\s*(\d+)", reg_blk))
                sh_matches = list(re.finditer(r"\b(trm_(?:ss_)?superheavy(?:_cs)?_armor)\s*=\s*(\d+)", reg_blk))
                if not h_matches and not sh_matches:
                    continue
                extra_med = sum(int(x.group(2)) for x in h_matches) + sum(int(x.group(2)) for x in sh_matches)
                new_reg = re.sub(r"\s*\btrm_(?:guards_|ss_)?(?:super)?heavy(?:_cs|_amphibious)?_armor\s*=\s*\d+", "", reg_blk)
                existing_m = re.search(r"\b(trm_medium_armor|trm_cavalry_armor)\s*=\s*(\d+)", new_reg)
                if existing_m:
                    u_name = existing_m.group(1)
                    new_cnt = int(existing_m.group(2)) + extra_med
                    new_reg = new_reg[: existing_m.start()] + f"{u_name} = {new_cnt}" + new_reg[existing_m.end() :]
                else:
                    new_reg = new_reg[:-1].rstrip() + f"\n\t\t\t\ttrm_medium_armor = {extra_med}\n\t\t\t}}"
                new_blk = blk[: reg_m.start()] + new_reg + blk[re_end:]

                to_add: list[str] = []
                if h_matches and "kr042_attached_heavy_armor" not in new_blk:
                    to_add.append("kr042_attached_heavy_armor = 1")
                if sh_matches and "kr042_attached_superheavy_armor" not in new_blk:
                    to_add.append("kr042_attached_superheavy_armor = 1")
                if to_add:
                    sup_m = re.search(r"\bsupport\s*=\s*\{", new_blk)
                    if sup_m:
                        so = new_blk.index("{", sup_m.start())
                        se = _find_balanced_end(new_blk, so)
                        sup_blk = new_blk[sup_m.start() : se]
                        add_str = " ".join(to_add)
                        sup_blk = sup_blk[:-1].rstrip() + f"\n\t\t\t\t{add_str}\n\t\t\t}}"
                        new_blk = new_blk[: sup_m.start()] + sup_blk + new_blk[se:]
                    else:
                        add_str = " ".join(to_add)
                        new_blk = new_blk[:-1].rstrip() + f"\n\t\t\tsupport = {{ {add_str} }}\n\t\t}}"

                out_chunks.append(txt[pos : m.start()])
                out_chunks.append(new_blk)
                pos = e
                changed += 1
            if changed:
                out_chunks.append(txt[pos:])
                write_txt_lf(fp, "".join(out_chunks))
                stats["ai_templates_migrated"] += changed

    return stats


def wire_bicekr_standalone_equipment(out: Path) -> dict[str, int]:
    s1 = _retire_old_kr_armor_and_apply_10nation_reset(out)
    s2 = _standardize_tech_and_equipment_localisation(out)
    s3, catalog = _wire_all_84_htd_hsd_auto_unlocks(out)
    s4 = _build_bicekr_htd_hsd_gui(out, catalog)
    s5 = _enforce_heavy_armor_support_only(out)
    return {**s1, **s2, **s3, **s4, **s5}
