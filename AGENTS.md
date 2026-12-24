# AGENTS.md — BICE-KR Cross-Platform Development & Mod Engineering Rules

> This file is loaded automatically by coding agents (Antigravity, Claude Code, Codex, Cursor, etc.) on **macOS, Windows, and Linux**. Follow these rules strictly before editing or generating files in `BICE-KR`.

## 1. Project Scope & Architecture

- **Target stack**: `Blackice HOI IV TEST 12.10.1` (HOI4 `1.20.2.0`) × `Kaiserreich 1.5+` (modern KR tag set).
- **Design model**: Clean, zero-invasion **Overlay + Declarative Python Generator** (`tools/`). Never commit unmodified multi-GB upstream files (`00_tank_modules.txt`, `00_ship_modules.txt`, etc.); keep patch contracts in `adaptation/*.json` and apply idempotently via `tools/build_integrated_mod.py`.
- **Stateless Self-Contained AI**: All AI templates (`common/ai_templates/`), naval blueprints (`common/ai_equipment/`), production/research/quota strategies (`common/ai_strategy/`), and triggers (`common/scripted_triggers/`) **MUST rely strictly on native HOI4 triggers** (`has_tech`, `can_research`, `has_design_based_on`, `num_equipment@*`, `check_expr`, `num_of_military_factories`, `num_divisions`, `date`, `has_war`, `controls_state`, `any_owned_state`). **Never introduce unread/unset custom flags or variables** that depend on external `on_actions` loops.

## 2. Canonical Modern Kaiserreich (1.5+) Tag Table

Always use modern KR tags (do **not** reintroduce deprecated `CSA` / `TEX` / `PSA`):

| Group | Tags | Notes |
|---|---|---|
| Union of Britain | `ENG`, `GBP` | British Isles syndicalist / Britain rework tags |
| Commune of France | `FRA` | Metropolitan France |
| German Empire | `GER` | Reichspakt lead |
| Austrian Empire | `AUS` | Bohemian-Austrian industrial core (`CZE` ammo shares `AUS`/`CZE`) |
| Russia | `RUS` | Uses `Suvorov` heavy line; `V-2` diesel gated by Kharkov (`state 221`), `date > 1941.6.1`, or `num_of_military_factories > 55` |
| Italian States | `ITA`, `SRI`, `SIC`, `VNC`, `PAP`, `SRD` | All 6 Italian peninsula KR tags |
| American Factions (2ACW) | `USA`, `WCA`, `APG`, `ACC`, `NEE` | `WCA` (Workers' Congress), `APG` (American People's Gov.), `ACC` (Constitutionalist Coalition), `NEE` (New England) |
| British Exiles / Canada | `IMP`, `CAN` | `IMP` (Exile Empire / Dominion of Canada) + `CAN` (independent Canada) |
| Empire of Japan | `JAP` | Island lightweight armor & combined fleet |
| National France | `NFA` | Algiers exile line + Sahara kits |

## 3. Cross-Platform Agent & macOS/Windows HOI4 Optimization Guardrails

1. **Zero hardcoded OS paths**: Never hardcode `E:\SteamLibrary\...`, `C:\Users\...`, or `/Users/...` in Python scripts. Always import `tools/env_paths.py` (`get_repo_root()`, `resolve_bice_dir()`, `resolve_hoi4_mod_dir()`, `load_offline_snapshot()`).
2. **Offline-first reproducibility**: Every build, art, and audit script MUST run cleanly without Steam Workshop files installed (falling back to `adaptation/bice_12_10_1_offline_snapshot.json`), while seamlessly upgrading to live BICE `12.10.1` files when `--bice` or `BICE_DIR` is provided.
3. **Strict macOS / Linux Case-Sensitivity**: All `texturefile` paths in `interface/*.gfx`, `icon` references, and file paths MUST match exact on-disk casing and use forward slashes `/` only. `tools/audit_bice_kr.py` enforces exact case checks via `os.listdir()` even on case-insensitive filesystems.
4. **Line endings & encodings**:
   - `.txt`, `.gfx`, `.gui`, `.mod`, `.py`, `.md`, `.json`: **UTF-8 (no BOM)** + **`LF` (`\n`)**.
   - `localisation/**/*.yml`: **UTF-8 WITH BOM (`EF BB BF`)** + **`LF` (`\n`)**.
5. **macOS Metal / OpenGL & Windows DirectX DDS compatibility**:
   - All `.dds` textures use standard uncompressed 32-bit `A8R8G8B8` (128-byte header, exact `128 + W*H*4` bytes, multiple-of-4 dimensions).
   - Never ship `.DS_Store`, `._*` AppleDouble files, or `Thumbs.db` in mod packages.
6. **Progression & Performance**:
   - Never dump 1940–1945 HTD/HSD variants at `on_startup`; trigger variant creation via technology `on_research_complete` so human players, AI, and dynamically spawned civil-war tags (`WCA`, `APG`, `ACC`, `NEE`) all receive historical presets cleanly and without duplication.
   - Keep `common/scripted_triggers/` lean and stateless to minimize daily AI tick overhead on both Apple Silicon macOS and Windows.

## 4. Standard Cross-Platform Commands (macOS / Linux / Windows)

```bash
# Install minimal Python dependency (Pillow)
python3 -m pip install -r requirements.txt

# 1. Regenerate mod content, stateless AI, and specs (auto-detects BICE or uses offline snapshot)
python3 tools/build_bicekr_content.py

# 2. Regenerate DDS textures, tech/equipment/module (GFX_EMI_*) sprites
python3 tools/generate_art.py

# 3. Run full static + semantic + case-sensitivity + slot-compatibility + zero-dead-flag audit
python3 tools/audit_bice_kr.py

# 4. Build & deploy integrated overlay for macOS or Windows HOI4 Launcher
python3 tools/build_integrated_mod.py --install-launcher-mod
# Or specify explicit paths:
python3 tools/build_integrated_mod.py --bice "/path/to/1851181613" --out "/path/to/BICE-KR_local_test"
```
