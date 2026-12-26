# BICE-KR 美术与图标生成清单（GPU 硬件解码 DXT5 + SHA-256 显存去重）

## 主视觉原画（仓内自包含 `docs/art/`）
- [ammo_cutaway.png](art/ammo_cutaway.png) — APCBC / APHE / API-T 炮弹剖面
- [tank_banner.png](art/tank_banner.png) — 五系坦克侧视蓝图横幅
- [naval_banner.png](art/naval_banner.png) — 海军主力舰与驱逐/潜艇蓝图横幅

## 显存、带宽与 GPU 卸载统计
- 编码格式：**DXT5 (BC3, GPU 硬件解码, 4:1 压缩)**（128 字节标准头，`dwFlags=0x81007`，`mips=1`，与实盘 Kaiserreich `1.5+` DXT5 头一致，Apple Silicon Metal/OpenGL 与 Windows DirectX 11 均由 GPU 固定功能纹理单元硬件直解，零 CPU 解压开销）
- 逻辑图标条目：**302** 条 → SHA-256 去重后落盘唯一 `.dds` 文件：**188** 个（消除 **114** 个重复文件，总显存与磁盘占用降至 **1.32 MiB**，较原始 302 张非压缩 `8.43 MiB` 直降 **-84.4%**）
- 编码后端：`Multi-CPU(20 cores)`（支持多核 CPU `ProcessPoolExecutor` 并行与 PyTorch MPS/CUDA GPU 批量加速）
- 科技图标定义（`interface/bicekr_tech_icons.gfx`）：**396** 条（含 **178** 条 `GFX_<tech_id>_medium` 自动绑定）
- 装备图标定义（`interface/bicekr_equipment_icons.gfx`）：**84** 条
- 设计器模块图标定义（`interface/bicekr_module_icons.gfx`）：**338** 条（全覆盖 338 个 `GFX_EMI_*` 模块图标并复用去重 `.dds` 零额外显存开销）
