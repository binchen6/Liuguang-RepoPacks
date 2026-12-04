# 流光影院 · 仓库适配包

客户端从 [manifest.json](manifest.json) 获取索引，下载后核对 SHA-256，再热启用规则。**每个仓库一个独立 ZIP**，包内按站点分派，支持单独在线安装和本地导入。

## 当前索引

| ID | 仓库 | 版本 | 条目 |
| --- | --- | --- | ---: |
| feimao-desktop | 肥猫 | 1.0.1 | 41 |
| moyu-desktop | 摸鱼 | 1.0.1 | 104 |
| xiaosa-desktop | 潇洒 | 1.0.1 | 116 |
| xiaohuban-desktop | 小虎斑 | 1.0.1 | 146 |
| fantaitang | 饭太硬旧版迁移 | 1.0.0 | 7 |

摸鱼只有 `moyu-desktop` 一个活动条目；索引 `aliases.y456y` 指向它。历史 `packs/y456y` 源码及 [旧版下载](https://github.com/binchen6/Liuguang-RepoPacks/releases/tag/v1.0.0) 保留，旧链接可继续下载和导入。历史附件不覆盖、不删除。

407 个参考站点的逐项状态见 [覆盖表](docs/reference-site-coverage.json)。规则数量包括状态说明，不等于已通过播放验收。原生、通用路由、协议映射、搜索、详情、线路解析与实际音视频解码须分别记录证据。

## 在线升级和本地导入

新版客户端把安装来源写在自己的 `.installation.json`，不信任 ZIP 中的来源声明。在线安装绑定清单来源，刷新清单后比较同 ID 版本并显示“更新”，更新仍核对摘要、ID、版本并保留失败回滚。本地导入不比较在线版本、不显示更新，也不会被导入仓库时的自动下载覆盖；卸载后可重新选择在线安装。旧安装没有来源记录时按本地导入处理。

清单别名只合并展示和识别历史 ID，不改写本地包身份。旧客户端忽略 aliases，仍可读取活动 packs 和原下载链接。新版适配能力放在 `extensions.sites`；旧客户端只读取 `sites`，不启用新特性。

本次构建与逐项实测见 [2026-12-04 验证记录](docs/verification-2026-12-04.md)。

## 给 Agent 的执行教程

先确认用户授权范围，然后连续完成分析、实现、验证、打包和交付。已有发布授权时直接执行，不重复索要许可；未授权时交付可审查的 ZIP、差异和证据，再询问发布。不要自动创建 Issue、发送消息或提交第三方服务数据。

### 1. 收集并解析资源

读取用户提供的本地 ZIP、配置、JAR 和参考网页。记录仓库入口、站点 key/type/API、资源相对路径及资源版本；配置可能是 JSON、注释 JSON、Base64、图片附加数据或 AES 包装，多仓入口需继续解析。敏感 ext、Cookie、令牌、解密密钥只留在用户本地，公开覆盖表使用摘要。

本地仓库在客户端“设置 → 片源 → 导入本地包”导入；适配包在“仓库资源包 → 导入 ZIP”导入，两者用途不同。保留嵌套路径以及 JAR、脚本、扩展数据、直播列表的相对引用。

### 2. 选择实现层

优先原生 C#，其次通用引擎，再用仓库专属规则。通用协议缺陷修在客户端；同构站点用 alias，稳定的专属差异可用 CMS、JS、B站预设或声明式 protocol。`info` 仅说明当前限制，不能算适配成功，也不能遮挡可执行的原生、通用或本地 JAR 实现。

对安卓资源先区分配置封装、DEX 封装、API 响应加密、运行时 native 调用和媒体 DRM。标准 AES 配置及已识别的可移植 DEX 封装可在本地解析；不执行原生 SO。不能因文件完整便声称所有远端接口可用，也不能把一个站点的密钥或 ext 套给其他站点。

### 3. 按仓库制作独立包

```
packs/<稳定ID>/
  pack.json
  scripts/optional.js
  README.md
  LICENSE
```

`pack.json` 根字段包含 id/name/version/description、sites 和仓库范围。ID 建立后保持稳定，版本用三段数字。ZIP 根直接包含 pack.json；只分发声明式数据、文本及沙箱 JS，不分发原始 JAR、SO、Python、可执行文件和私人凭据。第三方代码附许可证和出处。

参考 [扩展字段与协议](docs/extension-format.md)。根 sites 只使用旧版五类规则；新 protocol、mergeExt、headers、验证等级、共享复用写在 `extensions: {schemaVersion:1, sites:[...]}`，每条声明非空 requires。未知能力由客户端回退到旧 sites。`overrideUniversal` 只在明确误识别时使用，并提供复现证据。

### 4. 备用网址与重复规则

不要仅绑定域名。添加 repositoryFingerprints、repositorySignature 和辅助 matchRepositoryUrls/matchHosts。新客户端持久化仓库 AdapterIdentity；未见过的新域名可按稳定 key/API 签名识别：至少三项相交，覆盖包签名至少 60%，当前仓库至少 50%。仓库内容也发生大幅变化时需更新签名，不承诺任意不同内容自动归为同仓库。

重复规则先选可执行实现，再按声明的 verification、features、priority、精确匹配、仓库范围和版本比较。跨仓库共享必须显式声明 rule-reuse-v1 和 reuseIdentities，且当前站点 API、type、规范化 ext/header 摘要相同；始终使用当前站点参数。verification 只填实际验证等级，不能为抢优先级虚报 playback。

### 5. 验证与生成

结构验证不能替代功能验证。逐项检查首页、搜索（有结果与无结果）、分类分页、选集标签和数量、全部线路的代表集、播放解析与实际音视频解码；记录超时、403/404、账号要求与上游停用。测试卸载恢复、重复包择优、备用网址、离线导入、在线更新、失败回滚，以及旧客户端忽略新扩展。

使用独立数据目录，禁止覆盖用户已有账号和配置。DEX 转换必须保留仅大小写不同的类名，Windows 普通目录会冲突，应用 ZIP 文件系统。加密 DEX 解包后检查 magic、长度、SHA-1 和 Adler32；未知封装报告具体限制。

```powershell
python scripts/validate_pack.py --repo .
python scripts/build_reference_catalog.py --references <资源目录> --inventory <客户端导出清单> --version 1.0.1 --release-tag reference-repositories-v1.0.1
python scripts/validate_pack.py --repo . --zip dist/moyu-desktop-v1.0.1.zip
```

Python 命令需替换为本机可用解释器。构建脚本会从参考资源生成四个按仓库 ZIP、确定性摘要、覆盖表和活动索引；保留旧包源文件。客户端验证命令见扩展文档。

### 6. 发布和核验

先准备可审查源码、ZIP、测试记录，再依授权提交任务文件（不要 git add .）。新版本使用新附件名，先创建 Release 草稿并上传，核对 GitHub 附件 digest/size 与本地和索引一致，再发布，最后推送清单。检查公开下载和实际客户端导入，不以草稿或本地标签作为完成。失败时保留旧索引可用。

应用 beta 预发行不属于稳定更新通道；需要首次手动安装。适配包在线升级与应用更新分别工作。更新教程和覆盖表时同步明确实际通过范围，避免将导入成功写成搜索、选集、选源、播放全部成功。
