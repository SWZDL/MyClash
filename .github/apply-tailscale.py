#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 Config/concordConfig.yaml 生成独立的 Tailscale 配置。

主配置文件与覆写脚本不再包含 Tailscale；只有
Config/concordConfigTailscale.yaml 使用 Concord 的 mesh.tailscale。

用法: python3 .github/apply-tailscale.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "Config" / "concordConfig.yaml"
TARGET = ROOT / "Config" / "concordConfigTailscale.yaml"
ICON_NETWORK = "https://fastly.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Network.png"
HOSTNAME = "flclash-android"

MESH_LINES = [
    "# Tailscale（仅本文件启用；请填入自己的预授权 Key，留空则在客户端交互登录）",
    "# 多台设备请按需修改 hostname，state-dir 由内核按数据目录解析",
    "mesh:",
    "  tailscale:",
    "    enable: true",
    f"    hostname: {HOSTNAME}",
    "    auth-key: '' # 填入 tskey-auth-...；留空则走交互式登录",
    "    control-url: https://controlplane.tailscale.com",
    "    state-dir: ./tailscale",
    "    ephemeral: false",
    "    accept-routes: true",
]

GROUP_LINES = [
    "  # Tailscale 策略组（使用 Concord 内置 TAILSCALE 出站）",
    "  - name: 'Tailscale'",
    "    <<: *group_common_select",
    "    proxies: ['TAILSCALE', '直连']",
    f"    icon: '{ICON_NETWORK}'",
]

RULES_LINES = [
    "  # Tailscale 网段优先（置于最前）",
    "  - IP-CIDR,100.64.0.0/10,Tailscale,no-resolve",
    "  - IP-CIDR,100.100.100.100/32,Tailscale,no-resolve",
    "  - DOMAIN-SUFFIX,ts.net,Tailscale",
]


def find_top_level_section(lines, key):
    pattern = re.compile(rf"^{re.escape(key)}:\s*$")
    start = next((i for i, line in enumerate(lines) if pattern.match(line)), None)
    if start is None:
        raise RuntimeError(f"未找到顶层配置段: {key}:")

    end = start + 1
    while end < len(lines):
        line = lines[end]
        if line and not line[0].isspace() and not line.startswith("#"):
            break
        end += 1
    return start, end


def trim_trailing_separators(lines, start, end):
    idx = end
    while idx > start + 1 and (
        not lines[idx - 1].strip() or lines[idx - 1].lstrip().startswith("#")
    ):
        idx -= 1
    return idx


def insert_block(lines, idx, block):
    chunk = [""] + block
    if idx < len(lines) and lines[idx].strip():
        chunk.append("")
    lines[idx:idx] = chunk


def generate():
    with open(SOURCE, encoding="utf-8", newline="") as f:
        text = f.read().replace("\r\n", "\n").replace("\r", "\n")

    if re.search(r"^mesh:\s*$", text, re.M):
        raise RuntimeError("基础配置已包含顶层 mesh: 段，请检查生成脚本")
    if "- name: 'Tailscale'" in text:
        raise RuntimeError("基础配置已包含 Tailscale 策略组，请检查生成脚本")

    text = text.replace("#  concord配置（全量版）", "#  concord配置（全量版，含 Tailscale）", 1)
    text = re.sub(
        r"^#  配置链接：.*concordConfig\.yaml.*$",
        "#  配置链接：https://raw.githubusercontent.com/SWZDL/MyClash/main/Config/concordConfigTailscale.yaml",
        text,
        count=1,
        flags=re.M,
    )
    header_note = (
        "#  本文件是 YAML 配置（不是覆写脚本）：请在配置页通过URL导入，不要粘贴到配置脚本\n"
        "#  由 .github/apply-tailscale.py 生成；仅此配置启用 Concord mesh.tailscale"
    )
    if header_note not in text:
        header_end = text.find("#  ---------------------")
        if header_end != -1:
            text = text[:header_end] + header_note + "\n" + text[header_end:]
        else:
            text = header_note + "\n" + text

    lines = text.split("\n")

    proxies_start, proxies_end = find_top_level_section(lines, "proxies")
    mesh_idx = trim_trailing_separators(lines, proxies_start, proxies_end)
    insert_block(lines, mesh_idx, MESH_LINES)

    groups_start, groups_end = find_top_level_section(lines, "proxy-groups")
    group_idx = trim_trailing_separators(lines, groups_start, groups_end)
    insert_block(lines, group_idx, GROUP_LINES)

    rules_start, _ = find_top_level_section(lines, "rules")
    lines[rules_start + 1:rules_start + 1] = RULES_LINES

    result = "\n".join(lines)
    if result.count("\nmesh:\n") + (1 if result.startswith("mesh:\n") else 0) != 1:
        raise RuntimeError("生成的 mesh: 段数量异常")
    if result.count("- name: 'Tailscale'") != 1:
        raise RuntimeError("生成的 Tailscale 策略组数量异常")
    if "type: tailscale" in result or "type: 'tailscale'" in result:
        raise RuntimeError("生成结果仍包含旧的 proxies.type: tailscale")

    with open(TARGET, "w", encoding="utf-8", newline="") as f:
        f.write(result)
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
