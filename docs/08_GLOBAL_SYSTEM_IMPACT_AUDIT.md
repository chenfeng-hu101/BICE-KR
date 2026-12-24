# 全局系统联动审查与原有 AI 体系适配优化报告

本报告记录针对 `BICE-KR`（基于 `Blackice HOI IV TEST 12.10.1` + `Kaiserreich`）沿用原 `kr_blackice` 既有 AI 编制、刷兵、生产与升级体系后的**适配性修改**与**针对性优化**。

## 一、全子系统联动总览

| 子系统 | 处理方式 | 关键变更与审核结果 |
|---|---|---|
| **1. 陆军营连编制**（`common/units/`） | 沿用原 KR 支援单位 | 搬运原 [KR_RUS_support_330.txt](../common/units/KR_RUS_support_330.txt) 与 [KR_major_tracked_support_342.txt](../common/units/KR_major_tracked_support_342.txt)（团属步炮/反坦/防空与履带支援连），并与 `BICE 12.10.1` `trm_*` 原型完全兼容。 |
| **2. 底盘 / 船体模块槽继承与 HSD** | 适配修复 | 全部 44 个 `bicekr_chassis_*` 补齐 `module_slots = inherit` + 有效 `default_modules`（含 0 钨 `APCBC`）；40 个 `bicekr_ship_*` 补齐 `parent` + `module_slots = inherit`；修正潜艇 `fixed_ship_sub_hull_slot`/鱼雷槽与航母飞行甲板槽。 |
| **3. 国策加速卡 & MIO** | 科技分类精细对齐（零侵入 KR 国策） | 178 项 `tech_bicekr_*` 科技精细映射至 KR 国策与 `12.10.1` MIO 真实使用的全部细粒度分类（`armor_chassis`/`cat_medium_armor`/`cat_heavy_armor`/`bb_tech`/`cv_tech`/`dd_tech`/`ss_tech` 等）。 |
| **4. 原有 AI 模板（7 个 `KR_*` 文件）** | **沿用并定向优化** | 撤销另起炉灶的独立模板，完整搬运 `KR_AUS_armor_412`、`KR_AUS_formations_380`、`KR_major_formations_342`、`KR_RUS_armor_365`、`KR_RUS_formations_330`、`KR_standards_684`、`KR_tracked_ai_356` 及 23 个传递依赖 `scripted_triggers`，1,726 条营连引用全部通过校验。 |
| **5. AI 舰船蓝图（`common/ai_equipment/`）** | 沿用 GER + 补齐十国 | 完整保留原 [KR_GER_naval_118.txt](../common/ai_equipment/KR_GER_naval_118.txt)（33 艘德舰蓝图），并以 [bicekr_ai_equipment_10nations.txt](../common/ai_equipment/bicekr_ai_equipment_10nations.txt) 补齐十国 40 艘新舰船蓝图（共 73 套全部校验通过）。 |
| **6. 原有 AI 刷兵、产线与科研（14 个 `KR_*` 文件）** | **沿用并定向优化** | 撤销独立产线文件，完整沿用 `KR_tank_continuity_558`、`KR_tracked_ai_356`、`KR_major_air_armour_350`、`KR_major_production_342`、`KR_RUS_production_330`、`KR_RUS_procurement_432`、`KR_AUS_armor_412`、`KR_AUS_arms_355`、`KR_ENG_continental_armour_444`、`KR_GER_armor_116`、`KR_SRI_armour_676`、`KR_ai_shipyard_policy_396`，并按原架构重建 [KR_tank_upgrade_365.txt](../common/ai_strategy/KR_tank_upgrade_365.txt)（44 条底盘换代）与 [KR_major_armour_research_398.txt](../common/ai_strategy/KR_major_armour_research_398.txt)（178 条科研引导）。 |

## 二、针对原有模板、刷兵与装备生产的 6 项核心优化

1. **修复 `KR_AUS_armor_412.txt` 中 105 处嵌套 `modifier` 语法缺陷**：原文件把 `modifier = { factor = 0 ... }` 错误嵌套在 `modifier = { add = ... }` 内部导致解析报错与奥地利装甲配额失效，现已用括号深度解析器全部平铺为合法同级 `modifier`（嵌套错误 `105 → 0`）。
2. **打破 `can_upgrade_in_field = { always = no }` 造成的野战换装僵死**：
   - `KR_standards_684.txt`：保留 1 级基础师保守策略，为 15 个 2/3 级主力步兵师开启安全的装备门控野战换装（和平或步枪库存 `> 2200`）。
   - `KR_AUS_armor_412.txt`：为 70 个 `_supported` / `_signals` 装甲师开启装备就绪后的野战补齐支援连。
   - `KR_tracked_ai_356.txt`（28 个）与 `KR_RUS_armor_365.txt`：改为底盘库存 `> 36` 或和平态允许野战换装。
3. **放宽 `KR_major_formations_342.txt` & `KR_RUS_formations_330.txt` 过严的 12 项边缘库存卡死**：保留步枪/火炮/坦克核心门槛，将马匹/挽马/军服/炮车等边缘门槛下调 35%，避免因缺几匹挽马导致整师永久拒绝换装。
4. **平滑 `KR_tank_continuity_558.txt` 刷兵配额悬崖并补齐重坦/骑兵坦训练**：保留原 `kr684_armour_quota_full` 与 `kr381_armor_goal` 总控框架，新增 `kr558_bicekr_heavy_cavalry_training`（解锁重坦/高级中坦/骑兵坦后自动挂钩训练）、临近上限前 3 师的软减速带（`kr724_bicekr_soft_taper_armor_training`），并适度上调大国战时硬上限（`AUS 19→24`、`RUS 35→42`、`SRI 7→10`）。
5. **消除 `KR_tracked_ai_356.txt` 产线反复启停导致的效率归零**：将 29 处自行火炮/歼击车/突击炮的停产库存上限由 `75` 辆提升至 `180` 辆，稳住产线生产效率。
6. **彻底清除 536+ 处失效旧 ID 并补全十国海军船坞策略**：
   - 全部 43 处旧 `12.4.0` / `kr214` / `kr330` / `kr342` / `kr384` 触发器科技名、24 处 `kr116` / `kr201` / `kr355` 策略科技名、8 处 `kr092` / `kr206` 死旗标已精准映射到 `BICE 12.10.1` 与 `BICE-KR`。
   - `KR_ai_shipyard_policy_396.txt` 补齐 `AUS`、`VNC`、`CSA`、`TEX`、`PSA`、`NEE` 造船倾向。
   - 全部 3,973 条 `has_tech` / `can_research` / `research_tech` / `research_weight_factor` 引用经静态审核 **0 错误**。
