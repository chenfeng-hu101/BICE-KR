# -*- coding: utf-8 -*-
"""
Wire ALL BICE-KR Reset Equipment (180+ techs, 228 zero-tungsten basic ammo modules,
44 HTD tank presets, 40 HSD ship presets) cleanly into BICE-KR_Standalone (Route A):

  1. Remap ENG, FRA, AUS, and ITA/SRI/SIC BICE-KR armor & basic-ammo tech trees into
     the custom KR armor folders that those nations actually see in Standalone
     (`kr096_armour_eng_folder`, `kr096_armour_fra_folder`, `kr096_tank_parts_folder`,
     `kr355_austrian_armour_folder`, `kr383_ita/sri/sic_armor_folder`) at strictly
     verified non-overlapping coordinates with matching BICE 12.11 grid origins.
  2. Patch `KR_tank_modules_092.txt` so KR ENG & FRA tank guns accept our zero-tungsten
     APCBC/APHE basic ammunition modules.
  3. Inject `on_research_complete = { <bicekr_htd/hsd_effect> = yes }` onto ALL 84
     BICE-KR chassis & hull techs AND emit an O(1) weekly/startup sync effect
     (`zz_bicekr_sync_htd_hsd.txt`) so BOTH players using BICE 12.11's scripted research
     queue (`set_technology`) AND AI automatically receive all 84 historical designs!
"""

from __future__ import annotations

import re
from pathlib import Path

from env_paths import read_text_safe, write_txt_lf


def _find_balanced_end(txt: str, open_idx: int) -> int:
    depth = 0
    in_quote = False
    for j in range(open_idx, len(txt)):
        c = txt[j]
        if c == '"':
            in_quote = not in_quote
        elif not in_quote:
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return j + 1
    return len(txt)


def _shift_folder_positions(txt: str, old_folder: str, new_folders: list[str], dx: int, dy: int = 0) -> tuple[str, int]:
    """Replace `folder = { name = old_folder position = { x = X y = Y } }` with one or more shifted folder blocks."""
    pat = re.compile(
        rf"folder\s*=\s*\{{\s*name\s*=\s*{re.escape(old_folder)}\s+position\s*=\s*\{{\s*x\s*=\s*(-?[0-9.]+)\s+y\s*=\s*(-?[0-9.]+)\s*\}}\s*\}}",
        re.S,
    )
    count = 0

    def _repl(m: re.Match[str]) -> str:
        nonlocal count
        count += 1
        x = int(round(float(m.group(1)))) + dx
        y = int(round(float(m.group(2)))) + dy
        blocks = [
            f"folder = {{\n\t\t\tname = {nf}\n\t\t\tposition = {{ x = {x} y = {y} }}\n\t\t}}"
            for nf in new_folders
        ]
        return "\n\t\t".join(blocks)

    return pat.sub(_repl, txt), count


def _remap_standalone_armor_and_ammo_folders(out: Path) -> dict[str, int]:
    stats = {"armor_techs_remapped": 0, "ammo_techs_wired": 0, "kr92_guns_patched": 0}
    tdir = out / "common/technologies"

    # 1. ENG -> kr096_armour_eng_folder (existing max x=36; ENG techs at x=40..44 -> dx=0; also include GBR!)
    p_eng = tdir / "bicekr_armor_ENG.txt"
    if p_eng.is_file():
        txt = read_text_safe(p_eng)
        txt = txt.replace(
            "OR = { original_tag = ENG original_tag = GBP }",
            "OR = { original_tag = ENG original_tag = GBP original_tag = GBR }",
        )
        txt, n = _shift_folder_positions(txt, "trm_armour_eng_folder", ["kr096_armour_eng_folder"], dx=0)
        write_txt_lf(p_eng, txt)
        stats["armor_techs_remapped"] += n

    # 2. FRA -> kr096_armour_fra_folder (existing max x=40; FRA techs at x=31..35 -> dx=+13 => x=44..48)
    p_fra = tdir / "bicekr_armor_FRA.txt"
    if p_fra.is_file():
        txt = read_text_safe(p_fra)
        txt, n = _shift_folder_positions(txt, "trm_armour_fra_folder", ["kr096_armour_fra_folder"], dx=13)
        write_txt_lf(p_fra, txt)
        stats["armor_techs_remapped"] += n

    # 3. AUS -> kr355_austrian_armour_folder (existing max x=58; AUS techs at x=13..17 -> dx=+49 => x=62..66)
    p_aus = tdir / "bicekr_armor_AUS.txt"
    if p_aus.is_file():
        txt = read_text_safe(p_aus)
        txt, n = _shift_folder_positions(txt, "trm_armour_minor_cze_folder", ["kr355_austrian_armour_folder"], dx=49)
        write_txt_lf(p_aus, txt)
        stats["armor_techs_remapped"] += n

    # 4. ITA/SRI/SIC/VNC/PAP/SRD/LOM -> ALL 4 Italian folders share identical (190, 172) grid origin!
    #    Max existing x across all 4 Italian folders is 55 (kr383_sri_armor_folder), so dx=+32 => x=59..63 is 0-overlap in ALL 4!
    p_ita = tdir / "bicekr_armor_ITA.txt"
    if p_ita.is_file():
        txt = read_text_safe(p_ita)
        txt, n = _shift_folder_positions(
            txt,
            "trm_armour_ita_folder",
            ["trm_armour_ita_folder", "kr383_ita_armor_folder", "kr383_sri_armor_folder", "kr383_sic_armor_folder"],
            dx=32,
        )
        write_txt_lf(p_ita, txt)
        stats["armor_techs_remapped"] += n

    # 5. Basic zero-tungsten ammo techs (`bicekr_ammo_basic.txt`):
    #    - Add kr355_austrian_armour_folder (x=70) to CZE/AUS ammo techs (same grid origin 190,172)
    #    - Add kr383_ita/sri/sic_armor_folder (x=67) to ITA ammo techs (same grid origin 190,172)
    #    - Add kr096_tank_parts_folder (x=32) to GEN ammo techs (same grid origin 200,172)
    #    - Clone pixel-exact companion ammo techs for ENG (`kr096_armour_eng_folder` at x=48) &
    #      FRA (`kr096_armour_fra_folder` at x=52) because trm_armour_eng/fra use grid origin (1480,700)
    #      whereas kr096_armour_eng/fra use (200,172)!
    p_ammo = tdir / "bicekr_ammo_basic.txt"
    if p_ammo.is_file():
        txt = read_text_safe(p_ammo)

        def _extract_tech_block(src: str, tid: str) -> tuple[int, int, str] | None:
            m = re.search(rf"(?m)^\t{re.escape(tid)}\s*=\s*\{{", src)
            if not m:
                return None
            o = src.index("{", m.start())
            e = _find_balanced_end(src, o)
            return m.start(), e, src[m.start() : e]

        # 5a. Update CZE/AUS, ITA, GEN basic ammo techs in place (shared identical grid origin!)
        for tid, old_f, new_fs, nx, ny in [
            ("tech_bicekr_ammo_cze_basic_apcbc", "trm_armour_minor_cze_folder", ["trm_armour_minor_cze_folder", "kr355_austrian_armour_folder"], 70, 0),
            ("tech_bicekr_ammo_cze_basic_aphe", "trm_armour_minor_cze_folder", ["trm_armour_minor_cze_folder", "kr355_austrian_armour_folder"], 70, 2),
            ("tech_bicekr_ammo_ita_basic_apcbc", "trm_armour_ita_folder", ["trm_armour_ita_folder", "kr383_ita_armor_folder", "kr383_sri_armor_folder", "kr383_sic_armor_folder"], 67, 0),
            ("tech_bicekr_ammo_ita_basic_aphe", "trm_armour_ita_folder", ["trm_armour_ita_folder", "kr383_ita_armor_folder", "kr383_sri_armor_folder", "kr383_sic_armor_folder"], 67, 2),
            ("tech_bicekr_ammo_gen_basic_apcbc", "tank_techs_folder", ["tank_techs_folder", "kr096_tank_parts_folder"], 32, 0),
            ("tech_bicekr_ammo_gen_basic_aphe", "tank_techs_folder", ["tank_techs_folder", "kr096_tank_parts_folder"], 32, 2),
        ]:
            hit = _extract_tech_block(txt, tid)
            if not hit:
                continue
            s, e, blk = hit
            fblocks = "\n\t\t".join(
                f"folder = {{\n\t\t\tname = {nf}\n\t\t\tposition = {{ x = {nx} y = {ny} }}\n\t\t}}"
                for nf in new_fs
            )
            new_blk, n = re.subn(
                rf"folder\s*=\s*\{{\s*name\s*=\s*{re.escape(old_f)}\s+position\s*=\s*\{{[^}}]*\}}\s*\}}",
                fblocks,
                blk,
                count=1,
                flags=re.S,
            )
            if n:
                txt = txt[:s] + new_blk + txt[e:]
                stats["ammo_techs_wired"] += 1

        # 5b. Clone ENG & FRA ammo techs into kr096_armour_eng_folder (x=48) & kr096_armour_fra_folder (x=52)
        cloned_blocks: list[str] = []
        clone_specs = [
            (
                "tech_bicekr_ammo_eng_basic_apcbc",
                "tech_bicekr_ammo_kr096_eng_basic_apcbc",
                "tech_bicekr_ammo_eng_basic_aphe",
                "tech_bicekr_ammo_kr096_eng_basic_aphe",
                "OR = { original_tag = ENG original_tag = GBP original_tag = GBR }",
                "trm_armour_eng_folder",
                "kr096_armour_eng_folder",
                48,
                0,
            ),
            (
                "tech_bicekr_ammo_eng_basic_aphe",
                "tech_bicekr_ammo_kr096_eng_basic_aphe",
                None,
                None,
                "OR = { original_tag = ENG original_tag = GBP original_tag = GBR }",
                "trm_armour_eng_folder",
                "kr096_armour_eng_folder",
                48,
                2,
            ),
            (
                "tech_bicekr_ammo_fra_basic_apcbc",
                "tech_bicekr_ammo_kr096_fra_basic_apcbc",
                "tech_bicekr_ammo_fra_basic_aphe",
                "tech_bicekr_ammo_kr096_fra_basic_aphe",
                "original_tag = FRA",
                "trm_armour_fra_folder",
                "kr096_armour_fra_folder",
                52,
                0,
            ),
            (
                "tech_bicekr_ammo_fra_basic_aphe",
                "tech_bicekr_ammo_kr096_fra_basic_aphe",
                None,
                None,
                "original_tag = FRA",
                "trm_armour_fra_folder",
                "kr096_armour_fra_folder",
                52,
                2,
            ),
        ]
        for src_id, dst_id, old_lead, new_lead, allow_expr, old_f, new_f, nx, ny in clone_specs:
            if f"\t{dst_id} = {{" in txt:
                continue
            hit = _extract_tech_block(txt, src_id)
            if not hit:
                continue
            _, _, blk = hit
            cblk = blk.replace(f"\t{src_id} = {{", f"\t{dst_id} = {{", 1)
            if old_lead and new_lead:
                cblk = cblk.replace(f"leads_to_tech = {old_lead}", f"leads_to_tech = {new_lead}")
            ab_m = re.search(r"allow_branch\s*=\s*\{", cblk)
            if ab_m:
                ab_o = cblk.index("{", ab_m.start())
                ab_e = _find_balanced_end(cblk, ab_o)
                cblk = cblk[: ab_m.start()] + f"allow_branch = {{\n\t\t\t{allow_expr}\n\t\t}}" + cblk[ab_e:]
            cblk = re.sub(
                rf"folder\s*=\s*\{{\s*name\s*=\s*{re.escape(old_f)}\s+position\s*=\s*\{{[^}}]*\}}\s*\}}",
                f"folder = {{\n\t\t\tname = {new_f}\n\t\t\tposition = {{ x = {nx} y = {ny} }}\n\t\t}}",
                cblk,
                count=1,
                flags=re.S,
            )
            cloned_blocks.append(cblk)
            stats["ammo_techs_wired"] += 1

        if cloned_blocks:
            last_brace = txt.rfind("}")
            txt = txt[:last_brace].rstrip() + "\n\n" + "\n\n".join(cloned_blocks) + "\n}\n"
        write_txt_lf(p_ammo, txt)

        # Add localisation + GFX aliases for the 4 cloned ENG/FRA kr096 ammo techs
        en_ammo = (
            'l_english:\n'
            ' tech_bicekr_ammo_kr096_eng_basic_apcbc:0 "Basic British Tank APCBC Shells"\n'
            ' tech_bicekr_ammo_kr096_eng_basic_apcbc_desc:0 "Standard zero-tungsten capped armour-piercing shells for British tank guns."\n'
            ' tech_bicekr_ammo_kr096_eng_basic_aphe:0 "Basic British Tank APHE Shells"\n'
            ' tech_bicekr_ammo_kr096_eng_basic_aphe_desc:0 "Standard armour-piercing high-explosive shells for British tank guns."\n'
            ' tech_bicekr_ammo_kr096_fra_basic_apcbc:0 "Basic French Tank APCBC Shells"\n'
            ' tech_bicekr_ammo_kr096_fra_basic_apcbc_desc:0 "Standard zero-tungsten capped armour-piercing shells for French tank guns."\n'
            ' tech_bicekr_ammo_kr096_fra_basic_aphe:0 "Basic French Tank APHE Shells"\n'
            ' tech_bicekr_ammo_kr096_fra_basic_aphe_desc:0 "Standard armour-piercing high-explosive shells for French tank guns."\n'
        )
        zh_ammo = (
            'l_simp_chinese:\n'
            ' tech_bicekr_ammo_kr096_eng_basic_apcbc:0 "英国基础被帽风帽穿甲弹（APCBC）"\n'
            ' tech_bicekr_ammo_kr096_eng_basic_apcbc_desc:0 "为英国坦克主炮配发不消耗钨矿的基础被帽风帽穿甲弹。"\n'
            ' tech_bicekr_ammo_kr096_eng_basic_aphe:0 "英国基础穿甲榴弹（APHE）"\n'
            ' tech_bicekr_ammo_kr096_eng_basic_aphe_desc:0 "为英国坦克主炮配发兼顾穿深与软攻的基础穿甲榴弹。"\n'
            ' tech_bicekr_ammo_kr096_fra_basic_apcbc:0 "法国基础被帽风帽穿甲弹（APCBC）"\n'
            ' tech_bicekr_ammo_kr096_fra_basic_apcbc_desc:0 "为法国坦克主炮配发不消耗钨矿的基础被帽风帽穿甲弹。"\n'
            ' tech_bicekr_ammo_kr096_fra_basic_aphe:0 "法国基础穿甲榴弹（APHE）"\n'
            ' tech_bicekr_ammo_kr096_fra_basic_aphe_desc:0 "为法国坦克主炮配发兼顾穿深与软攻的基础穿甲榴弹。"\n'
        )
        (out / "localisation/english/zz_bicekr_standalone_ammo_l_english.yml").write_bytes(b"\xef\xbb\xbf" + en_ammo.encode("utf-8"))
        (out / "localisation/simp_chinese/zz_bicekr_standalone_ammo_l_simp_chinese.yml").write_bytes(b"\xef\xbb\xbf" + zh_ammo.encode("utf-8"))
        ammo_gfx = """spriteTypes = {
\tSpriteType = { name = "GFX_tech_bicekr_ammo_kr096_eng_basic_apcbc_medium" texturefile = "gfx/interface/technologies/bicekr_ammo_eng_apcbc.dds" }
\tSpriteType = { name = "GFX_tech_bicekr_ammo_kr096_eng_basic_aphe_medium" texturefile = "gfx/interface/technologies/bicekr_ammo_eng_aphe.dds" }
\tSpriteType = { name = "GFX_tech_bicekr_ammo_kr096_fra_basic_apcbc_medium" texturefile = "gfx/interface/technologies/bicekr_ammo_fra_apcbc.dds" }
\tSpriteType = { name = "GFX_tech_bicekr_ammo_kr096_fra_basic_aphe_medium" texturefile = "gfx/interface/technologies/bicekr_ammo_fra_aphe.dds" }
}
"""
        write_txt_lf(out / "interface/zz_bicekr_standalone_ammo.gfx", ammo_gfx)

    # 6. Patch KR_tank_modules_092.txt so KR ENG & FRA tank guns accept our zero-tungsten APCBC/APHE ammo categories!
    p_m92 = out / "common/units/equipment/modules/KR_tank_modules_092.txt"
    if p_m92.is_file():
        mtxt = read_text_safe(p_m92)
        gun_ammo_add = {
            "kbi092_trm_weapon_c_eng_75_mk5": "trm_ammo_c_eng_75_mk5",
            "kbi092_trm_weapon_c_fra_37_sa38": "trm_ammo_c_fra_37_sa38",
            "kbi092_trm_weapon_c_fra_47_sa34": "trm_ammo_c_fra_47_sa34",
            "kbi092_trm_weapon_c_fra_47_sa35": "trm_ammo_c_fra_47_sa35",
            "kbi092_trm_weapon_c_fra_75_apx": "trm_ammo_c_fra_75_apx",
        }
        for gname, ammo_cat in gun_ammo_add.items():
            m = re.search(rf"(?m)^\t{re.escape(gname)}\s*=\s*\{{", mtxt)
            if not m:
                continue
            o = mtxt.index("{", m.start())
            e = _find_balanced_end(mtxt, o)
            blk = mtxt[m.start() : e]
            if ammo_cat in blk:
                continue
            new_blk, n = re.subn(
                r"(fixed_trm_tank_ammunition_slot\s*=\s*\{)([^}]*)\}",
                rf"\1\2 {ammo_cat} }}",
                blk,
                count=1,
            )
            if n:
                mtxt = mtxt[: m.start()] + new_blk + mtxt[e:]
                stats["kr92_guns_patched"] += 1
        if stats["kr92_guns_patched"]:
            write_txt_lf(p_m92, mtxt)

    return stats


def _wire_all_84_htd_hsd_auto_unlocks(out: Path) -> dict[str, int]:
    """
    Match all 44 HTD tank presets & 40 HSD ship presets to their exact BICE-KR technologies,
    inject `on_research_complete` onto every chassis/hull tech, AND emit an O(1) self-scoped
    weekly/startup sync effect so BICE 12.11's scripted research queue (`set_technology`)
    also unlocks every historical design cleanly for Players & AI!
    """
    tdir = out / "common/technologies"
    eq_to_tech: dict[str, tuple[Path, str]] = {}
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
            em = re.search(r"enable_equipments\s*=\s*\{([^}]*)\}", blk)
            if em:
                for eq in em.group(1).split():
                    eq_to_tech[eq] = (tf, tid)

    tech_to_effects: dict[tuple[Path, str], list[str]] = {}
    all_pairs: list[tuple[str, str]] = []  # (tech_id, effect_name)

    for rel in (
        "common/scripted_effects/bicekr_htd_armor_effects.txt",
        "common/scripted_effects/bicekr_hsd_naval_effects.txt",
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
            if tm and tm.group(1) in eq_to_tech:
                tf_path, tid = eq_to_tech[tm.group(1)]
                tech_to_effects.setdefault((tf_path, tid), []).append(eff_name)
                all_pairs.append((tid, eff_name))
                # Wrap effect body with idempotency flag so native on_research_complete + weekly sync NEVER duplicate variants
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

    # 1. Inject on_research_complete onto every matched BICE-KR chassis/hull tech
    by_file: dict[Path, list[tuple[str, list[str]]]] = {}
    for (tf_path, tid), effs in tech_to_effects.items():
        by_file.setdefault(tf_path, []).append((tid, effs))

    techs_injected = 0
    for tf_path, items in by_file.items():
        txt = read_text_safe(tf_path)
        for tid, effs in items:
            m = re.search(rf"(?m)^\t{re.escape(tid)}\s*=\s*\{{", txt)
            if not m:
                continue
            o = txt.index("{", m.start())
            e = _find_balanced_end(txt, o)
            blk = txt[m.start() : e]
            if "on_research_complete" in blk:
                continue
            calls = "\n".join(
                f"\t\t\tif = {{ limit = {{ NOT = {{ has_country_flag = bicekr_variant_{ef} }} }} set_country_flag = bicekr_variant_{ef} {ef} = yes }}"
                for ef in effs
            )
            hook = f"\n\t\ton_research_complete = {{\n{calls}\n\t\t}}\n\t}}"
            new_blk = blk[:-1].rstrip() + hook
            txt = txt[: m.start()] + new_blk + txt[e:]
            techs_injected += 1
        write_txt_lf(tf_path, txt)

    # 2. Emit tag-dispatched O(1) weekly/startup sync effect (cuts ~160x84 weekly checks by ~20x!)
    grouped: dict[tuple[str, ...], list[tuple[str, str]]] = {}
    all_allowed_tags: set[str] = set()
    for tid, ef in sorted(all_pairs):
        tgs = tech_to_tags.get(tid, ())
        grouped.setdefault(tgs, []).append((tid, ef))
        all_allowed_tags.update(tgs)

    sync_lines = [
        "# Auto-generated by wire_bicekr_standalone_equipment.py\n",
        "# Ensures all 84 BICE-KR historical tank (HTD) & ship (HSD) designs automatically appear in Production\n",
        "# when their chassis/hull technology is completed via BICE 12.11's scripted research queue OR native research!\n",
        "# Tag-dispatched so each nation checks ONLY its own 6-10 designs and ~140 minor nations do 0 work.\n",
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
                    f"set_country_flag = bicekr_variant_{ef} {ef} = yes }}\n"
                )
            sync_lines.append("\t}\n")
        else:
            for tid, ef in items:
                sync_lines.append(
                    f"\tif = {{ limit = {{ has_tech = {tid} NOT = {{ has_country_flag = bicekr_variant_{ef} }} }} "
                    f"set_country_flag = bicekr_variant_{ef} {ef} = yes }}\n"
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

    return {"techs_injected": techs_injected, "htd_hsd_synced": len(all_pairs)}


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

    # 1. Disable line-regiment heavy & super-heavy tank battalions in Division Designer (`active = no`)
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

    # 2. Ensure `kr042_attached_superheavy_armor` support company exists alongside `kr042_attached_heavy_armor`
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

    # 3. Migrate all `division_template` blocks in scripted_effects & history/units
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

    # 4. Update `division_has_battalion_in_template = trm_heavy_armor` checks in KR scripts so they recognize `kr042_attached_heavy_armor`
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

    # 5. Migrate ALL `target_template` blocks in `common/ai_templates/*.txt`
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

    # 6. Wire Standalone attached heavy/super-heavy support companies into off-player land score
    sim_eff_p = out / "common/scripted_effects/bicekr_offplayer_sim_effects.txt"
    if sim_eff_p.is_file():
        stxt = read_text_safe(sim_eff_p)
        anchor = "\tadd_to_temp_variable = { _arm_pts = num_battalions_with_type@trm_superheavy_armor }\n"
        inject = (
            "\tadd_to_temp_variable = { _arm_pts = num_battalions_with_type@kr042_attached_heavy_armor }\n"
            "\tadd_to_temp_variable = { _arm_pts = num_battalions_with_type@kr042_attached_superheavy_armor }\n"
        )
        if anchor in stxt and "kr042_attached_heavy_armor" not in stxt:
            write_txt_lf(sim_eff_p, stxt.replace(anchor, anchor + inject, 1))
            stats["trigger_checks_updated"] += 1

    return stats


def _standardize_tech_and_equipment_localisation(out: Path) -> dict[str, int]:
    """Strip awkward weapon modifier suffixes ('武器总成'/'武器套件'/'armament') so only model names remain."""
    stats = {"loc_files_standardized": 0, "loc_lines_standardized": 0}
    loc_root = out / "localisation"
    if not loc_root.is_dir():
        return stats
    replacements = [
        (" 武器总成", ""),
        ("武器总成", ""),
        (" 武器套件", ""),
        ("武器套件", ""),
        ("基础被帽风帽穿甲弹", "基础穿甲弹 (APCBC)"),
        ("基础穿甲榴弹", "基础穿甲榴弹 (APHE)"),
    ]
    for yml in sorted(loc_root.rglob("*.yml")):
        txt = read_text_safe(yml)
        is_kbi093_en = yml.name == "KR_military_projects_093_l_english.yml"
        if not is_kbi093_en and not any(old in txt for old, _ in replacements):
            continue
        new_lines: list[str] = []
        hits = 0
        for ln in txt.splitlines(keepends=True):
            nln = ln
            for old, new in replacements:
                if old in nln:
                    nln = nln.replace(old, new)
            if is_kbi093_en and "kbi093_gun_" in nln and ' armament"' in nln:
                nln = nln.replace(' armament"', '"')
            if nln != ln:
                hits += 1
            new_lines.append(nln)
        if hits:
            write_txt_lf(yml, "".join(new_lines))
            stats["loc_files_standardized"] += 1
            stats["loc_lines_standardized"] += hits
    return stats


def _inject_missing_bicekr_gridboxes(out: Path) -> dict[str, int]:
    """Inject missing `<root>_tree` gridboxtype entries into countrytechtreeview.gui for all BICE-KR root techs."""
    stats = {"gridboxes_injected": 0}
    ctv_p = out / "interface/countrytechtreeview.gui"
    if not ctv_p.is_file():
        return stats

    roots_by_folder: dict[str, set[str]] = {}
    targets_by_folder: dict[str, set[str]] = {}
    for tf in sorted((out / "common/technologies").glob("bicekr_*.txt")):
        raw = "\n".join(re.sub(r"#.*", "", l) for l in read_text_safe(tf).splitlines())
        for tm_m in re.finditer(r"(?m)^\t([A-Za-z0-9_]+)\s*=\s*\{", raw):
            tid = tm_m.group(1)
            blk = raw[tm_m.start() : _find_balanced_end(raw, raw.index("{", tm_m.start()))]
            if re.search(r"\ballow\s*=\s*\{\s*always\s*=\s*no\s*\}", blk):
                continue
            leads = re.findall(r"\bleads_to_tech\s*=\s*([A-Za-z0-9_]+)", blk)
            for fm in re.finditer(r"folder\s*=\s*\{\s*name\s*=\s*([A-Za-z0-9_]+)", blk, re.S):
                fld = fm.group(1)
                roots_by_folder.setdefault(fld, set()).add(tid)
                targets_by_folder.setdefault(fld, set()).update(leads)

    ctv = read_text_safe(ctv_p)
    for fld, tids in sorted(roots_by_folder.items()):
        roots = sorted(tids - targets_by_folder.get(fld, set()))
        missing = [r for r in roots if f'"{r}_tree"' not in ctv]
        if not missing:
            continue
        fm = re.search(rf'containerWindowType\s*=\s*\{{\s*name\s*=\s*"{re.escape(fld)}"', ctv)
        if not fm:
            continue
        fo = ctv.index("{", fm.start())
        fe = _find_balanced_end(ctv, fo)
        fblk = ctv[fm.start() : fe]
        gm = re.search(r"gridboxtype\s*=\s*\{", fblk)
        if not gm:
            continue
        go = fblk.index("{", gm.start())
        ge = _find_balanced_end(fblk, go)
        tpl = fblk[gm.start() : ge]
        nm = re.search(r'name\s*=\s*"([^"]+)"', tpl)
        if not nm:
            continue
        old_name = nm.group(1)
        inj = ""
        for r in missing:
            inj += "\n\t\t" + tpl.replace(f'"{old_name}"', f'"{r}_tree"', 1)
            stats["gridboxes_injected"] += 1
        fblk = fblk[:ge] + inj + fblk[ge:]
        ctv = ctv[: fm.start()] + fblk + ctv[fe:]

    if stats["gridboxes_injected"]:
        write_txt_lf(ctv_p, ctv)
    return stats


def _prune_legacy_htd_hsd_gui(out: Path) -> int:
    removed = 0
    for rel in (
        "interface/zz_bicekr_htd_hsd.gui",
        "common/scripted_guis/zz_bicekr_htd_hsd_gui.txt",
        "common/scripted_effects/zz_bicekr_htd_hsd_ui.txt",
        "common/scripted_triggers/zz_bicekr_htd_hsd_ui.txt",
        "common/scripted_localisation/zz_bicekr_htd_hsd_loc.txt",
        "common/synchronized_dynamic_tokens/zz_bicekr_htd_hsd_tokens.txt",
        "localisation/english/zz_bicekr_htd_hsd_l_english.yml",
        "localisation/simp_chinese/zz_bicekr_htd_hsd_l_simp_chinese.yml",
    ):
        p = out / rel
        if p.is_file():
            p.unlink()
            removed += 1
    return removed


def wire_bicekr_standalone_equipment(out: Path) -> dict[str, int]:
    pruned = _prune_legacy_htd_hsd_gui(out)
    s1 = _remap_standalone_armor_and_ammo_folders(out)
    s2 = _wire_all_84_htd_hsd_auto_unlocks(out)
    s3 = _enforce_heavy_armor_support_only(out)
    s4 = _standardize_tech_and_equipment_localisation(out)
    s5 = _inject_missing_bicekr_gridboxes(out)
    return {"stale_htd_gui_pruned": pruned, **s1, **s2, **s3, **s4, **s5}
