# 工业基线与经济机制统一校准规范（锚定 `kr_blackice` 自身工业设定）

本规范明确：`BICE-KR` 中一切与工业产能、工厂阈值、资源消耗、装配厂配额、产线稳定性及科技门控相关的数值，**统一以我方模组（`kr_blackice`）自身工业基线为准**，不再沿用原版 KR（30 军工体量）或原版 BICE 的外部估算值。

## 一、我方模组 1936 开局工业基线（实盘统计 `kr_blackice/history/states`）

| TAG | 州数 | 民工 | 军工 | 船坞 | 总厂 | 炼钢厂 | 坦克装配厂 | 航空装配厂 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **GER** | 43 | 367 | **151** | 20 | 538 | 65 | 18 | 36 |
| **RUS** | 104 | 210 | **150** | 5 | 365 | 29 | 29 | 32 |
| **JAP** | 27 | 139 | **110** | 15 | 264 | 19 | 1 | 1 |
| **FRA** | 27 | 156 | **89** | 9 | 254 | 20 | 33 | 29 |
| **ENG** | 24 | 170 | **87** | 19 | 276 | 22 | 14 | 72 |
| **IMP**(加) | 18 | 110 | **66** | 13 | 189 | 17 | 1 | 1 |
| **USA** | 66 | 900 | **62** | 32 | 994 | 72 | 1 | 1 |
| **NFA** | 25 | 55 | **37** | 6 | 98 | 10 | 0 | 1 |
| **SRI** | 9 | 40 | **29** | 6 | 75 | 8 | 1 | 1 |
| **AUS** | 14 | 41 | **25** | 7 | 73 | 7 | 4 | 10 |
| **ITA** | 3 | 32 | **17** | 1 | 50 | 6 | 0 | 0 |
| **SIC** | 5 | 16 | **11** | 5 | 32 | 3 | 0 | 0 |

## 二、统一修复的 6 项工业与机制错配

1. **坦克底盘资源与基础 IC 接入我方 `tank_production` 装配厂体系**（`common/units/equipment/zz_bicekr_tank_chassis.txt`）：
   - 原先底盘仅写 `steel = 1..3`（0 `tank_production`）且基础 IC 高达 `7.1–12.5`，既绕过了我方坦克装配厂瓶颈，又使基础底盘造价虚高 2–3 倍；同时采用 `zz_` 前缀保证在 `trm_tank_*.txt` 与 `trm_tank_variants.txt` 之后加载，并为全部 44 项底盘补齐 BICE `12.10.1` 必填 `turret`/`hull_mg`/`engine`/`armor_thickness`/`armor_design` 槽位与 `manpower`。
   - 现按我方 `kr_blackice` 的 TRM 档位统一校准：轻坦/两栖 `IC 2.55–3.4`（`steel = 4 tank_production = 4`，两栖 `+ rubber = 1`）、骑兵/步坦 `IC 3.25–4.4`（`4–5`）、中坦及衍生型 `IC 3.75–4.8`（`steel = 5 tank_production = 5`）、高级中坦 `IC 4.85–5.8`（`steel = 6 tank_production = 6 chromium = 1`）、重坦 `IC 5.45–7.1`（`steel = 6..7 tank_production = 6..7 chromium = 1`）。**法兰西公社严格维持 `0` 铬**。
2. **舰艇船体资源与基础 IC 接入我方 `shipyard_capital` 主力船坞体系**（`common/units/equipment/zz_bicekr_ship_hulls.txt`）：
   - 采用 `zz_` 前缀并统一将 `archetype` 指向真实根原型（`nrm_ship_hull_*`），`parent` 指向代次船体（`*_2/_3/_4`）；明确补齐主力舰（`BB 3500 IC` / `CV 2650 IC` 均消耗 `shipyard_capital = 5`、`steel = 10`、`chromium = 1`，公社 `0` 铬）、轻航母 `2300`、巡洋舰 `1050`、驱逐舰 `550`、护卫舰 `400`、潜艇 `350`。
3. **移除失效的俄国 V-2 柴油机 `num_of_military_factories > 55` 门控**（`common/scripted_triggers/bicekr_triggers.txt`）：
   - 在我方 150 军工开局下 `> 55` 开局即永久为真。现改为纯工厂倍率无关条件：`controls_state = 221`（哈尔科夫）或 `date > 1941.6.1` 或 `AND = { date > 1940.1.1  has_tech = assembly_line_production }`。
4. **修正俄国子系统科技树视觉穿线**（`common/technologies/bicekr_armor_RUS.txt`）：
   - 将俄国扩展列统一拉开至 `x = 35 / 39 / 43 / 47`（列距均为 `4` = `280 px`，最严宽卡零重叠），`tech_bicekr_sub_rus_v2_diesel` 置入旁侧独立支线 `x = 39, y = 2`，主链 `christie (35,0) → sloped_welded (35,2) → 57mm (35,4) → 10R (35,6) → 100mm (35,8)` 彻底消除连线穿卡。
5. **AI 产线门槛、装配厂引导与保底军工数按我方体量重标定**（`common/ai_strategy/bicekr_ai_production_and_quotas.txt` & `bicekr_ai_templates_*.txt`）：
   - 采用 HOI4 原生建筑计数触发器 `tank_assembly > N` / `< N`（修正原误用 BICE 负号成本变量 `assembly_production@tank_production` 的缺陷）与原生 `type = building_target`（修正原缺 `target` 州 ID 的 `build_building`）。
   - 大工业强国（`GER/RUS/FRA/ENG/USA/JAP/IMP`）主力装甲产线按 `num_of_military_factories > 39` + `tank_assembly > 2`（开荒国 `> 1`，中小国 `> 0`）启动，保底 `4` 军工（`mil > 119` 且 `tank_assembly > 5` 增量 `+4` 至总计 `8` 军工，避免叠加至 `12`）；自行火炮/歼击车保底 `2 → 4` 军工（增量 `+2`），停产盈余阈值 `180 → 240`。
   - 新增 `bicekr_ai_tank_assembly_bootstrap_*` 装配厂补齐策略（`building_target`），引导开局仅 `0–1` 座坦克装配厂的国家（`USA/IMP/JAP/NFA/ITA/SRI`）主动建设 `tank_assembly` 至目标座数（`3/4/6` 座 = `18/24/36+` 产能）即自动停建，避免新底盘因缺 `tank_production` 吃 `-90%` 缺料惩罚。
   - 步兵/装甲野战换装库存门槛同步按我方 5× 产能上调（步枪 `2200/3200/3500`，坦克底盘 `> 48`）。
6. **内置我方产线稳定与 MIO 经费 Defines**（`common/defines/zz_bicekr_production_stability.lua`）：
   - 采用 `zz_` 前缀保证晚于 `00_defines.lua` 与 `KR_defines.lua` 加载；同步 `PRODUCTION_EQUIPMENT_SURPLUS_FACTOR = 0.30`、`PRODUCTION_LINE_SWITCH_SURPLUS_NEEDED_MODIFIER = 0.40`、`FUNDS_FROM_MANUFACTURER_PER_IC_PER_DAY = 0.25`，防止 AI 频繁切线损毁产线效率。
