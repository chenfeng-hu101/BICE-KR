# BICE-KR 美术与图标生成清单（macOS & Windows 双端兼容 + 内容寻址显存去重）

## 主视觉原画（仓内自包含 `docs/art/`）
- [ammo_cutaway.png](art/ammo_cutaway.png) — APCBC / APHE / API-T 炮弹剖面
- [tank_banner.png](art/tank_banner.png) — 五系坦克侧视蓝图横幅
- [naval_banner.png](art/naval_banner.png) — 海军主力舰与驱逐/潜艇蓝图横幅

## 生成与显存优化统计
- 逻辑图标清单条目：**302** 条 → SHA-256 去重后落盘唯一 `.dds` 文件：**188** 个（消除 **114** 个字节重复贴图，显存与启动 GPU 纹理句柄直降 **~37.7%**，总大小 **5.19 MiB**，32-bit 非压缩 `A8R8G8B8` 128 字节头，macOS Metal/OpenGL 与 Windows DirectX 双端兼容）
- 科技图标定义（`interface/bicekr_tech_icons.gfx`）：**396** 条（含 **178** 条 `GFX_<tech_id>_medium` 自动绑定）
- 装备图标定义（`interface/bicekr_equipment_icons.gfx`）：**84** 条
- 设计器模块图标定义（`interface/bicekr_module_icons.gfx`）：**338** 条（全覆盖 338 个 `GFX_EMI_*` 模块图标并复用去重 `.dds` 零额外显存开销）
