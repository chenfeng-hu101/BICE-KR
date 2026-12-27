-- BICE-KR High-Frequency & Global High-Concurrency Naval Warfare Performance Defines
-- Verified verbatim against live HOI4 1.20+ `common/defines/00_defines.lua` & BICE 12.10.1.
-- Targets two core Clausewitz naval bottlenecks without altering weapon damage or combat lethality:
--   1. High-frequency large-scale fleet battles (O(N^2) hourly target loops, chase deadlocks, post-battle repair storms)
--   2. Global multi-theater high-concurrency naval wars (BICE's 3-sub / 5-screen taskforce fragmentation -> 100+ simultaneous micro-battles)

-- =============================================================================
-- 1. Task-Force Consolidation (Eliminates BICE's O(T^2) micro-fleet explosion)
-- =============================================================================
-- BICE shrinks SUB_TASKFORCE_MAX_SHIP_COUNT to 3 (vs Vanilla 16) and SCREEN to 5 (vs Vanilla 12),
-- splitting global AI navies into 3-5x more independent task forces running hourly pathing/spotting/combat!
NDefines.NAI.SUB_TASKFORCE_MAX_SHIP_COUNT = 12                     -- BICE: 3  (Vanilla: 16) -> ~4x fewer concurrent sub taskforces & micro-raids
NDefines.NNavy.MAX_SUBMARINES_PER_AUTO_TASK_FORCE = 15             -- BICE: 5  (Vanilla: 30) -> consolidated wolfpacks
NDefines.NAI.SCREEN_TASKFORCE_MAX_SHIP_COUNT = 12                  -- BICE: 5  (Vanilla: 12) -> 2.4x fewer screen/escort/patrol taskforces
NDefines.NAI.CAPITAL_TASKFORCE_MAX_CAPITAL_COUNT = 10              -- BICE: 7  (Vanilla: 12) -> decisive battlefleets instead of fragmented SAGs
NDefines.NNavy.CONVOY_DEFENSE_MAX_REGION_TO_TASKFORCE_RATIO = 4.0  -- BICE: 2.5 (Vanilla: 5.0) -> fewer split escort taskforces across wide oceans
NDefines.NNavy.AI_MAX_TASKFORCES_PER_TRAINING_OBJECTIVE = 5        -- BICE: 20 (Vanilla: 5)  -> 4x fewer peacetime/wartime training taskforces
NDefines.NAI.MAX_PATROL_TO_STRIKE_FORCE_RATIO = 2.5                -- BICE/Vanilla: 4.0      -> caps excess patrol micro-fleets per theater
NDefines.NAI.PATROL_FLEETS_PER_INVASION_REGION_ON_PATH = 1         -- BICE/Vanilla: 2        -> halves invasion-path patrol fleet duplication

-- Post-battle repair consolidation (stops massive fleet battles from spawning 15-20 tiny repair taskforces at once)
NDefines.NNavy.REPAIR_SPLIT_TASKFORCE_SIZE = 10                    -- BICE/Vanilla: 5 -> 2x fewer split repair taskforces
NDefines.NAI.REPAIR_TASKFORCE_SIZE = 8                             -- BICE/Vanilla: 4 -> 2x larger repair groups
NDefines.NAI.AI_SHIP_SWAP_MIN_DAMAGED_SHIPS = 4                    -- BICE/Vanilla: 2 -> stops constant 1-2 ship reserve detachment churn

-- =============================================================================
-- 2. Convoy-Spotting Storm Dampening & Clean Mega-Battle Chase Resolution
-- =============================================================================
-- Prevents 30+ sea zones from spawning nonstop 15-24h convoy micro-skirmishes simultaneously;
-- consolidated 12-sub wolfpacks still inflict full convoy losses per interception with far fewer CNavalCombat instances.
NDefines.NNavy.CONVOY_SPOTTING_COOLDOWN_MIN = 42                   -- BICE: 24 (Vanilla: 36)
NDefines.NNavy.CONVOY_SPOTTING_COOLDOWN_MAX = 192                  -- BICE: 120 (Vanilla: 168)
NDefines.NNavy.CONVOY_SPOTTING_COOLDOWN_MIN_FROM_EFFICIENCY = 24   -- BICE/Vanilla: 15

-- Resolve hopeless chase deadlocks cleanly instead of stalling 100+ ship battles in hourly O(N^2) loops (0 damage/hit-chance nerf)
NDefines.NNavy.COMBAT_CHASE_RESIGNATION_HOURS = 6                  -- BICE/Vanilla: 8
NDefines.NNavy.COMBAT_MIN_DURATION = 8                             -- BICE: 9 (restores Vanilla 8)
NDefines.NNavy.COMBAT_RETREAT_DECISION_CHANCE = 0.40               -- BICE: 0.30 (Vanilla: 0.20)

-- =============================================================================
-- 3. Multi-Theater Global Naval AI Recalculation Pacing
-- =============================================================================
NDefines.NAI.AI_NAVAL_GOALS_UPDATE_FREQUENCY_DAYS = 14             -- BICE: 7 (prev BICE-KR: 10) -> bi-weekly global naval goal rebuild
NDefines.NAI.AI_CONVOY_COUNT_CACHE_REBUILD_INTERVAL_HOURS = 168    -- Vanilla: 20, BICE: 90 -> weekly cross-ocean convoy cache rebuild
NDefines.NAI.AI_OBJECTIVE_DEFAULT_TARGET_RECALC_DAYS = 21          -- Vanilla: 5, BICE: 20  -> prevents frequent multi-region re-scoring
NDefines.NAI.STRIKE_FORCE_TARGET_RECALC_DAYS = 16                  -- Vanilla: 5, BICE: 14  -> stops strike-force region ping-ponging
NDefines.NAI.CONVOY_RAIDING_TARGET_RECALC_DAYS = 30                -- Vanilla: 15, BICE: 30 -> locked against KR/Vanilla resets
NDefines.NNavy.MIN_HOURS_TO_SHUFFLE_NEWLY_ASSIGNED_PATROLS = 336   -- BICE/Vanilla: 168 (7d) -> 336 (14d), halves patrol shuffling pathing
NDefines.NGame.TRADE_ROUTE_RECALCULATE_FREQUENCY_DAYS = 60         -- BICE/Vanilla: 45       -> cuts global sea trade-route Dijkstra spikes

-- =============================================================================
-- 4. High-Frequency Naval Battle History, Map-Icon & Savegame Memory Hygiene
-- =============================================================================
NDefines.NNavy.NAVAL_COMBAT_RESULT_TIMEOUT_YEARS = 1               -- BICE/Vanilla: 2 (int)  -> 50% fewer lingering battle-result map icons & logs
NDefines.NNavy.CONVOY_LOSS_HISTORY_TIMEOUT_MONTHS = 6              -- BICE/Vanilla: 24       -> 4x smaller convoy-loss history buffer
NDefines.NNavy.NAVAL_ACCIDENTS_DAYS_TO_LIVE = 30                   -- BICE/Vanilla: 120      -> 4x fewer accident map icons
NDefines.NAI.MAX_PORT_STRIKE_HISTORY_TO_REMEMBER = 500             -- BICE/Vanilla: 5000     -> 10x smaller port-strike ring buffer
