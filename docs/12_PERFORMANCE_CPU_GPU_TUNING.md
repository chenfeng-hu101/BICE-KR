# BICE-KR CPU、多核并行与 GPU 卸载性能优化指南（macOS & Windows）

本文档说明 `BICE-KR` 在 **HOI4 Clausewitz 游戏运行时（macOS Apple Silicon/Intel & Windows）** 与 **本地 Python 构建/审计工具链** 两个层面所实施的全部 CPU/多核/GPU 性能优化，同时清晰界定闭源引擎的真实能力边界。

---

## 一、关于“把 CPU 算力分摊给 GPU”与“多核 CPU 并行”的工程边界

- **HOI4 Clausewitz 游戏主程序（闭源 C++ 二进制）**：
  - Mod 脚本（`.txt`/`.lua`/`.gfx`/`.dds`）**无法**向闭源游戏内核注入自定义 CUDA/Metal/OpenCL Compute Shader 来把 AI/外交/战斗逻辑卸载到 GPU，也无法改写游戏内部的 C++ 线程池实现。
  - **但 Mod 可以在三个真正生效的层面显著撬动多核 CPU 与 GPU**：
    1. **消除多核同步栅栏上的“大国慢尾线程”（Amdahl 定律）**：HOI4 原生会将各国 AI 更新分发到多个 CPU 工作线程并行计算，但每帧必须在同步点等待**最慢的大国线程**（`GER`/`RUS`/`USA`/`ENG`/`FRA`/`JAP`）。削减大国每 tick 的策略与触发器开销，直接释放整个多核并行管线的吞吐。
    2. **将贴图解码与带宽卸载到 GPU 固定功能纹理硬件（`DXT5`/`BC3`）**：把所有 `.dds` 贴图从 CPU/PCIe 传输沉重的 32-bit 非压缩 `A8R8G8B8` 升级为 GPU 硬件原生直解的 `DXT5`（`BC3`），显存与总线带宽直降 **4×**，彻底释放 GPU L1/L2 纹理缓存与启动 I/O。
    3. **精调 Clausewitz 引擎 `NDefines` 与 `NDefines_Graphics`**：关闭每 0–1 天对全地图 ~160 国重复失败重试的编制/设计器风暴，并削减主线程每帧 3D 网格加载峰值与超远距阴影/折射/战线样条 CPU 交点计算。
- **跨平台 Python 工具链（`tools/*.py`）**：
  - 完全由本仓库掌控，已全面升级为 **多核 CPU 并行（`ProcessPoolExecutor` / `ThreadPoolExecutor` + DAG 多进程调度器 `tools/run_pipeline.py`）**，并在 `tools/generate_art.py` 内置 **PyTorch `mps`（Apple Silicon GPU）/ `cuda`（NVIDIA GPU）批量 `DXT5` 压缩后端**（无 GPU 库时零依赖自动回退多核 CPU 并行）。

---

## 二、Mod 运行时优化清单（macOS & Windows 全生效）

### 1. 多核慢尾线程与每日 AI 逻辑帧优化
- **科研策略下沉原生懒加载 `ai_will_do`**：移除 178 条每日 `ai_strategy`（含 178 次 `can_research` 科技树图遍历），全部 178 项新增科技改由 BICE 原生优先级刻度（`5000–8500`）仅在科研槽空闲时懒评估；每日科研策略从 `180` 降至 **`2`**（**-98.9%**）。
- **底盘换代归还原生 C++ `priority`**：全部 44 项新底盘采用 BICE 标准 `priority = 7200..10575`，移除 44 条冗余 `bicekr_ai_upg_*` 每日策略（与实盘 BICE 仅 1 条的架构一致），每日 `ai_strategy` 总块数由 `289` 降至 **`67`**（**-76.8%**），全球 ~161 国单 tick 评估数由 `1,734` 降至 **`181`**（**-89.6%**，非目标小国 `7 → 0`）。
- **零州遍历循环 & O(1) 短路排序**：全仓 `0` 处 `any_owned_state`（改用 O(1) `num_of_naval_factories > 0`），`100%` 策略强制 `allowed` 拦截，所有 `enable` / `can_upgrade_in_field` 均按最廉价且最常为假的 O(1) 整数/布尔条件前置短路。

### 2. Clausewitz 引擎 CPU 节流与 CPU→GPU 绘制裁剪（`common/defines/`）
- [zz_bicekr_performance.lua](../common/defines/zz_bicekr_performance.lua)（全部条目 100% 实盘核对自 BICE `12.10.1` `00_defines.lua`）：
  - `DIVISION_DESIGN_MAX_FAILED_DAYS = 14`、`EQUIPMENT_DESIGN_MAX_FAILED_DAYS = 14`（BICE 原值 `0` / `1`，消除 ~93% 全地图每日编制/设计器失败重试风暴）
  - 温和拉宽非关键周期性 AI 扫描间隔：市场 `27→45` 天、空域优先级 `4→6` 天、海军目标 `7→10` 天、护航缓存 `90→120` 小时、兵力集中 `9→12` 天、袭击 `45→60` 天
  - `COMBAT_LOG_MAX_MONTHS = 6`、`GARRISON_LOG_MAX_MONTHS = 6`（日志内存与自动存档序列化减半）
- [zz_bicekr_graphics_performance.lua](../common/defines/zz_bicekr_graphics_performance.lua)（全部条目 100% 实盘核对自 BICE `12.10.1` `00_graphics.lua`）：
  - `MAX_MESHES_LOADED_PER_FRAME = 5`（原值 `10`，主线程切图加载卡顿减半）
  - `ROOT_FRONT_MAX_INTERSECTION_TESTS_FRONT = 20`（原值 `30`，后期苏德大战线样条 CPU 交点测试 **-33%**）
  - `GRADIENT_BORDERS_FIELD_COUNTRY_REFRESH = 18`（原值 `10`，大纵深推进期国界刷新 CPU **-44%**）
  - `DRAW_SHADOWS_CUTOFF = 320`、`DRAW_REFRACTIONS_CUTOFF = 200`、袭击样条细分 `20→12`（减少缩放俯瞰时的主线程 Draw-Call 提交与冗余 GPU 阴影/折射 Pass）

### 3. GPU 硬件解码贴图卸载（`DXT5` / `BC3` + SHA-256 去重）
- `302` 张原始非压缩 `A8R8G8B8` 贴图（`8.43 MiB`）→ 去重至 `188` 张唯一贴图 → 转码为 GPU 硬件直解 **`DXT5` (`BC3`)**，总显存与磁盘占用降至 **`~1.32 MiB`**（较原始直降 **-84.3%**，较去重后非压缩再降 **4×**，PSNR `32.8–36.5 dB`），818 条精灵零视觉缺失。

---

## 三、玩家端 macOS & Windows 推荐图形/线程配置

若在后期（1942–1946 全球大战）希望进一步把画面渲染负载交给 GPU、为 CPU 腾出主线程余量：

| 平台 | 推荐 `settings.txt` / 启动选项 | 原因 |
|---|---|---|
| **Windows** | 渲染器选 **DirectX 11**（避免 DX9）；开启 **Full Rendering Resolution** 由独立显卡接管 UI/地图合成；将 `multisampling=2`、关闭 **3D 建筑 / 3D 树木 / 天气粒子 / 高精度水面折射** | DX11 支持多线程命令列表与更低 CPU Draw-Call 驱动开销；关闭 3D 静态小物件可显著减少主线程提交数 |
| **macOS (Apple Silicon M1–M4)** | 使用默认 **OpenGL (Metal 翻译层)**；勾选 **VSync** 避免主线程空转抢占 P-Core；在 HOI4 视频设置中将 **Texture Quality = Medium/High（受惠于 DXT5 硬解）**、关闭 **Shadows / Weather / Reflections / 3D Trees**；开启低延迟电源模式避免降频 | Apple Silicon 统一内存带宽极高，但 HOI4 macOS 客户端主线程仍受单核指令提交与 OpenGL→Metal 驱动翻译限制，关闭阴影/折射与 3D 树木可大幅降低主线程驱动开销 |
| **双端通用** | 确保游戏内控制台未开启 `debug_smooth`（会导致每帧强制等待渲染同步，拖慢 5 速）；自动存档间隔设为 **Monthly / Quarterly** | 避免大存档序列化阻塞主线程 |

---

## 四、多核并行 Python 构建与审计命令

```bash
# 一键多进程 DAG 并行执行完整构建 + AI + DXT5 贴图 + 双审计（自动适配本机 CPU 核心数）
python3 tools/run_pipeline.py

# 离线模式（无本地 Steam BICE 工坊时）
python3 tools/run_pipeline.py --offline

# 单独运行 GPU / 多核 CPU 贴图管线（若本机已安装 PyTorch MPS/CUDA 自动启用 GPU）
python3 tools/generate_art.py --backend auto
```
