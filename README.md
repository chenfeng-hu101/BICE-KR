# BICE-KR (`Blackice HOI IV TEST 12.10.1` × `Kaiserreich`)

基于 **Blackice HOI IV TEST `12.10.1`（HOI4 `1.20.2.0`）** 适配的 Kaiserreich 特色装甲、全口径基础弹药（APCBC/APHE）、十国特色海军与历史设计（HTD/HSD）叠加模组仓库与规范库。

> 说明：本仓库为**干净的 Overlay 源码与规范仓库**，不包含 `BICE 12.10.1`（2.8 GB）或 `kr_blackice`（3.4 GB）的未修改上游大文件。如需本地合成完整可测试模组，请使用 [tools/build_integrated_mod.py](tools/build_integrated_mod.py)。

## 主视觉预览

![APCBC / APHE / API-T 炮弹剖面](docs/art/ammo_cutaway.png)
![KR 特色装甲谱系蓝图](docs/art/tank_banner.png)
![海军舰艇谱系蓝图](docs/art/naval_banner.png)

## 核心内容与静态审核指标

| 指标 | 数量 |
|---|---:|
| 扫描并纳入 `BICE 12.10.1` 坦克主炮数 | 114（排除 62 门火炮/榴弹炮/防空炮/反坦克步枪，59 门记录于弹药槽自动补丁清单） |
| 坦克主炮基础弹药模块（APCBC/APCBC-T & APHE/APHE-I，0 钨） | 228 |
| 新增模块总数（弹药 + 装甲子系统 + 海军模块） | 338 |
| 新增底盘 / 船体（`equipments`） | 84（44 坦克底盘 + 40 舰艇船体） |
| 新增科技（`technologies`，含天数制 `research_cost`） | 178（24 弹药 + 60 装甲子系统 + 44 底盘 + 50 海军） |
| HTD / HSD 史实预设（`create_equipment_variant`） | 84（44 坦克 + 40 舰艇） |
| 生成 32-bit `A8R8G8B8` `.dds` 贴图 | 302 |
| 注册 `GFX_*` 精灵（含 `GFX_<tech_id>_medium`） | 480 |
| 静态审核错误 / 像素级科技卡片重叠 | **0 / 0** |

覆盖国家 / 多政权路由：`ENG`、`FRA`、`GER`、`AUS`、`RUS`、`ITA`（`ITA/SRI/SIC/VNC`）、`USA`（`USA/CSA/TEX/PSA/NEE`）、`CAN`、`JAP`、`NFA`。

## 规范文档索引
- [01_BICE_12_10_1_ADAPTATION_SPEC.md](docs/01_BICE_12_10_1_ADAPTATION_SPEC.md) — BICE `12.4.0 → 12.10.1` 适配规范与天数制说明
- [02_AMMO_SYSTEM_SPEC.md](docs/02_AMMO_SYSTEM_SPEC.md) — 全口径 APCBC / APHE 基础弹药系统规范
- [03_ARMOR_10NATIONS_SPEC.md](docs/03_ARMOR_10NATIONS_SPEC.md) — 十国特色装甲谱系与 HTD 设计规范
- [04_NAVAL_10NATIONS_SPEC.md](docs/04_NAVAL_10NATIONS_SPEC.md) — 十国特色海军与 HSD 设计规范
- [05_PORTING_AND_LOCALIZATION_STANDARDS.md](docs/05_PORTING_AND_LOCALIZATION_STANDARDS.md) — 移植、编码与本地化规范
- [06_ART_GENERATION_MANIFEST.md](docs/06_ART_GENERATION_MANIFEST.md) — 美术原画与 `.dds` 图标生成清单
- [07_STATIC_AUDIT_REPORT.md](docs/07_STATIC_AUDIT_REPORT.md) — 静态审核与像素级布局校验报告
- [08_GLOBAL_SYSTEM_IMPACT_AUDIT.md](docs/08_GLOBAL_SYSTEM_IMPACT_AUDIT.md) — 全局系统联动审查报告（编制 / AI 刷兵 / 装备生产 / 国策加速卡 / MIO）

早期考据蓝图归档于 `docs/reference/`。

## 常用脚本
```bash
# 重新生成模组数据、搬运优化原有 KR AI 体系与规范文档
python tools/build_bicekr_content.py
python tools/port_and_optimize_legacy_ai.py

# 重新生成 .dds 贴图与 .gfx 定义
python tools/generate_art.py

# 运行完整静态审核与像素级科技树重叠校验
python tools/audit_bice_kr.py

# 本地合成 BICE 12.10.1 + BICE-KR（并自动注入 59 门缺失坦克主炮弹药槽）
python tools/build_integrated_mod.py --out "E:/SteamLibrary/mod_projects/BICE-KR_local_test"
```

## 校验范围说明
当前已完成离线全量静态审核（语法、BOM、重复 ID、跨文件引用、HTD/HSD 模块有效性、`.dds` 文件头与尺寸、13 个科技页最严宽卡边界零重叠），**尚未启动 HOI4 实机运行测试**。
