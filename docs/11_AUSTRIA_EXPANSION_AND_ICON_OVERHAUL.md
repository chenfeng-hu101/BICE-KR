# BICE-KR 奥地利国策机制精细扩展与主要国家图标全量翻新说明

> 生成脚本：[build_austria_expansion.py](../tools/build_austria_expansion.py)、[generate_focus_idea_art.py](../tools/generate_focus_idea_art.py)、[build_major_icon_replacements.py](../tools/build_major_icon_replacements.py)

## 一、奥地利（AUS）国策树与机制移植与精细扩展

以 `kr_blackice` 的奥地利自建国策体系（`KR_AUS_federation_377` + `KR_AUS_imperial_joint_377`）为底稿，**保留全部既有流程与核心机制不变**（黑色星期一应对 → 1937 帝国大妥协与联邦整合 → 维也纳/多瑙河本土基建 → 联邦军备重整 → 四大皇冠领帝国联合开发树 → 陆海空三军改革 → 维也纳外交官邸与中欧共同主席团），干净移植至 `BICE-KR`（`KR 1.5+` + `BICE 12.10.1`）并完成精细补强：

### 1. 精细扩展的 18 项高价值国策（总计 168 项，0 坐标重叠）
- **经济与基建深化（3 项）**：
  - `AUS_EXP_danube_customs_union`（`多瑙河关税同盟`）：减消费品、加建造速度、+2 民工，解锁**多瑙河联邦建设委员会**决议组与霍夫堡签约剧情事件。
  - `AUS_EXP_alpine_hydro_grid`（`阿尔卑斯水电网`）：直建 2 座发电厂 + 1 座炼铝厂，缓解 BICE 前中期电力与铝业瓶颈。
  - `AUS_EXP_federal_railway_backbone`（`维也纳—布达佩斯—布拉格电气干线`）：全核心基建提升、-6% 补给消耗、+1 炼钢厂 +1 发电厂。
- **联邦国家建设与科研（3 项）**：
  - `AUS_EXP_imperial_council_charter`（`帝国科学院与理工联邦`）：+1 科研槽（上限 8 槽）+ 5% 科研速度 + 2 次电子科研加速。
  - `AUS_EXP_federal_civil_service`（`维也纳联邦文官体系`）：+0.15 政治点数、+6% 稳定度、+8% 非核心人力、+8% 征兵系数。
  - `AUS_EXP_crownland_integration_fund`（`皇冠领共同开发基金`）：提升皇冠领顺从度与凝聚力，解锁战时紧急军火总动员决议。
- **三军与 `BICE-KR` 特色装备直连（9 项）**：
  - `AUS_EXP_skoda_t21_t25_program`（`斯柯达 T-21/T-25 联邦中坦计划`）：2×100% 装甲科技加速 + 1500 斯柯达 MIO 资金 + 1 坦克装配厂 + 装甲攻速加成 + 米洛维采靶场事件。
  - `AUS_EXP_bohler_tank_destroyer`（`伯勒尔反装甲与零钨穿甲弹`）：2×100% 反坦加速 + 1200 伯勒尔 MIO 资金 + 隐藏穿甲加成。
  - `AUS_EXP_kuk_general_staff`（`重铸帝国总参谋部`）、`AUS_EXP_alpine_fortress_corps`（`帝国山地精锐军团`）、`AUS_EXP_danubian_blitz_doctrine`（`多瑙河诸兵种决战条令`）。
  - `AUS_EXP_danube_air_arsenal`（`多瑙河航空兵工厂联合体`）、`AUS_EXP_alpine_radar_shield`（`阿尔卑斯防空雷达网`）。
  - `AUS_EXP_ersatz_monarch_program`（`“代君主级”主力舰与斯柯达舰炮`：直连 BICE-KR 战列舰与重舰炮科技 + 2 船坞 + 龙骨铺设事件）、`AUS_EXP_adriatic_bastion_fleet`（`亚得里亚海壁垒舰队`）。
- **军工综合体与帝国联合树收官（3 项）**：
  - `AUS_EXP_danubian_military_industrial_complex`（`多瑙河联邦军工综合体`：+2 军工 +1 坦克装配厂 +1 火炮装配厂）。
  - `AUS_EXP_danube_strategic_reserves`（`帝国战略矿产与合成燃料局`：+1 炼钢厂 +1 炼铝厂 + 煤/铁矿 + 燃料储备）。
  - `AUS_IMP_J26`（`多瑙河帝国共同繁荣宪章`：帝国联合树终极里程碑，惠及奥地利与全部皇冠领）。

### 2. 交互机制、剧情事件与 BICE 12.10.1 / KR 1.5+ 深度适配
- 新增 **多瑙河联邦建设委员会（`bicekr_aus_federal_development`）** 7 项区域投资与演习决议 + 1 项中欧共同主席团新成员表决决议。
- 新增 **5 个双选项叙事事件（`bicekr_aus_flavor.1..5`）**，覆盖米洛维采 T-25 验收、维也纳理工科学大会、的里雅斯特“代君主级”龙骨铺设、蒂罗尔雪峰演习与霍夫堡关税同盟签约。
- **彻底清理兼容性隐患**：
  - 将全部旧版 `kr355_aus_*` 悬空科技卡重构为 `BICE-KR` / `BICE 12.10.1` 真实装甲/空军科技加速卡；
  - 将 `on_daily` 中的全局 `every_country` 物料分发改为 O(1) 自作用域触发，`any_owned_state` 改为 O(1) `num_owned_states > 0`；
  - 巴尔干外交与中欧共同主席团直连 `KR 1.5+` 原生 `balkan_war_ended` / `GER_add_to_mitteleuropa` / `MIT_set_new_chairman`；
  - 在 [build_integrated_mod.py](../tools/build_integrated_mod.py) 中自动为 `KR 1.5+` 的 `ausgleich_events.100` 注入防重触发守卫，杜绝双重 1937 大妥协冲突；
  - **全图国策时长统一（方案 B）**：在 [zz_bicekr_production_stability.lua](../common/defines/zz_bicekr_production_stability.lua) 中将 `NDefines.NFocus.FOCUS_POINT_DAYS` 覆写回 **`7`**（还原全图 100+ `KR 1.5+` 国家原版 21/35/42/56 天节奏），同时将奥地利 168 项国策 `cost` 精确按 `/7` 转为周数制（`1/2/3/4/5` = `7/14/21/28/35` 天，实际游戏天数分毫不差），并配套奥地利及四大皇冠领并行 AI 国策计划（[bicekr_aus_federation_plan.txt](../common/ai_strategy_plans/bicekr_aus_federation_plan.txt)）。

## 二、主要国家通用国策图标与通用民族精神图标全量替换

### 1. 原创生成 48 枚高清透明 32-bit DDS 图标
- 由 [generate_focus_idea_art.py](../tools/generate_focus_idea_art.py) 切割自 3 张 `docs/art/bicekr_*_sheet.jpg` 4×4 母版，采用边界漫水填充 + 软边羽化去底，导出无损 32-bit A8R8G8B8 `.dds` 并自动注册全部 `_shine` 发光动画（`interface/bicekr_focus_and_idea_icons.gfx`）：
  - **16 枚奥地利专属国策图标**（`bicekr_goal_aus_*.dds`，`88×88`）
  - **16 枚奥地利专属民族精神图标**（`bicekr_idea_aus_*.dds`，`64×64`）
  - **16 枚列强工业/军工/军事/科技主题图标**（`bicekr_maj_*.dds`，`88×88`，国策与精神双绑定零额外显存开销）

### 2. 覆盖全部主要国家（0 通用图标残留）
- **奥地利（AUS）**：全部 **168 项国策** 与 **70+ 项民族精神/动态修正** 实现 **100% 非通用图标**（`0 generic_*`）。
- **其余主要国家**（`GER`、`ENG`、`FRA`、`RUS`、`ITA`、`SRI`、`SIC`、`USA`、`WCA`、`APG`、`ACC`、`CAN/IMP`、`JAP`、`NFA`）：由全词边界、跨军种隔离、发光动画校验引擎生成 [major_icon_replacements.json](../adaptation/major_icon_replacements.json)，并在 `build_integrated_mod.py` 打包阶段按精确 ID 自动应用：
  - **15 份主要国家国策文件**：替换全部 **1,033 个通用国策图标**；
  - **14 份主要国家民族精神文件**：替换全部 **547 个通用民族精神图标**。
