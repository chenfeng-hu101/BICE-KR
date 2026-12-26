# 全局系统联动与无状态自包含 AI 架构报告（Stateless Native-Trigger AI）

本报告记录 `BICE-KR`（`Blackice 12.10.1` × `Kaiserreich 1.5+`）全面重构为**零外部状态依赖、仅使用 HOI4 原生触发器、面向 macOS 与 Windows 双端高性能运行**的自包含 AI 体系。

## 一、为何彻底替换旧版 `kr_blackice` 有状态 `KR_*` 体系

在静态与语义审查中，旧 `kr_blackice` 移植文件暴露出以下不可忽视的运行时问题：
1. **166 个自定义旗标与 67 个自定义变量从未在仓内写入**：如 `kr684_stock_*`、`kr412_selected_armor`、`kr381_armor_goal`、`HSD_GER_kr118_naval_*`，导致 23 套标准步兵、105 套奥地利装甲、33 艘德舰蓝图与装甲配额全部在实机中静默失活。
2. **新旧 KR TAG 割裂与重复超前科研**：旧脚本混用 `CSA/TEX/PSA/CAN` 与 `WCA/APG/ACC/IMP`，且 `KR_GER_armor_116.txt` 叠加 5 条重复规则从 1936 年强推 1941–1942 年科技。
3. **每日 AI 逻辑帧开销过高**：23 份超长 `scripted_triggers`（含 220 KB `KR_standards_684.txt` 与 171 KB `KR_US_armour_499.txt`）、每日 180 条 `can_research` 策略以及 `any_owned_state` 状态遍历显著拖慢 macOS/Windows 每日 tick。

本次重构彻底清除了原 **48 份**旧 `kr_blackice` 有状态 `KR_*.txt` 移植文件，并进一步实施 Clausewitz 引擎级运行时性能优化（懒加载原生 `ai_will_do` 取代 178 条每日科研策略、全仓 0 处 `any_owned_state` 州遍历、100% 严格 `allowed` 标签过滤、O(1) 短路触发器排序、同型底盘自动退场防产线抖动）。

## 二、新架构子系统总览

| 子系统 | 实现文件 | 规模 | 触发器与性能设计要点 |
|---|---|---:|---|
| **1. 原生触发器与事件同步层** | [bicekr_triggers.txt](../common/scripted_triggers/bicekr_triggers.txt)<br>[bicekr_on_actions.txt](../common/on_actions/bicekr_on_actions.txt) | 20 个触发器 | 100% 实盘 KR 1.5+ TAG（含 `IMP`/`GBP`/`LOM`，零 `CAN`/`CSA`/`TEX`/`PSA`）+ O(1) `num_of_naval_factories > 0` + 纯 `has_tech` 非设计器就绪判断（`has_design_based_on` 严格仅限 `trm_*_chassis`）+ 事件驱动自动同步 BICE `*_armor` 科技页旗标 |
| **2. 十国步兵 AI 模板** | [bicekr_ai_templates_infantry.txt](../common/ai_templates/bicekr_ai_templates_infantry.txt) | 30 套编制 | 10 国 × Tier 1/2/3，O(1) `date`/`has_tech`/`has_war`/库存变量前置短路，避免无谓 `has_design_based_on` 扫描 |
| **3. 十国装甲 AI 模板** | [bicekr_ai_templates_armor.txt](../common/ai_templates/bicekr_ai_templates_armor.txt) | 30 套编制 | 10 国中坦基础/支援配齐/重坦三档编制，0 嵌套 `modifier`、0 重复 `has_design_based_on`、和平或底盘库存 `> 48` 短路优先 |
| **4. 十国舰船 AI 蓝图** | [bicekr_ai_equipment_naval.txt](../common/ai_equipment/bicekr_ai_equipment_naval.txt) | 40 套蓝图<br>（39 角色组） | 按 `(nation, naval_role)` 合并角色块并按年代升序设 `priority`（匹配 BICE 原生格式），全部 40 艘新舰船严格绑定解锁科技 `has_tech` |
| **5. 科研与产线/配额策略** | [bicekr_ai_research.txt](../common/ai_strategy/bicekr_ai_research.txt)<br>[bicekr_ai_production_and_quotas.txt](../common/ai_strategy/bicekr_ai_production_and_quotas.txt) | 2 条科研<br>65 条产线/配额 | 全部 178 项 BICE-KR 科技下沉至原生懒加载 `ai_will_do`（每日开销归零）；全部 44 项新底盘通过 `priority = 7200..10575` 由引擎原生 C++ 自动换代（移除 44 条冗余日常策略，大国慢尾线程再降 ~40%）；全部 67 条策略 100% 带 `allowed` 拦截、0 州循环 |
