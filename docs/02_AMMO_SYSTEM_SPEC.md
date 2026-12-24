# 坦克主炮基础弹药系统规范（APCBC / APHE）

## 适用范围（仅坦克主炮，不含火炮）
- **纳入范围**：`BICE 12.10.1` 中 **全部 114 门坦克主炮**（`trm_weapon_c` 直射坦克炮与 20mm 轻坦机炮 `trm_weapon_ac`）。
- **明确排除（共 62 门）**：
  - 全部近距支援火炮 / 榴弹炮 / 突击炮（`trm_weapon_c_cs`，如 `StuH 42/43`、`RW 61`、`ML-20`、`M-30`、`95mm Howitzer`、`105mm M4`、`75/18` 等）
  - 全部防空炮（`trm_weapon_aa`）
  - 反坦克步枪与野战炮 / 锥膛特种炮（`EW141`、`20mm AT-Rifle`、`88mm 25-pdr`、`sPzB 41`、`PaK 41`）
- **弹药类型（0 钨消耗）**：
  - **APCBC / APCBC-T**（口径 ≥ 75mm 自动带曳光 `-T`）：侧重转正与中远距离穿深（`ap_attack ×1.12`，`tungsten = 0`）。
  - **APHE / APHE-I**（口径 ≥ 75mm 自动带燃烧 `-I`）：侧重击穿后破片杀伤（`soft_attack +13%`，`ap_attack ×0.96`，`tungsten = 0`）。
- 共生成 **228 个弹药模块**（`common/units/equipment/modules/bicekr_ammo_modules.txt`）与 **24 项国家弹药解锁科技**（`common/technologies/bicekr_ammo_basic.txt`）。
- 对原本缺少弹药槽的 **59 门坦克主炮**（含 `FRA` 全部 13 门、`AUS/CZE`、`USA`、`ENG`、`RUS`、`JAP` 等），由 [gun_ammo_slot_patches.json](../adaptation/gun_ammo_slot_patches.json) 记录并在本地集成构建时自动注入。
