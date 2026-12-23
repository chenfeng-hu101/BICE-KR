# BICE 12.10.1 适配规范（HOI4 1.20.2.0）

## 基线版本
- 上游基线：`Blackice HOI IV TEST 12.10.1`（创意工坊 `1851181613`，支持 `1.20.2.0`）
- 历史迁移源：`kr_blackice`（基于 `12.4.0` / `stage773`）
- 差异清单：[bice_12_4_vs_12_10_1_manifest.json](../adaptation/bice_12_4_vs_12_10_1_manifest.json)（共检出 105 处三方冲突文件）

## 关键架构变更
1. **`research_cost` 天数制**：`12.10.1` 将 `RESEARCH_BASE_DAYS = 100`，所有科技成本改为真实基础天数（例如 `78–215` 天），严禁沿用 `12.4.0` 的 `0.8–1.6` 系数。
2. **零侵入 Overlay 设计**：本仓库不复制 `00_tank_modules.txt`（909 KB）、`00_ship_modules.txt`（1.4 MB）等巨型原版文件；全部新增模块、科技、底盘、船体均通过独立 `bicekr_*.txt` 文件挂载。
3. **火炮弹药槽补丁合约**：`12.10.1` 的 176 门主炮中仅 77 门自带 `fixed_trm_tank_ammunition_slot`（法国公社全部 13 门均缺失）。`tools/build_integrated_mod.py` 读取 [gun_ammo_slot_patches.json](../adaptation/gun_ammo_slot_patches.json) 自动为缺失的 99 门火炮幂等注入弹药槽。
4. **像素级零重叠坐标规划**：所有 `bicekr_*` 科技启用 `force_use_small_tech_layout = yes`（`72×72 px`），并放置在原生文件夹 `max_x + 4` 之外，`dx >= 4`（`280 px`）或 `dy >= 2`（`140 px`）。
