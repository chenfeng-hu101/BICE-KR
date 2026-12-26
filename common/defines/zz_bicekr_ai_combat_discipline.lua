-- BICE-KR AI Combat Discipline Defines
-- Prevents AI from launching hopeless offensive battleplans at a major numerical or
-- supply disadvantage and grinding all infantry/armor equipment to zero (e.g. Entente
-- Southern France beachheads, stalemated European fronts).
-- Every key below is verified verbatim against `common/defines/00_defines.lua` (NAI).

-- Do not activate battleplans at 0.45 force ratio (>2:1 disadvantage); require near-parity (0.85)
NDefines.NAI.PLAN_ACTIVATION_SUPERIORITY_AGGRO = 0.85
NDefines.NAI.PLAN_VALUE_TO_EXECUTE = 0.35

-- Abort grinding plans earlier when divisions lose equipment strength
NDefines.NAI.PLAN_FACTION_WEAK_TO_ABORT = 0.20
NDefines.NAI.STR_UNIT_WEAK = 0.65
NDefines.NAI.STR_UNIT_NORMAL = 0.80

-- Cancel losing attacks sooner instead of bleeding equipment for 48+ hours
NDefines.NAI.CANCEL_COMBAT_DISADVANTAGE_RATIO = 1.25
NDefines.NAI.CANCEL_COMBAT_MIN_DURATION_HOURS = 24

-- Switch to careful stance when locally disadvantaged and respect poor beachhead supply/org
NDefines.NAI.AGGRESSIVENESS_CHECK_CAREFUL = 0.85
NDefines.NAI.ATTACK_HEAVILY_DEFENDED_LIMIT = 1.95
NDefines.NAI.FRONT_EVAL_UNIT_SUPPLY_AND_ORG_LACK_IMPACT = 0.25
