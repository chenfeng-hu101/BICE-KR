import re
from pathlib import Path

KR = Path(r"E:\SteamLibrary\mod_projects\kr_blackice\runtime_lab\current_mod")
BICE = Path(r"E:\SteamLibrary\steamapps\workshop\content\394360\1851181613")

def rd(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig", errors="replace")

b_techs = set()
for p in (BICE / "common/technologies").glob("*.txt"):
    b_techs.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", rd(p), re.M))
b_units = set()
for p in (BICE / "common/units").glob("*.txt"):
    b_units.update(re.findall(r"^\t([a-zA-Z0-9_]+)\s*=\s*\{", rd(p), re.M))
for fn in ("KR_RUS_support_330.txt", "KR_major_tracked_support_342.txt"):
    b_units.update(re.findall(r"^\s+([a-zA-Z0-9_]+)\s*=\s*\{", rd(KR / "common/units" / fn), re.M))

TRIG_FILES = [
    'KR_AUS_main_412.txt', 'KR_AUS_vienna_377.txt', 'KR_Entente_war_462.txt',
    'KR_RUS_army_323.txt', 'KR_RUS_formations_330.txt', 'KR_SRI_templates_465.txt',
    'KR_Spain_settlement_542.txt', 'KR_US_armour_499.txt', 'KR_ai_feedback_396.txt',
    'KR_eastern_wall_237.txt', 'KR_formation_availability_381.txt', 'KR_formations_658.txt',
    'KR_major_342.txt', 'KR_opening_factions_038.txt', 'KR_partners_659.txt',
    'KR_recruitment_stop_676.txt', 'KR_reserve_scope_468.txt', 'KR_sparse_reserves_381.txt',
    'KR_standards_684.txt', 'KR_support_411.txt', 'KR_tracked_ai_356.txt',
    'KR_unit_limits_410.txt', 'KR_weltkrieg_entry_567.txt'
]

bad_techs = set()
for fn in TRIG_FILES:
    txt = rd(KR / "common/scripted_triggers" / fn)
    for m in re.finditer(r"has_tech\s*=\s*([a-zA-Z0-9_]+)", txt):
        t = m.group(1)
        if t not in b_techs:
            bad_techs.add((fn, t))
print(f"Non-BICE-12.10.1 has_tech in 23 trigger files ({len(bad_techs)}):")
for x in sorted(bad_techs):
    print(" ", x)

# Also inspect KR_GER_armor_116.txt, KR_AUS_arms_355.txt, KR_SRI_armour_676.txt
for fn in ("KR_GER_armor_116.txt", "KR_AUS_arms_355.txt", "KR_SRI_armour_676.txt"):
    txt = rd(KR / "common/ai_strategy" / fn)
    print(f"\n=== {fn} (first 500 chars) ===")
    print(txt[:500])
