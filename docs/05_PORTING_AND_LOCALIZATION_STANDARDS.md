# 移植与本地化规范

1. **命名规范**：所有新增对象使用 `bicekr_` 前缀（科技 `tech_bicekr_*`、模块 `bicekr_mod_*`/`bicekr_nmod_*`/`bicekr_ammo_*`、底盘 `bicekr_chassis_*`、舰船 `bicekr_ship_*`、图标 `GFX_bicekr_*`）。
2. **编码规范**：`.txt`/`.gfx`/`.gui` 使用 UTF-8（无 BOM）；`.yml` 必须使用 **UTF-8 with BOM**。
3. **贴图规范**：所有 `.dds` 使用 32-bit 非压缩 `A8R8G8B8` 格式写入，确保与 HOI4 `1.20.2.0` 渲染器 100% 兼容且无压缩色带伪影。
4. **静态审核标准**：每次提交前必须运行 `python tools/audit_bice_kr.py`，达到：
   - 大括号失衡 = `0`
   - `.yml` 缺 BOM = `0`
   - 重复 ID = `0`
   - 失效引用 / 跨 folder `leads_to_tech` = `0`
   - 缺失 `GFX_*` 或 `.dds` = `0`
   - 像素级科技卡片重叠（含与原生 `BICE 12.10.1` 对比）= `0`
5. **本地集成测试**：运行 `python tools/build_integrated_mod.py --out <目标目录>` 可在本地将 `1851181613` + `BICE-KR` 合成完整可启动模组，同时自动打入火炮弹药槽补丁。
