# 十国特色海军与 HSD 规范

所有海军扩展科技均挂载于 `mtg_navaltechs_folder` 原生区间（`x=[0..59]`）右侧独立列（`x=64..100`，列距 `4` = `280 px`），采用 `force_use_small_tech_layout = yes`。

| TAG | 国家 | 扩展列坐标 | 海军科技数 | 船体/HSD 数 |
|---|---|---:|---:|---:|
| `ENG` | 不列颠联盟 | `x=64` | 5 | 4 |
| `FRA` | 法兰西公社 | `x=68` | 5 | 4 |
| `GER` | 德意志帝国 | `x=72` | 5 | 4 |
| `AUS` | 奥地利帝国 | `x=76` | 5 | 4 |
| `RUS` | 俄罗斯 | `x=80` | 5 | 4 |
| `ITA` | 意大利诸邦 | `x=84` | 5 | 4 |
| `USA` | 美利坚诸政权 | `x=88` | 5 | 4 |
| `CAN` | 加拿大自治领 | `x=92` | 5 | 4 |
| `JAP` | 大日本帝国 | `x=96` | 5 | 4 |
| `NFA` | 国民法国 | `x=100` | 5 | 4 |

## 实现文件
- [bicekr_ship_modules.txt](../common/units/equipment/modules/bicekr_ship_modules.txt)
- [bicekr_ship_hulls.txt](../common/units/equipment/bicekr_ship_hulls.txt)
- [bicekr_naval_10nations.txt](../common/technologies/bicekr_naval_10nations.txt)
- [bicekr_hsd_naval_effects.txt](../common/scripted_effects/bicekr_hsd_naval_effects.txt)
