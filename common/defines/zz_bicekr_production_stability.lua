-- BICE-KR Production Stability & MIO Defines
-- Calibrated strictly to our mod's (kr_blackice) industrial & production-efficiency baseline
-- (mirrors zz_KR_production_stability_727.lua & KR_RUS_735_mio_ai.lua).

NDefines.NAI.PRODUCTION_EQUIPMENT_SURPLUS_FACTOR = 0.30
NDefines.NAI.PRODUCTION_EQUIPMENT_SURPLUS_FACTOR_GARRISON = 0.35
NDefines.NAI.PRODUCTION_LINE_SWITCH_SURPLUS_NEEDED_MODIFIER = 0.40
NDefines.NIndustrialOrganisation.FUNDS_FROM_MANUFACTURER_PER_IC_PER_DAY = 0.25

-- Unify focus point scale with Kaiserreich 1.5+ (7 days per cost point across all 100+ KR nations).
-- Overrides BICE 12.10.1's FOCUS_POINT_DAYS = 1; BICE-KR Austria focuses use exact /7 week-scale (1/2/3/4/5 = 7/14/21/28/35 days).
NDefines.NFocus.FOCUS_POINT_DAYS = 7
