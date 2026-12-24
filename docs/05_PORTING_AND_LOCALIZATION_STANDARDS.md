# 移植、跨平台开发与本地化规范（macOS / Windows / Linux）

1. **命名规范**：所有新增对象使用 `bicekr_` 前缀（科技 `tech_bicekr_*`、模块 `bicekr_mod_*`/`bicekr_nmod_*`/`bicekr_ammo_*`、底盘 `bicekr_chassis_*`、舰船 `bicekr_ship_*`、图标 `GFX_bicekr_*` / `GFX_EMI_bicekr_*`）。
2. **跨平台编码与换行规范**：
   - `.txt`/`.gfx`/`.gui`/`.mod`/`.py`/`.md`/`.json`：UTF-8（无 BOM）+ `LF`。
   - `localisation/**/*.yml`：**UTF-8 with BOM** + `LF`。
   - 严禁出现 Windows 反斜杠 `\` 路径、`.DS_Store`、`._*` 或 `Thumbs.db`。
3. **严格大小写一致（macOS APFS / Linux 兼容）**：`.gfx` 中所有 `texturefile` 及脚本中 `icon` 引用必须与磁盘真实大小写 100% 匹配，由 `tools/audit_bice_kr.py` 跨平台强校验。
4. **贴图与显存规范（macOS Metal/OpenGL & Windows DirectX 双端兼容）**：所有 `.dds` 使用 32-bit 非压缩 `A8R8G8B8` 标准 128 字节头（尺寸为 4 的倍数），经 SHA-256 去重仅保留 188 个唯一贴图（5.19 MiB），并为全部 338 个新模块复用注册 `GFX_EMI_*` 设计器图标。
5. **无状态 AI 与运行时性能门禁**：`tools/audit_bice_kr.py` 强制校验 0 未写入自定义旗标、0 未赋值自定义变量、0 废弃 KR TAG、0 缺失 `allowed` 全局泄露策略、0 `any_owned_state` 州遍历、0 重复 `.dds` 显存浪费、0 科技年代倒挂、0 未解锁装备、0 巡洋舰战列舰槽位错配、0 像素级卡片重叠。
6. **双端一键部署**：运行 `python3 tools/build_integrated_mod.py --install-launcher-mod` 自动适配 macOS (`~/Documents/Paradox Interactive/Hearts of Iron IV/mod`) 或 Windows (`%USERPROFILE%/Documents/Paradox Interactive/Hearts of Iron IV/mod`) 并生成前斜杠 `.mod` 描述符。
