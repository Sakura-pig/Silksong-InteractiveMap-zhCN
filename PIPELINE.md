# 汉化工作流与管线（Silksong Interactive Map 中文汉化）

> 本文档面向**后续版本/新地图追加**：记录从游戏与 mod 提取文本、翻译、构建、验证到发布的完整管线，以及每一步使用的命令。

---

## 1. 总览

```text
┌─────────────────────┐     ┌──────────────────────────┐
│ 游戏 resources.assets │     │  mod DLL (SilkSongMap...) │
│  ZH_*/EN_* TextAsset │     │  内嵌 mapdata.json + #US   │
└─────────┬───────────┘     └────────────┬─────────────┘
          │ 解密(AES-256-ECB)             │ 解析 PE/元数据
          ▼                               ▼
┌─────────────────────┐     ┌──────────────────────────┐
│ official_names.json │     │ mapdata.en.json + #US 串  │
│ 官方英→中名称对照     │     │ (待翻译的原文)             │
└─────────┬───────────┘     └────────────┬─────────────┘
          │                               │ 对照官方名/术语表
          └──────────┬────────────────────┘
                     ▼
          ┌─────────────────────────┐
          │ translations/*.json     │
          │ 术语表 / UI / mapdata.zh │
          └───────────┬─────────────┘
                      │ build_dll.py
                      ▼
          ┌─────────────────────────┐
          │ 汉化 DLL (与原版同尺寸)   │
          └───────────┬─────────────┘
                      │ verify_dll.py
                      ▼
          ┌─────────────────────────┐
          │ GitHub Release 发布      │
          └─────────────────────────┘
```

---

## 2. 数据源

| 来源 | 内容 | 用途 |
|---|---|---|
| **mod DLL** `SilkSongMapInteractive.dll` | 内嵌 `mapdata.json`（MapGenie 数据）+ `#US` 元数据堆（UI/通知/配置描述）+ 图标/地图资源 | 翻译对象 |
| **游戏** `Hollow Knight Silksong_Data/resources.assets` | 405 个 TextAsset（`ZH_*`/`EN_*`），官方多语言本地化表 | **官方译名基准**（最权威） |
| **游戏** `Managed/Assembly-CSharp.dll` | `StringEncrypt` 类（AES 密钥）、`TeamCherry.Localization` | 解密官方文本 |
| **Wiki** hkss.huijiwiki.com | 页面标题=官方译名；「其他译名」=早期修车组译名 | 辅助校对/交叉验证 |

### 官方文本解密方式（已验证）

- 游戏 `resources.assets` 中 `ZH_*` TextAsset = `Base64(AES-256-ECB + PKCS7(明文))`
- 密钥：`StringEncrypt..cctor` 中 `keyArray = Encoding.UTF8.GetBytes("UKu52ePUBwetZ9wNX88o54dnfKRu0T1l")`（32 字节）
- 解密后为 XML：`<entries><entry name="KEY">文本</entry>...</entries>`
- 工具：`tools/extract_game_text.py`

---

## 3. 仓库结构

```text
silksong-repo/
├── original/                     # 英文原件
│   ├── SilkSongMapInteractive.dll   # 当前基线版本
│   ├── mapdata.en.json              # 内嵌 mapdata 原文
│   └── UI_strings.en.txt            # #US 字符串清单
├── output/                       # 构建产物（汉化 DLL，中文文件名）
├── translations/                 # 翻译数据（构建输入）
│   ├── 术语表.json                 # 英文 → 官方中文
│   ├── UI界面字符串.json           # #US 字符串映射
│   ├── mapdata.zh-CN.修车组标准.json  # 完整汉化地图数据
│   ├── mapdata.zh-CN.基础版.json      # （当前与标准版一致）
│   ├── 地点描述翻译_00..15.json      # 描述对照（人工核对记录）
│   └── 修车组标准术语对照表.md        # 历史参考（已由官方标准取代）
├── tools/                        # 可复用管线脚本（见第 4 节）
└── README.md
```

---

## 4. 工具清单（tools/）

| 脚本 | 作用 | 典型命令 |
|---|---|---|
| `extract_game_text.py` | 解包游戏本地化资源 → 官方中英对照 | `python tools/extract_game_text.py --game "E:\\SteamLibrary\\...\\Hollow Knight Silksong" --out ./game_loc` |
| `extract_mod.py` | 解析 mod DLL → `mapdata.en.json`、`us_strings.json`、`layout.json` | `python tools/extract_mod.py --dll original/SilkSongMapInteractive.dll --out ./mod_extract` |
| `diff_mapdata.py` | 新旧 mapdata 增量对比（新增/删除/变更） | `python tools/diff_mapdata.py --old old/mapdata.en.json --new new/mapdata.en.json --out diff.json` |
| `build_dll.py` | 重建 #US 堆 + 修补 ldstr + 替换 mapdata | `python tools/build_dll.py --src original/SilkSongMapInteractive.dll --ui translations/UI界面字符串.json --mapdata translations/mapdata.zh-CN.修车组标准.json --out output/xxx.dll` |
| `verify_dll.py` | 验证数据一致/URL/占位符/翻译生效 | `python tools/verify_dll.py --dll output/xxx.dll --orig original/SilkSongMapInteractive.dll --mapdata translations/mapdata.zh-CN.修车组标准.json --ui translations/UI界面字符串.json --en original/mapdata.en.json` |

依赖：`pip install UnityPy pycryptodome dnfile`（仅 extract_game_text 需要）。

---

## 5. 完整流程（首次或大版本）

### 5.1 纳入新原版 DLL

```powershell
# 将新版 SilkSongMapInteractive.dll 放入 original/，并记录版本
Copy-Item <新DLL> original/SilkSongMapInteractive.dll
```

### 5.2 提取 mod 资源

```powershell
python tools/extract_mod.py --dll original/SilkSongMapInteractive.dll --out ./mod_extract
# 输出：mapdata.en.json / us_strings.json / layout.json
```

### 5.3 提取游戏官方文本（可选但推荐）

```powershell
python tools/extract_game_text.py --game "E:\SteamLibrary\steamapps\common\Hollow Knight Silksong" --out ./game_loc
# 输出：official_names.json（英→中）、official_map_zones.json（区域名）
```

### 5.4 翻译

- **UI 字符串**：对比 `#US` 原文与 `translations/UI界面字符串.json`，新增/变更的补译；配置段名/键名（`Controls`、`Minimap`、`OpenMapKey` 等）保留英文。
- **mapdata**：
  - 新地点 → 翻译 `title` / `description`；
  - 名称（区域/敌人/NPC/物品/Boss）→ 以 `official_names.json` 为准；
  - 描述中的名称引用同步替换；
  - 保留链接 `[...](...)`、数字、`**加粗**`、`_斜体_` 等标记原样。

### 5.5 构建

```powershell
python tools/build_dll.py --src original/SilkSongMapInteractive.dll `
  --ui translations/UI界面字符串.json `
  --mapdata translations/mapdata.zh-CN.修车组标准.json `
  --out output/SilkSongMapInteractive.zh-CN.修车组标准.dll
```

### 5.6 验证（必须全绿）

```powershell
python tools/verify_dll.py --dll output/SilkSongMapInteractive.zh-CN.修车组标准.dll `
  --orig original/SilkSongMapInteractive.dll `
  --mapdata translations/mapdata.zh-CN.修车组标准.json `
  --ui translations/UI界面字符串.json --en original/mapdata.en.json
```

验收标准：
- `mapdata == repo JSON: True`
- `translated values present` 达到预期（缺失项应为已删除旧串）
- `original keys left: 0`、`placeholder mismatches: 0`、`URL set mismatches: 0`
- 文件尺寸与原版一致
- 程序集可加载（PowerShell `ReflectionOnlyLoadFrom` + 资源数 50）

### 5.7 发布

1. 更新 `output/`、`translations/`，提交 push；
2. 打包 `translations_zhCN_full.zip`；
3. 创建 GitHub Release（tag 如 `v1.1.9.1`），上传 2 个 DLL + 1 个 zip（**附件名用 ASCII**）。

---

## 6. 新地图上线 · 追加 SOP（重点）

当 mod 发布新版（新增区域/地点/描述）时，按以下清单执行：

- [ ] **1. 获取新版 mod DLL**（NexusMods 下载，注意需登录；放入 `original/`）
- [ ] **2. 提取资源**：`python tools/extract_mod.py --dll ... --out ./mod_new`
- [ ] **3. 增量对比**：`python tools/diff_mapdata.py --old original/mapdata.en.json --new mod_new/mapdata.en.json --out diff.json`
- [ ] **4. 处理 diff**：
  - `added` 地点 → 翻译 title/description，追加到 `mapdata.zh-CN.*.json`；
  - `changed` 字段 → 对比翻译；
  - `removed` 地点 → 从汉化数据删除对应条目；
  - 新增 #US 字符串 → 补译并加入 `UI界面字符串.json`；
- [ ] **5. 名称校对**：新名称查 `official_names.json`（官方为准）；
- [ ] **6. 构建**：`python tools/build_dll.py ...`（若 #US 新堆超过原堆大小会报错，需精简翻译或等待上游增大堆）
- [ ] **7. 验证**：`python tools/verify_dll.py ...` 全绿 + 加载测试；
- [ ] **8. 发布**：更新 README 版本历史，push，发 Release。

### 增量翻译建议

1. 新地点优先复用现有 `术语表.json` 与 `official_names.json`；
2. 描述翻译模板参考 `地点描述翻译_*.json`（en/zh 对照）；
3. 翻译后做一次「链接集合/数字/占位符」自动检查；
4. 若地图数据大幅更新（新增区域），考虑重新生成 `地点描述翻译_*.json` 对照。

---

## 7. 关键技术细节与陷阱

### 7.1 #US 字符串堆
- 在原 metadata `#US` 流内**原地重建**：按原堆顺序重新编码所有字符串，记录 `旧偏移 → 新偏移`，再修补所有 `ldstr`（0x72）的 token 为 `0x70000000 | new_off`。
- **新堆必须 ≤ 原堆大小**（中文通常更短）；超出会 `[ERROR]` 退出。
- 修补后余量填 0。

### 7.2 方法头布局（该 mod 特定编译器）
- fat header：`CodeSize` 在 `+4`，代码从 `+12` 开始（非常规 ECMA 布局）。
- 已用 `LoadMapData` / `CreateMapUI` / `ShowNotification` 等验证。

### 7.3 资源区定位
- 资源起址 = 第一个资源（`ability.png`，长度 2744）的**长度前缀**位置 = `PNG 签名位置 - 4`。
- `mapdata` 位置 = 资源起址 + `ManifestResource.Offset`；该处 4 字节为长度前缀，随后是 UTF-8 JSON。
- 替换时长度 ≤ 原长度，尾部补 0；文件尺寸不变。

### 7.4 官方文本解密
- `resources.assets` 中 `ZH_*` TextAsset = Base64(AES-256-ECB + PKCS7)。
- 密钥来自 `Assembly-CSharp.dll` 的 `StringEncrypt..cctor`（`Encoding.UTF8.GetBytes`）。
- 注意 UnityPy 需 `FALLBACK_UNITY_VERSION = '6000.0.0f1'`（游戏为 Unity 6）。

### 7.5 术语替换陷阱
- **危险通用词**（`记忆`、`使者`、`大臣`、`芦苇`、`碎刺`、`摇篮`、`幽火`、`钟心`、`丝心`、`织者`、`浆质` 等）不能无脑全局替换，需按上下文或长词优先。
- 替换必须**长词优先**（避免 `钟心` 破坏 `钟心镇`）。
- 成就名与状态词（如 `已联结`/`已认领`）不要替换到描述中。
- 替换后检查重复词（`先生先生`、`镇镇`、`虫虫`）。

### 7.6 两版策略
- 早期为「修车组标准版 + 基础版」；自 v1.1.9.1 起**两版统一为游戏官方简中**。
- 若未来需要区分，可再引入独立术语集，但构建流程相同。

---

## 8. 版本与发布规范

- 标签：`v<上游版本>`（如 `v1.1.9`），术语修订用 `v<上游版本>.1`（如 `v1.1.9.1`）。
- Release 附件（ASCII 名）：
  - `SilkSongMapInteractive.zh-CN.xiuche-standard.dll`
  - `SilkSongMapInteractive.zh-CN.base.dll`
  - `translations_zhCN_full.zip`
- README 版本历史记录：上游版本、汉化内容、术语基准。

---

## 9. 快速命令速查

```powershell
# 提取 mod
python tools/extract_mod.py --dll original/SilkSongMapInteractive.dll --out ./mod_extract
# 提取官方文本
python tools/extract_game_text.py --game "E:\SteamLibrary\steamapps\common\Hollow Knight Silksong" --out ./game_loc
# 增量对比
python tools/diff_mapdata.py --old original/mapdata.en.json --new mod_extract/mapdata.en.json --out diff.json
# 构建
python tools/build_dll.py --src original/SilkSongMapInteractive.dll --ui translations/UI界面字符串.json --mapdata translations/mapdata.zh-CN.修车组标准.json --out output/SilkSongMapInteractive.zh-CN.修车组标准.dll
# 验证
python tools/verify_dll.py --dll output/SilkSongMapInteractive.zh-CN.修车组标准.dll --orig original/SilkSongMapInteractive.dll --mapdata translations/mapdata.zh-CN.修车组标准.json --ui translations/UI界面字符串.json --en original/mapdata.en.json
```