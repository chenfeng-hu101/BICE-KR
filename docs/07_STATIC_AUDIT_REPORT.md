# BICE-KR 跨平台静态与语义审核报告（Static & Semantic Audit Report）

> 说明：本报告由 [audit_bice_kr.py](../tools/audit_bice_kr.py) 在 `live_bice_12_10_1` 模式下生成（支持 macOS / Windows / Linux 离线与实盘双模式校验），未启动 HOI4 实机运行。

## 汇总指标
| 校验项 | 结果 |
|---|---:|
| 语法大括号 + LF + 无 BOM 检查文件数（`.txt`/`.gfx`/`.gui`/`.mod`） | 54 |
| 本地化 UTF-8 BOM + LF + 双语对齐检查文件数（`.yml`） | 4 |
| 新增模块数（`equipment_modules`） | 338 |
| 新增底盘/船体数（`equipments`，100% 科技解锁） | 84 |
| 新增科技数（`technologies`） | 180 |
| HTD / HSD 史实预设数（`on_research_complete` 驱动） | 84 |
| 注册精灵总数 / 模块 `GFX_EMI_*` 图标数 / 唯一 `.dds` 贴图数（GPU 显存） | 923 / 338 / 236（`DXT5` 188 张，2.52 MiB，重复 0） |
| 运行时性能门禁：每日 `ai_strategy` 块 / `can_research` / 缺失 `allowed` / 州循环 | **67 / 2 / 0 / 0** |
| AI 编制营连校验条目（`common/ai_templates/`） | 569 |
| AI 舰船蓝图校验条目（`common/ai_equipment/`） | 40 |
| AI 生产策略装备引用校验（`common/ai_strategy/`） | 60 |
| AI 策略与触发器科技引用校验（`has_tech`/`research_*`） | 25 |
| AI 模板嵌套 `modifier` 语法缺陷 | **0** |
| 科技链年代倒挂（`leads_to_tech` `year` 校验） | **0** |
| 无状态 AI 门禁：未写入旗标 / 未赋值变量 / 废弃 KR TAG | **0 / 0 / 0** |
| 审核科技树分页数 / 像素级最严宽卡重叠数 | 13 / **0** |
| **总错误数（Errors）** | **0** |
| 总警告数（Warnings） | 0 |

## 校验维度
1. **macOS / Windows / Linux 跨平台兼容性**：强制校验全仓 `LF` 换行、`.yml` UTF-8 BOM、零反斜杠路径、零 `.DS_Store`/`._*`/`Thumbs.db` 垃圾文件、基于 `os.listdir()` 的严格区分大小写 `.dds` 路径存在性，以及 `128 + W×H×4` 且宽高为 4 倍数的无压缩 `A8R8G8B8` DDS 文件头。
2. **语义与槽位安全**：校验全部 84 项新底盘/船体均被科技 `enable_equipments` 解锁、全部 44 坦克底盘 `sprite` 为合法 3D 模型、全部巡洋舰禁用战列舰 `nrm_armour_layout_BB_*`、全部 338 模块拥有 `GFX_EMI_*` 设计器图标。
3. **无状态自包含 AI 不变量**：强制校验全仓 0 个未写入自定义旗标、0 个未赋值自定义变量、0 个旧版废弃 KR TAG（`CSA`/`TEX`/`PSA`）以及 0 处科技链年代倒挂。
4. **最严宽卡像素零重叠**：即使引擎忽略 `force_use_small_tech_layout = yes` 按宽卡（`203×84` / `204×72`）渲染，与 KR 内部及原生 BICE `12.10.1` 依然零重叠。

## 错误明细
无错误 ✅
