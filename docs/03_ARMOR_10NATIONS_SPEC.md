# 十国特色装甲谱系与 HTD 规范（现代 Kaiserreich 1.5+ TAG）

| KR TAG 路由 | 国家 / 阵营 | 挂载科技页 | 扩展列坐标 | 子系统科技数 | 底盘/HTD 数 |
|---|---|---|---|---:|---:|
| `ENG, GBP` | 不列颠联盟 | `trm_armour_eng_folder` | `x=40/44` | 6 | 4 |
| `FRA` | 法兰西公社 | `trm_armour_fra_folder` | `x=31/35` | 6 | 4 |
| `GER` | 德意志帝国 | `trm_armour_ger_folder` | `x=47/51` | 6 | 6 |
| `AUS` | 奥地利帝国 | `trm_armour_minor_cze_folder` | `x=13/17` | 6 | 4 |
| `RUS` | 俄罗斯 | `trm_armour_sov_folder` | `x=35/39/43` | 6 | 6 |
| `ITA, SRI, SIC, VNC, PAP, SRD, LOM` | 意大利诸邦 | `trm_armour_ita_folder` | `x=27/31` | 6 | 4 |
| `USA, WCA, APG, ACC, NEE` | 美利坚诸政权 | `trm_armour_usa_folder` | `x=47/51` | 6 | 4 |
| `IMP` | 加拿大自治领 / 帝国流亡政府 | `trm_armour_eng_folder` | `x=58/62` | 6 | 4 |
| `JAP` | 大日本帝国 | `trm_armour_jap_folder` | `x=27/31` | 6 | 4 |
| `NFA` | 国民法国 | `trm_armour_fra_folder` | `x=49/53` | 6 | 4 |

## 关键工程与考据约束
- **严格年代单调（0 年代倒挂）**：所有十国子系统与底盘科技链按 `start_year` 升序排列；俄国 `V-2` 柴油机（1939，位于旁侧支线 `x=39, y=2`，受哈尔科夫 `221` 州 / `date > 1941.6.1` / `1940 + assembly_line_production` 原生条件门控）不再卡死后续科技。
- **100% 可装槽底盘与完整 14 槽 HTD**：所有 44 项底盘置于 `zz_bicekr_tank_chassis.txt`（严格晚于 `trm_tank_*.txt` 与 `trm_tank_variants.txt` 加载），完整填充 `turret`/`hull_mg`/`engine`/`armor_thickness`/`armor_design` 槽位与合法 3D `sprite`，全部 44 套 HTD 配齐真实炮塔/战斗室及全部 14 项必填 TRM 槽位。
- **60 项特色子系统 100% 映射 BICE `12.10.1` 真实 TRM 槽位**：全部模块按无线电（`trm_radio`）、悬挂（`trm_suspension_*`）、传动（`trm_transmission_*` 含变速箱透传）、装甲工艺（`trm_armour_construction_*`）、产线标准（`trm_tank_construction_*`）与通用特装槽（`trm_special_*`）精准挂载，零原生 `tank_special_module` 不可装槽缺陷。
