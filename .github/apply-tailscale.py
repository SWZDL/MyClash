#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 Script/concordScript.js 生成独立的 Tailscale 覆写脚本。

默认配置与默认脚本保持无 Tailscale；只有 Script/concordScriptTailscale.js
为需要的设备追加 Concord 的 mesh.tailscale、Tailscale 策略组与优先规则。
脚本只接收并覆写用户自己的订阅配置，不包含任何代理服务器信息。

用法: python3 .github/apply-tailscale.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "Script" / "concordScript.js"
TARGET = ROOT / "Script" / "concordScriptTailscale.js"
SCRIPT_URL = "https://raw.githubusercontent.com/SWZDL/MyClash/main/Script/concordScriptTailscale.js"
ICON_NETWORK = "https://fastly.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Network.png"

TAILSCALE_CONFIG_BLOCK = """// --- Tailscale 独立配置（仅本脚本启用）---
// 脚本只覆写用户已有的订阅配置，本项目不包含任何代理服务器信息。
// FlClash 用户请在客户端「设置 → Tailscale」启用并填写自己的 Key；客户端可能覆盖或移除脚本返回的 mesh。
// 其他直接读取脚本 mesh 的 Concord 客户端：请下载脚本，在下方填写自己的 auth-key/hostname 后改用文件导入。
const tailscaleMeshConfig = {
  enable: true,
  hostname: 'flclash-android',
  'auth-key': '',
  'control-url': 'https://controlplane.tailscale.com',
  'state-dir': './tailscale',
  ephemeral: false,
  'accept-routes': true,
};
"""

TAILSCALE_GROUP_BLOCK = f"""  // Tailscale 策略组（Concord 启用 mesh.tailscale 后提供内置 TAILSCALE 出站）
  functionalGroups.push({{
    ...selectBaseOption,
    name: 'Tailscale',
    proxies: ['TAILSCALE', '直连'],
    icon: '{ICON_NETWORK}',
  }});
"""

ANCHOR_STATIC = "// --- 静态配置区域 ---\n"

ANCHOR_GROUPS = """  functionalGroups.push({
    ...selectBaseOption,
    name: '漏网之鱼',
    proxies: ['默认代理', '直连', ...groupNamesOfSelect],
    icon: `${iconBaseUrl}Stack.svg`,
  });

  const directGroup = {
"""

ANCHOR_RULES = """  newConfig['rules'] = [
    ...priorityRules,
"""

TAILSCALE_RULES_BLOCK = """  newConfig['rules'] = [
    // Tailscale 网段优先（置于最前）
    'IP-CIDR,100.64.0.0/10,Tailscale,no-resolve',
    'IP-CIDR,100.100.100.100/32,Tailscale,no-resolve',
    'DOMAIN-SUFFIX,ts.net,Tailscale',
    ...priorityRules,
"""

ANCHOR_OUTPUT = """  newConfig['proxies'] = [...mappedProxies, ...customProxies, ...directProxies];
  newConfig['proxy-groups'] = [
"""

TAILSCALE_OUTPUT_BLOCK = """  newConfig['proxies'] = [...mappedProxies, ...customProxies, ...directProxies];

  newConfig['mesh'] = {
    tailscale: { ...tailscaleMeshConfig },
  };
  newConfig['proxy-groups'] = [
"""


def require_once(text, needle, label):
    count = text.count(needle)
    if count != 1:
        raise RuntimeError(f"锚点异常（{label}）：期望 1 处，实际 {count} 处")


def generate():
    with open(SOURCE, encoding="utf-8", newline="") as f:
        text = f.read().replace("\r\n", "\n").replace("\r", "\n")

    if "tailscaleMeshConfig" in text or "mesh.tailscale" in text:
        raise RuntimeError("基础脚本已包含 Tailscale 定制，请检查生成逻辑")

    text = text.replace(" * concord配置覆写脚本（全量版）", " * concord配置覆写脚本（全量版，含 Tailscale）", 1)
    if not re.search(r"^ \* 脚本链接：", text, re.M):
        raise RuntimeError("未找到脚本头部的脚本链接行")
    text = re.sub(
        r"^ \* 脚本链接：.*$",
        f" * 脚本链接：{SCRIPT_URL}\n * 本文件由 .github/apply-tailscale.py 生成；仅本脚本启用 Concord mesh.tailscale",
        text,
        count=1,
        flags=re.M,
    )

    require_once(text, ANCHOR_STATIC, "静态配置区域")
    text = text.replace(ANCHOR_STATIC, ANCHOR_STATIC + "\n" + TAILSCALE_CONFIG_BLOCK, 1)

    require_once(text, ANCHOR_GROUPS, "漏网之鱼/直连策略组")
    group_insert = ANCHOR_GROUPS.replace(
        "\n  const directGroup = {",
        "\n" + TAILSCALE_GROUP_BLOCK + "\n  const directGroup = {",
    )
    text = text.replace(ANCHOR_GROUPS, group_insert, 1)

    require_once(text, ANCHOR_RULES, "rules 数组")
    text = text.replace(ANCHOR_RULES, TAILSCALE_RULES_BLOCK, 1)

    require_once(text, ANCHOR_OUTPUT, "proxies/proxy-groups 输出")
    text = text.replace(ANCHOR_OUTPUT, TAILSCALE_OUTPUT_BLOCK, 1)

    checks = {
        "tailscaleMeshConfig 定义": "const tailscaleMeshConfig = {",
        "mesh.tailscale 输出": "newConfig['mesh'] = {",
        "Tailscale 策略组": "name: 'Tailscale'",
        "Tailscale 出站成员": "proxies: ['TAILSCALE', '直连']",
        "Tailscale 优先规则": "'IP-CIDR,100.64.0.0/10,Tailscale,no-resolve'",
    }
    for label, needle in checks.items():
        require_once(text, needle, label)

    if "type: 'tailscale'" in text or "type: tailscale" in text:
        raise RuntimeError("生成脚本仍包含旧式 proxies.type: tailscale")
    if "AIsouler/MyClash/main/Script/concordScript.js" in text:
        raise RuntimeError("生成脚本的脚本链接仍指向上游 concordScript.js")

    with open(TARGET, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    return TARGET


def main():
    try:
        target = generate()
    except Exception as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1
    print(f"generated: {target.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
