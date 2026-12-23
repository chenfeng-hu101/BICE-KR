# 十国特色装甲谱系与 HTD 规范

| TAG | 国家 | 挂载科技页 | 扩展列坐标 | 子系统科技数 | 底盘/HTD 数 |
|---|---|---|---|---:|---:|
| `ENG` | 不列颠联盟 | `trm_armour_eng_folder` | `x=40/44` | 6 | 4 |
| `FRA` | 法兰西公社 | `trm_armour_fra_folder` | `x=31/35` | 6 | 4 |
| `GER` | 德意志帝国 | `trm_armour_ger_folder` | `x=47/51` | 6 | 6 |
| `AUS` | 奥地利帝国 | `trm_armour_minor_cze_folder` | `x=13/17` | 6 | 4 |
| `RUS` | 俄罗斯 | `trm_armour_sov_folder` | `x=35/39` | 6 | 6 |
| `ITA` | 意大利诸邦 | `trm_armour_ita_folder` | `x=27/31` | 6 | 4 |
| `USA` | 美利坚诸政权 | `trm_armour_usa_folder` | `x=47/51` | 6 | 4 |
| `CAN` | 加拿大自治领 | `trm_armour_eng_folder` | `x=58/62` | 6 | 4 |
| `JAP` | 大日本帝国 | `trm_armour_jap_folder` | `x=27/31` | 6 | 4 |
| `NFA` | 国民法国 | `trm_armour_fra_folder` | `x=49/53` | 6 | 4 |

## 关键考据约束
- **ENG**：纯不列颠联盟本土工业（流星/梅里特-布朗/霍斯特曼/WS19/百夫长），剔除加拿大/澳大利亚/美国外械泄漏。
- **FRA**：索玛铸造、纳德/科塔尔传动、FL10 自动装弹、无铬穿甲钢，不含流亡给 `NFA` 的雷诺/霍奇基斯/AMX。
- **GER**：无凡尔赛限制；三号/四号分离演化为豹式 G / 虎式 I 及猎豹等专职车辆。
- **AUS**：保留波希米亚工业（斯柯达/ČKD/太脱拉风冷柴油/伯勒尔）。
- **RUS**：禁用 `IS/KV` 命名，重坦线为 `苏沃洛夫-1/3`（100mm 主炮），大口径转 `SU-152` 突击炮；`V-2` 柴油机受哈尔科夫（221 州）或 1941 乌拉尔突破 flag 门控。
- **ITA / USA**：分别通过 `bicekr_is_ita`（`ITA/SRI/SIC/VNC`）和 `bicekr_is_usa`（`USA/CSA/TEX/PSA/NEE`）多政权路由。
- **CAN / JAP / NFA**：完整保留自治领铸造改装、日本岛屿轻量化与内火艇、国民法国撒哈拉套件与光复本土 ARL 44。
