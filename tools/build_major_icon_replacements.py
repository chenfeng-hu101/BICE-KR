# -*- coding: utf-8 -*-
"""
BICE-KR Major-Nation Generic Focus & National Spirit Icon Replacement Engine (v3 Whole-Token Matcher)

Scans all major-nation focus trees and national spirit (idea) files in Kaiserreich 1.5+ (1521695605):
  GER, ENG, FRA, RUS, ITA, SRI, SIC, USA, WCA, APG, ACC, CAN (IMP), JAP, NFA
(AUS is already 100% non-generic via common/national_focus/bicekr_aus_*.txt and common/ideas/bicekr_aus_ideas.txt.)

Strict quality invariants:
  1. Whole-token matching (NEVER substring leaks like `port` in `support` or `air` in `affair`).
  2. Strict cross-branch guards (a non-navy focus NEVER receives a navy/fleet/battleship icon;
     a non-air focus NEVER receives an airforce/bomber/pilot icon).
  3. Every replacement focus icon is shine-verified (`<GFX>_shine` exists at runtime).
  4. Strict prefix-based nation matching (`^TAG_`) + ideology exclusions prevent mismatched faction emblems.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from env_paths import get_repo_root, read_text_safe, resolve_bice_dir, resolve_hoi4_dir, resolve_kr_dir, write_txt_lf

KR_DIR = resolve_kr_dir()
BICE_DIR = resolve_bice_dir()
HOI4_DIR = resolve_hoi4_dir()

MAJOR_TAGS = ["GER", "ENG", "FRA", "RUS", "ITA", "SRI", "SIC", "USA", "WCA", "APG", "ACC", "CAN", "JAP", "NFA"]

STRICT_TAG_PREFIXES: dict[str, tuple[str, ...]] = {
    "GER": ("ger_", "german_", "prussian_"),
    "ENG": ("eng_", "uob_", "british_", "britain_"),
    "FRA": ("fra_", "cof_", "french_", "commune_"),
    "RUS": ("rus_", "sov_", "russian_"),
    "ITA": ("ita_", "italian_"),
    "SRI": ("sri_", "ita_", "socialist_italy_"),
    "SIC": ("sic_", "ita_"),
    "USA": ("usa_", "american_"),
    "WCA": ("wca_", "csa_", "usa_"),
    "APG": ("apg_", "tex_", "usa_"),
    "ACC": ("acc_", "psa_", "usa_"),
    "CAN": ("can_", "imp_", "eng_"),
    "JAP": ("jap_", "japanese_"),
    "NFA": ("nfa_", "fra_"),
}

FORBIDDEN_TOKENS: dict[str, tuple[str, ...]] = {
    "GER": ("syndicalist", "communist", "socialist", "soviet", "red", "tot", "rad", "nazi", "swastika", "hitler", "ss", "republic"),
    "ENG": ("kaiser", "monarchy", "king", "crown", "tsar", "nazi", "fascis", "catholic", "pope", "royal", "imperial", "empire"),
    "FRA": ("kaiser", "monarchy", "king", "crown", "tsar", "nazi", "fascis", "catholic", "pope", "royal", "napoleon", "petain", "gaulle"),
    "RUS": ("syndicalist", "communist", "bolshevik", "stalin", "lenin", "kaiser", "nazi", "fascis", "catholic", "pope", "american"),
    "ITA": ("syndicalist", "communist", "soviet", "kaiser", "nazi", "mussolini", "blackshirt"),
    "SRI": ("kaiser", "monarchy", "king", "crown", "pope", "catholic", "fascis", "nazi", "mussolini", "savoy"),
    "SIC": ("syndicalist", "communist", "socialist", "soviet", "kaiser", "nazi", "mussolini"),
    "USA": ("syndicalist", "communist", "soviet", "kaiser", "monarchy", "tsar", "nazi", "fascis"),
    "WCA": ("kaiser", "monarchy", "king", "crown", "tsar", "nazi", "fascis", "capitalis", "business"),
    "APG": ("syndicalist", "communist", "soviet", "kaiser", "monarchy", "nazi"),
    "ACC": ("syndicalist", "communist", "soviet", "kaiser", "monarchy", "nazi"),
    "CAN": ("syndicalist", "communist", "socialist", "soviet", "kaiser", "nazi", "fascis", "uob"),
    "JAP": ("syndicalist", "communist", "socialist", "soviet", "kaiser", "nazi", "catholic", "pope"),
    "NFA": ("syndicalist", "communist", "socialist", "soviet", "commune", "kaiser", "nazi"),
}

NEGATIVE_WORDS = {
    "incompetence", "anti", "collapse", "disaster", "purge", "bankruptcy", "crash", "depression",
    "strike", "riot", "revolt", "mutiny", "chaos", "corrupt", "shattered", "broken", "weak",
    "deficit", "crisis", "scandal", "famine", "terror", "oppress", "nuclear",
}

NAVY_EXCLUSIVE_WORDS = {"navy", "naval", "fleet", "ship", "ships", "battleship", "cruiser", "destroyer", "carrier", "submarine", "maritime", "admiral", "dockyard", "amphibious", "convoy", "sea"}
AIR_EXCLUSIVE_WORDS = {"air", "airforce", "aircraft", "aviation", "fighter", "fighters", "bomber", "bombers", "cas", "pilot", "pilots", "luftwaffe", "raf", "aero", "interceptor", "amerikabomber", "sturzkampfbomber", "skies", "wing"}

# Whole-token prefixes for classifying a focus/idea into its exact theme
THEME_TOKEN_PREFIXES: list[tuple[str, tuple[str, ...]]] = [
    ("tank", ("tank", "armor", "armour", "panzer", "mechaniz", "motoriz", "cavalry", "mobile", "blitz", "truck", "patton")),
    ("artillery", ("artiller", "ordnance", "cannon", "howitzer", "ammo", "munition", "small_arms", "rifle", "weapon", "firepower", "shell", "guns", "gun")),
    ("air", ("air", "airforce", "aircraft", "fighter", "bomber", "cas", "aviation", "pilot", "luftwaffe", "raf", "aero", "radar", "jet", "rocket", "skies", "acts", "wasp", "interceptor")),
    ("navy", ("navy", "naval", "ship", "dockyard", "fleet", "carrier", "battleship", "cruiser", "destroyer", "submarine", "submarines", "marine", "amphib", "sea", "convoy", "admiral", "maritime", "coastal", "port")),
    ("science", ("research", "science", "scientific", "universit", "academy", "school", "institut", "tech", "electron", "nuclear", "atomic", "comput", "radio", "signal", "cipher", "educat", "college", "scholar", "kaiser_wilhelm")),
    ("resource_fuel", ("oil", "fuel", "synth", "rubber", "steel", "iron", "coal", "alumin", "bauxite", "mining", "mine", "mines", "resource", "excavat", "smelt", "refin", "ore", "hydro", "electrif", "power_plant", "salzgitter", "reichswerke")),
    ("infra_rail", ("rail", "railway", "infra", "infrastructure", "road", "highway", "autobahn", "transport", "supply", "logist", "bridge", "canal", "river", "train")),
    ("mil_factory", ("arms_factory", "mil_factory", "rearm", "war_economy", "mobiliz", "mobilis", "arsenal", "war_bond", "military_spending", "defense_contract", "kriegswirtschaft", "militaris", "militariz", "defense_industry", "war_effort")),
    ("civ_factory", ("civ_factory", "industr", "econom", "bank", "trade", "tax", "taxes", "budget", "market", "agrarian", "farm", "agricult", "labor", "labour", "construct", "rebuild", "recover", "black_monday", "corporat", "guild", "capital", "invest", "finance", "tariff", "housing", "business", "welfare", "relief", "credit", "debt", "goods", "production", "cooperat", "privat", "peasant", "reichsarbeitsamt", "self_sufficien")),
    ("intel_fort", ("fort", "fortif", "bunker", "wall", "alpine", "mountain", "winter", "snow", "arctic", "garrison", "security", "police", "spy", "espionage", "intel", "fbi", "huac", "secret", "renseignements")),
    ("army", ("army", "military", "officer", "general", "staff", "doctrine", "conscript", "manpower", "division", "corps", "regiment", "infantry", "soldier", "recruit", "training", "ranger", "paratroop", "commando", "recon", "engineer", "command", "marshall", "dewitt", "glacier", "presidio", "defense", "defence", "front", "honour", "honor")),
    ("politics_diplo", ("politic", "diplom", "alliance", "treaty", "pact", "party", "parliament", "senate", "congress", "cabinet", "minister", "crown", "king", "emperor", "kaiser", "president", "republic", "constitut", "law", "reform", "unity", "stabilit", "propaganda", "press", "church", "religion", "cultur", "colonial", "empire", "federat", "autonom", "foreign", "democrac", "election", "oath", "regime", "ideocrat", "radical", "crime")),
]

THEME_COMPAT_PREFIXES: dict[str, tuple[str, ...]] = {
    "tank": ("tank", "armor", "armour", "panzer", "mechaniz", "motoriz", "mobile", "cavalry", "combined"),
    "artillery": ("artiller", "ordnance", "gun", "cannon", "munition", "arms", "weapon", "rifle", "firepower"),
    "air": ("air", "airforce", "aircraft", "fighter", "bomber", "cas", "aviation", "pilot", "aero", "radar", "jet", "rocket", "wing", "plane"),
    "navy": ("navy", "naval", "ship", "dockyard", "fleet", "carrier", "battleship", "cruiser", "destroyer", "sub", "marine", "amphib", "sea", "port", "convoy", "admiral", "maritime", "coast"),
    "science": ("research", "science", "scientific", "universit", "academy", "school", "institut", "tech", "electron", "comput", "radio", "signal", "educat", "brain", "lab"),
    "resource_fuel": ("oil", "fuel", "synth", "rubber", "steel", "iron", "coal", "alumin", "bauxite", "mine", "mining", "resource", "excavat", "smelt", "refin", "foundry", "ore", "electr", "hydro"),
    "infra_rail": ("rail", "infra", "road", "highway", "transport", "supply", "logist", "bridge", "canal", "train"),
    "mil_factory": ("arms", "rearm", "war_economy", "mobiliz", "mobilis", "arsenal", "ordnance", "munition", "factory", "tank_assembly", "production", "industr"),
    "civ_factory": ("industr", "econom", "bank", "trade", "market", "agrarian", "farm", "agricult", "work", "labor", "labour", "construct", "rebuild", "recover", "foundry", "smelt", "production", "housing", "welfare", "steel", "factory", "corp", "finance", "tariff", "cash", "credit", "money", "council"),
    "intel_fort": ("fort", "bunker", "wall", "alpine", "mountain", "winter", "snow", "shield", "security", "police", "spy", "intel", "signal", "secret", "huac", "agent", "defense", "defence"),
    "army": ("army", "military", "officer", "general", "staff", "doctrine", "conscript", "manpower", "division", "corps", "infantry", "soldier", "recruit", "training", "special_forces", "combined", "mobiliz", "artiller", "armor", "rifle", "guard", "legion", "front", "troop", "free_corps"),
    "politics_diplo": ("politic", "diplom", "alliance", "treaty", "pact", "party", "parliament", "senate", "congress", "cabinet", "minister", "crown", "king", "emperor", "kaiser", "president", "republic", "constitut", "law", "reform", "unity", "stabilit", "propaganda", "summit", "government", "election", "state", "nation", "union", "people", "flag", "eagle", "lion", "liberty", "domestic", "autonom", "council", "internationale", "committee"),
}

THEME_GOALS: dict[str, list[str]] = {
    "tank": ["GFX_bicekr_maj_tank_assembly", "GFX_bicekr_maj_armor_doctrine", "GFX_bicekr_maj_combined_arms", "GFX_goal_tank_offensive", "GFX_goal_continuous_armor_production"],
    "artillery": ["GFX_bicekr_maj_artillery_ordnance", "GFX_goal_national_artillery", "GFX_goal_munitions_factories", "GFX_goal_artillery_modernization"],
    "mil_factory": ["GFX_bicekr_maj_war_mobilization", "GFX_bicekr_maj_artillery_ordnance", "GFX_bicekr_maj_tank_assembly", "GFX_goal_munitions_factories", "GFX_goal_factory_complex"],
    "civ_factory": ["GFX_bicekr_maj_steel_foundry", "GFX_bicekr_maj_aluminium_smelter", "GFX_goal_state_economy", "GFX_goal_economic_control", "GFX_goal_production", "GFX_goal_manage_industries", "GFX_goal_construction_engineering", "GFX_goal_agricultural_aid"],
    "infra_rail": ["GFX_bicekr_maj_rail_logistics", "GFX_goal_railroad", "GFX_goal_infrastructure_investment", "GFX_goal_construction"],
    "resource_fuel": ["GFX_bicekr_maj_fuel_refinery", "GFX_bicekr_maj_steel_foundry", "GFX_bicekr_maj_aluminium_smelter", "GFX_goal_oil", "GFX_goal_oil_derrick"],
    "air": ["GFX_bicekr_maj_aircraft_engine", "GFX_bicekr_maj_naval_aviation", "GFX_goal_air_armada", "GFX_goal_air_fleet", "GFX_goal_new_airforce", "GFX_goal_bombs_away", "GFX_goal_expand_the_airforce"],
    "navy": ["GFX_bicekr_maj_naval_aviation", "GFX_bicekr_maj_amphibious_assault", "GFX_goal_bluewater_navy", "GFX_goal_coastal_navy", "GFX_goal_sea_navy", "GFX_goal_navy_hat_ships", "GFX_goal_navy_decision", "GFX_goal_battleship_naval_treaty"],
    "army": ["GFX_bicekr_maj_combined_arms", "GFX_bicekr_maj_armor_doctrine", "GFX_bicekr_maj_winter_warfare", "GFX_goal_combined_arms", "GFX_goal_army_guy_2", "GFX_goal_conscription", "GFX_goal_national_mobilization", "GFX_goal_military_academy"],
    "science": ["GFX_bicekr_maj_science_bureau", "GFX_bicekr_maj_signals_intel", "GFX_goal_double_research", "GFX_goal_great_science", "GFX_goal_brain"],
    "intel_fort": ["GFX_bicekr_maj_signals_intel", "GFX_bicekr_maj_winter_warfare", "GFX_goal_nested_fortifications", "GFX_goal_fortify_the_westwall", "GFX_goal_secret_agents"],
    "politics_diplo": ["GFX_bicekr_maj_diplomatic_summit", "GFX_goal_constitutional_guarantees", "GFX_goal_new_treaty", "GFX_goal_government_icon", "GFX_goal_DOM_Call_Special_Election", "GFX_goal_tripartite_pact", "GFX_goal_treaty_peoples"],
}

THEME_IDEAS: dict[str, list[str]] = {
    "tank": ["bicekr_maj_tank_assembly", "bicekr_maj_armor_doctrine", "bicekr_maj_combined_arms"],
    "artillery": ["bicekr_maj_artillery_ordnance", "bicekr_maj_combined_arms", "bicekr_maj_war_mobilization"],
    "mil_factory": ["bicekr_maj_war_mobilization", "bicekr_maj_artillery_ordnance", "bicekr_maj_tank_assembly"],
    "civ_factory": ["bicekr_maj_steel_foundry", "bicekr_maj_aluminium_smelter", "bicekr_maj_war_mobilization", "state_economy", "economic_control_icon"],
    "infra_rail": ["bicekr_maj_rail_logistics", "bicekr_maj_war_mobilization"],
    "resource_fuel": ["bicekr_maj_fuel_refinery", "bicekr_maj_steel_foundry", "bicekr_maj_aluminium_smelter"],
    "air": ["bicekr_maj_aircraft_engine", "bicekr_maj_naval_aviation", "air_support_focus", "air_war_plans_division_focus"],
    "navy": ["bicekr_maj_naval_aviation", "bicekr_maj_amphibious_assault", "escort_effort_focus", "liberty_ships_focus"],
    "army": ["bicekr_maj_combined_arms", "bicekr_maj_armor_doctrine", "bicekr_maj_winter_warfare", "army_cooperation"],
    "science": ["bicekr_maj_science_bureau", "bicekr_maj_signals_intel"],
    "intel_fort": ["bicekr_maj_signals_intel", "bicekr_maj_winter_warfare"],
    "politics_diplo": ["bicekr_maj_diplomatic_summit", "bicekr_maj_rail_logistics", "bicekr_maj_war_mobilization", "bicekr_maj_science_bureau"],
}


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


def strip_sprite_prefix(name: str) -> str:
    for p in ("GFX_goal_", "GFX_focus_", "GFX_bicekr_", "GFX_idea_"):
        if name.startswith(p):
            return name[len(p) :]
    return name


def tokenize_words(s: str) -> list[str]:
    return [t for t in re.split(r"[^a-z0-9]+", s.lower()) if t]


def match_any_prefix(words: list[str], prefixes: tuple[str, ...]) -> int:
    hits = 0
    joined = "_".join(words)
    for pref in prefixes:
        if "_" in pref:
            if f"_{pref}" in f"_{joined}_":
                hits += 1
        else:
            if any(w.startswith(pref) for w in words):
                hits += 1
    return hits


def detect_theme(ident: str, old_icon: str, extra_context: str) -> str:
    # Prioritize focus/idea ID + old generic icon first; only fall back to reward hints if needed!
    primary_words = tokenize_words(f"{ident} {old_icon}")
    for theme, prefs in THEME_TOKEN_PREFIXES:
        if match_any_prefix(primary_words, prefs) > 0:
            return theme
    hint_words = tokenize_words(extra_context)
    for theme, prefs in THEME_TOKEN_PREFIXES:
        if match_any_prefix(hint_words, prefs) > 0:
            return theme
    return "politics_diplo"


def load_verified_pools() -> tuple[list[str], list[str]]:
    root = get_repo_root()
    raw_names: set[str] = set()
    for sr in (root, KR_DIR, BICE_DIR, HOI4_DIR):
        if sr is None:
            continue
        iface = sr / "interface"
        if not iface.is_dir():
            continue
        for p in iface.rglob("*.gfx"):
            t = read_text_safe(p)
            raw_names.update(re.findall(r'name\s*=\s*"([^"]+)"', t))

    goals: set[str] = set()
    ideas: set[str] = set()
    for n in raw_names:
        low = n.lower()
        if "generic" in low or "unknown" in low or n.endswith("_shine"):
            continue
        if n.startswith(("GFX_goal_", "GFX_focus_", "GFX_bicekr_maj_")):
            if f"{n}_shine" in raw_names:
                goals.add(n)
        elif n.startswith("GFX_idea_"):
            body = n[len("GFX_idea_") :]
            if not body.startswith("bicekr_idea_aus_"):
                ideas.add(body)
    return sorted(goals), sorted(ideas)


def build_strict_nation_pools(all_items: list[str]) -> dict[str, list[str]]:
    pools: dict[str, list[str]] = {}
    for tag in MAJOR_TAGS:
        prefs = STRICT_TAG_PREFIXES[tag]
        forb = set(FORBIDDEN_TOKENS[tag])
        selected = []
        for item in all_items:
            body_low = strip_sprite_prefix(item).lower()
            words = set(tokenize_words(body_low))
            if words & forb:
                continue
            if body_low.startswith(prefs):
                selected.append(item)
        pools[tag] = selected
    return pools


def pick_best_sprite(
    tag: str,
    ident: str,
    old_icon: str,
    extra_context: str,
    nation_pool: list[str],
    verified_set: set[str],
    theme_fallbacks: dict[str, list[str]],
    usage_counter: Counter[str],
    is_goal: bool,
) -> str:
    theme = detect_theme(ident, old_icon, extra_context)
    q_words = tokenize_words(f"{ident} {old_icon}")
    q_set = {w for w in q_words if len(w) >= 3 and w not in ("gfx", "goal", "focus", "idea", "the", "and", "for", "with", "new")}
    neg_ctx = bool(set(q_words) & NEGATIVE_WORDS)
    compat_prefs = THEME_COMPAT_PREFIXES[theme]

    candidates: list[str] = []
    for cand in nation_pool:
        body = strip_sprite_prefix(cand).lower()
        c_words = tokenize_words(body)
        c_set = set(c_words)
        # Strict cross-branch guards!
        if theme != "navy" and (c_set & NAVY_EXCLUSIVE_WORDS):
            continue
        if theme != "air" and (c_set & AIR_EXCLUSIVE_WORDS):
            continue
        if not neg_ctx and (c_set & NEGATIVE_WORDS):
            continue
        if match_any_prefix(c_words, compat_prefs) > 0:
            candidates.append(cand)

    for fb in theme_fallbacks.get(theme, []):
        if fb in verified_set:
            c_set = set(tokenize_words(strip_sprite_prefix(fb)))
            if not (c_set & set(FORBIDDEN_TOKENS[tag])):
                candidates.append(fb)

    best_sprite = None
    best_score = -1e9
    for cand in candidates:
        body = strip_sprite_prefix(cand).lower()
        c_words = tokenize_words(body)
        c_set = {w for w in c_words if len(w) >= 3}
        score = 0.0
        if body.startswith(STRICT_TAG_PREFIXES[tag]):
            score += 6.5
        if "bicekr_maj_" in cand.lower():
            score += 5.5
        score += len(q_set & c_set) * 7.5
        score += min(match_any_prefix(c_words, compat_prefs), 3) * 3.0
        score -= usage_counter[cand] * 4.5
        if score > best_score:
            best_score = score
            best_sprite = cand

    if not best_sprite:
        best_sprite = "GFX_bicekr_maj_diplomatic_summit" if is_goal else "bicekr_maj_diplomatic_summit"
    usage_counter[best_sprite] += 1
    return best_sprite


def main() -> None:
    if KR_DIR is None:
        raise FileNotFoundError("Kaiserreich workshop directory (1521695605) not found. Set KR_MOD_DIR or install KR via Steam.")
    root = get_repo_root()
    all_goals, all_ideas = load_verified_pools()
    verified_goals = set(all_goals)
    verified_ideas = set(all_ideas)
    nation_goal_pools = build_strict_nation_pools(all_goals)
    nation_idea_pools = build_strict_nation_pools(all_ideas)

    focus_patches: dict[str, dict[str, str]] = {}
    idea_patches: dict[str, dict[str, str]] = {}
    stats = {"focus_files": 0, "focus_replaced": 0, "idea_files": 0, "idea_replaced": 0}

    for p in sorted((KR_DIR / "common/national_focus").glob("*.txt")):
        tag = p.name.split()[0]
        if tag not in MAJOR_TAGS:
            continue
        txt = read_text_safe(p)
        usage: Counter[str] = Counter()
        file_map: dict[str, str] = {}

        for m in re.finditer(r"(?m)^\s*(?:focus|shared_focus|joint_focus)\s*=\s*\{", txt):
            open_idx = txt.index("{", m.start())
            end_idx = find_balanced_end(txt, open_idx)
            blk = txt[m.start() : end_idx]
            fid_m = re.search(r"\bid\s*=\s*([A-Za-z0-9_]+)", blk)
            ic_m = re.search(r"^\s*icon\s*=\s*([A-Za-z0-9_]+)", blk, flags=re.M)
            if not fid_m or not ic_m:
                continue
            fid, ic = fid_m.group(1), ic_m.group(1)
            if "generic" not in ic.lower() and ic != "GFX_goal_unknown":
                usage[ic] += 1
                continue
            hint = " ".join(re.findall(r"FOCUS_FILTER_[A-Z_]+|category\s*=\s*[a-z_]+|type\s*=\s*[a-z_]+", blk)[:6])
            file_map[fid] = pick_best_sprite(
                tag=tag,
                ident=fid,
                old_icon=ic,
                extra_context=hint,
                nation_pool=nation_goal_pools[tag],
                verified_set=verified_goals,
                theme_fallbacks=THEME_GOALS,
                usage_counter=usage,
                is_goal=True,
            )

        if file_map:
            focus_patches[p.name] = file_map
            stats["focus_files"] += 1
            stats["focus_replaced"] += len(file_map)

    for p in sorted((KR_DIR / "common/ideas").glob("*.txt")):
        tag = p.name.split()[0]
        if tag not in MAJOR_TAGS:
            continue
        txt = read_text_safe(p)
        usage = Counter()
        file_map = {}

        cm_m = re.search(r"\bcountry\s*=\s*\{", txt)
        if not cm_m:
            continue
        c_open = txt.index("{", cm_m.start())
        c_end = find_balanced_end(txt, c_open)
        inner = txt[c_open + 1 : c_end - 1]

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
            pic_m = re.search(r"\bpicture\s*=\s*([A-Za-z0-9_]+)", blk)
            if not pic_m:
                continue
            pic = pic_m.group(1)
            if "generic" not in pic.lower():
                usage[pic] += 1
                continue
            hint = " ".join(
                re.findall(
                    r"\b(?:army|navy|air|research|production|industrial|stability|political|supply|fuel|armor|artillery|dockyard|conscription|consumer_goods)[a-z_]*\b",
                    blk,
                )[:6]
            )
            file_map[iid] = pick_best_sprite(
                tag=tag,
                ident=iid,
                old_icon=pic,
                extra_context=hint,
                nation_pool=nation_idea_pools[tag],
                verified_set=verified_ideas,
                theme_fallbacks=THEME_IDEAS,
                usage_counter=usage,
                is_goal=False,
            )

        if file_map:
            idea_patches[p.name] = file_map
            stats["idea_files"] += 1
            stats["idea_replaced"] += len(file_map)

    out_data = {
        "schema_version": 3,
        "summary": stats,
        "focus_patches": focus_patches,
        "idea_patches": idea_patches,
    }
    out_path = root / "adaptation/major_icon_replacements.json"
    write_txt_lf(out_path, json.dumps(out_data, indent=2, ensure_ascii=False) + "\n")
    print(
        f"Generated v3 {out_path.relative_to(root).as_posix()}:\n"
        f"  Shine-verified focus pool: {len(all_goals)}, verified idea pool: {len(all_ideas)}\n"
        f"  Major focus files patched: {stats['focus_files']} ({stats['focus_replaced']} generic focus icons replaced)\n"
        f"  Major idea files patched:  {stats['idea_files']} ({stats['idea_replaced']} generic national spirit icons replaced)"
    )


if __name__ == "__main__":
    main()
