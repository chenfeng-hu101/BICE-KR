# 十国特色装甲谱系与 HTD 规范（现代 Kaiserreich 1.5+ TAG）

| KR TAG 路由 | 国家 / 阵营 | 挂载科技页 | 扩展列坐标 | 子系统科技数 | 底盘/HTD 数 |
|---|---|---|---|---:|---:|
| `ENG, GBP` | 不列颠联盟 | `trm_armour_eng_folder` | `x=40/44` | 6 | 4 |
| `FRA` | 法兰西公社 | `trm_armour_fra_folder` | `x=31/35` | 6 | 4 |
| `GER` | 德意志帝国 | `trm_armour_ger_folder` | `x=47/51` | 6 | 6 |
| `AUS` | 奥地利帝国 | `trm_armour_minor_cze_folder` | `x=13/17` | 6 | 4 |
| `RUS` | 俄罗斯 | `trm_armour_sov_folder` | `x=35/39` | 6 | 6 |
| `ITA, SRI, SIC, VNC, PAP, SRD` | 意大利诸邦 | `trm_armour_ita_folder` | `x=27/31` | 6 | 4 |
| `USA, WCA, APG, ACC, NEE` | 美利坚诸政权 | `trm_armour_usa_folder` | `x=47/51` | 6 | 4 |
| `IMP, CAN` | 加拿大自治领 / 帝国流亡政府 | `trm_armour_eng_folder` | `x=58/62` | 6 | 4 |
| `JAP` | 大日本帝国 | `trm_armour_jap_folder` | `x=27/31` | 6 | 4 |
| `NFA` | 国民法国 | `trm_armour_fra_folder` | `x=49/53` | 6 | 4 |

## 关键工程与考据约束
- **严格年代单调（0 年代倒挂）**：所有十国子系统与底盘科技链按 `start_year` 升序排列；俄国 `V-2` 柴油机（1939，受哈尔科夫 `221` 州 / `date > 1941.6.1` / `55+` 军工原生条件门控）作为 `1937` 克里斯蒂悬挂的独立支线，不再卡死后续科技。
- **有效 3D 兵模与国别资源分化**：全部 44 底盘使用合法 HOI4 3D `sprite`（`light_armor`/`medium_armor`/`heavy_armor`），并按 KR 国情设定 `build_cost_ic`/`reliability`/`resources`（如 `FRA` 0 铬高铝、`ENG` 高可靠 0 铬、`RUS` 低成本宽履带）。
- **子系统按功能分化**：60 个特色模块按引擎（汽油/风冷柴油）、传动、悬挂、无线电、垂稳、光学、自动装弹、火炮升级、两栖、冶金与铸甲分设独立属性。
