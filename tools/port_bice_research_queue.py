# -*- coding: utf-8 -*-
"""
BICE TEST (12.11.0 / 1851181613) Scripted Research Queue & Research Centres Compiler
for BICE-KR Standalone (Route A).

Ports BICE 12.11's complete scripted research queue UI, research centres, MIO research integration,
idea research modifiers, tech sharing groups, and focus/event `add_tech_bonus` queue cards onto
`BICE-KR_Standalone` while compiling ALL custom technologies (all 180 BICE-KR techs + all KR
custom armor/air/doctrine techs), ALL KR ideas, ALL KR MIOs, and ALL KR focus/event tech bonuses!
"""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

from env_paths import get_repo_root, read_text_safe, resolve_bice_dir, write_txt_lf

DEFAULT_BICE = resolve_bice_dir() or Path(os.environ.get("BICE_DIR", str(get_repo_root().parent / "1851181613")))

# Extra KR custom folders in BICE-KR_Standalone -> (permission_flag, base_template_folder)
KR_CUSTOM_TECH_FOLDERS: dict[str, tuple[str, str]] = {
    "kr096_tank_parts_folder": ("tank_techs_folder", "tank_techs_folder"),
    "kr096_armour_eng_folder": ("armor_folder", "trm_armour_eng_folder"),
    "kr096_armour_fra_folder": ("armor_folder", "trm_armour_fra_folder"),
    "kr355_austrian_armour_folder": ("armor_folder", "trm_armour_minor_cze_folder"),
    "kr355_austrian_air_folder": ("air_techs_folder", "luftwaffe_folder"),
    "kr383_ita_armor_folder": ("armor_folder", "trm_armour_ita_folder"),
    "kr383_sic_armor_folder": ("armor_folder", "trm_armour_ita_folder"),
    "kr383_sri_armor_folder": ("armor_folder", "trm_armour_ita_folder"),
    "kr383_ita_air_folder": ("air_techs_folder", "italyair_folder"),
    "kr383_sic_air_folder": ("air_techs_folder", "italyair_folder"),
    "kr383_sri_air_folder": ("air_techs_folder", "italyair_folder"),
}

# Fallback folder pixel origins (gridbox_x, gridbox_y, wide_dx, wide_dy, small_dx, small_dy)
FOLDER_GRID_DEFAULTS: dict[str, tuple[int, int, int, int, int, int]] = {
    "mtg_navaltechs_folder": (393, 164, -131, 1, -131, 1),
    "tank_techs_folder": (338, 167, -66, -7, -1, -2),
}


def _find_balanced_end(txt: str, open_idx: int) -> int:
    depth = 0
    in_quote = False
    in_comment = False
    for j in range(open_idx, len(txt)):
        c = txt[j]
        if in_comment:
            if c == "\n":
                in_comment = False
            continue
        if c == '"':
            in_quote = not in_quote
        elif not in_quote:
            if c == "#":
                in_comment = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return j + 1
    return len(txt)


def _strip_comments(txt: str) -> str:
    return "\n".join(re.sub(r"#.*", "", line) for line in txt.splitlines())


def _copy_static_bice1211_files(bice: Path, out: Path) -> dict[str, int]:
    stats = {"files_copied": 0, "sprites_merged": 0, "textures_copied": 0, "loc_merged": 0}

    # 1. Core scripted effects, triggers, GUIs, and synchronized dynamic tokens
    direct_copies = [
        "common/scripted_effects/research_gfx_effects.txt",
        "common/scripted_triggers/dedicated_research_triggers.txt",
        "common/scripted_guis/BI_research_tabs_scripted_gui.txt",
        "common/scripted_guis/BI_topbar.txt",
        "common/synchronized_dynamic_tokens/research_gfx.txt",
        "interface/countrytechnologyview.gui",
        "interface/countrytechnologyview.gfx",
        "interface/_BI_misc_scripted_gui.gui",
        "interface/alerts.gui",
        "interface/alerts.gfx",
        "gfx/interface/alerts/global_diplorequest_icons.dds",
    ]
    for rel in direct_copies:
        src = bice / rel
        if src.is_file():
            dst = out / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            stats["files_copied"] += 1

    # 2. dedicated_research_effects.txt (strip WW2 SOV-specific state IDs in BI_special_research_centre_slot_scores
    #    and map vanilla island state categories tiny_island/small_island -> KR zero_island/one_island)
    dre_src = bice / "common/scripted_effects/dedicated_research_effects.txt"
    dre_txt = read_text_safe(dre_src)
    m_sp = re.search(r"(?m)^BI_special_research_centre_slot_scores\s*=\s*\{", dre_txt)
    if m_sp:
        sp_open = dre_txt.index("{", m_sp.start())
        sp_end = _find_balanced_end(dre_txt, sp_open)
        dre_txt = (
            dre_txt[: m_sp.start()]
            + "BI_special_research_centre_slot_scores = {\n\t# KR map uses universal vp/industry scoring\n}"
            + dre_txt[sp_end:]
        )
    dre_txt = dre_txt.replace("has_state_category = tiny_island", "has_state_category = zero_island")
    dre_txt = dre_txt.replace("has_state_category = small_island", "has_state_category = one_island")
    write_txt_lf(out / "common/scripted_effects/dedicated_research_effects.txt", dre_txt)
    stats["files_copied"] += 1

    # 2b. Fix vanilla `has_government = communism` in BI_research_tabs_scripted_gui.txt -> KR socialist ideologies
    brt_path = out / "common/scripted_guis/BI_research_tabs_scripted_gui.txt"
    if brt_path.is_file():
        brt_txt = read_text_safe(brt_path)
        brt_txt = brt_txt.replace(
            "has_government = communism",
            "OR = { has_government = totalist has_government = syndicalist has_government = radical_socialist }",
        )
        write_txt_lf(brt_path, brt_txt)

    # 3. Clean KR-safe generate_research_bonus.txt (no WW2 AST/BEL starting bonuses leaking into KR)
    write_txt_lf(
        out / "common/scripted_effects/generate_research_bonus.txt",
        "# BICE-KR Standalone: no WW2 BICE starting research bonuses\ncreate_starting_research_bonuses = {\n}\n",
    )

    # 4. BI_tab_view.txt: take BICE 12.11 version and wire BOTH KR HTD (Historical Tank Designs) &
    #    KR HSD (Historical Ship Designs) top-right buttons cleanly in the Production view!
    #    IMPORTANT: NEVER expose HSD/HTD buttons to unsupported majors (`major_country = yes`) or fall back to
    #    setting `show_HTD` — `BI_production_view_menu` hides when `show_HTD` is set, permanently hiding the
    #    Production header if `HTD_GUI.txt` won't open!
    btv_txt = read_text_safe(bice / "common/scripted_guis/BI_tab_view.txt")
    m_hsd_c = re.search(r"open_HSD_menu_click\s*=\s*\{", btv_txt)
    if m_hsd_c:
        o = btv_txt.index("{", m_hsd_c.start())
        e = _find_balanced_end(btv_txt, o)
        btv_txt = (
            btv_txt[: m_hsd_c.start()]
            + "open_HSD_menu_click = {\n"
            "\t\t\t\tif = {\n"
            "\t\t\t\t\tlimit = { has_country_flag = show_HTD NOT = { has_country_flag = HED_armor } }\n"
            "\t\t\t\t\tclr_country_flag = show_HTD\n"
            "\t\t\t\t\tadd_to_variable = { ui_HTD = 1 }\n"
            "\t\t\t\t}\n"
            "\t\t\t\telse_if = {\n"
            "\t\t\t\t\tlimit = { tag = GER }\n"
            "\t\t\t\t\tclr_country_flag = HED_armor\n"
            "\t\t\t\t\tclear_array = HED_entry\n"
            "\t\t\t\t\tset_variable = { HTD_target = THIS }\n"
            "\t\t\t\t\tkr118_naval_open = yes\n"
            "\t\t\t\t\tset_country_flag = show_HTD\n"
            "\t\t\t\t\tclr_country_flag = HED_armor\n"
            "\t\t\t\t\tadd_to_variable = { ui_HTD = 1 }\n"
            "\t\t\t\t}\n"
            "\t\t\t\telse_if = {\n"
            "\t\t\t\t\tlimit = { kr760_naval_supported_tag = yes }\n"
            "\t\t\t\t\tclr_country_flag = HED_armor\n"
            "\t\t\t\t\tclear_array = HED_entry\n"
            "\t\t\t\t\tset_variable = { HTD_target = THIS }\n"
            "\t\t\t\t\tkr760_naval_open = yes\n"
            "\t\t\t\t\tset_country_flag = show_HTD\n"
            "\t\t\t\t\tclr_country_flag = HED_armor\n"
            "\t\t\t\t\tadd_to_variable = { ui_HTD = 1 }\n"
            "\t\t\t\t}\n"
            "\t\t\t}"
            + btv_txt[e:]
        )
    m_htd_c = re.search(r"open_HTD_menu_click\s*=\s*\{", btv_txt)
    if m_htd_c:
        o = btv_txt.index("{", m_htd_c.start())
        e = _find_balanced_end(btv_txt, o)
        btv_txt = (
            btv_txt[: m_htd_c.start()]
            + "open_HTD_menu_click = {\n"
            "\t\t\t\tif = {\n"
            "\t\t\t\t\tlimit = { has_country_flag = show_HTD has_country_flag = HED_armor }\n"
            "\t\t\t\t\tclr_country_flag = show_HTD\n"
            "\t\t\t\t\tadd_to_variable = { ui_HTD = 1 }\n"
            "\t\t\t\t}\n"
            "\t\t\t\telse_if = {\n"
            "\t\t\t\t\tlimit = { kr096_htd_available = yes }\n"
            "\t\t\t\t\tset_country_flag = HED_armor\n"
            "\t\t\t\t\tclear_array = HED_entry\n"
            "\t\t\t\t\tset_variable = { HTD_target = THIS }\n"
            "\t\t\t\t\tkr096_htd_open = yes\n"
            "\t\t\t\t\tset_country_flag = show_HTD\n"
            "\t\t\t\t\tset_country_flag = HED_armor\n"
            "\t\t\t\t\tadd_to_variable = { ui_HTD = 1 }\n"
            "\t\t\t\t}\n"
            "\t\t\t}"
            + btv_txt[e:]
        )
    # Match visibility strictly to tags that actually have KR HSD / HTD trees (no dead buttons on unsupported majors!)
    m_hsd_v = re.search(r"open_HSD_menu_visible\s*=\s*\{", btv_txt)
    if m_hsd_v:
        o = btv_txt.index("{", m_hsd_v.start())
        e = _find_balanced_end(btv_txt, o)
        btv_txt = (
            btv_txt[: m_hsd_v.start()]
            + "open_HSD_menu_visible = {\n"
            "\t\t\t\tOR = {\n"
            "\t\t\t\t\ttag = GER\n"
            "\t\t\t\t\tkr760_naval_supported_tag = yes\n"
            "\t\t\t\t}\n"
            "\t\t\t}"
            + btv_txt[e:]
        )
    m_htd_v = re.search(r"open_HTD_menu_visible\s*=\s*\{", btv_txt)
    if m_htd_v:
        o = btv_txt.index("{", m_htd_v.start())
        e = _find_balanced_end(btv_txt, o)
        btv_txt = (
            btv_txt[: m_htd_v.start()]
            + "open_HTD_menu_visible = {\n"
            "\t\t\t\tkr096_htd_available = yes\n"
            "\t\t\t}"
            + btv_txt[e:]
        )
    write_txt_lf(out / "common/scripted_guis/BI_tab_view.txt", btv_txt)
    stats["files_copied"] += 1

    # 4a-2. Restore BICE 12.11 `research_alert_entry_container` in `_BI_dynamic_topbar_scripted_gui.gui`,
    #       keep vanilla alerts packed on Row 1 (y=38) and Row 2 (y=80, offset y=42), and place BICE's
    #       scripted alert bar (`alert_entry_container`) cleanly on Row 3 (y=122) WITHOUT the dummy
    #       grey `overlay_research` placeholder so Row 2 is never emptied or jumped over and Row 3
    #       only appears when real BICE alerts (idle research, energy, food, fuel, MIO) are active!
    tb_p = out / "interface/_BI_dynamic_topbar_scripted_gui.gui"
    b_tb_p = bice / "interface/_BI_dynamic_topbar_scripted_gui.gui"
    if tb_p.is_file() and b_tb_p.is_file():
        tb_txt = read_text_safe(tb_p)
        b_tb_txt = read_text_safe(b_tb_p)
        if "research_alert_entry_container" not in tb_txt:
            rm = re.search(r'containerWindowType\s*=\s*\{\s*name\s*=\s*"research_alert_entry_container"', b_tb_txt)
            if rm:
                ro = b_tb_txt.index("{", rm.start())
                re_end = _find_balanced_end(b_tb_txt, ro)
                rblk = b_tb_txt[rm.start() : re_end]
                last_b = tb_txt.rfind("}")
                tb_txt = tb_txt[:last_b].rstrip() + "\n\t" + rblk + "\n}\n"
        # Strip any dummy grey `overlay_research` placeholder block (and its scripted_gui trigger so error.log stays clean)
        tb_txt = re.sub(
            r'\s*iconType\s*=\s*\{\s*name\s*=\s*"overlay_research"[^}]*\}',
            "",
            tb_txt,
            flags=re.S,
        )
        bi_tb_sg_p = out / "common/scripted_guis/BI_topbar.txt"
        if bi_tb_sg_p.is_file():
            bi_sg_txt = read_text_safe(bi_tb_sg_p)
            m_ov = re.search(r"[ \t]*overlay_research_visible\s*=\s*\{", bi_sg_txt)
            if m_ov:
                ov_end = _find_balanced_end(bi_sg_txt, bi_sg_txt.index("{", m_ov.start()))
                bi_sg_txt = bi_sg_txt[: m_ov.start()] + bi_sg_txt[ov_end:]
                write_txt_lf(bi_tb_sg_p, bi_sg_txt)
        tb_txt = re.sub(
            r'(name\s*=\s*"alert_entry_container"\s*position\s*=\s*\{\s*x\s*=\s*674\s+y\s*=\s*)\d+(\s*\})',
            r"\g<1>122\2",
            tb_txt,
            count=1,
            flags=re.S,
        )
        write_txt_lf(tb_p, tb_txt)
    ag_p = out / "interface/alerts.gui"
    if ag_p.is_file():
        ag_txt = read_text_safe(ag_p)
        ag_txt = re.sub(
            r'(name\s*=\s*"alerticon_endposition"\s*position\s*=\s*\{\s*x\s*=\s*)\d+(\s+y\s*=\s*0\s*\})',
            r"\g<1>315\2",
            ag_txt,
            count=1,
            flags=re.S,
        )
        ag_txt = re.sub(
            r'(name\s*=\s*"alerticon_offset"\s*position\s*=\s*\{\s*x\s*=\s*45\s+y\s*=\s*)\d+(\s*\})',
            r"\g<1>42\2",
            ag_txt,
            count=1,
            flags=re.S,
        )
        write_txt_lf(ag_p, ag_txt)

    # 4b. Repair legacy HTD_GUI.txt window visibility AND internal ship_tab / armor_tab switching & visibility
    #     (guards against nonexistent `HTD_open_window` or stale `major_country` checks if legacy HTD_GUI.txt remains)
    htd_gui_p = out / "common/scripted_guis/HTD_GUI.txt"
    if htd_gui_p.is_file():
        htd_txt = read_text_safe(htd_gui_p)
        # 4b-1. Widen `visible = { ... }` (whitespace-tolerant) so GER & all kr760 HSD tags can open the window
        m_vis = re.search(r"\bvisible\s*=\s*\{", htd_txt)
        if m_vis:
            vo = htd_txt.index("{", m_vis.start())
            ve = _find_balanced_end(htd_txt, vo)
            vblk = htd_txt[m_vis.start() : ve]
            if "kr096_htd_available" in vblk and ("kr760_naval_supported_tag" not in vblk or "tag = GER" not in vblk):
                htd_txt = (
                    htd_txt[: m_vis.start()]
                    + "visible = { OR = { kr096_htd_available = yes tag = GER kr760_naval_supported_tag = yes } has_country_flag = show_HTD }"
                    + htd_txt[ve:]
                )
        # 4b-2. Fix `ship_tab_click` if it calls nonexistent `HTD_open_window` or lacks GER/kr760 dispatch
        m_stc = re.search(r"\bship_tab_click\s*=\s*\{", htd_txt)
        if m_stc:
            so = htd_txt.index("{", m_stc.start())
            se = _find_balanced_end(htd_txt, so)
            sblk = htd_txt[m_stc.start() : se]
            if "HTD_open_window" in sblk or "kr760_naval_open" not in sblk or "kr118_naval_open" not in sblk:
                htd_txt = (
                    htd_txt[: m_stc.start()]
                    + "ship_tab_click = {\n"
                    "\t\t\t\tif = {\n"
                    "\t\t\t\t\tlimit = { tag = GER }\n"
                    "\t\t\t\t\tclr_country_flag = HED_armor\n"
                    "\t\t\t\t\tclear_array = HED_entry\n"
                    "\t\t\t\t\tset_variable = { HTD_target = THIS }\n"
                    "\t\t\t\t\tkr118_naval_open = yes\n"
                    "\t\t\t\t\tset_country_flag = show_HTD\n"
                    "\t\t\t\t\tclr_country_flag = HED_armor\n"
                    "\t\t\t\t\tadd_to_variable = { ui_HTD = 1 }\n"
                    "\t\t\t\t}\n"
                    "\t\t\t\telse_if = {\n"
                    "\t\t\t\t\tlimit = { kr760_naval_supported_tag = yes }\n"
                    "\t\t\t\t\tclr_country_flag = HED_armor\n"
                    "\t\t\t\t\tclear_array = HED_entry\n"
                    "\t\t\t\t\tset_variable = { HTD_target = THIS }\n"
                    "\t\t\t\t\tkr760_naval_open = yes\n"
                    "\t\t\t\t\tset_country_flag = show_HTD\n"
                    "\t\t\t\t\tclr_country_flag = HED_armor\n"
                    "\t\t\t\t\tadd_to_variable = { ui_HTD = 1 }\n"
                    "\t\t\t\t}\n"
                    "\t\t\t}"
                    + htd_txt[se:]
                )
        # 4b-3. Fix `armor_tab_click` if it calls nonexistent `HTD_open_window` or lacks kr096 guard
        m_atc = re.search(r"\barmor_tab_click\s*=\s*\{", htd_txt)
        if m_atc:
            ao = htd_txt.index("{", m_atc.start())
            ae = _find_balanced_end(htd_txt, ao)
            ablk = htd_txt[m_atc.start() : ae]
            if "HTD_open_window" in ablk or "kr096_htd_open" not in ablk:
                htd_txt = (
                    htd_txt[: m_atc.start()]
                    + "armor_tab_click = {\n"
                    "\t\t\t\tif = {\n"
                    "\t\t\t\t\tlimit = { kr096_htd_available = yes }\n"
                    "\t\t\t\t\tset_country_flag = HED_armor\n"
                    "\t\t\t\t\tclear_array = HED_entry\n"
                    "\t\t\t\t\tset_variable = { HTD_target = THIS }\n"
                    "\t\t\t\t\tkr096_htd_open = yes\n"
                    "\t\t\t\t\tset_country_flag = show_HTD\n"
                    "\t\t\t\t\tset_country_flag = HED_armor\n"
                    "\t\t\t\t\tadd_to_variable = { ui_HTD = 1 }\n"
                    "\t\t\t\t}\n"
                    "\t\t\t}"
                    + htd_txt[ae:]
                )
        # 4b-4. Fix `ship_tab_visible`: replace generic `major_country = yes` with KR HSD tags (preserving HTD_page side-effect!)
        m_stv = re.search(r"\bship_tab_visible\s*=\s*\{", htd_txt)
        if m_stv:
            vo = htd_txt.index("{", m_stv.start())
            ve = _find_balanced_end(htd_txt, vo)
            vblk = htd_txt[m_stv.start() : ve]
            if "major_country = yes" in vblk and "kr760_naval_supported_tag" not in vblk:
                vblk_new = vblk.replace(
                    "major_country = yes",
                    "OR = { tag = GER kr760_naval_supported_tag = yes }",
                )
                htd_txt = htd_txt[: m_stv.start()] + vblk_new + htd_txt[ve:]
        # 4b-5. Hide `armor_tab` on HSD-only nations (e.g. JAP/SRD) that have no kr096 tank tree
        if "armor_tab_visible" not in htd_txt:
            m_trig = re.search(r"\btriggers\s*=\s*\{", htd_txt)
            if m_trig:
                ins = m_trig.end()
                htd_txt = (
                    htd_txt[:ins]
                    + "\n\t\t\tarmor_tab_visible = {\n\t\t\t\tkr096_htd_available = yes\n\t\t\t}"
                    + htd_txt[ins:]
                )
        write_txt_lf(htd_gui_p, htd_txt)

    # 4c. Patch interface/countrytechtreeview.gui for BICE 12.11 layout:
    #     - Inject @TECH_X_OFFSET = 500 & shift all tech folder containers right by 500px so the left
    #       512px BI_research_queue_container no longer overlaps the tech tree!
    #     - Remove all 15 legacy BICE 12.4 `*_overlay_folder_tab` buttons (which drew permanent red X circles).
    ctv_p = out / "interface/countrytechtreeview.gui"
    if ctv_p.is_file():
        ctv = read_text_safe(ctv_p)
        if "@TECH_X_OFFSET" not in ctv:
            ctv = re.sub(
                r"(guiTypes\s*=\s*\{)",
                r"\1\n\t@TECH_X_OFFSET = 500",
                ctv,
                count=1,
            )
        ctv = re.sub(
            r"position\s*=\s*\{\s*x\s*=\s*0\s+y\s*=\s*47\s*\}",
            "position = { x=@TECH_X_OFFSET y=47 }",
            ctv,
        )
        # Strip every buttonType whose name ends with `_overlay_folder_tab`
        out_parts: list[str] = []
        pos = 0
        for m in re.finditer(r"buttonType\s*=\s*\{", ctv):
            o = ctv.index("{", m.start())
            e = _find_balanced_end(ctv, o)
            blk = ctv[m.start() : e]
            if re.search(r'name\s*=\s*"[A-Za-z0-9_]+_overlay_folder_tab"', blk):
                out_parts.append(ctv[pos : m.start()])
                pos = e
        out_parts.append(ctv[pos:])
        write_txt_lf(ctv_p, "".join(out_parts))

    # 4d. Remove all 15 legacy BICE 12.4 `*_overlay_folder` blocks from common/technology_tags/00_technology.txt
    tt_p = out / "common/technology_tags/00_technology.txt"
    if tt_p.is_file():
        tt = read_text_safe(tt_p)
        out_parts = []
        pos = 0
        for m in re.finditer(r"(?m)^\s*[A-Za-z0-9_]+_overlay_folder\s*=\s*\{", tt):
            o = tt.index("{", m.start())
            e = _find_balanced_end(tt, o)
            out_parts.append(tt[pos : m.start()])
            pos = e
        out_parts.append(tt[pos:])
        write_txt_lf(tt_p, "".join(out_parts))

    # 4e. Update KR_tank_ui_096.txt scripted GUI & legacy tech triggers from BICE 12.4
    #     `selected_research_slot_state` to BICE 12.11's `has_country_flag` / `research_slot_selected`
    kr096_gui_p = out / "common/scripted_guis/KR_tank_ui_096.txt"
    if kr096_gui_p.is_file():
        write_txt_lf(
            kr096_gui_p,
            "scripted_gui = {\n"
            "\tkr096_rights_ENG = { context_type = player_context window_name = \"BI_tech_prevent\" parent_window_name = \"kr096_armour_eng_folder\" visible = { NOT = { has_country_flag = armor_folder } } }\n"
            "\tkr096_rights_FRA = { context_type = player_context window_name = \"BI_tech_prevent\" parent_window_name = \"kr096_armour_fra_folder\" visible = { NOT = { has_country_flag = armor_folder } } }\n"
            "\tkr096_rights_shared = { context_type = player_context window_name = \"BI_tech_prevent\" parent_window_name = \"kr096_tank_parts_folder\" visible = { NOT = { has_country_flag = tank_techs_folder } } }\n"
            "}\n",
        )
    for tf in (out / "common/technologies").glob("*.txt"):
        t_txt = read_text_safe(tf)
        if "selected_research_slot_state" in t_txt:
            write_txt_lf(tf, t_txt.replace("selected_research_slot_state", "research_slot_selected"))

    # 5. Remove legacy BICE 12.4 scripted_triggers/dedicated_research_effects.txt and update KR_research_rights_385.txt
    legacy_trig = out / "common/scripted_triggers/dedicated_research_effects.txt"
    if legacy_trig.is_file():
        legacy_trig.unlink()
    kr385_trig = out / "common/scripted_triggers/KR_research_rights_385.txt"
    if kr385_trig.is_file():
        write_txt_lf(
            kr385_trig,
            "# Updated for BICE 12.11 country_flag research rights model\n"
            "kr385_slot_allows_armor = { OR = { is_ai = yes has_country_flag = armor_folder has_country_flag = tank_techs_folder } }\n"
            "kr385_slot_allows_air = { OR = { is_ai = yes has_country_flag = air_techs_folder has_country_flag = air_techs_folder_army has_country_flag = air_techs_folder_navy } }\n",
        )

    # 6. Modifier definitions required by dedicated_research_effects.txt & BICE 12.11 UI
    write_txt_lf(
        out / "common/modifier_definitions/zz_bice1211_research_modifiers.txt",
        "research_breakthrough_gain = {\n\tcolor_type = good\n\tvalue_type = percentage\n\tprecision = 0\n\tcategory = country\n}\n"
        "research_starting_days = {\n\tcolor_type = good\n\tvalue_type = number\n\tprecision = 0\n\tcategory = country\n\tpostfix = days\n}\n"
        "ahead_of_time_penalty = {\n\tcolor_type = bad\n\tvalue_type = percentage\n\tprecision = 0\n\tcategory = country\n}\n"
        "research_speed_per_year = {\n\tcolor_type = good\n\tvalue_type = percentage\n\tprecision = 2\n\tcategory = country\n}\n"
        "license_research_speed_factor = {\n\tcolor_type = good\n\tvalue_type = percentage\n\tprecision = 0\n\tcategory = country\n}\n"
        "min_coal_export = {\n\tcolor_type = neutral\n\tvalue_type = percentage\n\tprecision = 0\n\tcategory = country\n}\n"
        "own_capitulation_compliance = {\n\tcolor_type = bad\n\tvalue_type = percentage\n\tprecision = 0\n\tcategory = country\n}\n",
    )

    # 6b. Union BICE 12.11 synchronized dynamic tokens into out/common/synchronized_dynamic_tokens/tokens.txt
    #     (ensures no_research_bonus, no_aot_bonus, alert_empty_research, ahead_of_time_penalty, etc. resolve cleanly)
    bice_tok_p = bice / "common/synchronized_dynamic_tokens/tokens.txt"
    out_tok_p = out / "common/synchronized_dynamic_tokens/tokens.txt"
    if bice_tok_p.is_file() and out_tok_p.is_file():
        out_tok_lines = read_text_safe(out_tok_p).splitlines()
        out_tok_set = {l.strip() for l in out_tok_lines if l.strip() and not l.strip().startswith("#")}
        extra_toks: list[str] = []
        for l in read_text_safe(bice_tok_p).splitlines():
            s = l.strip()
            if s and not s.startswith("#") and s not in out_tok_set:
                extra_toks.append(s)
                out_tok_set.add(s)
        for req_tok in ("no_research_bonus", "no_aot_bonus", "alert_empty_research", "ahead_of_time_penalty", "all"):
            if req_tok not in out_tok_set:
                extra_toks.append(req_tok)
                out_tok_set.add(req_tok)
        if extra_toks:
            write_txt_lf(
                out_tok_p,
                "\n".join(out_tok_lines).rstrip()
                + "\n\n# Merged from BICE 12.11 synchronized_dynamic_tokens/tokens.txt\n"
                + "\n".join(extra_toks)
                + "\n",
            )

    # 7. Ensure alert_empty_research exists in alerts_scripted_effects.txt
    al_path = out / "common/scripted_effects/alerts_scripted_effects.txt"
    if al_path.is_file():
        al_txt = read_text_safe(al_path)
        if "alert_empty_research =" not in al_txt:
            al_txt = (
                al_txt.rstrip()
                + "\n\nalert_empty_research = {\n"
                "\tif = {\n\t\tlimit = {\n\t\t\tall_of_scopes = {\n\t\t\t\tarray = research_slots\n"
                "\t\t\t\tif = {\n\t\t\t\t\tlimit = { NOT = { has_variable = current_research@ROOT } }\n"
                "\t\t\t\t\tadd_to_temp_variable = { research_slots_unused = 1 }\n\t\t\t\t}\n\t\t\t}\n\t\t}\n\t}\n"
                "\tcustom_effect_tooltip = alert_empty_research_desc\n}\n"
            )
            write_txt_lf(al_path, al_txt)

    # 8. Merge ONLY genuinely missing defined_text blocks from BICE 12.11 00_scripted_localisation.txt.
    #    Scan ALL `out/common/scripted_localisation/*.txt` (not just 00_scripted_localisation.txt!) so
    #    `zz_bice1211_research_loc.txt` NEVER duplicates or hijacks KR HSD/HTD scripted loc (`GetHEDWindow`,
    #    `GetHDTTechIcon`, `GetHSDPrerequisite`, etc.) defined in custom KR_* files!
    def _extract_dt(path: Path) -> dict[str, str]:
        if not path.is_file():
            return {}
        t = read_text_safe(path)
        res: dict[str, str] = {}
        for m in re.finditer(r"(?m)^[ \t]*defined_text\s*=\s*\{", t):
            o = t.index("{", m.start())
            e = _find_balanced_end(t, o)
            blk = t[m.start() : e]
            clean_blk = _strip_comments(blk)
            nm = re.search(r"\bname\s*=\s*([A-Za-z0-9_]+)", clean_blk)
            clean_q = re.sub(r'"[^"]*"', '""', clean_blk)
            if nm and clean_q.count("{") == clean_q.count("}") and clean_q.count("{") > 0:
                res[nm.group(1)] = blk
        return res

    dt_bice = _extract_dt(bice / "common/scripted_localisation/00_scripted_localisation.txt")
    dt_out: dict[str, str] = {}
    sl_dir = out / "common/scripted_localisation"
    if sl_dir.is_dir():
        for sp in sorted(sl_dir.glob("*.txt")):
            if sp.name == "zz_bice1211_research_loc.txt":
                continue
            dt_out.update(_extract_dt(sp))
    new_dts = [dt_bice[k] for k in sorted(set(dt_bice) - set(dt_out))]
    if new_dts:
        write_txt_lf(
            out / "common/scripted_localisation/zz_bice1211_research_loc.txt",
            "# BICE 12.11 Scripted Localisation for Research Queue & Alerts\n" + "\n\n".join(new_dts) + "\n",
        )

    # 9. Merge missing UI sprites + textures from BICE 12.11 into interface/zz_bice1211_research.gfx
    b_sprites: dict[str, str] = {}
    for gp in (bice / "interface").rglob("*.gfx"):
        gt = read_text_safe(gp)
        for m in re.finditer(r"(?m)^[ \t]*(?:frameAnimatedSpriteType|spriteType|SpriteType|progressbartype|corneredTileSpriteType|textSpriteType)\s*=\s*\{", gt):
            o = gt.index("{", m.start())
            e = _find_balanced_end(gt, o)
            blk = gt[m.start() : e]
            clean_blk = _strip_comments(blk)
            nm = re.search(r'name\s*=\s*"([^"]+)"', clean_blk)
            if nm and clean_blk.count("{") == clean_blk.count("}"):
                b_sprites[nm.group(1)] = blk

    o_sprites: set[str] = set()
    for gp in (out / "interface").rglob("*.gfx"):
        if gp.name == "zz_bice1211_research.gfx":
            continue
        o_sprites.update(re.findall(r'name\s*=\s*"([^"]+)"', read_text_safe(gp)))

    ref_sprites: set[str] = set()
    for rel in (
        "interface/_BI_misc_scripted_gui.gui",
        "interface/_BI_historical_tank_scripted_gui.gui",
        "interface/countrytechnologyview.gui",
        "common/scripted_localisation/zz_bice1211_research_loc.txt",
        "common/scripted_effects/dedicated_research_effects.txt",
        "common/scripted_effects/research_gfx_effects.txt",
        "common/scripted_guis/BI_tab_view.txt",
        "common/scripted_guis/HTD_GUI.txt",
        "common/scripted_guis/BI_research_tabs_scripted_gui.txt",
    ):
        p = out / rel
        if p.is_file():
            ref_sprites.update(re.findall(r'"(GFX_[A-Za-z0-9_]+)"', read_text_safe(p)))
            ref_sprites.update(re.findall(r"\b(GFX_[A-Za-z0-9_]+)\b", read_text_safe(p)))
    # Also scan BICE 12.11's BI_research_scripted_gui.txt, countrytechtreeview.gfx, and BI_texticons.gfx
    for b_rel in (
        "common/scripted_guis/BI_research_scripted_gui.txt",
        "interface/countrytechtreeview.gfx",
        "interface/BI_texticons.gfx",
        "interface/texticons.gfx",
    ):
        bp = bice / b_rel
        if bp.is_file():
            ref_sprites.update(re.findall(r'"(GFX_[A-Za-z0-9_]+)"', read_text_safe(bp)))
            ref_sprites.update(re.findall(r"\b(GFX_[A-Za-z0-9_]+)\b", read_text_safe(bp)))
    ref_sprites.update({
        "GFX_alert_empty",
        "GFX_alert_empty_research",
        "GFX_research_line_active_bg",
        "GFX_research_line_inactive_bg",
        "GFX_research_aot_texticon",
        "GFX_research_old_texticon",
        "GFX_idea_entry_bg_4_highlight",
    })

    # Also copy all new research/techtree .dds textures from BICE 12.11
    tex_dirs = [
        "gfx/interface/alerts/alert_empty.dds",
        "gfx/interface/alerts/alert_empty_research.dds",
        "gfx/interface/empty_research_slot_glow.dds",
        "gfx/interface/research_aot_icon.dds",
        "gfx/interface/research_line_active_bg.dds",
        "gfx/interface/research_line_active_highlight.dds",
        "gfx/interface/research_line_inactive_bg.dds",
        "gfx/interface/research_line_lost_bg.dds",
        "gfx/interface/research_old_icon.dds",
        "gfx/interface/military_industrial_organization/research_line_mio_bg.dds",
        "gfx/interface/technology_view/research_line_bg_v4.dds",
    ]
    for trel in tex_dirs:
        src_t = bice / trel
        if src_t.is_file():
            dst_t = out / trel
            dst_t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_t, dst_t)
            stats["textures_copied"] += 1

    # Copy BICE 12.11 research-queue textures (`BI/*.dds`, `queue_line*.dds`, `*_overlay.dds`, `research_time_bg.dds`),
    # and fill ONLY missing files in `gfx/interface/techtree/` so existing KR HSD/HTD status strips are never clobbered!
    research_queue_overwrite = {"queue_line.dds", "queue_line_long.dds", "research_time_bg.dds"}
    for sub_t in ("gfx/interface/techtree", "gfx/interface/techtree/BI"):
        src_d = bice / sub_t
        if src_d.is_dir():
            dst_d = out / sub_t
            dst_d.mkdir(parents=True, exist_ok=True)
            for fp in src_d.glob("*.dds"):
                dst_fp = dst_d / fp.name
                force_ov = (
                    sub_t.endswith("/BI")
                    or fp.name in research_queue_overwrite
                    or fp.name.endswith("_overlay.dds")
                )
                if force_ov or not dst_fp.is_file():
                    shutil.copy2(fp, dst_fp)
                    stats["textures_copied"] += 1

    missing_sp_blocks: list[str] = []
    for sp_name in sorted((ref_sprites & set(b_sprites)) - o_sprites):
        blk = b_sprites[sp_name]
        missing_sp_blocks.append(blk)
        # Copy any referenced texturefile from BICE 12.11 if missing in out
        for tm in re.finditer(r'(?:texturefile|textureFile1|textureFile2)\s*=\s*"([^"]+)"', blk, re.I):
            trel = tm.group(1).replace("\\", "/")
            src_t = bice / trel
            dst_t = out / trel
            if src_t.is_file() and not dst_t.is_file():
                dst_t.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_t, dst_t)
                stats["textures_copied"] += 1

    if missing_sp_blocks:
        write_txt_lf(
            out / "interface/zz_bice1211_research.gfx",
            "spriteTypes = {\n" + "\n".join("\t" + b.replace("\n", "\n\t") for b in missing_sp_blocks) + "\n}\n",
        )
        stats["sprites_merged"] = len(missing_sp_blocks)

    # 10. Merge new localisation keys from BICE 12.11 research/alert/misc English YMLs (+ Chinese UI translations)
    existing_en: set[str] = set()
    for yp in (out / "localisation/english").rglob("*.yml"):
        if yp.name == "zz_bice1211_research_l_english.yml":
            continue
        existing_en.update(re.findall(r"^\s*([A-Za-z0-9_.\-]+):\d*", read_text_safe(yp), re.M))

    new_loc: dict[str, str] = {}
    for yname in (
        "BI_scripted_gui_l_english.yml",
        "research_l_english.yml",
        "research_categories_l_english.yml",
        "BI_alerts_l_english.yml",
        "BI_misc_l_english.yml",
        "BI_decisions_l_english.yml",
    ):
        yp = bice / "localisation/english" / yname
        if not yp.is_file():
            continue
        for line in read_text_safe(yp).splitlines():
            m = re.match(r'^\s*([A-Za-z0-9_.\-]+):\d*\s*"(.*)"\s*(?:#.*)?$', line)
            if m and m.group(1) not in existing_en:
                new_loc[m.group(1)] = m.group(2)

    zh_overrides = {
        "alert_empty_research_desc": "§Y有空闲的科研槽！§!\\n当前有 §Y[?research_slots_unused]§! 个科研槽处于空闲状态，点击科研界面安排研究或加入队列。",
        "TECH_QUEUE_TITLE": "科研槽",
        "TECH_RESEARCH_SPEED": "[?modifier@research_speed_factor|+=%0]",
        "TECH_RESEARCH_SPEED_TOOLTIP": "£research_speed_texticon  §Y科研速度§!\\n影响研究各项科技所需的时间。",
        "TECH_AHEAD_OF_TIME_SPEED": "[?modifier@ahead_of_time_penalty|-=%0]",
        "TECH_AHEAD_OF_TIME_SPEED_TOOLTIP": "£research_aot_texticon  §Y超前研究惩罚§!\\n影响提前研究未来年份科技时的时间惩罚。",
        "TECH_RESEARCH_SPEED_PER_YEAR": "[?modifier@research_speed_per_year|=+%2]",
        "TECH_RESEARCH_SPEED_PER_YEAR_TOOLTIP": "§Y£research_old_texticon  落后科技每年追赶加成§!\\n研究早于当前年份的旧科技时每年获得的额外科研速度加成。",
        "TECH_SLOT_INACTIVE_TOOLTIP": "§G点击§!选择此 §Y科研槽§!\\n£GFX_tab ：切换到下一个科研槽",
        "TECH_SLOT_TIME_LEFT": "剩余 §Y[GetResearchDaysRemaining]§! 天",
        "TECH_SLOT_IN_QUEUE": "此 §Y科研槽§! 队列中共有 [?research_queue@ROOT^num|Y0] 项待研究科技",
        "TECH_SLOT_RIGHT_TOOLTIP": "§Y[?v.GetTokenLocalizedKey]§!\\n专精领域科研速度：[?speed|%+=]",
        "TECH_SLOT_EXPAND_TOOLTIP": "§G点击§!展开或折叠该科研队列\\n§GShift+点击§!展开或折叠所有科研队列",
        "TECH_SLOT_RESEARCH_SPEED_TITLE": "£research_speed_texticon §Y总科研速度：[?t|%0+=]§!",
        "TECH_SLOT_RESEARCH_SPEED_BONUS": "      - 科研加速卡：[?tech_bonus|%0+=]",
        "TECH_SLOT_RESEARCH_SPEED_MODIFIER": "      - 国家与理念修正：[?research_modifiers|%0+=]",
        "TECH_SLOT_RESEARCH_SPEED_SPECIFIC": "      - 研究中心加成：[?research_slot_speed@ROOT|%0+=]",
        "TECH_SLOT_RESEARCH_SPEED_FOLDER": "      - 专精领域加成：[?folder_speed|=+%1]",
        "TECH_SLOT_RESEARCH_SPEED_LOST": "      - 研究中心沦陷惩罚：[?research_slot_lost_speed@ROOT|%0+=]",
        "TECH_SLOT_RESEARCH_SPEED_LICENSE": "      - 生产许可加成：[?ROOT.license_bonus@var:tech|%0+=]",
        "TECH_SLOT_RESEARCH_SPEED_SHARING": "      - 阵营科技共享：[?ROOT.research_sharing_bonus@var:tech|%0+=] §L（上限：50%）§!",
        "TECH_SLOT_RESEARCH_SPEED_XP": "      - 军事经验加速：[?ROOT.tech_xp_bonus@var:tech|%0+=]",
        "TECH_SLOT_RESEARCH_SPEED_MIO": "      - 军工组织（[?current_research_MIO@ROOT.GetTokenLocalizedKey]）：[?mio_bonus|%0+=]",
        "TECH_SLOT_RESEARCH_SPEED_YEAR": "      - 落后科技追赶：[?research_year_bonus|%0+] §L（上限：[?max_bonus|%0]）§!",
        "RESEARCH_SETTINGS": "§Y科研队列设置§!",
        "RESEARCH_QUEUE_NOTIFICATION": "启用后，科技研发完成时弹出提示通知",
        "RESEARCH_QUEUE_SKIP_UNAVAILABLE": "启用后，队列中暂不可研发的科技将被自动跳过",
        "RESEARCH_QUEUE_OVERLAY": "启用后，点击整个科技图标即可直接加入队列",
        "HSD_UI_OPEN_TT": "§Y点击§!查看§Y史实海军设计（HSD）§!",
        "HTD_UI_OPEN_TT": "§Y点击§!查看§Y史实装甲设计（HTD）§!",
    }

    en_lines = ["l_english:\n"] + [f' {k}:0 "{v}"\n' for k, v in sorted(new_loc.items())]
    zh_lines = ["l_simp_chinese:\n"] + [f' {k}:0 "{zh_overrides.get(k, v)}"\n' for k, v in sorted(new_loc.items())]
    (out / "localisation/english/zz_bice1211_research_l_english.yml").write_bytes(b"\xef\xbb\xbf" + "".join(en_lines).encode("utf-8"))
    (out / "localisation/simp_chinese/zz_bice1211_research_l_simp_chinese.yml").write_bytes(b"\xef\xbb\xbf" + "".join(zh_lines).encode("utf-8"))
    stats["loc_merged"] = len(new_loc)

    return stats


def _parse_gui_folder_grids(out: Path) -> dict[str, tuple[int, int, int, int, int, int]]:
    """Read exact gridbox and wide/small item offsets for every folder from countrytechtreeview.gui."""
    gui_txt = read_text_safe(out / "interface/countrytechtreeview.gui")
    grids: dict[str, tuple[int, int, int, int, int, int]] = dict(FOLDER_GRID_DEFAULTS)

    # Extract gridbox position inside each folder containerWindowType
    folder_grid_pos: dict[str, tuple[int, int]] = {}
    for m in re.finditer(r'containerWindowType\s*=\s*\{\s*name\s*=\s*"([A-Za-z0-9_]+_folder)"', gui_txt):
        fname = m.group(1)
        o = gui_txt.index("{", m.start())
        e = _find_balanced_end(gui_txt, o)
        blk = gui_txt[m.start() : e]
        gm = re.search(r"gridboxtype\s*=\s*\{([^}]*\{[^}]*\}[^}]*)\}", blk, re.S)
        if gm:
            pm = re.search(r"position\s*=\s*\{\s*x\s*=\s*(-?\d+)\s+y\s*=\s*(-?\d+)", gm.group(1))
            if pm:
                folder_grid_pos[fname] = (int(pm.group(1)), int(pm.group(2)))

    # Extract item offset from techtree_<folder>_item
    for fname, (gx, gy) in folder_grid_pos.items():
        wide_dx, wide_dy = -66, -7
        small_dx, small_dy = -1, -2
        im = re.search(rf'name\s*=\s*"techtree_{re.escape(fname)}_item"', gui_txt)
        if im:
            seg = gui_txt[im.start() : im.start() + 300]
            pm = re.search(r"position\s*=\s*\{\s*x\s*=\s*(-?\d+)\s+y\s*=\s*(-?\d+)", seg)
            if pm:
                wide_dx, wide_dy = int(pm.group(1)), int(pm.group(2))
        sm = re.search(rf'name\s*=\s*"techtree_{re.escape(fname)}_small_item"', gui_txt)
        if sm:
            seg = gui_txt[sm.start() : sm.start() + 300]
            pm = re.search(r"position\s*=\s*\{\s*x\s*=\s*(-?\d+)\s+y\s*=\s*(-?\d+)", seg)
            if pm:
                small_dx, small_dy = int(pm.group(1)), int(pm.group(2))
        grids[fname] = (gx, gy, wide_dx, wide_dy, small_dx, small_dy)

    return grids


def _calibrate_bice1211_folder_offsets(bice: Path) -> dict[tuple[str, bool], tuple[int, int]]:
    """
    Calibrate exact (base_x, base_y) pixel offsets where `tech_x = base_x + 70*x` and `tech_y = base_y + 70*y`
    directly from BICE 12.11's own `_BI_research_array_generation.txt` + `common/technologies/*.txt`.
    """
    b_arr = read_text_safe(bice / "history/units/_BI_research_array_generation.txt")
    arr_x = {m.group(1): int(m.group(2)) for m in re.finditer(r"global\.tech_x@([A-Za-z0-9_]+)\s*=\s*(-?\d+)", b_arr)}
    arr_y = {m.group(1): int(m.group(2)) for m in re.finditer(r"global\.tech_y@([A-Za-z0-9_]+)\s*=\s*(-?\d+)", b_arr)}

    counts: dict[tuple[str, bool], dict[tuple[int, int], int]] = {}
    for tf in sorted((bice / "common/technologies").glob("*.txt")):
        raw = _strip_comments(read_text_safe(tf))
        at_v = {m.group(1): float(m.group(2)) for m in re.finditer(r"^\s*(@[A-Za-z0-9_]+)\s*=\s*(-?[0-9.]+)", raw, re.M)}
        for m in re.finditer(r"(?m)^\t([A-Za-z0-9_]+)\s*=\s*\{", raw):
            tid = m.group(1)
            if tid not in arr_x or tid not in arr_y:
                continue
            bo = raw.index("{", m.start())
            be = _find_balanced_end(raw, bo)
            blk = raw[m.start() : be]
            fm = re.search(
                r"folder\s*=\s*\{\s*name\s*=\s*([A-Za-z0-9_]+)\s+position\s*=\s*\{\s*x\s*=\s*(@?[A-Za-z0-9_.-]+)\s+y\s*=\s*(@?[A-Za-z0-9_.-]+)",
                blk,
                re.S,
            )
            if not fm:
                continue
            fld = fm.group(1)
            xv = at_v.get(fm.group(2)) if fm.group(2).startswith("@") else float(fm.group(2))
            yv = at_v.get(fm.group(3)) if fm.group(3).startswith("@") else float(fm.group(3))
            if xv is None or yv is None:
                continue
            is_small = bool(re.search(r"force_use_small_tech_layout\s*=\s*yes", blk))
            ox = int(round(arr_x[tid] - 70.0 * xv))
            oy = int(round(arr_y[tid] - 70.0 * yv))
            bucket = counts.setdefault((fld, is_small), {})
            bucket[(ox, oy)] = bucket.get((ox, oy), 0) + 1

    offsets: dict[tuple[str, bool], tuple[int, int]] = {}
    for key, bucket in counts.items():
        offsets[key] = max(bucket.items(), key=lambda kv: kv[1])[0]
    return offsets


def _compile_research_array_generation(bice: Path, out: Path) -> tuple[int, dict[str, list[str]]]:
    """
    Start from BICE 12.11's `_BI_research_array_generation.txt`, RECOMPUTE pixel-exact
    `global.tech_x` & `global.tech_y` for 100% of visible technologies in `out/common/technologies/*.txt`
    (fixing all BICE 12.4 vs 12.11 layout drifts like T-70/T-80!), append all BICE-KR & KR custom
    technologies, and emit `common/synchronized_dynamic_tokens/zz_bicekr_research_tokens.txt`
    so Multiplayer runs with ZERO dynamic-token OOS warnings!
    """
    rag_txt = read_text_safe(bice / "history/units/_BI_research_array_generation.txt")
    existing_techs: set[str] = set(re.findall(r"global\.tech_cost@([A-Za-z0-9_]+)\s*=", rag_txt))
    existing_in_folder: set[tuple[str, str]] = set(
        re.findall(r"add_to_array\s*=\s*\{\s*global\.([A-Za-z0-9_]+)\s*=\s*token:([A-Za-z0-9_]+)\s*\}", rag_txt)
    )
    bice_sync_tokens: set[str] = set()
    for tp in (out / "common/synchronized_dynamic_tokens").glob("*.txt"):
        if tp.name in {"zz_bicekr_research_tokens.txt", "zz_bicekr_script_tokens.txt"}:
            continue
        bice_sync_tokens.update(re.findall(r"\b([A-Za-z0-9_]+)\b", _strip_comments(read_text_safe(tp))))

    offsets = _calibrate_bice1211_folder_offsets(bice)
    eq_to_techs: dict[str, list[str]] = {}
    coord_overrides: dict[str, tuple[int, int]] = {}
    append_lines: list[str] = []
    extra_tokens: set[str] = set()
    added = 0

    for tf in sorted((out / "common/technologies").glob("*.txt")):
        raw = _strip_comments(read_text_safe(tf))
        at_vars: dict[str, float] = {
            m.group(1): float(m.group(2))
            for m in re.finditer(r"^\s*(@[A-Za-z0-9_]+)\s*=\s*(-?[0-9.]+)", raw, re.M)
        }
        tm = re.search(r"\btechnologies\s*=\s*\{", raw)
        if not tm:
            continue
        t_open = raw.index("{", tm.start())
        t_end = _find_balanced_end(raw, t_open)
        body = raw[t_open + 1 : t_end - 1]

        pos = 0
        id_pat = re.compile(r"(?m)^\s*([A-Za-z0-9_]+)\s*=\s*\{")
        while True:
            m = id_pat.search(body, pos)
            if not m:
                break
            tid = m.group(1)
            bo = body.index("{", m.start())
            be = _find_balanced_end(body, bo)
            blk = body[m.start() : be]
            pos = be
            if tid.startswith("@"):
                continue

            ee_m = re.search(r"enable_equipments\s*=\s*\{([^}]*)\}", blk)
            unlocks = ee_m.group(1).split() if ee_m else []
            for eq in unlocks:
                eq_to_techs.setdefault(eq, []).append(tid)

            if re.search(r"\ballow\s*=\s*\{\s*always\s*=\s*no\s*\}", blk):
                continue

            fms = list(
                re.finditer(
                    r"folder\s*=\s*\{\s*name\s*=\s*([A-Za-z0-9_]+)\s+position\s*=\s*\{\s*x\s*=\s*(@?[A-Za-z0-9_.-]+)\s+y\s*=\s*(@?[A-Za-z0-9_.-]+)",
                    blk,
                    re.S,
                )
            )
            if not fms:
                continue

            is_small = bool(re.search(r"force_use_small_tech_layout\s*=\s*yes", blk))
            rc_m = re.search(r"\bresearch_cost\s*=\s*([0-9.]+)", blk)
            rc = float(rc_m.group(1)) if rc_m else 1.0
            days = int(round(rc * 90.0)) if rc < 20.0 else int(round(rc))
            yr_m = re.search(r"\bstart_year\s*=\s*(\d+)", blk)
            yr = int(yr_m.group(1)) if yr_m else 1936
            cats_m = re.search(r"\bcategories\s*=\s*\{([^}]*)\}", blk)
            cats = cats_m.group(1).split() if cats_m else []
            leads = re.findall(r"\bleads_to_tech\s*=\s*([A-Za-z0-9_]+)", blk)

            for fm in fms:
                fld, xs, ys = fm.group(1), fm.group(2), fm.group(3)
                x_val = at_vars.get(xs) if xs.startswith("@") else float(xs)
                y_val = at_vars.get(ys) if ys.startswith("@") else float(ys)
                if x_val is None or y_val is None:
                    continue
                if (fld, is_small) in offsets:
                    ox, oy = offsets[(fld, is_small)]
                elif (fld, False) in offsets:
                    wx, wy = offsets[(fld, False)]
                    ox, oy = (wx - 65, wy - 5) if is_small else (wx, wy)
                else:
                    ox, oy = (262, 160) if is_small else (327, 165)
                tx = int(round(ox + 70.0 * x_val))
                ty = int(round(oy + 70.0 * y_val))
                coord_overrides[tid] = (tx, ty)

                if (fld, tid) not in existing_in_folder:
                    append_lines.append(f"\tadd_to_array = {{ global.{fld} = token:{tid} }}")
                    existing_in_folder.add((fld, tid))
                if tid not in existing_techs:
                    existing_techs.add(tid)
                    extra_tokens.add(tid)
                    append_lines.append(f"\tset_variable = {{ global.tech_x@{tid} = {tx} }}")
                    append_lines.append(f"\tset_variable = {{ global.tech_y@{tid} = {ty} }}")
                    append_lines.append(f"\tset_variable = {{ global.tech_cost@{tid} = {days} }}")
                    append_lines.append(f"\tset_variable = {{ global.tech_date@{tid} = {yr} }}")
                    for c in cats:
                        append_lines.append(f"\tadd_to_array = {{ global.tech_categories@{tid} = token:{c} }}")
                    for eq in unlocks:
                        append_lines.append(f"\tadd_to_array = {{ global.tech_unlocks@{tid} = token:{eq} }}")
                    for lt in leads:
                        append_lines.append(f"\tadd_to_array = {{ global.tech_dependents@{tid} = token:{lt} }}")
                    added += 1

    # Rewrite ALL existing BICE techs' tech_x / tech_y in rag_txt to match Standalone's ACTUAL tech file positions!
    def _rep_xy(m: re.Match[str]) -> str:
        axis, tid = m.group(1), m.group(2)
        if tid in coord_overrides:
            val = coord_overrides[tid][0] if axis == "x" else coord_overrides[tid][1]
            return f"global.tech_{axis}@{tid} = {val}"
        return m.group(0)

    rag_txt = re.sub(r"global\.tech_(x|y)@([A-Za-z0-9_]+)\s*=\s*-?\d+", _rep_xy, rag_txt)

    extra_block = "\ninstant_effect = {\n\t# BICE-KR & KR custom technologies compiled for BICE 12.11 Research Queue\n" + "\n".join(append_lines) + "\n}\n"
    dst = out / "history/units/_BI_research_array_generation.txt"
    dst.parent.mkdir(parents=True, exist_ok=True)
    write_txt_lf(dst, rag_txt.rstrip() + "\n" + extra_block)

    # Register all new tech tokens as synchronized dynamic tokens (prevents MP OOS warnings!)
    new_sync = sorted(extra_tokens - bice_sync_tokens)
    tok_txt = "".join(f"{t}\n" for t in new_sync)
    write_txt_lf(out / "common/synchronized_dynamic_tokens/zz_bicekr_research_tokens.txt", tok_txt)

    return added, eq_to_techs


def _compile_research_scripted_gui(bice: Path, out: Path) -> int:
    """Copy BICE 12.11 BI_research_scripted_gui.txt and append cloned queue blocks for all 11 KR custom folders."""
    gui_txt = read_text_safe(bice / "common/scripted_guis/BI_research_scripted_gui.txt")
    # Extract template blocks by folder name
    templates: dict[str, str] = {}
    for _, tmpl_folder in set(KR_CUSTOM_TECH_FOLDERS.values()):
        m = re.search(rf"(?m)^\tBI_tech_queue_{re.escape(tmpl_folder)}\s*=\s*\{{", gui_txt)
        if m:
            o = gui_txt.index("{", m.start())
            e = _find_balanced_end(gui_txt, o)
            templates[tmpl_folder] = gui_txt[m.start() : e]

    extra_blocks: list[str] = []
    for kr_folder, (perm_flag, tmpl_folder) in sorted(KR_CUSTOM_TECH_FOLDERS.items()):
        tmpl = templates.get(tmpl_folder)
        if not tmpl:
            continue
        blk = tmpl.replace(f"BI_tech_queue_{tmpl_folder}", f"BI_tech_queue_{kr_folder}")
        blk = blk.replace(f'parent_window_name = "{tmpl_folder}"', f'parent_window_name = "{kr_folder}"')
        blk = blk.replace(f"global.{tmpl_folder}", f"global.{kr_folder}")
        extra_blocks.append(blk)

    last_brace = gui_txt.rfind("}")
    merged = gui_txt[:last_brace].rstrip() + "\n\n" + "\n\n".join(extra_blocks) + "\n}\n"
    write_txt_lf(out / "common/scripted_guis/BI_research_scripted_gui.txt", merged)
    return len(extra_blocks)


def _compile_idea_research_modifiers(out: Path) -> tuple[int, int]:
    """Generate common/scripted_effects/generated_initialize_idea_research_modifiers.txt from ALL Standalone ideas."""
    idea_bonuses: dict[str, list[tuple[str, float]]] = {}
    all_cats: set[str] = set()

    for ip in sorted((out / "common/ideas").glob("*.txt")):
        txt = _strip_comments(read_text_safe(ip))
        # Walk every category block inside `ideas = { ... }` (country, industrial_concern, theorist, etc.)
        im = re.search(r"\bideas\s*=\s*\{", txt)
        if not im:
            continue
        io = txt.index("{", im.start())
        ie = _find_balanced_end(txt, io)
        inner = txt[io + 1 : ie - 1]
        pos = 0
        sec_pat = re.compile(r"(?m)^\s*([A-Za-z0-9_]+)\s*=\s*\{")
        while True:
            sm = sec_pat.search(inner, pos)
            if not sm:
                break
            so = inner.index("{", sm.start())
            se = _find_balanced_end(inner, so)
            sec_body = inner[so + 1 : se - 1]
            pos = se
            ipos = 0
            while True:
                m = sec_pat.search(sec_body, ipos)
                if not m:
                    break
                iid = m.group(1)
                bo = sec_body.index("{", m.start())
                be = _find_balanced_end(sec_body, bo)
                blk = sec_body[m.start() : be]
                ipos = be
                if iid in (
                    "law",
                    "use_list_view",
                    "designer",
                    "research_bonus",
                    "modifier",
                    "targeted_modifier",
                    "equipment_bonus",
                    "rule",
                    "allowed",
                    "available",
                    "cancel",
                    "on_add",
                    "on_remove",
                    "ai_will_do",
                ):
                    continue
                rbm = re.search(r"\bresearch_bonus\s*=\s*\{([^}]*)\}", blk, re.S)
                if not rbm:
                    continue
                pairs: list[tuple[str, float]] = []
                for km in re.finditer(r"([A-Za-z0-9_]+)\s*=\s*(-?[0-9.]+)", rbm.group(1)):
                    cat, val = km.group(1), float(km.group(2))
                    if val != 0.0:
                        pairs.append((cat, val))
                        all_cats.add(cat)
                if pairs and iid not in idea_bonuses:
                    idea_bonuses[iid] = pairs

    lines = ["# Auto-compiled by port_bice_research_queue.py for BICE-KR Standalone\n", "initialize_idea_research_modifiers = {\n"]
    for cat in sorted(all_cats):
        lines.append(f"\tclear_variable = research_modifier@{cat}\n")
    for iid in sorted(idea_bonuses):
        lines.append(f"\tif = {{\n\t\tlimit = {{ has_idea = {iid} }}\n")
        for cat, val in idea_bonuses[iid]:
            lines.append(f"\t\tadd_to_variable = {{ research_modifier@{cat} = {val:g} }}\n")
        lines.append("\t}\n")
    lines.append("}\n")
    write_txt_lf(out / "common/scripted_effects/generated_initialize_idea_research_modifiers.txt", "".join(lines))
    return len(idea_bonuses), len(all_cats)


def _compile_research_mios(out: Path, eq_to_techs: dict[str, list[str]]) -> tuple[int, int]:
    """Generate common/scripted_effects/generated_initialize_research_mios.txt from ALL Standalone MIOs."""
    # Parse equipment_groups -> set of equipments/archetypes
    eq_groups: dict[str, set[str]] = {}
    eg_dir = out / "common/equipment_groups"
    if eg_dir.is_dir():
        for p in sorted(eg_dir.glob("*.txt")):
            t = _strip_comments(read_text_safe(p))
            for m in re.finditer(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", t):
                o = t.index("{", m.start())
                e = _find_balanced_end(t, o)
                blk = t[m.start() : e]
                em = re.search(r"equipment_type\s*=\s*\{([^}]*)\}", blk, re.S)
                if em:
                    eq_groups[m.group(1)] = set(em.group(1).split())

    # Map archetype -> child equipment ids
    arch_to_eqs: dict[str, set[str]] = {}
    for p in (out / "common/units/equipment").glob("*.txt"):
        t = _strip_comments(read_text_safe(p))
        for m in re.finditer(r"(?m)^\t([A-Za-z0-9_]+)\s*=\s*\{", t):
            eid = m.group(1)
            o = t.index("{", m.start())
            e = _find_balanced_end(t, o)
            blk = t[m.start() : e]
            arch_to_eqs.setdefault(eid, set()).add(eid)
            # Infantry and mobile tank MIOs use the native armor category,
            # not a named equipment group. Expand it through its archetypes.
            if re.search(r"(?m)^\s*is_archetype\s*=\s*yes\b", blk) and re.search(r"(?m)^\s*type\s*=\s*armor\b", blk):
                eq_groups.setdefault("armor", set()).add(eid)
            am = re.search(r"\barchetype\s*=\s*([A-Za-z0-9_]+)", blk)
            if am:
                arch_to_eqs.setdefault(am.group(1), set()).add(eid)

    # Parse all MIO definitions (both base templates and concrete organizations)
    mio_defs: dict[str, tuple[str | None, list[str]]] = {}
    mio_dir = out / "common/military_industrial_organization/organizations"
    if mio_dir.is_dir():
        for p in sorted(mio_dir.glob("*.txt")):
            t = _strip_comments(read_text_safe(p))
            pos = 0
            pat = re.compile(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{")
            while True:
                m = pat.search(t, pos)
                if not m:
                    break
                mid = m.group(1)
                o = t.index("{", m.start())
                e = _find_balanced_end(t, o)
                blk = t[m.start() : e]
                pos = e
                inc_m = re.search(r"\binclude\s*=\s*([A-Za-z0-9_]+)", blk)
                parent = inc_m.group(1) if inc_m else None
                eqm = re.search(r"\bequipment_type\s*=\s*\{([^}]*)\}", blk, re.S)
                eq_toks = eqm.group(1).split() if eqm else []
                mio_defs[mid] = (parent, eq_toks)

    def _resolve_eq_toks(mid: str, depth: int = 0) -> list[str]:
        if depth > 6 or mid not in mio_defs:
            return []
        parent, toks = mio_defs[mid]
        if toks:
            return toks
        return _resolve_eq_toks(parent, depth + 1) if parent else []

    tech_sets: dict[tuple[str, ...], str] = {}
    mio_to_set: dict[str, str] = {}
    for mid in sorted(mio_defs):
        # Skip abstract template MIOs (typically end with _template or no allowed)
        if mid.endswith("_template") or mid.startswith("generic_"):
            continue
        raw_toks = _resolve_eq_toks(mid)
        if not raw_toks:
            continue
        expanded_eqs: set[str] = set()
        for tok in raw_toks:
            if tok in eq_groups:
                for sub in eq_groups[tok]:
                    expanded_eqs.add(sub)
                    expanded_eqs.update(arch_to_eqs.get(sub, ()))
            else:
                expanded_eqs.add(tok)
                expanded_eqs.update(arch_to_eqs.get(tok, ()))
        matched_techs: set[str] = set()
        for eq in expanded_eqs:
            matched_techs.update(eq_to_techs.get(eq, ()))
        if not matched_techs:
            continue
        key = tuple(sorted(matched_techs))
        if key not in tech_sets:
            tech_sets[key] = f"register_research_mio_set_{len(tech_sets) + 1:03d}"
        mio_to_set[mid] = tech_sets[key]

    lines = [
        "# Auto-compiled by port_bice_research_queue.py for BICE-KR Standalone\n",
        "initialize_research_mios = {\n",
        "\tif = {\n\t\tlimit = { NOT = { has_country_flag = mio_initialized } }\n\t\tset_country_flag = mio_initialized\n",
    ]
    for mid, set_fn in sorted(mio_to_set.items()):
        lines.append(
            f"\t\tif = {{\n\t\t\tlimit = {{ has_military_industrial_organization = {mid} }}\n"
            f"\t\t\tset_temp_variable = {{ mio = token:{mid} }}\n"
            f"\t\t\t{set_fn} = yes\n"
            f"\t\t\tmio:{mid} = {{ set_variable = {{ mio_token = token:{mid} }} }}\n"
            f"\t\t}}\n"
        )
    lines.append("\t}\n}\n\n")
    for key, set_fn in sorted(tech_sets.items(), key=lambda kv: kv[1]):
        lines.append(f"{set_fn} = {{\n")
        for tid in key:
            lines.append(f"\tadd_to_array = {{ research_mios@{tid} = var:mio }}\n")
        lines.append("}\n")

    write_txt_lf(out / "common/scripted_effects/generated_initialize_research_mios.txt", "".join(lines))
    return len(mio_to_set), len(tech_sets)


def _compile_tech_sharing_groups(out: Path) -> int:
    """Generate common/scripted_effects/generated_update_technology_sharing_group.txt for ALL Standalone sharing groups."""
    groups: list[str] = []
    ts_dir = out / "common/technology_sharing"
    if ts_dir.is_dir():
        for p in sorted(ts_dir.glob("*.txt")):
            t = _strip_comments(read_text_safe(p))
            for m in re.finditer(r"technology_sharing_group\s*=\s*\{", t):
                o = t.index("{", m.start())
                e = _find_balanced_end(t, o)
                blk = t[m.start() : e]
                im = re.search(r"\bid\s*=\s*([A-Za-z0-9_]+)", blk)
                if im and im.group(1) not in groups:
                    groups.append(im.group(1))

    lines = ["# Auto-compiled by port_bice_research_queue.py\n", "update_technology_sharing_group = {\n"]
    for gid in sorted(groups):
        lines.append(
            f"\tif = {{\n\t\tlimit = {{ is_in_tech_sharing_group = {gid} }}\n"
            f"\t\tif = {{ limit = {{ NOT = {{ is_in_array = {{ global.tech_sharing_group@{gid} = THIS }} }} }} add_to_array = {{ global.tech_sharing_group@{gid} = THIS }} }}\n"
            f"\t\tif = {{ limit = {{ NOT = {{ is_in_array = {{ tech_sharing_groups = token:{gid} }} }} }} add_to_array = {{ tech_sharing_groups = token:{gid} }} }}\n"
            f"\t}}\n\telse = {{\n"
            f"\t\tif = {{ limit = {{ is_in_array = {{ global.tech_sharing_group@{gid} = THIS }} }} remove_from_array = {{ global.tech_sharing_group@{gid} = THIS }} }}\n"
            f"\t\tif = {{ limit = {{ is_in_array = {{ tech_sharing_groups = token:{gid} }} }} remove_from_array = {{ tech_sharing_groups = token:{gid} }} }}\n"
            f"\t}}\n"
        )
    lines.append("}\n")
    write_txt_lf(out / "common/scripted_effects/generated_update_technology_sharing_group.txt", "".join(lines))
    return len(groups)


def _wrap_add_tech_bonuses(bice: Path, out: Path) -> tuple[int, int, int]:
    """
    Wrap every active `add_tech_bonus = { ... }` in Standalone focuses, events, decisions, and
    scripted_effects so AI continues using native engine bonuses while Players receive BICE 12.11
    scripted research queue bonus cards! Emits all bonus name tokens into
    `common/synchronized_dynamic_tokens/research_bonus.txt`.
    """
    bonus_tokens: set[str] = set()
    bice_tok_path = bice / "common/synchronized_dynamic_tokens/research_bonus.txt"
    if bice_tok_path.is_file():
        for ln in read_text_safe(bice_tok_path).splitlines():
            s = ln.strip()
            if s and not s.startswith("#"):
                bonus_tokens.add(s)

    files_patched = 0
    bonuses_wrapped = 0
    skip_files = {"dedicated_research_effects.txt", "generate_research_bonus.txt"}

    scan_dirs = [
        out / "common/national_focus",
        out / "events",
        out / "common/decisions",
        out / "common/scripted_effects",
    ]
    pat = re.compile(r"\badd_tech_bonus\s*=\s*\{")

    for d in scan_dirs:
        if not d.is_dir():
            continue
        for fp in sorted(d.glob("*.txt")):
            if fp.name in skip_files:
                continue
            txt = read_text_safe(fp)
            if "add_tech_bonus" not in txt or "add_new_tech_bonus" in txt:
                continue

            pieces: list[str] = []
            pos = 0
            hits = 0
            while True:
                m = pat.search(txt, pos)
                if not m:
                    pieces.append(txt[pos:])
                    break
                # Skip commented lines
                ls = txt.rfind("\n", 0, m.start()) + 1
                prefix_on_line = txt[ls : m.start()]
                if "#" in prefix_on_line:
                    pieces.append(txt[pos : m.end()])
                    pos = m.end()
                    continue
                # Skip if already immediately inside effect_tooltip = { ... }
                if re.search(r"effect_tooltip\s*=\s*\{\s*$", txt[max(0, m.start() - 40) : m.start()]):
                    pieces.append(txt[pos : m.end()])
                    pos = m.end()
                    continue

                o = txt.index("{", m.start())
                e = _find_balanced_end(txt, o)
                blk = txt[m.start() : e]
                inner = _strip_comments(txt[o + 1 : e - 1])

                nm = re.search(r'\bname\s*=\s*"?([A-Za-z0-9_]+)"?', inner)
                bname = nm.group(1) if nm else "tech_bonus"
                bm = re.search(r"\bbonus\s*=\s*([0-9.]+)", inner)
                bval = float(bm.group(1)) if bm else 0.0
                am = re.search(r"\bahead_reduction\s*=\s*([0-9.]+)", inner)
                aot = float(am.group(1)) if am else 0.0
                um = re.search(r"\buses\s*=\s*(\d+)", inner)
                uses = int(um.group(1)) if um else 1
                cats = re.findall(r"\bcategory\s*=\s*([A-Za-z0-9_]+)", inner)
                techs = re.findall(r"\btechnology\s*=\s*([A-Za-z0-9_]+)", inner)

                if not cats and not techs:
                    pieces.append(txt[pos:e])
                    pos = e
                    continue

                bonus_tokens.add(bname)
                reg_parts = [
                    "add_new_tech_bonus = yes",
                    f"set_variable = {{ research_bonus_name@var:b = token:{bname} }}",
                ]
                if bval > 0:
                    reg_parts.append(f"set_variable = {{ research_bonus_amount@var:b = {bval:g} }}")
                if aot > 0:
                    reg_parts.append(f"set_variable = {{ research_bonus_aot@var:b = {aot:g} }}")
                reg_parts.append(f"set_variable = {{ research_bonus_uses@var:b = {uses} }}")
                for c in cats:
                    reg_parts.append(f"add_to_array = {{ research_bonus_categories@var:b = token:{c} }}")
                for t in techs:
                    reg_parts.append(f"add_to_array = {{ research_bonus_technologies@var:b = token:{t} }}")
                reg_parts.append("register_research_bonus = yes")

                replacement = (
                    f"effect_tooltip = {{ {blk} }} "
                    f"hidden_effect = {{ if = {{ limit = {{ is_ai = yes }} {blk} }} "
                    f"else = {{ {' '.join(reg_parts)} }} }}"
                )
                pieces.append(txt[pos : m.start()])
                pieces.append(replacement)
                pos = e
                hits += 1

            if hits:
                write_txt_lf(fp, "".join(pieces))
                files_patched += 1
                bonuses_wrapped += hits

    tok_dst = out / "common/synchronized_dynamic_tokens/research_bonus.txt"
    tok_dst.parent.mkdir(parents=True, exist_ok=True)
    write_txt_lf(
        tok_dst,
        "# Auto-compiled research bonus tokens for BICE-KR Standalone\n"
        + "\n".join(sorted(bonus_tokens))
        + "\n",
    )
    return files_patched, bonuses_wrapped, len(bonus_tokens)


def _emit_on_actions(out: Path) -> None:
    oa = """# BICE 12.11 Scripted Research Queue & Research Centres On-Actions (BICE-KR Standalone)
on_actions = {
	on_startup = {
		effect = {
			set_variable = {
				global.year_and_ratio = {
					value = global.year
					add = {
						value = global.num_days
						subtract = {
							value = 365
							multiply = global.year
						}
						divide = 365
					}
				}
			}
			random_country = {
				load_oob = _BI_research_array_generation
			}
			every_country = {
				limit = { exists = yes }
				if = {
					limit = { NOT = { has_country_flag = placed_research_centre } }
					country_event = EAI_M.8000
				}
				if = {
					limit = { NOT = { is_in_array = { alerts = token:alert_empty_research } } }
					add_to_array = { alerts = token:alert_empty_research }
				}
				research_on_startup = yes
				for_each_scope_loop = {
					array = research_slots
					if = {
						limit = {
							NOT = { state = 273 }
							NOT = { state = 514 }
							check_variable = { research_rights@PREV^num = 0 }
						}
						kr730_grant_all_folders_on_state_for_PREV = yes
					}
				}
				initialize_idea_research_modifiers = yes
				initialize_research_mios = yes
				update_mio_research_availability = yes
				update_technology_sharing_group = yes
			}
		}
	}
	on_daily = {
		effect = {
			if = {
				limit = { NOT = { check_variable = { global.bice1211_research_day = global.num_days } } }
				set_variable = { global.bice1211_research_day = global.num_days }
				set_variable = {
					global.year_and_ratio = {
						value = global.year
						add = {
							value = global.num_days
							subtract = {
								value = 365
								multiply = global.year
							}
							divide = 365
						}
					}
				}
			}
			if = {
				limit = { is_ai = no }
				update_research_restriction = yes
				update_technology_research = yes
			}
		}
	}
	on_weekly = {
		effect = {
			if = {
				limit = { NOT = { has_country_flag = initialized_research } }
				research_on_startup = yes
			}
			initialize_research_mios = yes
			update_technology_sharing_group = yes
			update_mio_research_availability = yes
			if = {
				limit = { is_ai = no }
				initialize_idea_research_modifiers = yes
				update_technology_research_speed_modifiers_weekly = yes
			}
			else = {
				update_research_centre_construction = yes
				update_research_centre_placement = yes
			}
		}
	}
}
"""
    write_txt_lf(out / "common/on_actions/zz_bice1211_research_on_actions.txt", oa)


def port_bice1211_research_queue(out: Path, bice_dir: Path | None = None) -> dict[str, int]:
    bice = resolve_bice_dir(bice_dir) or DEFAULT_BICE
    if not bice.is_dir():
        raise FileNotFoundError(f"BICE TEST (1851181613) directory not found: {bice}")

    s1 = _copy_static_bice1211_files(bice, out)
    extra_techs, eq_to_techs = _compile_research_array_generation(bice, out)
    extra_gui_folders = _compile_research_scripted_gui(bice, out)
    n_ideas, n_idea_cats = _compile_idea_research_modifiers(out)
    n_mios, n_mio_sets = _compile_research_mios(out, eq_to_techs)
    n_sharing = _compile_tech_sharing_groups(out)
    bf_files, bf_count, bf_tokens = _wrap_add_tech_bonuses(bice, out)
    _emit_on_actions(out)

    return {
        **s1,
        "extra_techs_compiled": extra_techs,
        "extra_gui_folders": extra_gui_folders,
        "ideas_compiled": n_ideas,
        "idea_cats": n_idea_cats,
        "mios_compiled": n_mios,
        "mio_sets": n_mio_sets,
        "sharing_groups": n_sharing,
        "bonus_files_wrapped": bf_files,
        "bonuses_wrapped": bf_count,
        "bonus_tokens": bf_tokens,
    }


if __name__ == "__main__":
    import sys
    out_arg = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("BICEKR_STANDALONE_OUT", str(get_repo_root().parent / "BICE-KR_Standalone")))
    res = port_bice1211_research_queue(out_arg)
    print("BICE 12.11 Research Queue Port Summary:", res)
