# KR-BICE 英法公社（ENG / FRA）装甲科技与子系统考据规划

> [!IMPORTANT]
> 本规划采用与德/俄重制相同的考据标准，完全基于 **`Kaiserreich` 1936 实有数据**、**企业流亡与留存图谱**、**KR-BICE 现有资源/炼油成本机制** 及 **英法二战真实机械史**，先厘清国家资源约束与技术条件，再给出可落地的装备线与子系统设计草案，供审定后再行写码落地。

---

## 一、底层国家环境与资源硬约束（KR + KR-BICE 实测对比）

通过直接统计 `Kaiserreich` 与 `kr-bice` 的 1936 年地块叠加数据（对照文件：[00_buildings.txt](file:///e:/SteamLibrary/mod_projects/kr-bice/common/buildings/00_buildings.txt)），第三国际双核在**人力、资源禀赋与战略结构**上与德俄存在根本差异：

| 国家（1936 开局） | 核心本土兵源 | 民工 / 军工 / 船坞 | 现有特种炼厂 | 钢 (`Steel`) | 铝 (`Alu`) | 煤 (`Coal`) | 石油 (`Oil`) | 钨 (`Tungsten`) | 铬 (`Chromium`) | 橡胶 (`Rubber`) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| **不列颠联盟 (`ENG`)** | `44.09M` | `36 / 20 / 19` *(KR-BICE 29/16/17)* | 炼钢 `42`、炼铝 `6`、合成油 `1` | `275` *(249)* | `25` *(16)* | `218` *(163)* | **`27`** *(苏格兰页岩油)* | **`23`** *(苏格兰高地 `18`+格兰扁 `5`)* | `2` | `0` |
| **法兰西公社 (`FRA`)** | `38.90M` | `34 / 21 / 9` *(KR-BICE 23/18/6)* | 炼钢 `18`、炼铝 `10` | `349` | **`301`** *(全欧第一)* | `50` *(偏紧)* | **`2`** *(几乎为零)* | **`0`** | **`0`** | `0` |
| *对照：德意志帝国 (`GER`)* | `83.76M` | `77 / 30 / 12` | 炼钢 `72`、炼铝 `36`、合成油 `2`、合成胶 `1` | `551` | `118` | `185` | `4` *(另加橡胶 `101` 来源)* | `3` | `3` | `101` *(KR)* / 靠合成胶 |
| *对照：俄国 (`RUS`)* | `109.29M` | `50 / 33 / 5` | 炼钢 `30`、炼铝 `4`、合成油 `3`、合成胶 `1` | `478` | `111` | `73` | `85` *(KR-BICE 10)* | `72` *(28)* | `300` *(84)* | `0` |

> [!NOTE]
> 在 `kr-bice` 的建筑体系中，一座 `synthetic_refinery` 造价高达 `25000` IC，一座 `synthetic_rubber_refinery` 高达 `27000` IC（[00_buildings.txt](file:///e:/SteamLibrary/mod_projects/kr-bice/common/buildings/00_buildings.txt)）。因此 **原生矿产与国策/事件补资源能力** 直接决定了坦克不能无脑吃铬、吃钨、烧高油耗。

### 关键资源发现（直接推翻 OTL 刻板印象）
1. **法兰西公社是“全欧第一铝矿 + 无钨无铬无油缺煤 + 人力腰斩”的特殊政权**：
   - 官方 KR 国策 [FRA focus (Commune of France).txt](file:///e:/SteamLibrary/steamapps/workshop/content/394360/1521695605/common/national_focus/FRA%20focus%20(Commune%20of%20France).txt) 中的 `FRA_synthetic_chemistry` 明确写明：*“石油、橡胶、钨与铬悉数匮乏，一旦开战绝不可依赖国外进口”*；但法国在普罗旺斯（`89`）、朗格多克（`74`）、里昂（`51`）、罗讷（`43`）坐拥 **`301` 点铝矿** 与水电资源（`FRA_new_hydroelectric_dams`），且在洛林（`119`）、里尔（`50`）保有 **`349` 点钢铁**。
   - **工程推论**：
     - 法国 **不应该** 大量使用高消耗 **铬（`chromium`）** 的超厚渗碳/重合金坦克底盘（现行 `trm_heavy_tank_chassis_fra_arl44_1` 硬塞了 `chromium = 1` 并不合理），而必须靠 **SOMUA / FAMH 拿手的大弧度一体铸造与大倾角几何防弹** 来弥补冶金合金元素短板。
     - 法国 **不应该** 走英国那种高度依赖 **钨（`tungsten = 1..2`）** 钨芯穿甲弹（APCR/APDS）的炮弹体系，而应依托 `Puteaux (APX)` 全口径长管高初速钢芯 APCBC（`75mm SA 44 → 90mm SA 45 → 100mm SA 47`）、**无需钨的空心装药破甲弹（`HEAT / OCC`）** 以及 **双用途榴弹/高炮转直瞄（`FRA_dual_purpose_howitzers`）** 来破甲。
     - 法国 **坐拥海量铝土矿与水电**，且兵源仅 `38.90M`（不到德国一半、俄国四成），天然适合将 **全铝缸体航空衍生轻量化引擎 / 铝制负重轮（OTL 战后 Lorraine 40t 与 Panhard 路线） / 轻量化轮履装甲侦察车** 作为特色技术突破！

2. **不列颠联盟是“有煤有钨有页岩油、船坞与军工对半开、缺铝缺铬且兵源偏紧”的岛屿工业强国**：
   - `ENG` 本土拥有 `218` 煤炭、`27` 原油（苏格兰页岩油 + 东米德兰，且有决议 `ENG_scottish_oil` 与事件 `union_of_britain_events.363` 解锁强力合成油精神 `ENG_synthetic_oil_lover`：[ENG ideas (Union of Britain).txt](file:///e:/SteamLibrary/steamapps/workshop/content/394360/1521695605/common/ideas/ENG%20ideas%20(Union%20of%20Britain).txt)），最重要的是 **苏格兰高地自带 `23` 点钨矿**（远超法、德本土），但仅有 `25` 铝与 `2` 铬，且 `19` 座船坞 + 空军抢占大量国家钢铝与人力（开局陆军仅 `24` 师、仅 `1` 个装甲师）。
   - **工程推论**：
     - 英国 **有充足煤炭与钨** 支撑 `6-pdr → 17-pdr → 77mm HV → 20-pdr` 高初速反坦炮与 **APDS（脱壳穿甲弹，`tungsten = 1..2`）** 体系，使其在中型底盘座圈内即可打出超越口径级别的穿深，不需要走苏联/德国式百吨巨炮强堆。
     - 英国同样 **缺铬（仅 `2`）**，这完美契合现有 BICE 中 `Churchill` 底盘本身不吃 `chromium`（仅吃钢与产能）的特质，也说明英国重甲路线应走 **厚均质钢板铆接转焊接 + 精密散热与模块化外置悬挂（Churchill / Centurion Horstmann）**，而非大面积使用高铬合金钢。
     - 因为海空抢产量、兵员少（`44.09M`）且有海外登陆远征需求（`ENG_on_foreign_shores` / `ENG_republican_marines`），英国 **没有工业余力同时铺两条互相浪费的平庸车系**，也不像俄德那样靠装甲海换战损——它需要高可靠性、高战略机动（`Rolls-Royce Meteor` + `Merritt-Brown`）、高单位火力效率的 **精锐装甲师体系**，并在中期迅速从“步巡分立”合流为 **万能主力坦克（Centurion）**。

---

## 二、KR 正史工商业流亡与留存考据（MIO × 将领 × 国策）

### 1. 法兰西公社（`FRA`）vs 阿尔及尔流亡国法（`NFA`）

在 KR 世界观里，**“法国的资本家与老牌汽车寡头集体流亡阿尔及尔，但国营兵工厂、重型机器制造与激进工程师留在了本土”**（见 [NFA - NatFrance l_english.yml](file:///e:/SteamLibrary/steamapps/workshop/content/394360/1521695605/localisation/english/KR_country_specific/NFA%20-%20NatFrance%20l_english.yml) 与 [FRA_organization.txt](file:///e:/SteamLibrary/steamapps/workshop/content/394360/1521695605/common/military_industrial_organization/organizations/FRA_organization.txt)）：

- **流亡去 `NFA` 的势力（公社不可再用其作为本土主牌）**：
  - **`Renault`（路易·雷诺本人 + 雷诺品牌）**、`Hotchkiss`（霍奇基斯火炮/轻坦）、`Citroën`（雪铁龙）、`Peugeot`、`Schneider`（施耐德工业集团）、`Émile Rimailho`（火炮专家）、`de Gaulle`（戴高乐）、`Touzet du Vigier`。
  - *影响*：正史中 1936 年第三共和国把雷诺旗下的伊西莱穆利诺厂国有化才诞生了 **`AMX`（Atelier de Construction d'Issy-les-Moulineaux）**；而在 KR 中正史 `FRA_organization.txt` **完全没有 `AMX`**（[FRA focus (Commune of France).txt](file:///e:/SteamLibrary/steamapps/workshop/content/394360/1521695605/common/national_focus/FRA%20focus%20(Commune%20of%20France).txt) 中的 `FRA_chars_du_futur` 也明确用 **`Lorraine B1`、`ARL 44`、`SOMUA M4`** 替代了 `AMX M4`，用 **`Brandt H35`** 替代了霍奇基斯 H35，`Lorraine 42` 替代后续战车）。
- **留在公社（`FRA`）的四大装甲工造局 + 关键科学家与理论派系**：
  1. **`SOMUA` (`FRA_somua_organisation`)**：中坦/骑兵铸造装甲绝对支柱；且 **Maurice Lavirotte（[FRA characters.txt](file:///e:/SteamLibrary/steamapps/workshop/content/394360/1521695605/common/characters/FRA%20characters.txt) 中的 `FRA_maurice_lavirotte` 装甲专家科学家）** 就留在公社！正史他正是 `S40 / SARL 42 / ARL 44` 的核心总师。
  2. **`FAMH` (`FRA_famh_organisation`，圣夏蒙)** & **`Atelier de Rueil (ARL)`**：重型破垒战车、大口径炮架与大型机械传动（延续 `Char 2C → Char B1 → ARL 44` 谱系）。
  3. **`Argenteuil-Lorraine` (`FRA_lorraine_dietrich_organisation`)**：高机动履带载具、航空/装甲高功率发动机与后期轻量化高速主战车（`Lorraine 37L → 47mm 追猎车 → Lorraine 42 / 40t`）。
  4. **`Atelier de Construction de Puteaux` (`APX` / `FRA_atelier_de_puteaux_organisation`)** + **`De Dion-Bouton`** + **`Panhard`** + **`Berliet`**：负责全系车载炮（47/75/90/100mm）、半自动炮塔、摇摆炮塔潜力和轮式装甲侦察车。
  5. **KR 公社内部军改路线对坦克设计的直接影响**（直接耦合 `FRA` 新版军事国策树）：
     - **工团派（`FRA_principe_de_concentration`）**：信奉 *“炮兵是战场唯一女王”*，强化 `APX`、精准火控与 **双用途 75/90mm 高射/加榴炮（`FRA_dual_purpose_howitzers`）**——天然催生 **大口径突击炮与反重甲炮塔**。
     - **无政府派（`FRA_supremacy_of_movement`）**：由 `Charles Delestraint`（`KR_mobile_warfare_expert`）与 `Aimé Doumenc` 推动，彻底推翻老旧骑兵/步兵慢吞吞与单人炮塔保守派，同时叠加全部 4 个装甲国策额外加成——天然催生 **全员无线电 + 改型三人炮塔 + `SOMUA / Lorraine` 快速突破集群**。
     - **雅各宾派（`FRA_the_methodical_war`）** vs **索雷尔派（`FRA_all_for_the_revolution`）**：前者偏向后勤重甲筑垒消耗（`Mobile Fortresses`），后者偏向民兵扩军与高速低耗突击（`Proletarian Knights` + 轻装快速车辆）。

### 2. 不列颠联盟（`ENG`）vs 自治领加拿大（`CAN`）

与法国恰恰相反，KR 设定的不列颠革命让英国最激进的 **皇家坦克兵团（RTC）机械化先驱** **集体留在了不列颠联盟**（见 [ENG characters.txt](file:///e:/SteamLibrary/steamapps/workshop/content/394360/1521695605/common/characters/ENG%20characters.txt)、[CAN characters.txt](file:///e:/SteamLibrary/steamapps/workshop/content/394360/1521695605/common/characters/CAN%20characters.txt) 与 [ENG_organization.txt](file:///e:/SteamLibrary/steamapps/workshop/content/394360/1521695605/common/military_industrial_organization/organizations/ENG_organization.txt)）：

- **留在 `ENG` 的核心人物与 MIO**：
  - **装甲理论界半壁江山全在不列颠**：`Basil Liddell Hart`（机动司令 + 装甲专家）、`Percy Hobart`（军事理论家 + 装甲与工兵先驱）、`Giffard Martel`、`Charles Broad`、`Raymond Briggs`、`Frederick Pile`、`Eric Dorman-Smith`；外加科研侧 `Alan Turing`、`Frank Whittle`、`Robert Watson-Watt`、`Barnes Wallis`、`James Chadwick`。
  - **留存企业 MIO**：
    1. **`Rolls Royce` (`ENG_rolls_royce_organisation`)**：在 KR 设定中直接承接了机械设计与中巡研发定位（代码注释 `#Vickers-Armstrong traits from vanilla` + **航发降额 Meteor V12 引擎**），且带 KR 独有 MIO 特质 **`ENG_mio_trait_expanded_turret_capacity`（扩充炮塔座圈容量！）**，完美支撑后期塞进 `77mm / 17-pdr / 20-pdr`。
    2. **`Vauxhall` (`ENG_vauxhall_organisation`)**：收归工会体制下的步兵/重型突破装甲主力（`Churchill / Excelsior / Black Prince` 谱系），专精厚甲与 `Merritt-Brown` 重载转向可靠性。
    3. **`Associated Equipment Cooperative (AEC)` (`ENG_aec_organisation`)**：重型柴油机（`AEC 190` 180-190hp 柴油机，解决汽油机易燃痛点）、轮式重炮载体（`Deacon`）与高可靠泛用底盘。
    4. **`Republican Arsenal` (`ENG_republican_arsenal_organisation`，原伍尔维奇兵工厂)** + **`Morris Motors` / `Austin`** + **`ICI` / `Marconi` / `English Electric`**：火炮（2pdr → 6pdr → 17pdr → 32pdr）、WS19 电台与雷达电子、化学合成油。
- **流亡到 `CAN` / `GBR` 的体系与 `kr-bice` 穿帮修复**：
  - 加拿大带走了 **Vickers 流亡分支（`IMP_canadian_vickers_organisation`）** 与 **Leyland（`IMP_leyland_organisation`）**，同时带走了 `Montgomery`、`Alexander`、`Alan Brooke`、`Richard O'Connor` 等野战将领（`J.F.C. Fuller` 则仅在 `GBR` 复国后才激活）；加、澳正史本土工业则是 `Massey-Harris`、`Montreal Locomotive Works`、`Canadian Pacific`、`GM Canada`（[CAN_organization.txt](file:///e:/SteamLibrary/steamapps/workshop/content/394360/1521695605/common/military_industrial_organization/organizations/CAN_organization.txt)）。
  - **KR 正史中 `Nuffield` 并不存在**（仅有 `Morris Motors` 留在 `ENG`）；而现行 `kr-bice` 的 [zz_ki_bice_mio_compat.txt](file:///e:/SteamLibrary/mod_projects/kr-bice/common/military_industrial_organization/organizations/zz_ki_bice_mio_compat.txt) 仍强行保留了原版英国的 `ENG_nuffield_organization` 与 `ENG_vickers_armstrong_eng_organization` 兼容条。
  - **现行 `kr-bice` 重大科技与资源排查发现**：
    1. **英联邦/美械穿帮**：[TRM_armour_ENG.txt](file:///e:/SteamLibrary/mod_projects/kr-bice/common/technologies/TRM_armour_ENG.txt) 中仍带有大量 `tag = AST / CAN / RAJ / SAF` 分支及美国/加拿大车型（`usa_ram`、`usa_grizzly`、`ast_ac1/3/4`、`usa_m4_turret`、`usa_75_m2_can`），`ENG` 的 HTD 里甚至还有 `M4 Sherman Firefly`！在 KR 世界观里加、澳、美是敌对或孤立阵营，**不列颠联盟绝无任何美制谢尔曼和英联邦车系，全部必须由英国本土工业独立收口**。
    2. **隐性子系统失踪 Bug**：[armor_techs_ENG.txt](file:///e:/SteamLibrary/mod_projects/kr-bice/common/technologies/armor_techs_ENG.txt) 把发动机/悬挂/传动组件挂在 `has_country_flag = ENG_armor_techs` 下，但全局初始化仅授出 `ENG_armor` 标志，**导致不列颠与德国此前一样面临子系统科技缺席的恶性 Bug**，重构时必须一并修正。
    3. **装配厂与矿产补正**：`kr-bice` 的 `zz_ki_bice_on_startup.txt` 在英格兰与苏格兰预设了 `iron`、`food` 以及 `tank_assembly` / `engine_assembly` / `artillery_assembly` 产线，并支持 `zz_ki_bice_prospecting.txt` 勘探铁/煤/铝土矿，进一步放大了不列颠靠精工总装线而非资源人海的优势。

---

## 三、八大子系统工程差异对比：公社 vs 不列颠联盟

为做出类似“德俄手感分明”的DIY体验，建议在 `armor_techs_FRA.txt`、`armor_techs_ENG.txt` 及通用模块层对英法做出彻底分化：

| 子系统 | 法兰西公社 (`FRA`) 真实约束与路线 | 不列颠联盟 (`ENG`) 真实约束与路线 |
|---|---|---|
| **1. 动力心脏 (`Engine`)** | **痛点：无石油(`2`)但海量铝(`301`)与水电**。<br>1936–39 沿 `Renault/Lorraine` 重型直列汽油机（高油耗、低马力重压 `B1`）；1941 后爆发 **全铝轻量化高功率航空改造型汽油机 / 轻型合金柴油机（`Lorraine-Dietrich / Hispano-Suiza`）**，高功重比且轻车重，但仍忌惮无节制油耗；若缺油可通过 `FRA_synthetic_chemistry` 缓和。 | **优势：航发底蕴最深 + 煤炭(`218`)与页岩油(`27`+事件)**。<br>前期被 `Nuffield Liberty / Meadows`（低压低可靠汽油机）拖累；中期分叉 **两条真实路线**：`AEC 190` 中速省油柴油机（配重甲慢车，防起火极省油） vs 1942 爆发的 **`Rolls-Royce Meteor` 600hp V12**（直接解决早中期巡洋坦克动力不足，极高功重比但小幅抢航发/高耗油）。 |
| **2. 变速与转向 (`Transmission & Gearbox`)** | **`Naeder` 静液压精细转向 + `Cotal` 电磁预选箱（`FAMH / SOMUA`）**：<br>1935 年起步即为“车体固定 75mm 炮瞄准”而生，转弯微操与低速精准度极强（提升防御/突破），但极其畏惧油品杂质、结构复杂昂贵、可靠性较低且难适配超大马力；1943+ 升级 **`Cotal` 重型八速电磁行星箱** 方能承载 45 吨级主力车。 | **`Wilson` 行星预选 → `Merritt-Brown` 三差速再生转向（1941）**：<br>英国工业史上被低估的顶级黑科技。`Merritt-Brown` 允许 40 吨重型坦克实现 **原地零半径转向**、极小功率损耗且极端可靠——在游戏手感上表现为：**同马力下地形机动惩罚大幅下降、高可靠性、低战损维修率**，哪怕 40+ 吨的重甲 `Churchill` 在泥地山地也不卡死！ |
| **3. 悬挂与车内容积 (`Suspension`)** | **多小负重轮连杆转向架 + 扭杆/液气前置 (`AMR/FCM/SOMUA` → 扭杆 `1942`)**：<br>战前板簧/水平螺旋弹簧抗冲击有限；1942 年 `Argenteuil-Lorraine` 借由充足铝材研发 **轻量化铝合金负重轮+扭杆悬挂**，极大削减非簧载重量，为高速突击留出车体空间。 | **三线演变：`Vickers` 外置平衡摇臂 (`Infantry`) vs `Christie` 内置螺旋 (`Cruiser`) vs `Horstmann` 外置模块化 (`Centurion`)**：<br>保留 **Christie 的经典真实代价**——早期 `Cruiser Mk III–VI / Cromwell` 机动飙到极致但内廓偏窄、难装大炮塔；`Horstmann` 1944+ 全外置模块悬挂彻底释放车体内空间且野外可整组快换（极大提升战地可靠性）。 |
| **4. 装甲冶金与构型 (`Metallurgy`)** | **核心王牌：`SOMUA` 大型一体铸造曲面 + 大倾角几何防弹（0 铬解法！）**：<br>因法国 `0 铬`，走不出德国 early Krupp 高合金渗碳硬钢路线，而是 **早期就点出大型厚壳铸造 (`cast`) + 1940–44 圆弧与大倾角斜甲**（抵消缺铬带来的等效劣势，跳弹率极高），代价比同等 RHA 更重、工时稍慢且多吃一点常规 `steel`（法国正好有 `349` 钢！）。 | **核心痛点：无铬(`2`)且早期铆接拖后腿 → 中期全焊接厚板 + 通用斜甲 (`Centurion`)**：<br>1936–40 大量早期巡洋与 `Matilda I/Valentine` 受制于 **铆接结构（`riveted` 易飞铆钉伤人）**，需到 1939–41 普及全焊接（`welded`）；`Matilda II / Churchill` 依靠多层垂直均质厚钢板叠甲（`steel` 充足、不吃 `chromium`），1944 后才结合倾斜前甲与铸造炮塔实现 `Comet / Centurion` 防护跃升。 |
| **5. 火炮与弹药分化 (`Guns & Ammo`)** | **无钨(`0`) → “全口径大装药高膛压炮 + OCC 空心破甲弹 (`HEAT`)”**：<br>1. 前期炮塔小，保留 `47mm SA 35 / SA 39` 高穿早熟优势，但缺少优质 HE；<br>2. 因 `0 钨`，中期拒绝卡死在细口径 APDS，转由 **`APX` 与 `FRA_dual_purpose_howitzers` 国策** 把 `75mm SA 44`、`90mm DCA -> 90mm SA 45`、`100mm SA 47` 拉上坦/歼击车；<br>3. 弹药走 **高威钢芯被帽弹 (`APCBC`) + 不吃钨的 `HEAT (OCC)` 破甲弹** 路线，同时保持全系最强的 75/105/155mm 中重型支援榴弹火力。 | **有钨(`23`) → “脱壳穿甲弹 (`APDS`) + 小口径高倍径反坦炮直挂”**：<br>1. 早期受“纯实心穿甲弹（`2-pdr` 无高爆）”困扰，对软目标/步兵偏弱（需要专门近距支援 `CS 95mm/75mm` 混编）；<br>2. `6-pdr (57mm)` 配 `Littlejohn / APDS` 与 `17-pdr (76.2mm) APDS` 彻底发挥英国 **本土钨矿** 优势，**以 76–84mm 中口径打出超越常规 90–100mm 的穿深**（代价：单车弹药耗 `tungsten = 1..2`，精度与毁伤后效略逊大口径炮但极能打穿厚重目标）。 |
| **6. 炮塔人与工效 (`Turret & Ergonomics`)** | **公社前期最大死穴 & 军改高潮点！**<br>1936–39 开局受限于保守学院派的 **APX 单人/狭小双人炮塔**（车长兼任炮手与装填，大幅压低射速/突破/防御，哪怕装甲很厚也挨打）；**必须研发 `1939–40 标准化三人炮塔座圈`（或完成 `FRA_reform_the_high_command`）** 后解锁三人宽炮塔（`SARL 42 / SOMUA M4`）；**1945–46 点出独特专利——`FL10` 自动装弹摇摆炮塔（`Oscillating Turret`）**，用 2 人加装填机实现极高短促爆发突破但牺牲俯仰防护！ | **早期即可享有优良三人炮塔人机，惟受座圈宽度掣肘**：<br>得益于 `RTC` 实战演习理念，英系自 `Cruiser Mk I (A9)` 起就普遍采用 **三人炮塔（车长专注索敌指挥）**，战地响应与装填效率显著高于同代法/苏；真正的卡点是 **座圈直径过窄（`Christie` 限制了 `17-pdr` 上车）**，直到 `ENG_rolls_royce_organisation` 理念下的大座圈方案（`Challenger / Comet 77mm HV / Centurion`）才彻底打通大炮上车。 |
| **7. 无线电与协同 (`Radios`)** | **两条线反差**：<br>开局因保密与成本限制，前线轻坦/步兵坦广泛缺装语音电台（`ER 51/53` 仅配发排长以上），突破协同差；完成 **`Radiola` 协同无线电重构（1939–40）** 后才全面标配全双工连排车际电台。 | **英系全二战隐形天花板：** **`Marconi / Pye WS No. 19`（1940–41）**：<br>单台电台集成了 **A波段营连长距 + B波段车际超短波 + 车内乘员通话器（IC）**，协同组织度恢复与突破效率全面领先同时期法俄（与德国 `FuG 5` 齐平）。 |
| **8. 光学与垂直稳定器 (`Optics & Stabilizer`)** | **光学**：中等实用水平（`APX/Puteaux`）；<br>**垂直稳定器**：法国直到 1946 后仍在探索，**46 前禁止解锁**（用自动装弹摇摆炮塔高初速短点射取代行进稳瞄）。 | **光学**：Vickers/Barr & Stroud 优质测距镜（1940 可点）；<br>**稳定器**：英国早期就有单轴电液实验，在 KR 中可设定为 **1944 末（配合 `Centurion` 与美/加或剑桥精密电机）比德国/法国更早实用化早期的防抖单轴稳定器**（或在三国际框架下仅 `ENG` / `CSA` 线掌握早期稳定器）。 |

---

## 四、两国外壳与武器谱系重塑建议（KR-BICE 实装架构）

> [!TIP]
> 在 **不引入任何 OTL 流亡企业（如公社禁用 Renault/Hotchkiss/AMX，不列颠禁用加拿大/澳洲/美制车）** 的原则下，以下规划把两国重新整编为清晰、符合历史延伸且与 KR 现有国策/MIO 无缝接轨的完整装备谱系（1930–1946）。

### A. 法兰西公社 (`FRA`) —— “金属铸造 × 铝制机动 × 大口径全装药革命”

#### 1. 核心设计哲学与去 OTL 化纠偏
- **去除 `AMX` 与 `Hotchkiss`（流亡去了 NFA）**：将原 `trm_medium_tank_chassis_fra_amx38 / amx40` 重构整合为 **`SOMUA` 与 `Lorraine` 演进线**，并与 KR 官方国策 `FRA_chars_du_futur` / `FRA_the_battlefields_new_queen` / `FRA_mobile_fortresses` 创建的型号完全一致：**`Brandt H35`、`FCM 36`、`SOMUA S35/S40`、`SARL 42`、`Lorraine B1 / B1 ter`、`Lorraine 42`、`ARL 44`、`SOMUA M4`**；
- **补全 1943–1946 后期与专用自行反坦/突击炮缺口**（不再 1940 断档）：加入 `Lorraine 155 / AC 46 / Foch` 对应 **Sorelian / Travailleur 大炮强军** 与 `SOMUA M4 / Lorraine 40t / Panhard EBR` 对应 **Anarchiste 机动主义**；
- **全面剥离 `chassis` 上的 `chromium = 1` 与弹药必吃 `tungsten`**，转为 `aluminium`（高铝发动机/轻量化负重轮）+ `steel`（厚铸甲）+ 少量 `tungsten` 可选（留给后期极少数穿甲弹，默认主打 `APCBC / OCC HEAT`）。

#### 2. 建议主力车族与关键节点清单

| 时期 | 车型路线 | 拟定代号 / 命名（KR 公社本土体系） | 主武器与关键子系统特征 | 战局定位与手感 |
|---|---|---|---|---|
| **1933–36** | 轻型侦察 / 机械化骑兵 | `AMR 33` / `AMR 35`（`Renault` 遗留改型，转交 `Argenteuil-Lorraine`）<br>`Brandt H35`（轻坦）/ `FCM 36`（焊接斜甲轻坦） | 13.2mm / 25mm SA 34 / 37mm SA 18 → **37mm SA 38**<br>**致命缺憾**：APX 单人炮塔 + 无标准语音电台；`FCM 36` 提前试水全焊接大倾角壳体 | 价格便宜、初期极硬（跳 20/37mm 炮），但突破与反步兵效率极低 |
| **1935–39** | 步兵重援 / 反德破垒先锋 | `Char D1` → `Char D2`（`Puteaux`）<br>`Char B1` → **`Lorraine B1 bis`**（`FAMH` + `Lorraine`） | 车体固定 **75mm SA 35** + 炮塔 **47mm SA 35** + **`Naeder` 静液压微调转向** + `APX` 厚铸甲 | 1939 开战初期德军 37mm 打不穿的移动堡垒，重火力压制强，但极耗燃料、双人/单人炮塔导致射速慢、可靠性平平 |
| **1936–41** | 机械化骑兵主力（核心中坦） | `AMC 35`（转 `SOMUA`）→ **`SOMUA S35`** → **`SOMUA S40`** | **全铸造大弧度曲面装甲（无铬高防弹）** + **47mm SA 35 / SA 39 高初速炮** + Cotal 电磁变速 | **开战中前期欧陆最均衡中坚**：护甲与机动均压德国 III 号早中期一头，唯受单人炮塔惩罚；1940 起改换扩座圈炮塔解套 |
| **1940–42** | 军改过渡 & 专职反坦/突击炮补齐 | `SAu 40`（`SOMUA` 75mm 突击炮）<br>`ARL V39`（`B1` 底盘 75mm APX 歼击车）<br>`Lorraine 37L-47`（轻量追猎车）<br>**`Lorraine B1 ter`**（增厚斜甲三人塔改型） | 经由 **`FRA_reform_the_high_command` + `Radiola` 协同电台 + `Lavirotte` 标准三人炮塔** 全面解放协同与射速！<br>专职歼击/突击炮将 **75mm APX / 75mm SA 42** 提前搬上战线 | **“法国 1940 军改破局点”**：彻底甩掉无电台、单人塔包袱；`SAu 40` 与 `ARL V39` 在高性价比下把德军四号 F2/III号M 挡在莱茵河 |
| **1942–44** | 本土主力标准化升级 | **`SARL 42`**（Lavirotte 中坦，42年主力）<br>**`Lorraine 42`**（`Argenteuil` 铝制轻量化高速中坦）<br>**`SOMUA S35 DCA`**（双联 25/40mm 自行高炮） | `SARL 42` 上 **新三人炮塔 + 75mm SA 42 / SA 44 长管炮** + **全铝航空衍生高功率发动机 + 铝合金负重轮/扭杆** | 造价比德制四号H/黑豹低 20–25%，机动轻快、省油抗泥泞、吃 `Aluminium` 极契合法国国情 |
| **1944–46** | 决战重坦 / 泛用主战 / 后期特种车辆 | **`ARL 44`**（`FAMH/ARL` 48吨过渡重坦）<br>**`SOMUA M4`**（45年重型主战/类似斜甲虎王体态）<br>**`SOMUA SM / Lorraine 40t`**（46年高机动全铝轮摇摆主战）<br>**`AC 46 / Foch 120`**（斜甲重歼击）& **`Lorraine 155`**（155mm 重自火）& **`Panhard EBR`**（45年 8x8 轮式重侦察） | `ARL 44` 配 **90mm SA 45**（高炮搬运，`0` 铬减合金重压）；<br>`SOMUA M4 / Lorraine 40t` 换装 **100mm SA 47 高膛压主炮（近千米初速钢芯 APCBC + OCC HEAT）** 及可选 **`FL10` 摇摆自动装弹炮塔**（大幅提爆发、限俯仰防弹） | 与德国“帝国虎/黑豹F”、俄国“苏沃洛夫-3/4”正面对轰，不依靠钨矿即可穿甲；`Lorraine 40t` 成为公社独占的高功重比铝合金高速重火力先锋 |

---

### B. 不列颠联盟 (`ENG`) —— “精锐机动 × 再生转向 × 钨芯高穿精工”

#### 1. 核心设计哲学与去 OTL 化纠偏
- **彻底剥离敌对阵营/海外租借分支**：删除 [TRM_armour_ENG.txt](file:///e:/SteamLibrary/mod_projects/kr-bice/common/technologies/TRM_armour_ENG.txt) 中所有 `CAN / AST / RAJ / SAF` 条件，以及 `Ram`、`Grizzly`、`Sentinel`、`M4 Sherman` 等全部北美/大洋洲车型与 `usa_*` 模块；
- **体现 KR 英国“皇家坦克兵团（RTC）掌权”后的思想演化**：
  - 早期（1936–39）因旧时期遗留与海岸/破垒防卫争论，仍在 **巡洋坦（高速防外陆）** 与 **步兵坦（抗反坦登岸掩护）** 间有所摇摆；
  - 进入实战化（1941+）后，在 `Hobart / Liddell Hart` 与 `Rolls-Royce`（**Meteor + 扩座圈**）推动下迅速向 **单一通用高速战车（Cromwell → Comet → Centurion）** 收口，把步兵重坦收敛为 **专门破堡/扫雷/登陆工程支线（Churchill AVRE/32pdr Tortoise）**，最大化节省本来就稀缺的英国人力（`44.09M`）。
- **全面绑定英国独有资源生态**：重甲不强吃铬，大步兵/通用坦利用 `Coal=218 / Tungsten=23`，火炮中期全面挂载 `APDS` 发挥钨矿威力，中坦靠 `Meteor` + `Merritt-Brown` + `WS19` 拉满机动、组织度与可靠性上限。

#### 2. 建议主力车族与关键节点清单

| 时期 | 车型路线 | 拟定代号 / 命名（KR 不列颠共和国命名风格） | 主武器与关键子系统特征 | 战局定位与手感 |
|---|---|---|---|---|
| **1932–38** | 侦察/超轻型/早期巡洋 | `Carden-Loyd` 机枪车 → `Vickers Light Mk IV/VI`（保留少量本土侦察线）<br>`Cruiser Mk I (A9)` → `Mk II (A10)` | **Vickers/Besa 机枪 + 早熟 QF 2-pdr (40mm)**<br>早期已具备 **三人炮塔** 人机优势，但受限于铆接结构、早期 Meadows 汽油机与薄甲 | 侦察极便宜、对轻车/早期间战坦克有较强穿透（但缺 HE，软攻偏弱） |
| **1938–41** | 克里斯蒂高速巡洋支线 | `Cruiser Mk III (A13)` → `Mk IV` → `Covenanter (Mk V)` → **`Crusader (Mk VI)`** | **`RTC / Morris-Rolls` 战间期引进的 Christie 长行程悬架** + `Liberty` 衍生/初期汽油机 + `QF 2-pdr → QF 6-pdr (57mm)`；<br>代价：**车内宽度受 Christie 弹簧挤压，炮塔座圈受限、可靠性偏低（尤其早期 `Covenanter`）** | 速度极快、适合本土反登陆包抄与欧陆穿插，但可靠性一般，需靠后勤维护 |
| **1937–43** | 共和步兵坦 / 防登陆重甲线 | `Matilda II`（39年，“铁壁女王”）<br>**`Valentine Mk I–VIII`**（`AEC` 参与量产的可靠通用步兵坦）<br>衍生：`Bishop`（25-pdr 自火）/ **`Archer`**（17-pdr 倒置伏击歼击车）/ `Deacon`（AEC 轮式 6-pdr） | **`AEC` 重型省油柴油机 + 无铬厚质铸造/焊接均质钢甲** + 极高可靠性（`Valentine` 与 `Matilda II` 极难击穿且极少抛锚）；<br>**`WS No. 19` 双波段电台（1940–41）率先列装** | `Matilda II` 在 1939–41 年极度耐打（但跑得慢）；`Valentine` 用全线最低工业成本实现最稳可靠的步兵伴随；`Archer` 用低级底盘扛起 17-pdr 在诺曼底/莱茵河当低价伏击杀手 |
| **1941–45** | 共和突破重坦 & 登陆工程线 | **`Churchill Mk I–VII`**（`Vauxhall`）<br>衍生：`Churchill CS 95mm`（重型支援突击炮）/ `AVRE 290mm/95mm` 破垒工程坦<br>支线原型：**`Excelsior (A33)` / `Black Prince (A43)`**（17-pdr 重坦）<br>**`Tortoise (A39)`**（1945 超重突击破垒炮，32-pdr 94mm） | **核心突破技术：`Merritt-Brown` 三差速再生转向 + `Vauxhall` 无铬加厚焊接装甲 + 深水涉渡套件 (`deep_wading`)**<br>使 40 吨级重坦实现原地零半径掉头且极其擅长山地/滩头/城市攻坚 | 完美替代德国/俄国吃铬重坦的生态位！不抢海空稀缺铬矿，凭极高地形适应性与正面 152mm 厚壁钢板专门撕裂齐格菲/大西洋防线 |
| **1942–44** | **巡洋主力蜕变（高机动主战中坚）** | `Cavalier (A24)` → `Centaur (A27L)` → **`Cromwell (A27M)`**（43主力，含 `95mm CS` 支援型 & **`Crusader/Cromwell AA` 双联 20mm Polsten / 40mm Bofors**）<br>大座圈歼击改型：**`Challenger (A30)`** → **`Avenger`**（17-pdr 旋转炮塔） | **核爆点：`Rolls-Royce Meteor` (600hp 航发转用 V12) + `Merritt-Brown` + 扩座圈**！<br>主炮配置 `QF 6-pdr (带 APDS)` 或 **`QF 75mm Mk V`**（高爆/穿甲均衡通用炮），彻底弥补早期英国火炮软攻瘸腿 | **全面追平德俄中期中坦的拐点**：极速、转向手感和可靠性全欧前列；如果缺 `76mm` 重炮，靠 `6-pdr APDS` 或配套 `Challenger 17-pdr` 实现高低搭配 |
| **1944–46** | **全欧终极“万能主战坦克”融合** | **`Comet (A34)`**（1944，过渡万能）<br>**`Centurion Mk I` (1945，17-pdr) → `Centurion Mk II/III` (1946–47，20-pdr)** | `Comet`：Cromwell 改良悬挂 + **77mm HV 高初速炮 + APDS（耗钨 1）**<br>`Centurion`：**彻底取消巡洋/步兵双轨分类！** 合流 **`Meteor` + `Merritt-Brown` + `Horstmann` 全外置模块化悬挂 + 倾斜首上厚甲 + `17-pdr / 20-pdr (84mm) APDS` + `Metrovick` 早期垂直稳瞄（`45` 后期解锁）** | 不需要造 `E-75 / 苏沃洛夫-4` 那种 70–90 吨笨重怪物：以 45–50 吨中型体格+顶级穿深与高机动作战，专克兵力有限条件下的精锐重装合成军攻坚 |

---

## 五、需要你拍板的关键设计分歧（确认后即进入实装）

1. **法国名称纠偏粒度**：
   - 在完全去掉 `AMX` 的前提下，原 BICE 科技树中的 `AMX 38 / AMX 40` 两台过渡中轻坦，你是希望**直接替换为 `SOMUA S38 / S40` 与 `Lorraine` 编号线**（100% 契合 KR 里路易·雷诺流亡导致 AMX 从未成立的正史），还是觉得玩家熟悉度考虑可以保留少量虚构工业号（如 `APX-38`）？
2. **法国 `0 钨 / 0 铬` 的处理尺度**：
   - 是严格按资源表执行——**法国大部分标准坦克/反坦炮弹改用 `steel` + `OCC / APCBC` 高爆热能弹，只有少数顶级长管弹才吃 1 点钨（倒逼玩家必须通过 `Phalanstère` 联盟贸易或打下伊比利亚/北欧来喂养高级 APCR）**；还是放宽一点通过 `FRA_synthetic_chemistry` / 矿产决策补足？
3. **不列颠的“精锐通用路线”分叉取舍**：
   - 由于 `ENG` 本土军工与人力极其宝贵，我们打算把不列颠树里的 `AST Sentinel`、`CAN Ram/Grizzly`、`USA M4 Sherman Firefly` **全部清洗出去**（留给后续制作加拿大/澳大拉西亚专树时使用），不列颠自己靠 **`Valentine / Archer / Cromwell / Challenger / Comet / Churchill / Centurion`** 完整打穿 1936–1946。你是否认同这种彻底清理英联邦/美械的方案？
4. **“陀螺仪稳定器”与“自动装弹机”两国专属度控制**：
   - 建议在 1945 年前后允许：**不列颠（`Centurion`）** 与 **CSA/美国派系** 掌握 **早期垂直稳定器**，而 **法国公社（`Lorraine 40t / SOMUA M4`）** 独占 **战后早期 `FL10` 摇摆自动装弹炮塔**（大幅提高突破与连射、轻微降低装甲/俯仰防弹、增加机械复杂度）。这两项各国“招牌绝活”的平衡取向你是否满意？
