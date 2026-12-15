# 流光影院 · 仓库适配包（Liuguang-RepoPacks）

> **给 AI Agent**：本文是面向流光影院（`2.2.2+`）的一站式适配手册。拿到用户的 TVBox 仓库地址或本地包后，按本文即可完整执行「**解析配置 → 判定适配层 → 编写规则 → 打包自检 → 实测验收 → 主动提议题提交**」。

客户端从 [`manifest.json`](manifest.json) 拉取索引，导入仓库时按主机、指纹或站点签名自动匹配、经 SHA-256 校验后热启用对应适配包。**每个仓库一个独立 ZIP**，支持在线自动更新与本地离线导入。

## 1.0.4 更新

与流光影院 3.0.1 随附的七个 ZIP 一致。按仓库身份和站点键逐行复核，更新说明和覆盖表。保留原有的站点顺序、仓库别名、26 条可执行规则、规则复用标识和脚本。具体协议支持随客户端更新。

- 640 条记录中，319 条匹配客户端内置目录，30 条匹配适配包，77 条使用目录桥，39 条为工具，2 条待补 AMNS 协议，173 条仍有安卓运行环境或密文配置限制。
- 3.0.1 默认有 263 条具备检索资格。覆盖表新增 `searchByDefault`，表示复核时的客户端设置。关闭外部适配器时，另有 60 条目录桥入口显示原因。站点开放状态、登录、区域和上游更新都可能影响实际结果。
- 先前受限的 221 条入口中，48 条恢复了至少一项能力。请参阅[首轮记录](https://github.com/binchen6/Liuguang-Cinema/blob/v3.0.1/docs/项目经验/复验/七仓221行复核-2026-12-15.md)与[逐站复核](https://github.com/binchen6/Liuguang-Cinema/blob/v3.0.1/docs/项目经验/复验/七仓197行复核-2026-12-15.md)。目录、详情和实际播放分开验收。

## 当前官方索引（v1.0.4 · 七仓 640 条记录）

| 包 ID | 适配仓库 | 版本 | 条目 | 入口 / 识别方式 |
| :--- | :--- | :---: | ---: | :--- |
| `feimao-desktop` | 肥猫 | `1.0.4` | 41 | `肥猫.net` + 指纹/签名 |
| `moyu-desktop` | 摸鱼 | `1.0.4` | 104 | `www.y456y.com` + 指纹/签名（`aliases.y456y` 兼容旧 ID） |
| `xiaosa-desktop` | 潇洒 | `1.0.4` | 116 | 共享主机，按指纹/站点签名匹配 |
| `xiaohuban-desktop` | 小虎斑 | `1.0.4` | 146 | `hb.小虎斑.site` + 指纹/签名 |
| `fantaitang` | 饭太硬 | `1.0.4` | 50 | `饭太硬.cc` / `饭太硬.net` / `fty.888484.xyz` + 指纹/签名 |
| `aowu-desktop` | 嗷呜 | `1.0.4` | 85 | `itv666.cc` + 指纹/签名 |
| `wangerxiao-desktop` | 王二小 | `1.0.4` | 98 | `new.王二小放牛娃.top` + 指纹/签名 |

- 逐站分类见 [`docs/reference-site-coverage.json`](docs/reference-site-coverage.json)。**条目数包含受限说明卡，不代表全站可播放**。
- 历史 `packs/y456y` 源码与 [`v1.0.0`](https://github.com/binchen6/Liuguang-RepoPacks/releases/tag/v1.0.0) 附件永久保留，旧客户端链接继续可用。

---

## 一、三层适配决策矩阵（能不进包就不进包）

客户端严格按 **原生 C# > 通用引擎 > 仓库适配包** 路由，通用缺陷修在客户端本体，**不要用适配包掩盖通用引擎 Bug**。

| 优先级 | 客户端已有能力（`2.2.2+`） | 判定与处理 |
| :--- | :--- | :--- |
| **1. 原生（示例）** | 玩偶/网盘(`Wogg`)、原站 HTML(`Html`)、B站(`Bili`，含 WBI+`buvid3`)、厂长(`Czsapp`)、豆瓣(`Douban`)、预告片(`Ygp`)、新6V(`Xb6v`)、立播(`Libvio`)、金牌/文采(`Jpys`)、瓜子(`Guazi`/含 `csp_Gz360`)、剧迷(`Gimy`)、韩剧/韩圈(`Hanju`)、热播(`Rebo`/`AppRJ`/`AppTT`)、SeedHub、短剧(`ShortDrama`)、盘搜(`PanSou`)、盘Ta(`PanTa`)、PanSearch、看球(`Kanqiu`)、推送(`Push`)、我的网盘(`MyDrive`)、T4/`desktopApi`(`HttpSpider`)、GetApp/QiJi 原生 AES(`AndroidApp`) | **直接命中则不进包**；仅类名不同但接口同构时，用包内 `alias` 映射（如 `csp_HBAppQiCAT → csp_AppQi`）。 |
| **2. 通用引擎** | 标准 CMS (`type: 0/1`)、T4 (`type: 4`)、`UniversalProtocol`(AList/AppYs/Emby/WebDAV)、`UniversalAutoHtml`、Jint `drpy2`（支持 base64-zlib 与重命名运行时）与 CatVod JS、内置 Python 3.14、内置 Java 17 DEX 引擎（支持常见 AES DEX 解包、`JvmFrameRepair`、`SpiderApi` 与 8 项原生加密桥接） | **开箱即用则不进包**。注意：远程仓禁止访问本地 `file://`，脚本与 JAR 保持原仓引用。 |
| **3. 仓库适配包** | 差异稳定局限于该仓库，且原生/通用实测无法直接处理 | 按下表选最轻规则类型进包：`alias` > `cms` > `bili-preset` > `extensions.protocol` > `js` > `info`。 |

**红线边界**：
- **严禁随包分发**：原生二进制、JAR/DEX、`.so`、Python、安装脚本、私人 Cookie/Token/AES 密钥、上游原始 `ext`。
- **闭源原生库站点**：依赖 Android ARM `.so`（如 `FishGuard`、未移植原生加密方法）或 Linux ELF 代理（如 `goproxy`）且无公开接口/CMS 兜底的站点，**诚实写 `info` 说明卡**，不绕过 DRM；若站点公开了 MacCMS 或 T4 接口，优先使用 `cms` 或 `desktopApi`。
- **说明卡不遮挡可执行实现**：客户端始终优先选择可执行规则、原生或已启用的本地 JAR，不会让 `info` 覆盖可用通道。

---

## 二、Agent 5 步执行流程（SOP）

### 第 1 步 · 解析仓库与站点清单

读取用户提供的仓库 URL 或本地 ZIP/JSON。TVBox 配置常见形态：标准 JSON、带注释 JSON、`8位**` Base64、图片 EOI 隐写、TVBox AES-128-CBC 加密文本，或多仓 `urls[]` 入口。

提取每个站点的 `key`、`name`、`type`、`api`、`ext`（含域名/备用地址/协议参数）。**敏感 `ext`、Cookie、令牌与解密密钥仅留用户本机，严禁写入适配包或公开文档**。

> 注意区分：本地仓库 ZIP 在客户端「设置 → 片源 → 导入本地包」导入；适配包 ZIP 在「仓库资源包 → 导入 ZIP」导入。

### 第 2 步 · 实测定位与规则选型

按「一、三层适配决策矩阵」逐站判定。已有客户端构建时，先用离线或在线探针复现（见客户端 `scripts/run-site-probe.ps1`），避免靠猜写规则：

- 同构原生站 → `alias`（复用 `aliasApi`，省略 `aliasExt` 即沿用原站 `ext`）
- 站点提供公开 MacCMS 接口 → `cms`（探测 `/api.php/provide/vod/`、`/provide/vod/`）
- B 站专题分类（音乐/少儿/听书/课程） → `bili-preset`
- 纯 HTTP JSON/AES-CBC/Form 接口 → `extensions.sites[].kind = "protocol"`（声明 `requires: ["pack-extensions-v1", "http-json-v1"]`）
- 需仓库专属 HTML 抓取或轻量签名 → `js`（Jint 沙箱 `drpy2` 或 CatVod JS 模块）
- Android ARM `.so` / 强验证码 / 纯工具入口 → `info`（诚实说明限制，不伪报可用）

### 第 3 步 · 编写 `packs/<id>/`

目录结构（`<id>` 为 1–64 位小写 ASCII 字母/数字/`-`/`_`，建立后保持稳定）：

```text
packs/<id>/
  pack.json            # 必填，UTF-8，须位于 ZIP 根目录
  scripts/site.js      # 仅 js 规则需要（包内相对路径）
  README.md            # 适用仓库、规则范围、实测样本与上游出处
  LICENSE              # 随包分发第三方脚本时必填
```

最小完整 `pack.json` 模板（兼顾旧客户端回退与 `2.2.2+` 新能力）：

```json
{
  "id": "example-desktop",
  "name": "示例仓库适配包",
  "version": "1.0.0",
  "description": "按仓库独立导入；包含受限说明，不代表全站可播放。",
  "restrictToRepository": true,
  "matchHosts": ["repo.example.org"],
  "matchRepositoryUrls": ["https://repo.example.org/tv.json"],
  "repositoryFingerprints": ["<64位小写hex：排序后的 'key\\tapi' 按\\n拼接的SHA-256>"],
  "repositorySignature": ["site_a\tcsp_demo", "site_b\tcsp_bili", "site_c\tscript-or-http"],
  "lives": [
    { "name": "示例补充直播", "url": "https://repo.example.org/live.txt" }
  ],
  "sites": [
    {
      "key": "site_a",
      "api": "csp_DemoCAT",
      "kind": "info",
      "title": "示例站点",
      "message": "需 2.2.2+ 客户端启用扩展适配；旧版沿用默认路由。"
    },
    {
      "key": "site_b",
      "api": "csp_Bili",
      "kind": "bili-preset",
      "defaultKeyword": "纪录片",
      "categories": [{ "id": "纪录片", "name": "纪录片" }]
    },
    {
      "key": "site_cms",
      "api": "csp_CustomCms",
      "kind": "cms",
      "endpoint": "https://api.example.org/api.php/provide/vod/",
      "preferredFlag": "主线4K"
    }
  ],
  "extensions": {
    "schemaVersion": 1,
    "sites": [
      {
        "key": "site_a",
        "api": "csp_DemoCAT",
        "kind": "alias",
        "aliasApi": "csp_AppQi",
        "requires": ["pack-extensions-v1", "android-app-v1", "rule-reuse-v1"],
        "overrideUniversal": true,
        "verification": "protocol",
        "features": ["home", "category", "search", "detail", "play"],
        "reuseIdentities": ["<当前站点 [api,type,ext,header] 规范JSON的SHA-256>"]
      }
    ]
  }
}
```

> 关键约定：
> 1. 根级 `sites` **只放旧版五类**（`alias`/`js`/`cms`/`bili-preset`/`info`）；`protocol`、`mergeExt`、`headers`、`reuseIdentities` 放 `extensions.sites` 并声明非空 `requires`。
> 2. 备用域名不靠单域名硬绑：务必填写 `repositoryFingerprints` + `repositorySignature`（详细算法与能力表见 [`docs/extension-format.md`](docs/extension-format.md)）。
> 3. `overrideUniversal` 默认 `false`，仅在实测通用层误判站型时对明确站点设 `true` 并写明复现依据。
> 4. `preferredFlag`（线路置顶）与根级 `lives`（补充直播源）已在 `2.2.2+` 生效。

### 第 4 步 · 打包、自检与诚实验收

在仓库根目录执行（ZIP 根目录必须直接含 `pack.json`，不可多套一层文件夹）：

```powershell
# 1) 打包（将 packs/<id> 内部文件直接打入 ZIP 根）
New-Item -ItemType Directory -Force dist | Out-Null
Compress-Archive -Path .\packs\<id>\* -DestinationPath .\dist\<id>-v<版本>.zip -Force

# 2) 结构、安全边界与清单一致性校验（零外部依赖）
py scripts/validate_pack.py --pack packs/<id> --zip dist\<id>-v<版本>.zip

# 3) 计算提交必需的 SHA-256 与字节数
(Get-FileHash -LiteralPath .\dist\<id>-v<版本>.zip -Algorithm SHA256).Hash.ToLowerInvariant()
(Get-Item -LiteralPath .\dist\<id>-v<版本>.zip).Length
```

交付前在独立数据目录（`TV_DATA_ROOT`）通过客户端「**设置 → 片源 → 仓库资源包 → 导入 ZIP**」离线安装实测，并**严格分级汇报证据**，不得混淆：

1. **结构校验**：`validate_pack.py` 0 错误；
2. **导入与匹配**：离线导入、自动匹配仓库、卸载恢复正常；
3. **目录与详情**：首页、分类分页、搜索（有/无结果）、详情线路与分集；
4. **解析（`RESOLVED`）**：`playerContent` 返回真实媒体 URL 与请求头；
5. **实播解码（`SAMPLE` / 桌面播放）**：真实音视频帧解码输出与时长推进（或说明未实机测试项）。

### 第 5 步 · 主动提议题提交适配（核心闭环）

完成第 4 步后，**Agent 应主动推动适配成果沉淀到本仓库**，避免好规则只留在本地：

- **若用户已明确授权提交/发布**：直接执行下方命令创建 Issue（或维护者权限下直接发版+提交 PR/Push），并向用户返回 Issue/Release 链接。
- **若用户尚未明确授权**：先交付 ZIP、差异摘要与分级验证结果，**紧接着主动询问**：「适配包已通过自检，是否需要我直接帮你在 `binchen6/Liuguang-RepoPacks` 创建适配包提交议题（`adapter-pack`），方便维护者审核入库？」并在用户确认后立刻执行。
- **若分析后发现需要客户端通用/原生修复或无法独立制作包**：同样主动询问是否代为提交「站点适配请求（`site-adaptation-request`）」议题。

#### 一键提交命令（推荐 `gh issue create`）

```powershell
# 场景 A：提交已完成自检的适配包（对应 .github/ISSUE_TEMPLATE/adapter-pack.yml）
gh issue create -R binchen6/Liuguang-RepoPacks `
  --label "adapter-pack" `
  --title "[适配包] <id> v<版本> - <仓库名称>" `
  --body-file .\issue-body.md

# 场景 B：提交站点适配请求（对应 .github/ISSUE_TEMPLATE/site-adaptation-request.yml）
gh issue create -R binchen6/Liuguang-RepoPacks `
  --label "adaptation-request" `
  --title "[适配请求] <仓库名称或域名>" `
  --body-file .\issue-body.md
```

`issue-body.md` 必须包含（Agent 提交前逐项核对，无私人凭据）：
1. **目标仓库地址**（单仓/多仓、是否加密）；
2. **包 ID、版本、SHA-256（64 位小写 hex）与 ZIP 字节数**（提醒用户把 `dist/<id>-v<版本>.zip` 拖入 Issue 评论附件，或附公开可核验源码 PR 链接）；
3. **`pack.json` 全文**（若含 `scripts/*.js` 一并附上源码与许可证说明）；
4. **站点规则分类表**：区分「可执行适配（`alias`/`cms`/`js`/`bili-preset`/`protocol`）」与「受限说明卡（`info`）」；
5. **分级验收记录**：明确写出客户端版本、Windows 版本，分别标注已实测项（首页/分类/搜索/详情/`RESOLVED`/`SAMPLE` 解码）与未实测项；
6. **上游出处与变更说明**（新增说明来源，升级说明与旧版差异）。

---

## 三、字段与安全限制速查

### `sites[]` 规则类型

| `kind` | 位置 | 必填 / 常用字段 | 说明 |
| :--- | :---: | :--- | :--- |
| `alias` | 根 / 扩展 | `aliasApi`，可选 `aliasExt`、`preferredFlag` | 复用客户端已有原生适配器 |
| `cms` | 根 / 扩展 | `endpoint`，可选 `typeFilter`、`categories`、`preferredFlag` | 指向 MacCMS JSON/XML 接口 |
| `js` | 根 / 扩展 | `scriptFile`，可选 `preferredFlag` | Jint 沙箱运行 `drpy2` 或 CatVod JS 模块 |
| `bili-preset` | 根 / 扩展 | `defaultKeyword`、`categories` | B 站原生适配主题分类预设 |
| `info` | 根 / 扩展 | `title`、`message` | 受限/工具说明卡（不遮挡可用实现） |
| `protocol` | **仅扩展** | `protocol.requests.{home,category,search,detail,play}` + `requires: ["pack-extensions-v1","http-json-v1"]` | 声明式 HTTP/JSON/AES 解码协议（最多 8 步，详见 [`docs/extension-format.md`](docs/extension-format.md)） |

- **Jint JS 沙箱内置**：`req`/`request`/`fetch`/`post`、`pdfh`/`pdfa`/`pd`/`pdfl`、`urljoin`、`base64Encode`/`base64Decode`/`btoa`/`atob`、`md5`/`sha1`/`sha256`、AES 加解密、`log`/`console.log`。完整样例见 [`packs/moyu-desktop/scripts/`](packs/moyu-desktop/scripts/)。
- **扩展规则必填与可选**：`requires`（必填非空）、`verification`（`playback` > `resolved` > `catalog` > `protocol` > `unverified`，**严禁虚报**）、`features`、`priority`、`matchExtContains`、`mergeExt`、`headers`、`reuseIdentities`。

### 安全与体积硬限制（客户端强制拦截）

| 项目 | 限制 |
| :--- | :--- |
| `manifest.json` | `schemaVersion: 1`，≤ 2 MiB，`id` 唯一 |
| ZIP 下载包 | 公开 HTTPS 直链，SHA-256 必填，≤ 32 MiB |
| ZIP 解压内容 | 根目录直接含 `pack.json`；总计 ≤ 64 MiB、≤ 1024 条目；拒绝 Zip-Slip 与重复路径 |
| 允许的文件扩展名 | 仅 `.json`、`.js`、`.md`、`.txt` 及目录；其余一律拒绝 |

---

## 四、发布流程（维护者）与终端用户用法

### 维护者发布顺序（ZIP 先行、清单后上）

1. 将更新后的 `packs/<id>/` 源码与文档提交到 `main`（升级保持同 `id`、递增版本号，切勿 `git add .`）。
2. 生成确定性 ZIP 并执行 `py scripts/validate_pack.py --repo . --verify-sha`。
3. 先建 GitHub Release 草稿并上传 `<id>-v<版本>.zip`，核对 GitHub 返回的 `digest`/`size` 与本地完全一致后再公开 Release（历史 Release 永不删改）。
4. 最后更新 `manifest.json`（含 `updatedAt`、`downloadUrl`、`sha256`、`sizeBytes`、`siteCount`）并推送，回验公开下载与新数据目录自动匹配安装。

### 终端用户导入

- **自动安装与更新**：在流光影院「设置 → 片源 → 导入仓库」填入仓库地址，客户端自动匹配并走国内加速镜像下载、校验后热启用；在线安装的包在「仓库资源包」页刷新即可提示更新。
- **离线导入**：在「设置 → 片源 → 仓库资源包 → 导入 ZIP」选择本地 ZIP；本地导入包不会自动被在线清单覆盖，卸载后可切换回在线安装。

## 相关文档与源码

- 扩展能力、声明式协议与在线/本地升级规范：[`docs/extension-format.md`](docs/extension-format.md)
- 七仓逐站覆盖表（640 条）：[`docs/reference-site-coverage.json`](docs/reference-site-coverage.json)
- 自检与构建工具：[`scripts/validate_pack.py`](scripts/validate_pack.py) · [`scripts/build_reference_catalog.py`](scripts/build_reference_catalog.py)
- 客户端主仓库与规范：[binchen6/Liuguang-Cinema](https://github.com/binchen6/Liuguang-Cinema) · [repository-site-adaptation.md](https://github.com/binchen6/Liuguang-Cinema/blob/main/docs/repository-site-adaptation.md) · [RepoPackModels.cs](https://github.com/binchen6/Liuguang-Cinema/blob/main/src/TV/Services/Packs/RepoPackModels.cs)
