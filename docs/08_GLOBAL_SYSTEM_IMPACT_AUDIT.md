# 全局系统联动审查与修改报告（Global System Impact Audit）

本报告记录针对 `BICE-KR`（基于 `Blackice HOI IV TEST 12.10.1` + `Kaiserreich`）新增坦克底盘、全口径坦克主炮基础弹药（APCBC/APHE）、十国特色装甲子系统与海军体系后，对全游戏关联子系统的全面检查与修复结论。

## 全局影响矩阵

| 子系统 | 是否需要联动修改 | 检查结论与具体处理 |
|---|---|---|
| **1. 陆军营连编制（`common/units/*.txt`）** | 无需改动文件（自动兼容） | `BICE 12.10.1` 装甲/自行火炮/歼击车营连均按 `trm_*_tank_chassis` **原型（archetype）** 需求装备，只要新底盘正确声明 `archetype` 与 `module_slots = inherit` 即可自动编入师级编制与补给。 |
| **2. 底盘/船体继承与预设槽位（`bicekr_tank_chassis.txt` / `bicekr_ship_hulls.txt` / `bicekr_hsd_naval_effects.txt`）** | **必须修改（已修复）** | 原先缺少 `module_slots = inherit` 与 `default_modules` / `parent`，且潜艇误用 `fixed_ship_hullform_slot`、航母未填 `fixed_ship_flightdeck_slot`。现已为全部 44 个底盘补齐 `module_slots = inherit` + 有效 `default_modules`（含 0 钨 `APCBC`），为全部 40 个船体补齐 `parent` + `module_slots = inherit`，并修正潜艇 `fixed_ship_sub_hull_slot` / 鱼雷槽与航母飞行甲板槽。 |
| **3. 国策科研加速卡（`common/national_focus/*.txt`）** | **通过科技分类对齐（已修复，零侵入 KR 国策）** | 扫描 `kr_blackice` 十国 126 个国策文件发现，KR 加速卡高频使用 `armor_tech`、`armor_chassis`、`armor_tech_component`、`cat_anti_tank`、`naval_equipment`、`bb_tech`、`cv_tech`、`cl_tech`、`dd_tech`、`ss_tech`、`naval_engine`、`naval_firecontrol`、`naval_antiair`、`naval_sub_equipment`、`naval_battery_heavy/light`。现已将全部 178 项 `tech_bicekr_*` 科技精细映射至上述 `BICE 12.10.1` 合法分类，无需覆盖 KR 原版国策文件即可 100% 吃满加速卡。 |
| **4. MIO 军工组织（`common/military_industrial_organization/`）** | 自动联动（已通过分类对齐） | `BICE 12.10.1` 的 43 个 MIO 文件按 `mio_cat_eq_*` 原型组与 `cat_light/medium/heavy_armor`、`armor_tech_special` 等科研分类生效；完成第 2、3 项修复后，现有 MIO 与通用 MIO 自动对 `BICE-KR` 科技与装备生效。 |
| **5. AI 刷兵编制（`common/ai_templates/`）** | **必须新增（已完成）** | `BICE 12.10.1` 原生仅含 `SOV`/`CZE`，缺少 `RUS`/`AUS`/`NFA`/`SRI/SIC/VNC`/`CSA/TEX/PSA/NEE` 装甲编制。已新增 [bicekr_ai_templates_10nations.txt](../common/ai_templates/bicekr_ai_templates_10nations.txt)（20 套中坦/重坦/骑兵坦师级编制，覆盖 17 个 KR TAG，190 条营连引用全部通过 `12.10.1` 实盘校验）。 |
| **6. AI 装备设计器（`common/ai_equipment/`）** | **必须新增（已完成）** | `BICE 12.10.1` 仅有 7 国海军蓝图，不含 `RUS`/`AUS`/`CAN`/`NFA`/`SRI+`/`CSA+` 且不认识 `bicekr_ship_*`。已新增 [bicekr_ai_equipment_10nations.txt](../common/ai_equipment/bicekr_ai_equipment_10nations.txt)（40 套十国舰船 AI 蓝图，全部模块通过实盘校验）。 |
| **7. AI 装备生产与兵种比例（`common/ai_strategy/`）** | **必须新增（已完成）** | 已新增 [bicekr_ai_production_10nations.txt](../common/ai_strategy/bicekr_ai_production_10nations.txt)（10 套分国别 `role_ratio`、`equipment_production_factor`、`equipment_variant_production_factor` 与海军 `unit_ratio`），引导 AI 优先生产挂载 0 钨 `APCBC` 的 `bicekr_chassis_*` 底盘与特色舰船，避免因缺钨卡死产线。 |
| **8. 弹药范围限定（仅坦克主炮）** | **已完成** | 仅 114 门坦克主炮（`trm_weapon_c` + 20mm `trm_weapon_ac`）生成 228 个 `APCBC`/`APHE` 弹药模块；62 门榴弹炮/突击炮/防空炮/反坦克步枪已排除。 |
