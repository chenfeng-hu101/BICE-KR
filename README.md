# BICE-KR (`Blackice HOI IV TEST 12.10.1` × `Kaiserreich 1.5+`)

基于 **Blackice HOI IV TEST `12.10.1`（HOI4 `1.20.2.0`）** 与 **现代 Kaiserreich `1.5+` TAG 体系** 适配的十国特色装甲、全口径零钨基础弹药（APCBC/APHE）、十国特色海军、科技驱动史实设计（HTD/HSD）及**无状态原生触发器 AI** 叠加模组仓库。

> **跨平台与双端优化**：全套工具链与模组产物全面适配 **macOS（Apple Silicon / Intel）+ Windows + Linux**（零 Windows 硬编码路径、内置 BICE `12.10.1` 离线快照支持无工坊复现、全仓强制 `LF`、严格区分大小写路径审计、零 `.DS_Store` 污染、32-bit `A8R8G8B8` 双端兼容 DDS、支持一键部署至 macOS/Windows HOI4 启动器）。
> 跨平台 Agent 协作规范请见 [AGENTS.md](AGENTS.md)。

## 主视觉预览

![APCBC / APHE / API-T 炮弹剖面](docs/art/ammo_cutaway.png)
![KR 特色装甲谱系蓝图](docs/art/tank_banner.png)
![海军舰艇谱系蓝图](docs/art/naval_banner.png)

## 核心内容与静态/语义审核指标

| 指标 | 数量 |
|---|---:|
| 纳入 `BICE 12.10.1` 坦克主炮数 | 114（排除 62 门榴弹炮/突击炮/防空炮/反坦克步枪，59 门记录于弹药槽自动补丁清单） |
| 坦克主炮基础弹药模块（APCBC/APCBC-T & APHE/APHE-I，0 钨） | 228 |
| 新增模块总数（弹药 + 分化装甲子系统 + 分化海军模块） | 338（100% 配齐 `GFX_EMI_*` 设计器图标） |
| 新增底盘 / 船体（`equipments`，100% 由科技解锁） | 84（44 坦克底盘 + 40 舰艇船体） |
| 新增科技（`technologies`，天数制，0 年代倒挂） | 178（24 弹药 + 60 装甲子系统 + 44 底盘 + 50 海军） |
| HTD / HSD 史实预设（`on_research_complete` 按科技触发） | 84（44 坦克 + 40 舰艇） |
| 无状态原生触发器 AI（0 死旗标 / 0 死变量 / 0 州循环 / 0 全局泄露） | 60 师级模板 + 40 舰船蓝图（39 角色组）+ 2 科研策略（178 项科技原生懒加载）+ 65 产线/配额策略（44 底盘走 C++ 原生 `priority`） |
| 唯一 `.dds` 贴图 / 注册 `GFX_*` 精灵 | 236（含 188 枚 GPU 硬解 `DXT5` + 48 枚原创奥地利与列强国策/精神图标，总计 **2.52 MiB**，0 重复）/ 923（含 338 条 `GFX_EMI_*`） |
| 奥地利（AUS）深度扩展国策树与机制 | 168 项国策（125 移植 + 17 新增 + 25 帝国联合 + 1 共同繁荣宪章，0 重叠 / 0 通用图标）+ 70+ 精神 + 联邦建设委员会决议 + 5 剧情事件 |
| 主要国家通用图标全量替换（`GER`/`ENG`/`FRA`/`RUS`/`ITA`/`SRI`/`SIC`/`USA`/`WCA`/`APG`/`ACC`/`IMP`/`JAP`/`NFA` + `AUS`） | 1,191+ 通用国策图标 + 608+ 通用民族精神图标替换为发光校验非通用图标（打包阶段自动 ID 映射应用） |
| 静态、语义、实盘三方联调、数值平衡与性能门禁错误 / 像素级宽卡重叠 | **0 / 0** |

覆盖现代 **Kaiserreich 1.5+** 国家与多政权路由（经实盘 `KR 1.5+` `country_tags` 100% 校验）：`ENG`/`GBP`、`FRA`、`GER`、`AUS`、`RUS`、`ITA`（`ITA/SRI/SIC/VNC/PAP/SRD/LOM`）、`USA`（`USA/WCA/APG/ACC/NEE`）、`IMP`（加拿大自治领/帝国流亡政府）、`JAP`、`NFA`。

## 规范文档索引
- [AGENTS.md](AGENTS.md) — 跨平台 Agent 开发规范与 macOS/Windows 优化守则
- [01_BICE_12_10_1_ADAPTATION_SPEC.md](docs/01_BICE_12_10_1_ADAPTATION_SPEC.md) — BICE `12.4.0 → 12.10.1` 适配与双端支持规范
- [02_AMMO_SYSTEM_SPEC.md](docs/02_AMMO_SYSTEM_SPEC.md) — 全口径 APCBC / APHE 基础弹药系统规范
- [03_ARMOR_10NATIONS_SPEC.md](docs/03_ARMOR_10NATIONS_SPEC.md) — 十国特色装甲谱系与 HTD 设计规范
- [04_NAVAL_10NATIONS_SPEC.md](docs/04_NAVAL_10NATIONS_SPEC.md) — 十国特色海军与 HSD 设计规范
- [05_PORTING_AND_LOCALIZATION_STANDARDS.md](docs/05_PORTING_AND_LOCALIZATION_STANDARDS.md) — 移植、跨平台开发与本地化规范
- [06_ART_GENERATION_MANIFEST.md](docs/06_ART_GENERATION_MANIFEST.md) — 美术原画与 `.dds` / `GFX_EMI_*` 图标清单
- [07_STATIC_AUDIT_REPORT.md](docs/07_STATIC_AUDIT_REPORT.md) — 跨平台静态与语义审核报告
- [08_GLOBAL_SYSTEM_IMPACT_AUDIT.md](docs/08_GLOBAL_SYSTEM_IMPACT_AUDIT.md) — 无状态原生触发器 AI 架构报告
- [09_INDUSTRIAL_BASELINE_CALIBRATION.md](docs/09_INDUSTRIAL_BASELINE_CALIBRATION.md) — 工业基线与经济机制统一校准规范（锚定我方 `kr_blackice` 工业设定）
- [10_EQUIPMENT_BALANCE_AUDIT.md](docs/10_EQUIPMENT_BALANCE_AUDIT.md) — 新装备数值平衡性实测审计报告（vs Live BICE `12.10.1`）
- [11_AUSTRIA_EXPANSION_AND_ICON_OVERHAUL.md](docs/11_AUSTRIA_EXPANSION_AND_ICON_OVERHAUL.md) — 奥地利国策机制精细扩展与主要国家图标全量翻新说明
- [12_PERFORMANCE_CPU_GPU_TUNING.md](docs/12_PERFORMANCE_CPU_GPU_TUNING.md) — CPU、多核并行与 GPU 卸载性能优化指南（macOS & Windows）

早期考据蓝图归档于 `docs/reference/`。

## 跨平台常用命令（macOS / Windows / Linux 通用）

```bash
# 安装最小依赖（Pillow）
python3 -m pip install -r requirements.txt

# 推荐：一键多核 DAG 并行执行完整生成 + DXT5 GPU 贴图 + 双审计
python3 tools/run_pipeline.py

# 也可分步执行（自动检测本机 BICE 12.10.1，缺省自动回退离线快照）
python3 tools/build_bicekr_content.py
python3 tools/build_stateless_ai.py
python3 tools/generate_art.py
python3 tools/audit_bice_kr.py

# 4. 本地打包并自动安装到当前系统（macOS 或 Windows）的 HOI4 Launcher mod 目录
python3 tools/build_integrated_mod.py --install-launcher-mod

# 也可手动指定路径（支持环境变量 BICE_DIR / HOI4_MOD_DIR）
python3 tools/build_integrated_mod.py --bice "/path/to/1851181613" --out "./dist/BICE-KR_local_test"
```

## 校验范围说明
当前已完成跨平台离线全量静态与语义审核（语法、LF、BOM、严格大小写路径、DDS 文件头与 4 倍数对齐、装备科技解锁闭环、年代单调性、槽位合法性、无状态 AI 零死旗标/零死变量、现代 KR TAG 校验、13 个科技页最严宽卡边界零重叠），尚未启动 HOI4 实机运行测试。
