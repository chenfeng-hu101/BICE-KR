# BICE 12.10.1 适配规范（HOI4 1.20.2.0 × Kaiserreich 1.5+）

## 基线版本与跨平台支持
- 上游基线：`Blackice HOI IV TEST 12.10.1`（创意工坊 `1851181613`，支持 `1.20.2.0`）× `Kaiserreich 1.5+`
- 运行平台：**macOS（Apple Silicon / Intel）+ Windows + Linux** 全平台一致构建与运行（`LF` 换行、严格区分大小写路径、无 `.DS_Store` 污染、32-bit `A8R8G8B8` DDS、支持离线快照复现）
- 差异清单：[bice_12_4_vs_12_10_1_manifest.json](../adaptation/bice_12_4_vs_12_10_1_manifest.json)（105 处三方冲突文件）

## 关键架构变更
1. **`research_cost` 天数制**：`12.10.1` 将 `RESEARCH_BASE_DAYS = 100`，所有科技成本改为真实基础天数（`78–215` 天）。
2. **零侵入 Overlay 设计**：本仓库不复制 `00_tank_modules.txt`、`00_ship_modules.txt` 等巨型上游文件；全部新增内容通过独立 `bicekr_*.txt` 挂载。
3. **坦克主炮弹药槽补丁合约**：纳入 **114 门坦克主炮**（排除 62 门榴弹炮/突击炮/防空炮/反坦克步枪）。`tools/build_integrated_mod.py` 读取 [gun_ammo_slot_patches.json](../adaptation/gun_ammo_slot_patches.json) 自动为缺失弹药槽的 **59 门坦克主炮** 幂等注入弹药槽（支持已有 `allowed_module_categories` 块的无损合并）。
4. **现代 KR 1.5+ TAG 全统一（0 未知标签）**：全面采用经实盘 Kaiserreich `1.5+` `common/country_tags/` 校验的 TAG（`ENG`/`GBP`、`FRA`、`GER`、`AUS`、`RUS`、`ITA`/`SRI`/`SIC`/`VNC`/`PAP`/`SRD`/`LOM`、`USA`/`WCA`/`APG`/`ACC`/`NEE`、`IMP`、`JAP`、`NFA`），彻底废弃旧版 `CSA`/`TEX`/`PSA`/`CAN`；并通过事件驱动 `bicekr_sync_armor_folder_flags` 自动补齐 BICE `12.10.1` 装甲科技页可见性旗标（`*_armor`），确保所有 KR 1.5+ 国家及美国内战动态裂变派系均可见完整装甲科技树。
5. **科技驱动预设发放（零开局剧透、零重复创建）**：84 套 HTD/HSD 预设绑定于对应底盘/海军科技的 `on_research_complete`，人类玩家、AI 及美国内战新裂变派系（`WCA`/`APG`/`ACC`/`NEE`）均在解锁科技时精准获取。
6. **无状态自包含高性能 AI（macOS & Windows 双端防卡顿）**：彻底移除旧 `kr_blackice` 外部旗标/变量依赖，全部 178 项新增科技采用 BICE 原生优先级的懒加载 `ai_will_do`（取代 178 条每日 `can_research` 策略，每日科研策略降至 2 条）、全仓 0 处 `any_owned_state` 州遍历、全部策略 100% 带 `allowed` 拦截（0 全球 160 国泄露）、旧底盘被新同型底盘替代后自动 `abort`、O(1) 短路触发器前置排序。
7. **显存与设计器 UI 优化**：`tools/generate_art.py` 通过 SHA-256 内容寻址去重消除 114 个重复 `.dds`（302 → 188 个，显存占用 8.43 → 5.19 MiB，-38.4%）；坦克底盘引擎/装甲槽位带宽精简优化，加快启动加载与设计器下拉流畅度。
