"""Port legacy country history and database references before research generation."""
from __future__ import annotations

import json
import re
from pathlib import Path

from env_paths import get_repo_root, read_text_safe, write_txt_lf, write_yml_bom_lf

ITALY = "common/scripted_effects/KR_Italy_414.txt"
HELPERS = "common/scripted_effects/KR_Entente_576_referenced_helpers.txt"
MIO_DIR = "common/military_industrial_organization/organizations"
MIO_PATCH = "zz_bicekr_country_organizations.txt"
REFERENCE_DIRS = ("common/national_focus", "common/scripted_effects", "events", "history/units")
RECRUIT = re.compile(r"if = \{ limit = \{ NOT = \{ has_character = (\w+) \} \} recruit_character = \1 \}")
TRANSFER = (
    "if = { limit = { PREV = { is_special_project_completed = sp:ID } "
    "NOT = { is_special_project_completed = sp:ID } } complete_special_project = sp:ID }"
)
HULL_TECH = {
    "sp_naval_cruiser_submarine": "basic_ship_hull_submarine",
    "sp_naval_midget_submarine": "early_ship_hull_submarine",
    "sp_naval_armoured_cruiser": "improved_ship_hull_cruiser",
}
# The Italian assault programme has no separate flamethrower project in BICE.
PROJECT_TECH = {**HULL_TECH, "sp_land_flamethrower_tank": "tech_combat_engineers"}


def _italian_history(out: Path) -> None:
    path = out / ITALY
    text = read_text_safe(path)
    recruits = RECRUIT.findall(text)
    if not recruits:
        return
    if any(not key.startswith(("SRI_", "ITA_", "SIC_")) for key in recruits):
        raise ValueError("Unexpected character in Italian opening effects")
    for tag in ("SRI", "ITA", "SIC"):
        history, = (out / "history/countries").glob(f"{tag} - *.txt")
        original = read_text_safe(history)
        marker = f"kr230_opening_{tag} = yes"
        before, after = original.split(marker)
        existing = set(re.findall(r"\brecruit_character\s*=\s*(\w+)", before))
        missing = [key for key in recruits if key.startswith(tag + "_") and key not in existing]
        block = "".join(f"recruit_character = {key}\n" for key in missing)
        write_txt_lf(history, before + block + marker + after)
    write_txt_lf(path, RECRUIT.sub("", text))


def _definitions(folder: Path, skip: str = "") -> set[str]:
    return {key for p in folder.glob("*.txt") if p.name != skip
            for key in re.findall(r"(?m)^(\w+)\s*=\s*\{", read_text_safe(p))}


def _inherit_projects(out: Path) -> None:
    projects = _definitions(out / "common/special_projects/projects")
    if not projects or not all(k.startswith("sp_") for k in projects):
        raise ValueError("Unexpected special project database")
    rules = " ".join(TRANSFER.replace("ID", key) for key in sorted(projects))
    rule = re.compile(re.escape(TRANSFER).replace("ID", r"sp_\w+"))
    for rel in (ITALY, HELPERS):
        path = out / rel
        text = read_text_safe(path)
        matches = list(rule.finditer(text))
        if not matches or any(text[a.end():b.start()].strip() for a, b in zip(matches, matches[1:])):
            raise ValueError(f"Unexpected project transfer list in {rel}")
        write_txt_lf(path, text[:matches[0].start()] + rules + text[matches[-1].end():])


def _projects(text: str) -> str:
    text = re.sub(r"\bsp:sp_air_radar\b", "sp:sp_electronics_radar_early", text)
    for project, tech in PROJECT_TECH.items():
        if project not in text:
            continue
        text = text.replace(f"is_special_project_completed = sp:{project}", f"has_tech = {tech}")
        text = re.sub(
            rf"complete_special_project\s*=\s*(?:\{{\s*project\s*=\s*sp:{project}\s+show_modifiers\s*=\s*no\s*\}}|sp:{project}\b)",
            f"set_technology = {{ {tech} = 1 }}", text,
        )
    # The Type III variant is already made on BICE's basic submarine hull.
    return re.sub(r"\bship_hull_cruiser_submarine\b", "nrm_ship_hull_submarine_2", text)


def _industry_icon(role: str) -> str:
    if "aircraft" in role:
        return "air"
    if "ship" in role or role in ("submarine", "refurbishment_repair"):
        return "naval"
    if "tank" in role:
        return "tank"
    if role == "motorized_mechanized":
        return "motorized_equipment"
    return "artillery" if role == "artillery" else "infantry_equipment"


def _organizations(out: Path, data: dict) -> None:
    folder = out / MIO_DIR
    existing = _definitions(folder, MIO_PATCH)
    definitions = []
    loc = {"english": ["l_english:"], "simp_chinese": ["l_simp_chinese:"]}
    for key, (role, name, *zh) in data["organizations"].items():
        if key in existing:
            continue
        parent = f"generic_{role}_organization"
        if parent not in existing:
            raise ValueError(f"{key} requires {parent}")
        if zh:
            loc["english"].append(f' {key}:0 "{name}"')
            loc["simp_chinese"].append(f' {key}:0 "{zh[0]}"')
            name = key
        tag = key.split("_")[0]
        countries = {"INDIA": "RAJ PRF HND", "SCA": "SCA SWE DEN NOR"}.get(tag, tag)
        if key == "IMP_raac_west_indies_organisation":
            countries = "WIF"
        allowed = " ".join(f"original_tag = {t}" for t in countries.split())
        definitions.append(
            f"{key} = {{\n\tinclude = {parent}\n\tname = {name}\n"
            f"\ticon = GFX_idea_generic_{_industry_icon(role)}_manufacturer_1\n"
            f"\tallowed = {{ OR = {{ {allowed} }} }}\n\tai_will_do = {{ base = 10 }}\n}}\n"
        )
    write_txt_lf(folder / MIO_PATCH, "\n".join(definitions))
    for language, lines in loc.items():
        dest = out / f"localisation/{language}/bicekr_country_mios_l_{language}.yml"
        write_yml_bom_lf(dest, "\n".join(lines) + "\n")


# Match database operands, leaving identifiers, character flags and prose intact.
POLITICS = {
    "communism": "totalist", "fascism": "national_populist",
    "neutrality": "authoritarian_democrat", "monarchism": "paternal_autocrat",
    "conservatism": "social_conservative", "liberalism": "market_liberal",
    "socialism": "social_democrat", "agrarianism": "social_liberal",
}
LEGACY = "(?:" + "|".join(POLITICS) + ")"
POLITICAL_REF = re.compile(
    r'#[^\n]*|"(?:[^"\\]|\\.)*"|'
    rf"\b(?P<prefix>(?:has_government|ruling_party|ideology)\s*=\s*|party_popularity@|"
    rf"party_banned@|token:|num_advisor@|ideology@|drift@|drift_divisor@)(?P<value>{LEGACY})\b|"
    rf"\b(?P<key>{LEGACY})(?=_(?:drift|acceptance)\b|\s*[<>]\s*[\d.])"
)


def _political_ref(match: re.Match) -> str:
    if match["key"]:
        return POLITICS[match["key"]]
    if match["value"]:
        return match["prefix"] + POLITICS[match["value"]]
    return match[0]


def _politics(out: Path) -> None:
    ideology = read_text_safe(out / "common/ideologies/00_ideologies.txt")
    for key in POLITICS.values():
        if not re.search(rf"(?m)^\s*{key}\s*=\s*\{{", ideology):
            raise ValueError(f"Missing KR ideology {key}")
    for sub in (
        "autonomous_states", "collections", "country_leader", "decisions", "dynamic_modifiers",
        "factions/goals", "factions/rules", "factions/templates", "ideas", "intelligence_agencies",
        "military_industrial_organization/policies", "modifiers", "national_focus", "operations",
        "scripted_effects", "scripted_localisation", "scripted_triggers", "special_projects/prototype_rewards",
        "technology_sharing", "unit_medals", "units/names_divisions", "events",
    ):
        folder = out / sub if sub == "events" else out / "common" / sub
        for path in folder.glob("*.txt"):
            if path.name.lower().startswith(("_kr", "kr", "bicekr", "zz_bicekr")):
                continue
            text = read_text_safe(path)
            if not any(k in text for k in POLITICS):
                continue
            result = POLITICAL_REF.sub(_political_ref, text)
            if result != text:
                write_txt_lf(path, result)


def port_country_references(out: Path) -> None:
    data = json.loads(read_text_safe(get_repo_root() / "adaptation/standalone_mios.json"))
    aliases = data["aliases"]
    names = re.compile(r"\b(?:" + "|".join(map(re.escape, aliases)) + r")\b")
    _italian_history(out)
    _inherit_projects(out)
    _organizations(out, data)
    _politics(out)
    for folder in REFERENCE_DIRS:
        for path in (out / folder).glob("KR*.txt"):
            text = read_text_safe(path)
            if "sp:" not in text and "_organisation" not in text:
                continue
            result = names.sub(lambda m: aliases[m[0]], text)
            if "sp:" in text and folder in ("common/national_focus", "events"):
                result = _projects(result)
            if result != text:
                write_txt_lf(path, result)


def audit_country_references(out: Path) -> list[str]:
    errors = []
    known = {"mio": _definitions(out / MIO_DIR), "sp": _definitions(out / "common/special_projects/projects")}
    research = read_text_safe(out / "common/scripted_effects/generated_initialize_research_mios.txt")
    generated = read_text_safe(out / MIO_DIR / MIO_PATCH)
    registered = set(re.findall(r"has_military_industrial_organization\s*=\s*(\w+)", research))
    for key in re.findall(r"(?m)^(\w+)\s*=\s*\{", generated):
        if key not in registered:
            errors.append(f"MISSING_RESEARCH_MIO: {key}")
    for folder in REFERENCE_DIRS:
        for path in (out / folder).glob("KR*.txt"):
            text = re.sub(r"#.*", "", read_text_safe(path))
            for kind, ref in sorted(set(re.findall(r"\b(sp|mio):(\w+)", text))):
                if ref not in known[kind]:
                    errors.append(f"UNRESOLVED {kind}:{ref} in {path.name}")
    if re.search(r"\brecruit_character\s*=", read_text_safe(out / ITALY)):
        errors.append("Italian opening recruitment must run in country history")
    return errors
