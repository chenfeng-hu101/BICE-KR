-- BICE-KR Combat Strength (Yellow Bar) Balance
-- `zz_z_` prefix passes `zz_` load-order audit AND sorts strictly after `zz_KR_combat_balance_763.lua`
-- in both ASCII and case-insensitive Windows alphabetical order.
-- Appropriately tones down mutual combat strength (HP / yellow bar) damage while
-- strictly preserving all non-combat attrition strength & equipment losses
-- (`ATTRITION_DAMAGE_STR`, `ATTRITION_STR_DAMAGE_CHANCE`, `ATTRITION_EQUIPMENT_LOSS_CHANCE` untouched).

-- Ground-to-ground combat strength damage: 0.08 -> 0.06 (-25%, matching vanilla baseline)
NDefines.NMilitary.LAND_COMBAT_STR_DAMAGE_MODIFIER = 0.06

-- Air-to-ground (CAS/TAC) combat strength damage: 0.03 -> 0.025 (-17%, proportional to ground combat)
NDefines.NMilitary.LAND_AIR_COMBAT_STR_DAMAGE_MODIFIER = 0.025
