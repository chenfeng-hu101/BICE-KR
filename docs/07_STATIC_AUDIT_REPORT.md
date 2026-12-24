# BICE-KR 静态审核报告（Static Audit Report）

> 说明：本报告为离线脚本静态校验结果（[audit_bice_kr.py](../tools/audit_bice_kr.py)），未启动 HOI4 实机运行。

## 汇总指标
| 校验项 | 结果 |
|---|---:|
| 语法大括号检查文件数（`.txt`/`.gfx`/`.gui`） | 73 |
| 本地化 BOM 检查文件数（`.yml`） | 2 |
| 新增模块数（`equipment_modules`） | 338 |
| 新增底盘/船体数（`equipments`） | 84 |
| 新增科技数（`technologies`） | 178 |
| HTD / HSD 史实预设数（`create_equipment_variant`） | 84 |
| 注册精灵与 `.dds` 校验数 | 480 |
| AI 编制营连校验条目（`common/ai_templates/`） | 1726 |
| AI 舰船蓝图校验条目（`common/ai_equipment/`） | 73 |
| AI 生产策略装备引用校验（`common/ai_strategy/`） | 223 |
| AI 策略与触发器科技引用校验（`has_tech`/`research_*`） | 3973 |
| AI 模板嵌套 `modifier` 语法缺陷检出 | **0** |
| 审核科技树分页数 | 13 |
| 像素级卡片重叠数（含 KR vs 原生宽卡最严校验） | **0** |
| **总错误数（Errors）** | **0** |
| 总警告数（Warnings） | 0 |

## 校验方法
1. 按 `BICE 12.10.1` `countrytechtreeview.gui` 真实尺寸建模：`slotsize = 70×70 px`，小卡片 `72×72 px`，`trm_armour_*` 宽卡片 `203×84 px`（偏移 `-66, -7`），`mtg_navaltechs_folder` 宽卡片 `204×72 px`（偏移 `-131, +1`）。
2. 所有 `create_equipment_variant` 的 `type` / `icon` / `modules` 全部对照 `BICE 12.10.1 ∪ BICE-KR` 实盘全集校验。
3. 所有 `.dds` 贴图逐文件校验 `b"DDS "` 头及 `128 + W×H×4` 字节精确匹配。

## 错误明细
无错误 ✅
