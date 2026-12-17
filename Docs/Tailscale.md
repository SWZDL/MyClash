# Tailscale 独立脚本（Concord / FlClash）

Tailscale 只通过独立的覆写脚本 [concordScriptTailscale.js](../Script/concordScriptTailscale.js) 启用；默认配置文件与默认覆写脚本（含 `concordScript.js`、`concordScriptLite.js`）仍不包含 Tailscale。

本项目不包含任何代理服务器或订阅信息，因此不下发 Tailscale 静态配置。该脚本只接收并覆写你已有的订阅，在需要的设备上追加顶层 `mesh.tailscale`（`enable: true`）。

启用 `mesh.tailscale` 后，Concord 会自动提供内置 Tailscale 出站（加入 `GLOBAL`，不参与 `include-all`），并在规则/分流模式之前自动接管 tailnet 域名、IP、split-DNS 后缀和已接受的子网路由。因此脚本**不再创建 `Tailscale` 策略组或专用规则**：即使客户端移除脚本返回的 `mesh`（例如 FlClash 自带 Tailscale 开关关闭时），也不会因引用不存在的 `TAILSCALE` 而出 `proxy group[7]:Tailscale: 'TAILSCALE' not found`。

脚本不会把 Tailscale 写进 `proxies`：`type: tailscale` 会被 Concord 搁置，并提示 `proxy type 'tailscale' is not supported; use 'mesh.tailscale' instead`。

## 使用方法（FlClash / Concord）

1. 在「配置」页选中你已有的机场订阅（代理服务器信息保持来自该订阅）。
2. 进入配置编辑页，把「扩展模式」切换为**脚本模式**，点击「前往配置脚本」→「通过URL导入」，粘贴：

   ```text
   https://raw.githubusercontent.com/SWZDL/MyClash/main/Script/concordScriptTailscale.js
   ```

3. **FlClash 用户**：还需在「设置 → Tailscale」启用 Tailscale，并填写自己的 hostname、auth-key（以及自建 Headscale 的 control-url）。FlClash 会用客户端 Tailscale 设置覆盖或移除脚本返回的 `mesh`：**开关关闭时 `TAILSCALE` 出站不会被注入，脚本等同于未启用 Tailscale（但不会再报策略组找不到）**；开启时以 App 设置为准。脚本内的 `mesh.tailscale` 供直接读取配置的 Concord 客户端使用。
4. 不需要 Tailscale 的其他设备继续使用默认脚本/配置即可，不要导入本脚本。

## 自定义 Tailscale 参数

脚本顶部的默认配置：

```js
const tailscaleMeshConfig = {
  enable: true,
  hostname: 'flclash-android',
  'auth-key': '',
  'control-url': 'https://controlplane.tailscale.com',
  'state-dir': './tailscale',
  ephemeral: false,
  'accept-routes': true,
};
```

- `auth-key`：`tskey-auth-...` 预授权 Key；不要提交到公开仓库。通过 URL 导入时无法修改它——直接读取脚本 `mesh` 的 Concord 客户端可下载脚本、填入私有 Key 后改用「文件导入」；FlClash 用户在自己的 Tailscale 设置里填写。
- `hostname`：多台设备建议使用不同主机名；`accept-routes` 在不需要子网路由时设为 `false`；自建 Headscale 修改 `control-url`（必须带 `http://` 或 `https://`）。
- 不要把 `type: tailscale` 加回 `proxies`，也不要自行添加引用 `TAILSCALE` 的策略组/规则（客户端移除 `mesh` 时会报找不到该出站）；不要把本脚本地址填到「配置页 → 通过URL导入」（那是 YAML 配置文件入口）。

## 生成与维护

`Script/concordScriptTailscale.js` 由 `.github/apply-tailscale.py` 从 `Script/concordScript.js` 生成；`Sync Upstream` 工作流每次同步上游后重新生成，自动跟随上游逻辑与规则集更新。需要调整 Tailscale 模板时修改生成脚本，不要只改生成文件。本脚本基于全量版；如需精简版 Tailscale 脚本，可再按 `concordScriptLite.js` 扩展。
