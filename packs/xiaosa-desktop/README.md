# 潇洒仓库适配包

按仓库独立导入；按仓库身份兼容备用网址，重复规则比较并复用。包含受限说明，不代表全站可播放。

参考入口：https://9877.kstore.space/sun.json

共 116 项站点规则/说明；无须下载逐站包。仓库指纹与站点签名识别备用域名。复用须明确声明 `rule-reuse-v1` 且 API、类型、ext、header 的规范化摘要一致，避免混用不同站点协议参数。验证等级、功能覆盖及优先级决定相同站点的更优规则；说明卡不会覆盖可用实现。

HBAppQi/HBgetapp 的 `overrideUniversal` 用于避免未识别的安卓类名被通用 HTML 接管；它们实际使用表单与 AES JSON 协议。

旧客户端只读取 `sites`，忽略 `extensions`。公开 ZIP 不包含原 JAR、SO、ext 账号和私人密钥。
