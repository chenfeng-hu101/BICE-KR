# 全局系统联动与无状态自包含 AI 架构报告（Stateless Native-Trigger AI）

本报告记录 `BICE-KR`（`Blackice 12.10.1` × `Kaiserreich 1.5+`）全面重构为**零外部状态依赖、仅使用 HOI4 原生触发器、面向 macOS 与 Windows 双端性能优化**的自包含 AI 体系。

## 一、为何彻底替换旧版 `kr_blackice` 有状态 `KR_*` 体系

在静态与语义审查中，旧 `kr_blackice` 移植文件暴露出以下不可忽视的运行时问题：
1. **166 个自定义旗标与 67 个自定义变量从未在仓内写入**：如 `kr684_stock_*`、`kr412_selected_armor`、`kr381_armor_goal`、`HSD_GER_kr118_naval_*`，导致 23 套标准步兵、105 套奥地利装甲、33 艘德舰蓝图与装甲配额全部在实机中静默失活。
2. **新旧 KR TAG 割裂与重复超前科研**：旧脚本混用 `CSA/TEX/PSA/CAN` 与 `WCA/APG/ACC/IMP`，且 `KR_GER_armor_116.txt` 叠加 5 条重复规则从 1936 年强推 1941–1942 年科技。
3. **每日 AI 逻辑帧开销过高**：23 份超长 `scripted_triggers`（含 220 KB `KR_standards_684.txt` 与 171 KB `KR_US_armour_499.txt`）以及单行 71 KB 的 `KR_AUS_armor_412.txt` 显著拖慢 macOS/Windows 每日 tick。

本次重构彻底清除了原 **48 份**旧 `kr_blackice` 有状态 `KR_*.txt` 移植文件（23 份触发器、14 份策略、7 份编制、2 份自定义营连、1 份舰船蓝图及旧 `bicekr_ai_equipment_10nations.txt`），并重建为 5 个精简、人类与 Agent 均可清晰阅读的无状态模块。

## 二、新架构子系统总览

| 子系统 | 实现文件 | 规模 | 触发器与设计要点 |
|---|---|---:|---|
| **1. 原生触发器层** | [bicekr_triggers.txt](../common/scripted_triggers/bicekr_triggers.txt) | 20 个触发器 | 纯现代 KR 1.5+ TAG 路由（`ENG/GBP`、`USA/WCA/APG/ACC/NEE`、`IMP/CAN`、`ITA/SRI/SIC/VNC/PAP/SRD` 等）+ `has_tech`/`has_design_based_on`/`any_owned_state`/`controls_state` 零旗标判定 |
| **2. 十国步兵 AI 模板** | [bicekr_ai_templates_infantry.txt](../common/ai_templates/bicekr_ai_templates_infantry.txt) | 30 套编制 | 10 国 × Tier 1/2/3，100% 选用 BICE `12.10.1` 原生营连（零未本地化全局污染单位）；Tier 1 保守禁野战换装，Tier 2/3 按我方工业体量开启库存门控（和平或步枪 `> 2200/3200/3500`） |
| **3. 十国装甲 AI 模板** | [bicekr_ai_templates_armor.txt](../common/ai_templates/bicekr_ai_templates_armor.txt) | 30 套编制 | 10 国中坦基础/支援配齐/重坦三档编制，多行规范缩进、0 嵌套 `modifier`、底盘库存 `> 48` 或和平允许野战换装 |
| **4. 十国舰船 AI 蓝图** | [bicekr_ai_equipment_naval.txt](../common/ai_equipment/bicekr_ai_equipment_naval.txt) | 40 套蓝图 | 全部 40 艘新舰船与对应解锁海军科技 `has_tech` 严格绑定；全部舰型（`BB/CV/CVL/CA/CL/DD/DE/SS`）100% 严格匹配 BICE `12.10.1` 船体代次槽位 |
| **5. 科研与产线/配额策略** | [bicekr_ai_research.txt](../common/ai_strategy/bicekr_ai_research.txt)<br>[bicekr_ai_production_and_quotas.txt](../common/ai_strategy/bicekr_ai_production_and_quotas.txt) | 180 条科研<br>109 条产线/配额 | 严格按 `start_year - 1` 对齐、0 重复叠加；使用原生 `tank_assembly` 建筑计数与 `building_target` 引导装配厂/船坞建设；增量式 `min_factories` 防叠加膨胀（`4→8`、`2→4`）；原生 `check_expr` 控制自行火炮/歼击车 `180/240` 辆平滑停产 |
