# 适配包扩展规范、协议与验证基线（v1.0.2 / 客户端 2.2.2+）

本文补充 [`README.md`](../README.md) 中 `extensions`、备用域名识别、跨包规则复用、声明式 `protocol` 及在线/本地升级的技术细节。

## 1. 本地仓库包 vs 仓库适配包

| 维度 | 本地仓库包（导入本地包） | 仓库适配包（仓库资源包） |
| :--- | :--- | :--- |
| 客户端入口 | 设置 → 片源 → 导入本地包 | 设置 → 片源 → 仓库资源包 → 导入 ZIP / 在线安装 |
| 允许内容 | ZIP/JSON/TXT/CONF，保留相对 JAR、脚本、`ext`、本地 `lives` | 仅声明式 `.json`、沙箱 `.js`、`.md`、`.txt`；**严禁二进制/JAR/SO/Python/凭据** |
| 体积限制 | ZIP ≤ 256 MiB、≤ 4096 项、解压 ≤ 256 MiB | ZIP ≤ 32 MiB、≤ 1024 项、解压 ≤ 64 MiB |
| 路径隔离 | 复制到 `TV_DATA_ROOT/repositories`，仅转换包内真实存在的 `clan://`/`assets://`/`/file/<pkg>/` | 复制到 `TV_DATA_ROOT/repo-packs/<id>`，严格防 Zip-Slip 与重复路径 |

> 在线仓库导入入口禁止读取 `file://` 本地文件；外部 Java/Python 引擎开关继续生效。

## 2. `extensions` 能力协商与旧版兼容

清单保持 `schemaVersion: 1`，历史包与下载地址永久有效：

- **旧版回退**：根级 `sites[]` 仅允许 5 类基础 `kind`（`alias`、`js`、`cms`、`bili-preset`、`info`）；旧客户端完全忽略 `extensions` 对象与 `aliases` 映射。
- **新版扩展**：`extensions: { "schemaVersion": 1, "sites": [...] }`，每条规则**必须声明非空 `requires`**；客户端遇到未知扩展版本或未实现能力时自动回退根级 `sites[]`。
- **已接入的 7 项能力标识**：
  - `pack-extensions-v1`：启用 `extensions.sites` 解析
  - `android-app-v1`：原生 GetApp / QiJi 表单与 AES-CBC 协议（支持远程地址文档、自定义 `init` 版本/UA、请求签名，不加载 `.so`）
  - `ext-merge-v1`：`mergeExt` 浅合并（字段设 `null` 表示删除）与 `matchExtContains`
  - `headers-v1`：规则级静态请求头 `headers`
  - `repository-fingerprint-v1`：`repositoryFingerprints`、`repositorySignature` 与 `matchRepositoryUrls`
  - `http-json-v1`：声明式 `protocol` 规则
  - `rule-reuse-v1`：显式跨仓库规则共享（须配 `reuseIdentities`）
- **线路与直播增强（`2.2.2+`）**：规则级 `preferredFlag` 置顶详情页默认播放线路；包根 `lives[]` 自动并入直播页频道源。

## 3. 备用域名识别与重复规则择优

### 备用域名身份识别

避免仅靠单一域名匹配，建议同时提供 `repositoryFingerprints`、`repositorySignature` 与辅助 `matchRepositoryUrls`/`matchHosts`：

1. **签名生成**：对仓库内每个站点取 `key.trim().lower() + "\t" + (api.startswith("csp_") ? api.trim().lower() : "script-or-http")`，去重并字典序排序得到 `repositorySignature`；以 `\n` 拼接后求 SHA-256 即 `repositoryFingerprints`。
2. **匹配门限**：已导入仓库持久化 `AdapterIdentity`，换备用域名或增删站点仍保持绑定；首次导入未见过的新域名时，按签名交集判定——至少 **3 项**相交，且覆盖包签名 ≥ **60%**、覆盖当前仓库 ≥ **50%**。仓库内容整体大改时应同步更新签名。

### 重复规则择优与跨仓共享

同站点命中多条规则时，客户端按固定优先级裁决：

`可执行实现 > info 说明卡` → `verification`（`playback` > `resolved` > `catalog` > `protocol` > `unverified`）→ `features` 覆盖数 → `priority` → 精确 `key` 匹配 → 仓库范围限定 → 语义化版本 → 稳定 ID。

- **跨仓共享门槛**：须声明 `rule-reuse-v1` 并列出 `reuseIdentities`（`[api.lower(), int(type), ext, header]` 规范 JSON 的 SHA-256）。仅在当前站点摘要完全一致时触发复用，**始终使用当前站点自己的参数与会话**，绝不串用另一仓库的凭据。
- **诚实声明**：`verification` 必须如实填写已验证等级，严禁为抢优先级虚报 `playback`。

## 4. 声明式 `protocol` 写法

仅允许写在 `extensions.sites[]` 中，须声明 `requires: ["pack-extensions-v1", "http-json-v1"]`：

- `protocol.requests` 定义 `home`、`category`、`search`、`detail`、`play` 五个可选端点。
- 请求方法支持 `GET`、`POST` JSON、`FORM`；模板变量支持 `{id}`、`{category}`、`{query}`、`{page}`、`{flag}`、`{ext.<字段>}`（`GET` 路径/查询参数自动 URL 转义）。
- 响应提取支持 `responsePath` 与字段 `mapping`；`decode` 管线最多 **8 步**，支持 `json-path`、`base64`、`hex`、`aes-cbc`、`aes-ecb`、`gzip-base64`。
- AES 密钥/IV 可通过 `{ext.<字段>}` 动态引用用户本地仓库参数，无需在公开适配包中分发任何密钥。解压后响应体积硬限 **4 MiB**。

## 5. 在线安装、本地导入与升级隔离

- 客户端将安装来源写入私有 `.installation.json`，**绝不信任 ZIP 内的来源字段**。
- **在线安装**：记录清单来源，刷新清单后同 ID 有更高版本即提示「更新」；升级全程核对 `id`、版本与 SHA-256，失败自动回滚保留旧包。
- **本地导入**：不参与在线版本比对、不显示更新、不被导入仓库时的自动安装覆盖；卸载后可改走在线安装。无来源记录的历史包默认按本地导入处理。
- **别名合并**：清单 `aliases`（如 `y456y → moyu-desktop`）仅用于界面合并与历史 ID 映射，不篡改本地已装包身份。

## 6. v1.0.2 七仓官方适配包基线（客户端 2.2.2-beta.3）

| 仓库 | 包 ID | 站点数 | 校验状态 |
| :--- | :--- | ---: | :--- |
| 肥猫 | `feimao-desktop` | 41 | 结构/SHA-256/离线导入/实播样本通过 |
| 摸鱼 | `moyu-desktop` | 104 | 结构/SHA-256/离线导入/实播样本通过 |
| 潇洒 | `xiaosa-desktop` | 116 | 结构/SHA-256/离线导入/实播样本通过 |
| 小虎斑 | `xiaohuban-desktop` | 146 | 结构/SHA-256/离线导入/实播样本通过 |
| 饭太硬 | `fantaitang` | 50 | 结构/SHA-256/离线导入/实播样本通过 |
| 嗷呜 | `aowu-desktop` | 85 | 结构/SHA-256/离线导入/实播样本通过 |
| 王二小 | `wangerxiao-desktop` | 98 | 结构/SHA-256/离线导入/实播样本通过 |
| **合计** | **7 个独立 ZIP** | **640** | 逐站明细见 [`reference-site-coverage.json`](reference-site-coverage.json) |

### 客户端配套验证命令（维护者 / 贡献者复现）

```powershell
# 适配包仓库自检（含 7 个 ZIP SHA-256 与体积核验）
py scripts/validate_pack.py --repo . --verify-sha

# 客户端仓库（binchen6/Liuguang-Cinema）回归与打包冒烟
./scripts/run-release-regressions.ps1 -RepositoryAdaptationOnly
./scripts/run-pack-import-smoke.ps1 -AppDirectory <客户端目录> -PackDirectory <ZIP目录> -OutputDirectory <隔离输出目录>
```

> 公开仓库与 ZIP 均不含原始 JAR、`.so`、上游 `ext`、Cookie、令牌或私人密钥。依赖闭源 ARM `.so`（如 `FishGuard`、未移植原生加密方法）或 Linux ELF 代理的站点仍标注为受限说明卡，或通过上游公开 CMS/`desktopApi` 兜底。
