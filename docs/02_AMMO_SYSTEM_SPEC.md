# 坦克主炮基础弹药系统规范（APCBC / APHE）

## 适用范围（仅坦克主炮，不含火炮）
- **纳入范围**：`BICE 12.10.1` 中 **全部 114 门坦克主炮**（`trm_weapon_c` 直射坦克炮与 20mm 轻坦机炮 `trm_weapon_ac`）。
- **明确排除（共 62 门）**：
  - 全部近距支援火炮 / 榴弹炮 / 突击炮（`trm_weapon_c_cs`）
  - 全部防空炮（`trm_weapon_aa`）
  - 反坦克步枪与野战炮 / 锥膛特种炮（`EW141`、`20mm AT-Rifle`、`88mm 25-pdr`、`sPzB 41`、`PaK 41`）
- **弹药类型（0 钨消耗，严格低于 BICE 钨芯 APCR，零数值膨胀）**：
  - **APCBC / APCBC-T**（口径 ≥ 75mm 自动带曳光 `-T`）：侧重转正与中远距离穿深（穿深增益不超过原生钨芯 APCR 的 50%，对甲攻击不超过原生 APCR 的 55%，`tungsten = 0`，`+0.8% IC`）。
  - **APHE / APHE-I**（口径 ≥ 75mm 自动带燃烧 `-I`）：侧重击穿后破片杀伤（`soft_attack +7.5%`，穿深增益不超过 APCR 的 25%，对甲攻击不超过 APCR 的 35%，`tungsten = 0`，`+1.0% IC`）。
- 共生成 **228 个弹药模块**（`common/units/equipment/modules/bicekr_ammo_modules.txt`）与 **24 项国家弹药解锁科技**（`common/technologies/bicekr_ammo_basic.txt`）。
- 对原本缺少弹药槽的 **59 门坦克主炮**，由 [gun_ammo_slot_patches.json](../adaptation/gun_ammo_slot_patches.json) 记录并在本地集成构建时安全注入。
