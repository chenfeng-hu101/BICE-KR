-- BICE-KR AI Combat Discipline Defines
-- Prevents AI from launching hopeless offensive battleplans at a major numerical or
-- supply disadvantage and grinding all infantry/armor equipment to zero (e.g. Entente
-- Southern France beachheads, stalemated European fronts).
-- Every key below is verified verbatim against `common/defines/00_defines.lua` (NAI).

-- Do not activate battleplans at 0.45 force ratio (>2:1 disadvantage); require ~0.68 parity
-- (calibrated so pre-war civil wars & real offensives still launch while suicide beachheads stay blocked)
NDefines.NAI.PLAN_ACTIVATION_SUPERIORITY_AGGRO = 0.68
NDefines.NAI.PLAN_VALUE_TO_EXECUTE = 0.20

-- Abort grinding plans when divisions are genuinely depleted without freezing civil-war militias
NDefines.NAI.PLAN_FACTION_WEAK_TO_ABORT = 0.15
NDefines.NAI.STR_UNIT_WEAK = 0.48
NDefines.NAI.STR_UNIT_NORMAL = 0.68

-- Cancel clearly losing attacks without prematurely halting breakthroughs
NDefines.NAI.CANCEL_COMBAT_DISADVANTAGE_RATIO = 1.45
NDefines.NAI.CANCEL_COMBAT_MIN_DURATION_HOURS = 24

-- Switch to careful stance when meaningfully disadvantaged and respect poor beachhead supply/org
NDefines.NAI.AGGRESSIVENESS_CHECK_CAREFUL = 0.70
NDefines.NAI.ATTACK_HEAVILY_DEFENDED_LIMIT = 1.95
NDefines.NAI.FRONT_EVAL_UNIT_SUPPLY_AND_ORG_LACK_IMPACT = 0.25
