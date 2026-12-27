# 《空洞骑士：丝之歌》互动地图 Mod 简体中文汉化

[![Mod 来源](https://img.shields.io/badge/NexusMods%20Mod%20420-Interactive%20Map-blue)](https://www.nexusmods.com/hollowknightsilksong/mods/420)

对 NexusMods 上的 **Interactive Map for Silksong**（mod id 420，`SilkSongMapInteractive.dll`）的完整简体中文汉化。
该 mod 为《空洞骑士：丝之歌》添加一张**全交互式游戏内地图**：支持缩放、平移、地点标记、路径导航、进度追踪与小地图；1.1.12 起支持全键鼠操作、行内按键提示与手动进度追踪。

> 🟢 **当前进度**：已跟进上游 **v1.1.12**（2026-12-23，Controls and progress update；含 v1.1.11 的 MapGenie v3-dlc 地图大更新）。

本项目将 mod 在游戏内显示的全部英文/法文文本翻译为简体中文，并提供两个版本名的汉化 DLL（自 v1.1.9.1 起内容一致）。

---

## ✨ 汉化范围

| 内容 | 数量 | 说明 |
|---|---|---|
| 游戏内 UI 硬编码字符串 | **139 条** | 按钮、通知（路径显示/居中/模式切换/新任务）、操作说明面板、1.1.12 新增的手动进度追踪按钮、行内按键提示与手柄图标等（原版英/法混合，全部译中） |
| 地图标题/区域/地点名称 | **2253 个地点** | 2253 个地点 + 40 个区域 + 50 个分类 + 7 个分组（含 NPC/敌人/物品/任务名） |
| 地点描述（MapGenie 维基体） | **1995 条** | 任务要求/奖励/敌人列表/物品效果/背景设定，保留 Markdown 与链接（1.1.12：新增 243 条 + 重译 211 条变更） |
| 分组/分类/区域 | 7 组 + 50 分类 + 40 区域 | 兴趣点/收集品/物品/装备/敌人/任务；新增 Reelbug（水生虫）、Pale Oil（苍白油）、Silk Wall（丝墙）分类 |

> ⚠️ **刻意保留英文的内容**：代码中用作进度追踪**查找键**的任务名/敌人名/NPC 名（如 `Citadel Seeker`、`Bone Hunter`）在 mod 逻辑中按英文名匹配游戏数据，翻译会破坏追踪/击杀统计；1.1.12 新增的 7 个内部物品键（`Trextant`、`Salt Satchel`、`Saltpillo`、`Linecaster`、`Deep Pearl`、`Lifeblood Lure`、`Seafarer`）同理保留原文。它们在地图数据中**显示的名称已翻译**，且任务通知名称取自游戏自身本地化，因此游戏内不会出现英文。

## 🆕 v1.1.12 上游更新亮点

- **1.1.11 地图更新（MapGenie v3-dlc）**：地点 1898 → 2253、分类 47 → 50、新增 40 个区域及 Undersea／纺络湾的 artwork 与标记图标；legend 按主题重组。
- **1.1.12 操作与进度更新**：全鼠标／键盘操作（光标可见、点击／拖拽／滚轮缩放）；打开地图时冻结本体的输入；行内按键提示（Xbox / PlayStation / Switch 手柄图标）；**手动进度追踪**（Mark as found / Undo manual mark，保存于 `BepInEx/config/SilkSongMapInteractive.manual-progress.json`，不改存档）；自动完成改进。

---

## 📦 目录结构

```
Silksong-InteractiveMap-zhCN/
├── original/                        # 英文原件（对照参考）
│   ├── SilkSongMapInteractive.dll   # 原版 mod（NexusMods 420，请从 Nexus 下载支持作者）
│   ├── mapdata.en.json              # 英文原始地图数据（2.0MB，内嵌资源提取）
│   └── UI_strings.en.txt            # DLL 内嵌代码字符串全文（含 UI 文本与内部键，0x偏移制表）
├── translations/                    # 翻译对照（英→中）
│   ├── 术语表.json                  # 1336 条核心术语对照（含官方术语对齐）
│   ├── UI界面字符串.json            # mod 界面硬编码字符串对照
│   ├── 描述结构短语.json            # 描述中结构化短语对照（**Required:** → **需求：**）
│   ├── 修车组标准术语对照表.md      # 修车组 55 组术语（原译 → 标准）
│   ├── 地点描述翻译_00~15.json      # 旧版（1.1.9）地点描述翻译分批存档；最新译文见 mapdata.zh-CN.*.json
│   ├── mapdata.zh-CN.修车组标准.json # 修车组标准版完整地图数据
│   └── mapdata.zh-CN.基础版.json     # 基础版完整地图数据
└── output/                          # 最后一版汉化 DLL 输出
    ├── SilkSongMapInteractive.zh-CN.修车组标准.dll   # ★ 推荐
    └── SilkSongMapInteractive.zh-CN.基础版.dll
```

---

## 📥 下载 Release

最新版本请从 [Releases](https://github.com/Sakura-pig/Silksong-InteractiveMap-zhCN/releases) 下载（**v1.1.12**）：

| 附件 | 说明 |
|---|---|
| `SilkSongMapInteractive.zh-CN.xiuche-standard.dll` | ★ 修车组标准版汉化 DLL（推荐，对应 output/ 中文名"修车组标准.dll"） |
| `SilkSongMapInteractive.zh-CN.base.dll` | 基础版汉化 DLL（对应 output/ 中文名"基础版.dll"） |
| `translations_zhCN_full.zip` | 翻译对照全量包（术语表/UI 对照/1995 条描述对照/完整汉化数据） |

> 仓库 `output/` 目录中的 DLL 为中文文件名（便于本地识别），与 Release 附件为同一产物。

---

## 🚀 使用方法

### 前置需求
- 《空洞骑士：丝之歌》(Hollow Knight: Silksong)
- [BepInEx 5](https://docs.bepinex.dev/)（mod 依赖 `BepInEx`、`0Harmony`、`UnityEngine` 等，随原版 mod 的环境即可）

### 安装步骤
1. 下载原版 mod：[NexusMods - Interactive Map for Silksong](https://www.nexusmods.com/hollowknightsilksong/mods/420)，确认 `BepInEx\plugins\SilkSongMapInteractive.dll` 存在；
2. **备份原文件** `BepInEx\plugins\SilkSongMapInteractive.dll`；
3. 从 `output/` 选择**一个**版本，复制到 `BepInEx\plugins\` 并重命名为 `SilkSongMapInteractive.dll`（先删除/移走原文件）；
4. 启动游戏。

> ⚠️ **两个版本不要同时放入 `plugins` 目录**——BepInEx 会同时加载同名程序集导致冲突，只保留一个。

### 版本选择

| 版本 | 适用场景 |
|---|---|
| **修车组标准版**（推荐） | 沿用早期名称；自 v1.1.9.1 起内容与基础版完全相同（统一为游戏官方简体中文） |
| 基础版 | 与修车组标准版内容完全一致，仅为旧下载链接保留 |

> ℹ️ 自 v1.1.9.1 起两个版本已统一为**游戏官方简体中文**，两份 DLL 内容完全相同（sha256 一致），任选其一即可。

---

## 🧭 翻译术语（节选）

以下术语自 v1.1.9.1 起统一采用《空洞骑士：丝之歌》游戏**官方简体中文**（两个版本一致）；v1.1.12 新增的 DLC「悲恸之海」内容采用**官方 DLC 文本**。

| 英文 | 简体中文 |
|---|---|
| Pharloom | 纺络 |
| Rosary | 念珠 |
| Shellwood | 壳木林 |
| Blasted Steps | 风蚀长阶 |
| Memorium | 忆廊 |
| Moss Grotto | 苔藓洞穴 |
| Court of Craws | 鸦虫庭 |
| Craw | 鸦虫 |
| Skarr | 斯卡尔 |
| Widow | 黑寡妇 |
| Phantom | 幽影 |
| Moss Mother | 苔藓之母 |
| Last Judge | 末代裁决者 |
| First Sinner | 原初罪者 |
| The Unravelled | 失缚怨魂 |
| Choir Flyer | 圣咏飞虫 |
| Bellhome | 钟居 |
| The Threadspun Town | 纺络 |

**v1.1.12（DLC「悲恸之海」）新增术语：**

| 英文 | 简体中文 |
|---|---|
| Reelbug | 水生虫 |
| Pale Oil | 苍白油 |
| Silk Wall | 丝墙 |
| Needolin | 织忆弦针 |
| Crest | 纹章 |
| Drowned Depths | 溺亡海渊 |
| Pharloom Bay | 纺络湾 |
| Grand Gate | 巨扉圣门 |

> 早期的「修车组标准」术语对照（`translations/修车组标准术语对照表.md`）仅作历史存档；v1.1.9.1 起已全面改用官方文本，旧译名已废弃。

---

## 🔧 汉化是如何实现的（技术说明）

原 mod 为 BepInEx 插件，文本存储于两处：

1. **代码内嵌字符串**（`#US` 元数据堆，UTF-16）：UI 按钮、通知、操作面板等硬编码文本（原版为英文/法文混杂）。
2. **内嵌资源 `mapdata.json`**（MapGenie 维基数据导出，v1.1.12 为 2.0MB）：全部地点/区域/NPC/敌人/物品/任务名称与描述。

汉化采用**直接修补 DLL** 的方式：
- 原地重建 `#US` 堆并重映射全部 `ldstr` 令牌（1.1.12 共 2422 处），无需改动任何方法逻辑；
- 以压缩格式（去除缩进）替换内嵌 `mapdata.json`（中文版更紧凑，体积反而更小）；
- 文件大小与结构保持不变（1.1.12 为 7,603,712 字节），仅替换文本资源。

翻译流程：核心术语表人工校对 + 1995 条描述由并行翻译引擎依据术语表/短语表/官方 DLC 文本产出，逐条校验（无遗漏、URL 原样保留）。v1.1.12 新增及变更的 454 条描述（新增 243 条、变更重译 211 条）全部通过 URL 集合与结构校验。

### ✅ v1.1.12 校验结果

- `verify_dll.py` 退出码 0：mapdata == 仓库 JSON；139/139 UI 译值生效；占位符 0 差异；URL 集合 0 差异；两个 DLL 均为 7,603,712 字节（与原版一致）
- AssemblyName OK：`SilkSongMapInteractive, Version=1.1.12.0`，53 个资源
- #US 堆 43,467 / 49,008 字节；重映射 `ldstr` 2422 处
- 术语对齐复核（2026-12-27）：以游戏官方文本（`INV_NAME_*` / 任务 `*_TITLE` / Journal `NAME_*` / 成就名）逐条核对，标题冲突 0；本轮补漏 **218 个地点标题**、**91 组旧译**（954 处，如 猎人笔记→猎人日志、壳片→甲壳碎片、尼多林→织忆弦针、灵丝滑翔→灵丝升腾…）、修正 **11 处**链接文字与目标标题不一致，术语表同步 48 条
- ⚠️ 未进行游戏内实际加载测试（仅做元数据 / 字节级校验）

---

## 📝 版本历史

| 版本 | 日期 | 说明 |
|---|---|---|
| **v1.1.12** | 2026-12-26 | 跟进上游 1.1.12（含 1.1.11 地图大更新）：地图数据升级到 MapGenie v3-dlc，2253 个地点（新增 360、移除 5、改名 8）、50 个分类（新增 3）、40 个区域、1995 条描述（新增 243、变更重译 211）；#US 字符串 1439 条（新增 122、移除 28），补译 24 条新 UI（手动进度追踪、行内操作提示等）、复用 115 条；重建两个 DLL。新增 DLC「悲恸之海」区域（纺络湾/溺亡海渊等）；修复旧版残留的「荒沼翼主」叠字（6 处）与重建的「猎人笔记」条目数（266 条）；按官方文本补全术语对齐：218 个地点标题、91 组旧译 954 处、11 处链接文本。 |
| **v1.1.10** | 2026-12-14 | 跟进上游 1.1.10（2026-12-12，DLC「悲恸之海」兼容修复）：mapdata 与 #US 字符串与 1.1.9 完全一致，复用现有翻译；仅重建两个 DLL。注：mod 地图数据尚未包含 DLC 新区域（纺络湾/溺亡海渊等） |
| v1.1.9.1 | 2026-11-28 | 术语全面对齐《空洞骑士：丝之歌》游戏官方简体中文（1.1.9）：从游戏 resources.assets 解密提取官方本地化文本，修正 393 处名称差异（区域/敌人/NPC/物品/Boss/成就）；两个版本统一为官方标准 |
| v1.1.9 | 2026-11-28 | 跟进上游 1.1.9：重新汉化 #US 字符串（新增小地图/烟雾路径/按键配置/PATH 按钮等 33 条，复用 98 条）；mapdata 与 1.1.6 完全一致直接复用；重建两个 DLL |
| v1.0.1 | 2026-11-28 | 修复翻译数据 bug：恢复 4 处分类模板/信息丢失的超链接；术语表 17 处旧译同步为修车组标准；描述对照文件 107 条同步为最终译文；重新构建两个 DLL |
| v1.0.0 | 2026-09-02 | 首发：修车组标准版 + 基础版汉化，含翻译对照全量包 |

> 本汉化已跟进上游 **1.1.12**（2026-12-23，Controls and progress update），术语以**游戏官方简体中文**为最终基准（通过解密游戏 `resources.assets` 中的官方本地化文本逐条校对）。旧版修车组译名已废弃；两个版本内容统一为官方标准。
>
> ⚠️ **已知情况**：DLC「悲恸之海」更新后游戏本体存在部分 bug；汉化仅替换文本，不修改代码逻辑。如遇到游戏本体异常（黑屏/卡顿/崩溃等），请先区分是游戏/mod 问题还是汉化问题。
>
> ℹ️ 1.1.12 新增「手动进度追踪」（Mark as found / Undo manual mark，进度保存在 `BepInEx/config/SilkSongMapInteractive.manual-progress.json`，不改存档）。该功能相关的 24 条新 UI 已译；7 个用于内部进度检测的英文物品名（Trextant 等）保留原文以免破坏自动追踪。

---

## ❓ FAQ

**Q：装了汉化后，地图里的名字和游戏里的名字不一样？**
A：本汉化的区域/敌人/NPC/物品/Boss 名称已逐条对齐游戏官方简体中文（1.1.9 起；1.1.12 新增 DLC 内容采用官方 DLC 中文文本），与游戏内显示一致。

**Q：为什么有些文本还是英文？**
A：任务名/敌人名/NPC 名以及 1.1.12 的 7 个物品名作为代码内的进度追踪查找键保留英文（见上文"刻意保留英文"）；场景名、存档字段等内部标识不显示给玩家。这些英文键本身不在界面中显示。

**Q：mod 更新了怎么办？**
A：汉化随原版版本更新，新版本发布后请重新下载对应汉化。

---

## 📜 致谢与免责声明

- 原版 mod：[Interactive Map for Silksong](https://www.nexusmods.com/hollowknightsilksong/mods/420)（NexusMods），版权归原作者所有；本仓库的 `original/` 仅供对照研究，请从 Nexus 下载原版并支持原作者。
- 早期术语参考：【修车组】《空洞骑士：丝之歌》汉化包 v1.3.2（SilksongFontsInject）；v1.1.9.1 起以游戏官方简体中文为准。
- 《空洞骑士：丝之歌》版权归 Team Cherry 所有。
- 本汉化为爱好者制作的非官方项目，与 Team Cherry、NexusMods 及 mod 原作者无关联；如原作者要求，将移除相关文件。
