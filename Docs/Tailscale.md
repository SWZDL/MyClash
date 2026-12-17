# Tailscale 独立配置（Concord / FlClash）

Tailscale 只在独立的 [concordConfigTailscale.yaml](../Config/concordConfigTailscale.yaml) 中启用，不再注入默认配置或覆写脚本。其他设备继续使用不含 Tailscale 的 `concordConfig.yaml`、`mihomoConfig.yaml` 或对应脚本即可。

> [!IMPORTANT]
> 本文件是静态 YAML 配置，不是 JavaScript 覆写脚本。请使用 FlClash「配置页 → 导入 → 通过URL导入」添加为独立配置。若粘贴到某个配置的「扩展模式 → 配置脚本」中，JS 引擎会把首行 YAML 注释 `#` 当成语法并报 `invalid first character of private name at eval_script:1:1`。

## 适用内核

本文件使用 Concord 的顶层 `mesh.tailscale` 配置（`enable: true`）。不要把 Tailscale 写回 `proxies` 或覆写脚本：Concord 会搁置 `proxies` 中 `type: tailscale` 的节点，并提示 `proxy type 'tailscale' is not supported; use 'mesh.tailscale' instead`。

启用 `mesh.tailscale` 后，Concord 会提供内置的 `TAILSCALE` 出站；配置文件中的 `Tailscale` 策略组（成员 `TAILSCALE` / `直连`）可直接使用它。Tailnet 域名、IP 与已接受的路由由 Concord 优先接管，同时本文件将 `100.64.0.0/10`、`100.100.100.100/32`、`ts.net` 规则放在最前。

## 使用方法

1. 打开 FlClash「配置」页，点击「导入 → 通过URL导入」，粘贴在线地址 `https://raw.githubusercontent.com/SWZDL/MyClash/main/Config/concordConfigTailscale.yaml`（或下载后通过文件导入）；不要把该地址填进「扩展模式 → 配置脚本」。
2. 把 `proxy-providers.provider1.url` 换成你的订阅链接；订阅需要解密时填写 `age-secret-key`。
3. 按需修改 `mesh.tailscale`：
   - `auth-key`：填入你自己的 Tailscale 预授权 Key（`tskey-auth-...`）；也可以留空，在客户端完成交互登录。
   - `hostname`：每台设备使用不同主机名；默认 `flclash-android`。
   - `state-dir`：默认 `./tailscale`，由 Concord 按数据目录解析。
   - `accept-routes`：默认 `true`；不需要接受子网路由时改为 `false`。
   - 如使用自建 Headscale，修改 `control-url`（必须带 `http://` 或 `https://`）。
4. 保存并重新应用配置。日志里不应再出现 `proxies.TAILSCALE`、`dropped quarantined members:TAILSCALE`。

## 生成与维护

`Config/concordConfigTailscale.yaml` 由 `.github/apply-tailscale.py` 从 `Config/concordConfig.yaml` 生成；`Sync Upstream` 工作流在每次同步上游后重新生成它，保证 DNS、规则集和策略组跟随上游更新。请修改生成脚本中的模板，而不是只改生成文件。

默认 `mihomoConfig*.yaml`、`concordConfig*.yaml` 与所有覆写脚本均保持无 Tailscale。本文件面向 Concord（FlClash 新内核）；mihomo 旧版客户端如需 Tailscale，请另行维护独立的 mihomo 配置。
