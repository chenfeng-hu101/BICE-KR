"""Repair inherited KR scripts when assembling the standalone mod."""
from __future__ import annotations

import re
from pathlib import Path

from env_paths import read_text_safe, resolve_hoi4_dir, write_txt_lf


XP_FILES = (
    "common/decisions/KR_GER_wartime_604.txt",
    "common/decisions/KR_RUS_campaigns_659.txt",
    "common/decisions/KR_wartime_campaigns_608.txt",
    "common/national_focus/KR_SRI_414.txt",
    "common/national_focus/KR_wartime_campaigns_608.txt",
    "common/scripted_effects/KR_Italy_414.txt",
    "events/KR_RUS_steppe_340.txt",
)
XP = re.compile(r"\badd_((?:army|navy|air)_experience)(?=\s*=)")
MANPOWER_FILES = (
    "common/scripted_effects/KR_early_oob_117.txt",
    "common/scripted_effects/KR_german_quality_676.txt",
    "common/scripted_triggers/KR_german_quality_676.txt",
)
COMPARE_FILES = (
    "common/scripted_effects/KR_asia_trees_621.txt",
    "common/scripted_effects/KR_Italy_414.txt",
    "common/scripted_effects/KR_direct_minor_trees_613.txt",
)
MANPOWER = re.compile(r"\bmanpower(?=\s*>\s*\d+)")
COMPARE = re.compile(r"limit = \{ value = ([\w^]+) not_equals = (\d+) \}")
ITALY = "common/ideas/KR_Italy_414.txt"
OWNER = re.compile(r"(available = \{ \d+ = \{ )owner( = \{ is_ally_with = ROOT \})")
AUS = "common/ai_templates/KR_AUS_armor_412.txt"
GUI = "interface/countrydiplomacyview.gui"
SYNC = "common/synchronized_dynamic_tokens"
# An additive priority's conditions must only contain triggers. The quota
# multiplier belongs after the entire additive modifier, including readiness.
PRIORITY = re.compile(
    r"(modifier = \{ add = \d+ check_variable = \{ var = kr412_selected_armor [^{}]+} )"
    r"(modifier = \{ factor = 0 NOT = \{ kr744_post_war_cutoff_reached = yes } "
    r"OR = \{ has_country_flag = kr684_armour_quota_full check_variable = \{ kr381_live_armored > \d+ } } }) "
    r"((?:[^{}]|\{[^{}]*\})*})"
)


def _diplomacy(out: Path, block_end) -> None:
    game = resolve_hoi4_dir()
    if not game or not (game / GUI).is_file():
        return
    # Restore native widgets from the installed game inside the existing KR layout.
    src = read_text_safe(game / GUI)
    dst = read_text_safe(out / GUI)
    for child, before in (
        ("actions_title", "actions_grid"),
        ("edit_auto_response", "actions_grid"),
        ("response_icon", "accept_icon"),
        ("recall_volunteers", "send_expeditionary_force"),
    ):
        if f'name = "{child}"' in dst:
            continue
        start = src.rindex("\n", 0, src.index(f'name = "{child}"'))
        start = src.rindex("\n", 0, start) + 1
        widget = src[start:block_end(src, src.index("{", start))]
        pos = dst.rindex("\n", 0, dst.index(f'name = "{before}"'))
        pos = dst.rindex("\n", 0, pos) + 1
        dst = dst[:pos] + widget + "\n\n" + dst[pos:]
    write_txt_lf(out / GUI, dst)


def _sync_script_tokens(out: Path) -> None:
    # Only literal keys, never dynamic var: lookups or partial $PARAM$ names.
    keys = set()
    pattern = re.compile(r"\b(?:token:|modifier@|research_mios@)([A-Za-z_]\w*)(?=[\s}?#]|$)")
    for folder in ("scripted_triggers", "scripted_effects", "scripted_guis", "scripted_localisation", "on_actions"):
        for p in (out / "common" / folder).glob("*.txt"):
            keys.update(pattern.findall(re.sub(r"#.*", "", read_text_safe(p))))
    target = out / SYNC / "zz_bicekr_script_tokens.txt"
    for p in (out / SYNC).glob("*.txt"):
        if p != target:
            keys.difference_update(re.sub(r"#.*", "", read_text_safe(p)).split())
    write_txt_lf(target, "".join(f"{key}\n" for key in sorted(keys)))


SCRIPT_FIXES = (
    (XP_FILES, XP, r"\1"),
    (MANPOWER_FILES, MANPOWER, "has_manpower"),
    (COMPARE_FILES, COMPARE, r"limit = { check_variable = { var = \1 value = \2 compare = not_equals } }"),
    ((ITALY,), OWNER, r"\1OWNER\2"),
    ((AUS,), PRIORITY, r"\1\3 \2"),
)


def patch_runtime(out: Path, block_end) -> None:
    for files, pattern, replacement in SCRIPT_FIXES:
        for rel in files:
            path = out / rel
            if not path.is_file():
                continue
            text, count = pattern.subn(replacement, read_text_safe(path))
            if count:
                write_txt_lf(path, text)
    _diplomacy(out, block_end)
    _sync_script_tokens(out)
    path = out / "common/script_enums.txt"
    text = read_text_safe(path)
    start = text.index("{", text.index("script_enum_equipment_bonus_type ="))
    end = block_end(text, start) - 1
    ids = set(re.findall(r"^bicekr_(?:chassis|ship)_\w+$", read_text_safe(out / SYNC / "bicekr_tokens.txt"), re.M))
    missing = ids.difference(text[start:end].split())
    if missing:
        write_txt_lf(path, text[:end] + "".join(f"\t{k}\n" for k in sorted(missing)) + text[end:])


def audit_runtime(out: Path) -> list[str]:
    errors = [f"INVALID_STANDALONE_SCRIPT: {p}" for files, pattern, _ in SCRIPT_FIXES
              for p in files if pattern.search(read_text_safe(out / p))]
    gui = read_text_safe(out / GUI)
    if resolve_hoi4_dir():
        for name in ("actions_title", "edit_auto_response", "response_icon", "recall_volunteers"):
            if f'name = "{name}"' not in gui:
                errors.append(f"MISSING_DIPLOMACY_WIDGET: {name}")
    return errors
