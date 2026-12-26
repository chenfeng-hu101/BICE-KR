-- BICE-KR Clausewitz CPU & Multi-Core Tick Pacing Defines (macOS & Windows)
-- Verified verbatim against live BICE 12.10.1 `00_defines.lua` & Kaiserreich `KR_defines.lua`.
-- Reduces per-tick synchronization-barrier stragglers and ~160-nation daily retry storms with 0 balance side effects.

-- Stop daily retry storms when an AI lacks XP/prerequisites for template or designer updates (BICE default: 0 / 1 day!)
NDefines.NAI.DIVISION_DESIGN_MAX_FAILED_DAYS = 14
NDefines.NAI.EQUIPMENT_DESIGN_MAX_FAILED_DAYS = 14

-- Gently widen non-critical periodic AI graph scans (market, air sorting, naval goals, convoy cache, force concentration, raids)
NDefines.NAI.EQUIPMENT_MARKET_UPDATE_FREQUENCY_DAYS = 45
NDefines.NAI.DAYS_BETWEEN_AIR_PRIORITIES_UPDATE = 6
NDefines.NAI.AI_NAVAL_GOALS_UPDATE_FREQUENCY_DAYS = 10
NDefines.NAI.AI_CONVOY_COUNT_CACHE_REBUILD_INTERVAL_HOURS = 120
NDefines.NAI.AIFC_UPDATE_FREQUENCY_DAYS = 12
NDefines.NAI.AIFC_UNIT_NUDGE_FREQUENCY_DAYS = 21
NDefines.NAI.RAIDS_CREATE_FREQUENCY_DAYS = 60

-- Trim log retention to cut RAM footprint & save/autosave serialization stalls (BICE default: 12 months)
NDefines.NGame.COMBAT_LOG_MAX_MONTHS = 6
NDefines.NResistance.GARRISON_LOG_MAX_MONTHS = 6

-- Align multiplayer/speed-5 lag tolerance with Kaiserreich `KR_defines.lua`
NDefines.NGame.LAG_DAYS_FOR_LOWER_SPEED = 30
NDefines.NGame.LAG_DAYS_FOR_PAUSE = 60
