# 十国特色海军与 HSD 规范（现代 Kaiserreich 1.5+ TAG）

所有海军扩展科技均挂载于 `mtg_navaltechs_folder` 原生区间（`x=[0..59]`）右侧独立列（`x=64..100`，列距 `4` = `280 px`），采用 `force_use_small_tech_layout = yes`，**全部 40 艘舰艇船体均由对应海军科技通过 `enable_equipments` 解锁并在 `on_research_complete` 自动生成 HSD 预设**。

| KR TAG 路由 | 国家 / 阵营 | 扩展列坐标 | 海军科技数 | 船体/HSD 数 |
|---|---|---:|---:|---:|
| `ENG, GBP` | 不列颠联盟 | `x=64` | 5 | 4 |
| `FRA` | 法兰西公社 | `x=68` | 5 | 4 |
| `GER` | 德意志帝国 | `x=72` | 5 | 4 |
| `AUS` | 奥地利帝国 | `x=76` | 5 | 4 |
| `RUS` | 俄罗斯 | `x=80` | 5 | 4 |
| `ITA, SRI, SIC, VNC, PAP, SRD, LOM` | 意大利诸邦 | `x=84` | 5 | 4 |
| `USA, WCA, APG, ACC, NEE` | 美利坚诸政权 | `x=88` | 5 | 4 |
| `IMP` | 加拿大自治领 / 帝国流亡政府 | `x=92` | 5 | 4 |
| `JAP` | 大日本帝国 | `x=96` | 5 | 4 |
| `NFA` | 国民法国 | `x=100` | 5 | 4 |

## 模块与槽位合规性
- 50 项海军特色模块精准映射到 BICE `12.10.1` 真实模块类别（`nrm_radar`、`nrm_fire_control_aa`、`nrm_fire_control`、`nrm_sonar`、`nrm_submarine_sonar`、`nrm_damagecontrol`、`nrm_subdivision`），杜绝同质化占位。
- 全部 9 艘重/轻巡洋舰（`CA`/`CL`）使用巡洋舰原生装甲布局 `nrm_armour_layout_1/2/3`（已彻底修复误用战列舰 `nrm_armour_layout_BB_1` 的缺陷）。

## 实现文件
- [bicekr_ship_modules.txt](../common/units/equipment/modules/bicekr_ship_modules.txt)
- [zz_bicekr_ship_hulls.txt](../common/units/equipment/zz_bicekr_ship_hulls.txt)
- [bicekr_naval_10nations.txt](../common/technologies/bicekr_naval_10nations.txt)
- [bicekr_hsd_naval_effects.txt](../common/scripted_effects/bicekr_hsd_naval_effects.txt)
