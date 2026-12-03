# 流光影院 · 仓库资源包（Liuguang-RepoPacks）

> **🤖 给 AI Agent 的提示词**：如果你是被用户要求「适配某个片源仓库 / 制作资源包 / 修复某站点」的 AI，请完整阅读本文档。它既是本仓库的介绍，也是一份可直接执行的操作规范——读完即可根据用户给出的仓库地址，独立完成「判定适配层 → 编写资源包 → 打包 → 验收 → 询问用户提交议题」的全流程。操作协议见 [Agent 工作协议](#-agent-工作协议)，字段规范见 [资源包规范](#-资源包规范)。

本仓库托管 **流光影院（Liuguang Cinema）** 按需下载的「仓库资源包」，为需要独立适配规则的第三方 TVBox 片源仓库提供 Windows 桌面端安全适配方案。客户端默认从本仓库的 [`manifest.json`](manifest.json) 读取索引，导入匹配的仓库时自动下载、SHA-256 校验并热启用对应资源包。

2026-12-03 新增肥猫、摸鱼、潇洒、小虎斑 **四个可独立导入的仓库适配包**，共登记 407 个站点条目，历史两个包及原下载地址保留。适配包按仓库分发，包内逐站分派。重复适配明确比较验证等级和功能覆盖，符合相同站点配置时复用更优规则；备用域名通过持久仓库身份和站点签名识别。覆盖表中标记 restricted 的条目只有受限说明，不能视为已实现播放。

参见 [逐站覆盖状态](docs/reference-site-coverage.json)、[扩展格式与验证范围](docs/extension-format.md)。新版规则放在 `extensions.sites` 并声明 `requires`；旧客户端只执行原来的 `sites`。公开包不包含原始 JAR、原生库、仓库账号或私人密钥。

- 适配优先级：**原生 C# > 通用引擎 > 仓库资源包**。可原生或通用适配的站点一律在客户端本体完成，只有差异稳定局限于某个仓库的站点才收拢进资源包。
- 安全边界：包内只允许声明式配置（`pack.json`）与沙箱化 JavaScript，**禁止任何二进制、JAR、Python、安装脚本或私人凭据**；下载强制 SHA-256 校验与防 Zip-Slip 路径保护。
- 透明合规：不破解闭源 DRM / 加密反篡改保护（如仅支持 Android ARM 的加密 `.so` 站点），此类站点以 `info` 说明卡诚实告知。

## 📦 当前资源包

| 资源包 ID | 名称 | 适配仓库 | 版本 | 内容概述 |
| :-- | :-- | :-- | :-- | :-- |
| `y456y` | 摸鱼 (y456y) 专属适配包 | `www.y456y.com` | `v1.0.0` | 有声听书（JS）、123 分享社区（JS）、短剧/网盘/看球 alias、B站主题预设、CMS 换源、`.so` 受限站点说明卡 |
| `fantaitang` | 饭太硬桌面适配包 | `饭太硬.cc`、`饭太硬.net`、`fty.888484.xyz` | `v1.0.0` | 旧版迁移启用；仓库公告与缺桌面接口站点的状态说明 |

---

## 🤖 Agent 工作协议

### 任务

用户提供一个 TVBox 片源仓库地址（单仓或多仓配置）。你的目标：找出其中**在流光影院桌面端无法开箱即用、且属于该仓库专属差异**的站点，按本文规范制作资源包（`packs/<id>/` + ZIP），交付给用户使用；完成后**必须主动询问用户是否提交议题**，把资源包与相关信息提交到本仓库，便于维护者审核入库。

### 第 1 步 · 获取并解析仓库配置

1. 直接抓取用户给出的地址。TVBox 配置可能是：标准 JSON、带注释的 JSON、`8位**` 前缀的 Base64、AES-128-CBC 加密文本（需按 TVBox 惯例解密）、或多仓入口（顶层 `urls` 数组，逐个解析子仓的 `sites` / `lives`）。
2. 解析出站点清单：每个站点记录 `key`、`name`、`type`、`api`、`ext`（可能内含 `site` / `siteUrl` / 备用域名数组）。
3. 同一仓库内 `key` 必须唯一；注意同一 `api` 出现在多个站点的情况（常见于同构站点，是 `alias` 的典型场景）。

### 第 2 步 · 判定哪些站点需要进包

按 **原生 > 通用 > 资源包** 的优先级逐站点判定，能不进包就不进包：

| 站点形态 | 结论 | 处理方式 |
| :-- | :-- | :-- |
| `type` 为 0/1（CMS XML/JSON）或 4（网页直连），或 `api`/`ext` 命中 AList、AppYs 系、PanSou 系等通用协议 | 通用层已覆盖 | **不进包** |
| `type: 3` 的 `csp_*`，但上游站点本身提供公开 CMS 接口 | 换源即可 | 包内 `cms` 规则指向该接口（可对站点域名探测 `/api.php/provide/vod/`、`/provide/vod/` 等端点族确认） |
| `type: 3` 的 `csp_*`，与客户端已有原生适配器同构（同类站型、接口结构一致） | 别名复用 | 包内 `alias` 规则映射到已有适配器，如 `csp_HonHon → csp_ShortDrama`、`csp_QiutongTY → csp_Kanqiu` |
| `type: 3` 的 `csp_*`，需要该站点专属的 HTML 解析或签名逻辑 | 随包脚本 | 包内 `js` 规则（drpy2 规则对象或 CatVod JS 模块） |
| B站主题类（音乐、听书、少儿、MV 等） | 主题预设 | 包内 `bili-preset` 规则 |
| Android ARM `.so` 加密、需应用内账号/验证码、桌面无公开接口、纯工具入口 | 桌面受限 | 包内 `info` 说明卡，诚实说明限制并引导使用同仓库已适配站点 |

判定依据可参考客户端的 [站点适配与验收](https://github.com/binchen6/Liuguang-Cinema/blob/main/docs/site-verification.md) 与 [站点矩阵](https://github.com/binchen6/Liuguang-Cinema/blob/main/docs/site-matrix.csv)。只有当原生与通用实现经过实测仍缺少相应规则时才进包；**通用解析器的缺陷应修在客户端通用层，不要用包规则掩盖**。

### 第 3 步 · 编写资源包

在 `packs/<id>/` 下创建（`<id>` 为新包用 1–64 个小写字母、数字、连字符或下划线，建立后保持稳定）：

```text
packs/<id>/
  pack.json            # 必须，UTF-8
  scripts/xxx.js       # 仅 js 规则需要，包内相对路径
  README.md            # 建议：适用仓库、命中范围、变更记录、测试样本与上游出处
  LICENSE              # 随包分发第三方代码时必须提供对应许可
```

`pack.json` 字段与五种规则类型的写法见 [资源包规范](#-资源包规范)。编写要点：

1. 包根声明 `id`（与目录名一致）、`name`、`version`（`主.次.修订`）、`description`。
2. 按第 2 步结论为每个站点写一条 `sites[]` 规则，`key` 与 `api` 都填**当前站点的实际值**（从第 1 步解析结果复制，不要凭空猜测）。
3. 需要把规则限定在本仓库时（推荐），设 `restrictToRepository: true` 并在包根 `matchHosts` 列出仓库域名。
4. `overrideUniversal` 保持默认 `false`；仅在实测确认通用层会把该站点错认成另一种站型时才对明确站点设 `true`，并在包 `description` 或 README 中附复现与验证结果。

### 第 4 步 · 打包与自检

1. 从 `packs/<id>/` 的**内容**（不是目录本身）创建 ZIP，确认 ZIP 根目录直接含 `pack.json`：

   ```powershell
   $packDirectory = '.\packs\<id>'
   $zipPath = '.\dist\<id>-v<版本>.zip'
   Compress-Archive -Path (Join-Path $packDirectory '*') -DestinationPath $zipPath
   (Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash.ToLowerInvariant()
   (Get-Item -LiteralPath $zipPath).Length
   ```

2. 自检清单（可用 [`scripts/validate_pack.py`](scripts/validate_pack.py) 自动校验）：
   - ZIP 根目录直接含 `pack.json`；包内只含 `.json` / `.js` / `.md` / `.txt` 与目录；ZIP ≤ 32 MiB，解压后 ≤ 64 MiB，条目 ≤ 1024；
   - 每个 `js` 规则的 `scriptFile` 在包内真实存在且为 UTF-8；
   - `id` / `version` 与将要登记进清单的值一致；`id` 命名合法。
3. 结构自检通过后，把 ZIP 交给用户，在流光影院「**设置 → 片源 → 仓库资源包 → 导入 ZIP**」离线安装验证：导入目标仓库核对规则生效，再测试卸载与恢复。无法亲自运行客户端时，明确告知用户完成这一步并反馈结果。

### 第 5 步 · 交付，并主动询问是否提交议题

打包完成并交付用户后，**你必须主动询问用户是否要提交议题（Issue）到本仓库**，以便维护者审核并将资源包正式入库。不要未经确认擅自创建 Issue。询问时说明议题将包含的内容：

- 资源包 ZIP 附件与 `pack.json` 全文；
- 目标仓库地址、站点命中范围（`key` / `api` 清单）、采用的规则类型；
- SHA-256 摘要与 ZIP 字节数；
- 验收情况（已实测项与待用户实测项）。

用户同意后，按 [提交议题](#-提交议题) 一节的模板创建 Issue（推荐使用 `gh issue create` 或仓库 Issue 表单），附上 ZIP 与全部信息；用户不同意则把文件留在本地并告知后续手动提交的路径。

---

## 📐 资源包规范

### manifest.json（仓库索引，维护者维护）

客户端按**清单条目**识别仓库并自动下载。`schemaVersion` 固定为 `1`，清单 ≤ 2 MiB，包 `id` 不得重复：

| 字段 | 必填 | 说明 |
| :-- | :-: | :-- |
| `id` | ✅ | 与 `pack.json` 的 `id` 一致，1–64 个 ASCII 字母/数字/连字符/下划线，建立后稳定不变 |
| `name` | ✅ | 展示名称 |
| `version` | ✅ | 与 `pack.json` 一致的 `主.次.修订`；包内容任何变化都必须递增并发布新 ZIP |
| `description` | 建议 | 一句话说明适配范围 |
| `matchHosts` | 建议 | 仓库主机名数组（精确主机名，客户端同时接受其子域名）。首选匹配方式 |
| `matchUrlKeywords` | 备选 | 多仓共用一个主机名时，改用含主机和稳定路径的关键词子串匹配 |
| `matchSiteApis` | 兜底 | 需 ≥ 2 个互不相同的站点 `api`，导入仓库的站点列表命中至少 2 项才判定匹配 |
| `downloadUrl` | ✅ | 公开 HTTPS 直链，指向该版本 ZIP（GitHub Release 资产地址） |
| `sha256` | ✅ | ZIP 的 64 位十六进制 SHA-256；客户端从 GitHub 官方地址核对摘要，国内镜像只传输 ZIP |
| `sizeBytes` / `siteCount` | 建议 | 与实际 ZIP 字节数 / 规则条数一致 |

各包的匹配条件必须互斥，避免一个仓库同时命中多个包。

### pack.json（包定义，ZIP 根目录）

| 字段 | 说明 |
| :-- | :-- |
| `id` / `name` / `version` / `description` | 与清单条目一致；通过清单安装时客户端会校验一致性 |
| `restrictToRepository` | `true` 时把整包规则限定在 `matchHosts` 声明的仓库地址（推荐，避免误伤其他仓库） |
| `matchHosts` | 配合 `restrictToRepository` 使用，填仓库主机名 |
| `sites[]` | 站点规则数组，每条至少填 `key` 或 `api`；`kind` 决定类型（下表） |
| `lives` | 直播源（预留字段，当前播放与直播路由尚未接入，勿依赖） |

规则分派逻辑：优先 `key` 精确匹配（同 `key` 全局唯一，勿与其他已装包重复）；只有需要适配同一 `api` 的所有站点时才省略 `key` 仅填 `api`；同时填写时 `key` 决定是否命中、`api` 用于标记支持。

### 五种规则类型（`kind`）

| `kind` | 专属字段 | 用途与要点 |
| :-- | :-- | :-- |
| `alias` | `aliasApi`（必填）、`aliasExt`（可选） | 调用客户端已有原生适配器。省略 `aliasExt` 沿用原站 `ext`。适合与已有适配器同构的站点 |
| `js` | `scriptFile`（必填，包内相对路径） | 在 Jint 沙箱运行 UTF-8 的 drpy2 规则对象或 CatVod JS 模块。需验证首页、分类、搜索、详情与播放入口 |
| `cms` | `endpoint`（必填）、`typeFilter`、`categories` | 指向 MacCMS JSON/XML 入口；`typeFilter` 指定默认分类，`categories` 提供 `{ "id", "name" }` 列表覆盖分类展示 |
| `bili-preset` | `defaultKeyword`、`categories` | 为客户端 B 站原生适配提供主题关键词与分类预设 |
| `info` | `title`、`message` | 说明卡：工具入口、账号/验证码限制、Android ARM `.so` 受限说明。验收以信息展示为准 |

可选通用字段：`overrideUniversal`（默认 `false`，含义与使用条件见上文）、`preferredFlag`（未接入，勿依赖）。

`cms` 示例（为 `csp_Duboku` 换源到公开接口并固定分类）：

```json
{
  "api": "csp_Duboku",
  "kind": "cms",
  "endpoint": "https://360zy.com/api.php/provide/vod",
  "typeFilter": "13",
  "categories": [
    { "id": "13", "name": "国产剧" },
    { "id": "15", "name": "韩国剧" }
  ]
}
```

`js` 规则示例（drpy2 规则对象，完整样例见 [`packs/y456y/scripts/`](packs/y456y/scripts/)）：

```javascript
var rule = {
  title: '站点名',
  host: 'https://example.org',
  url: '/fyclass/index_fypage.html',
  searchUrl: '/index.php?s=/search-index-wd-**.html',
  searchable: 1,
  quickSearch: 1,
  class_name: '分类A&分类B',
  class_url: 'cat-a&cat-b',
  headers: { 'User-Agent': 'Mozilla/5.0 …' },
  推荐: '选择器;标题&&Text;图片&&src;备注&&Text;链接&&href',
  一级: '…同上…',
  二级: { title: '…', img: '…', desc: '…', content: '…', tabs: '…', lists: '…' },
  搜索: '…同上…',
  play_parse: true
};
```

- 沙箱提供：`req` / `request` / `fetch` / `post`、`pdfh` / `pdfa` / `pd` / `pdfl`、`urljoin`、`base64Encode` / `base64Decode` / `btoa` / `atob`、`md5` / `sha1` / `sha256`、AES 加解密与 `log` / `console.log`。
- 也可写 CatVod JS 模块（`module.exports` 或 `__JS_SPIDER__`），实现 `init({ext, stype, skey})` 与 `homeContent` / `categoryContent` / `searchContent` / `detailContent` / `playerContent`；客户端会自动识别脚本形态并选择执行路径。
- 只使用公开数据或用户本机已有会话；脚本内不得硬编码私人凭据。

### 安全与体积限制（客户端强制）

| 项目 | 上限 / 要求 |
| :-- | :-- |
| 清单大小 | ≤ 2 MiB，`schemaVersion` 必须为 `1` |
| ZIP 下载 | ≤ 32 MiB，公开 HTTPS 地址，SHA-256 必填 |
| ZIP 解压后 | ≤ 64 MiB，条目数 ≤ 1024，拒绝 Zip-Slip 与重复路径 |
| 允许的文件类型 | `.json`、`.js`、`.md`、`.txt` 与目录；其余一律拒绝 |
| 禁止内容 | 原生二进制、JAR/DEX、Python、安装脚本、私人凭据、闭源 DRM 规避逻辑 |

---

## 🚀 打包与发布规范

发布遵循「**ZIP 先行、清单后上**」的顺序，保证任何时刻公开地址都可下载且校验一致：

1. **提交包源码**：`packs/<id>/` 写好 `pack.json`、脚本与说明后提交到本仓库 `main`。升级沿用同一 `id` 并递增版本号。
2. **创建 ZIP**：按第 4 步打包为 `<id>-v<版本>.zip`，核对 SHA-256 与字节数。
3. **发布 Release**：在本仓库创建 GitHub Release，标签使用 `<id>-v<版本>`（如 `fantaitang-v1.0.0`），上传 ZIP 作为资产。可用 `gh release create <id>-v<版本> dist/<id>-v<版本>.zip --title "…" --notes "…"`。
4. **回验下载**：从公开 HTTPS 地址重新下载 ZIP，核对 SHA-256 与字节数一致。
5. **更新清单**：ZIP 可公开下载后，才把新条目（或新版本号、新 `sha256`、新 `downloadUrl`、`sizeBytes`、`siteCount`）写入 `manifest.json` 并提交，同时更新 `updatedAt`。
6. **端到端验收**：用新的客户端数据目录刷新清单、导入目标仓库，验证自动匹配、首页/分类/搜索/详情/播放、非目标仓库不受影响、卸载后路由恢复；SHA-256 或版本不一致时客户端会保留上一份有效包。
7. **回滚**：把清单指回此前已验证的 ZIP 与摘要即可，历史版本 Release 保持公开不删除。

> 随客户端分发的默认清单与 ZIP（`y456y`）需要与客户端仓库同步更新：从官方仓库固定提交取清单、对应 Release 取 ZIP，核对摘要后一起更新，见客户端 [仓库与站点适配规范](https://github.com/binchen6/Liuguang-Cinema/blob/main/docs/repository-site-adaptation.md)。

---

## 📲 使用与导入方法（终端用户）

- **自动安装**：在流光影院「设置 → 片源 → 导入仓库」导入仓库地址时，客户端自动匹配清单，经国内加速通道下载并校验启用对应资源包；已安装时仅在清单版本更新后升级。
- **手动管理**：「设置 → 片源 → 仓库资源包」中可刷新清单、下载、更新或卸载任意资源包。
- **离线导入**：手持 ZIP 时在同一页面选择「导入 ZIP」，适合预发布验证与无网络环境。
- 安装资源包本身不添加点播或直播源，仍需导入对应仓库后浏览内容。

## 📮 提交议题

新增或更新资源包，请使用 Issue 与维护者沟通。两类模板：

| 模板 | 适用场景 |
| :-- | :-- |
| **资源包提交**（`adapter-pack`） | Agent 或贡献者已完成制作并通过自检，提交 ZIP 与 `pack.json` 等待审核入库 |
| **站点适配请求**（`site-adaptation-request`） | 只有一个仓库地址想让适配，尚无现成资源包 |

议题必填信息（Agent 代提时逐项核对）：

1. 目标仓库地址与导入形态（单仓/多仓、是否加密）；
2. 资源包 `id`、`name`、`version` 与 `pack.json` 全文；
3. 站点命中范围：每条规则的 `key` / `api` / `kind` 摘要，已适配项与 `info` 说明项分开列出；
4. ZIP 附件（≤ 32 MiB）及其 SHA-256 与字节数；
5. 验收情况：已实测环节（导入、匹配、首页/分类/搜索/详情/播放）与待验证项、测试环境（Windows 版本、客户端版本）；
6. 上游出处与变更说明（新增包说明来源站点与规则依据，升级包说明差异）。

维护者审核流程：核对规范符合性 → 本地导入验证 → 发布 Release → 更新 `manifest.json`。

## 🔗 相关链接

- 客户端主仓库：[binchen6/Liuguang-Cinema](https://github.com/binchen6/Liuguang-Cinema)
- 仓库与站点适配规范（含原生/通用层开发指南）：[docs/repository-site-adaptation.md](https://github.com/binchen6/Liuguang-Cinema/blob/main/docs/repository-site-adaptation.md)
- 站点适配与验收基线：[docs/site-verification.md](https://github.com/binchen6/Liuguang-Cinema/blob/main/docs/site-verification.md)
- 包模型源码：[RepoPackModels.cs](https://github.com/binchen6/Liuguang-Cinema/blob/main/src/TV/Services/Packs/RepoPackModels.cs) · [RepoPackService.cs](https://github.com/binchen6/Liuguang-Cinema/blob/main/src/TV/Services/Packs/RepoPackService.cs) · [RepoPackVodProvider.cs](https://github.com/binchen6/Liuguang-Cinema/blob/main/src/TV/Services/Packs/RepoPackVodProvider.cs)
- 包结构自检脚本：[scripts/validate_pack.py](scripts/validate_pack.py)
