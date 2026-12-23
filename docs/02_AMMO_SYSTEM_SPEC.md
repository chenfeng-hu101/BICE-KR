# 全口径基础弹药系统规范（APCBC / APHE）

## 设计原则
- 对 `BICE 12.10.1` 中 **全部 176 门坦克主炮** 自动配发两种零钨消耗基础弹药：
  - **APCBC / APCBC-T**（口径 ≥ 75mm 自动带曳光 `-T`）：侧重转正与中远距离穿深（`ap_attack ×1.12`，`tungsten = 0`）。
  - **APHE / APHE-I**（口径 ≥ 75mm 自动带燃烧 `-I`）：侧重击穿后破片杀伤（`soft_attack +13%`，`ap_attack ×0.96`，`tungsten = 0`）。
- 共生成 **352 个弹药模块**（`common/units/equipment/modules/bicekr_ammo_modules.txt`）与 **24 项国家弹药解锁科技**（`common/technologies/bicekr_ammo_basic.txt`）。
- 与 `12.10.1` 原生 `APCR` / `HEAT` 弹药共用相同 `category` 与 `gui_category`，可在设计器同一 `fixed_trm_tank_ammunition_slot` 中自由切换。
- 对原本缺少弹药槽的 **99 门火炮**（含 `FRA` 全部 13 门、`AUS/CZE` 等），由 [gun_ammo_slot_patches.json](../adaptation/gun_ammo_slot_patches.json) 记录并在本地集成构建时自动注入。
