#!/usr/bin/env python3
# 把 Surge/ikelee 下文件名带 ads 的模块按固定格式合并成 Surge/Module/Blockads.sgmodule
# 格式依据：应用名取模块内 #!name 去「去广告」，按拼音/字母/数字排序分组，
# 脚本名统一为应用名，参数键名加应用名前缀，MITM 域名合并去重。
# 内容无变化时不改文件（含 #!date），避免无意义提交。
# 依赖：pypinyin（pip install pypinyin==0.55.0）

import glob
import os
import re
import sys
from datetime import datetime, timedelta, timezone

from pypinyin import lazy_pinyin

SOURCE_DIR = "Surge/ikelee"
TARGET = "Surge/Module/Blockads.sgmodule"

HEADER = [
    "#!name = Block Ads | 软件去广告合集模块",
    "#!desc = 常用软件去广告合集",
    "#!author = RuCu6 Keywos fmz200 可莉🅥 QingRex Hey-sayiwanna 杏九",
    "#!category = Block Ads",
    "#!tag = 广告拦截模块",
]

# 排除名单：应用名（源文件名），删过的不要加回来
EXCLUDED = {
    "Bilibili_ads.sgmodule",       # 哔哩哔哩
    "BiliComic_ads.sgmodule",      # 哔哩哔哩漫画
    "YouTube_ads.sgmodule",        # YouTube
    "EasyBike_ads.sgmodule",       # 哈罗
    "Tencent_Video_ads.sgmodule",  # 腾讯视频
    "TubeMax_ads.sgmodule",        # TubeMax
}

SECTION_ORDER = [
    "General", "Rule", "Header Rewrite", "Host",
    "URL Rewrite", "Body Rewrite", "Map Local", "Script", "MITM",
]


# 多音字按应用实际读音（pypinyin 默认读法不对的）
PINYIN_OVERRIDES = {
    "脉脉": "maimai",
}


def sort_key(app):
    # 数字开头进 0 组，英文按字母，中文按拼音；组内按拼音/字母串排
    pinyin = PINYIN_OVERRIDES.get(app) or "".join(lazy_pinyin(app)).lower()
    first = app[0]
    if first.isdigit():
        group = "0"
    elif first.isascii() and first.isalpha():
        group = first.upper()
    else:
        group = pinyin[0].upper()
    return group, pinyin


def split_arguments(text):
    # 按逗号切分参数，跳过引号内的逗号
    parts, buf, quoted = [], [], False
    for ch in text:
        if ch == '"':
            quoted = not quoted
        if ch == "," and not quoted:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    if buf:
        parts.append("".join(buf))
    return [p for p in parts if p.strip()]


def parse_source(path):
    app = None
    arguments = []
    arguments_desc = ""
    sections = {}
    current = None
    for raw in open(path, encoding="utf-8", errors="replace"):
        line = raw.rstrip("\n").rstrip("\r")
        m = re.match(r"#!name *= *(.+)", line)
        if m and app is None:
            app = m.group(1).strip()
            if app.endswith("去广告"):
                app = app[:-3]
            continue
        m = re.match(r"#!arguments=(.+)", line)
        if m:
            arguments = split_arguments(m.group(1).strip())
            continue
        m = re.match(r"#!arguments-desc=(.+)", line)
        if m:
            arguments_desc = m.group(1).strip()
            continue
        m = re.match(r"^\[(.+)\]$", line)
        if m:
            current = m.group(1)
            sections.setdefault(current, [])
            continue
        if current and line.strip():
            sections[current].append(line)
    return app, arguments, arguments_desc, sections


def main():
    files = sorted(glob.glob(os.path.join(SOURCE_DIR, "*ads*.sgmodule")))
    apps = []
    for path in files:
        name = os.path.basename(path)
        if name in EXCLUDED:
            continue
        app, arguments, desc, sections = parse_source(path)
        if not app:
            print(f"::error::{name} 没有 #!name，中止")
            return 1
        unknown = set(sections) - set(SECTION_ORDER)
        if unknown:
            print(f"::error::{name} 有未知段 {unknown}，中止")
            return 1
        apps.append({
            "app": app, "file": name, "arguments": arguments,
            "desc": desc, "sections": sections,
        })

    # 同名应用注释带源文件名区分（去 _ads 后缀）
    counts = {}
    for a in apps:
        counts[a["app"]] = counts.get(a["app"], 0) + 1
    for a in apps:
        if counts[a["app"]] > 1:
            stem = a["file"].removesuffix(".sgmodule").removesuffix("_ads")
            a["label"] = f"{a['app']}（{stem}）"
        else:
            a["label"] = a["app"]
        a["group"], a["pinyin"] = sort_key(a["app"])

    apps.sort(key=lambda a: (a["group"] != "0", a["group"], a["pinyin"],
                             a["file"].lower()))

    # 参数合并：键名加应用名前缀，占位符同步改
    merged_args = []
    merged_desc = []
    for a in apps:
        a["keys"] = []
        for arg in a["arguments"]:
            key, _, value = arg.partition(":")
            key = key.strip()
            a["keys"].append(key)
            merged_args.append(f"{a['app']}_{key}:{value}")
        if a["desc"]:
            desc = a["desc"]
            for key in a["keys"]:
                desc = re.sub(rf"(^|\\n\\n){re.escape(key)}:",
                              rf"\g<1>{a['app']}_{key}:", desc)
            merged_desc.append(desc)

    def transform(a, section, line):
        for key in a["keys"]:
            line = line.replace("{{{" + key + "}}}",
                                "{{{" + a["app"] + "_" + key + "}}}")
        if section == "Script":
            # 脚本名统一改成应用名，= 右边原样保留
            line = re.sub(r"^[^=]+?(?=\s*=)", a["app"], line, count=1)
        return line

    # MITM 域名按应用顺序合并去重
    mitm_hosts = []
    seen = set()
    for a in apps:
        for line in a["sections"].get("MITM", []):
            m = re.match(r"hostname\s*=\s*(?:%APPEND%\s*)?(.+)", line)
            if not m:
                print(f"::error::{a['file']} MITM 行无法解析：{line}")
                return 1
            for host in m.group(1).split(","):
                host = host.strip()
                if host and host not in seen:
                    seen.add(host)
                    mitm_hosts.append(host)

    lines = list(HEADER)
    date_placeholder = "#!date = __DATE__"
    lines.append(date_placeholder)
    if merged_args:
        lines.append("#!arguments=" + ",".join(merged_args))
    if merged_desc:
        lines.append("#!arguments-desc=" + "\\n\\n".join(merged_desc))

    for section in SECTION_ORDER:
        if section == "MITM":
            if mitm_hosts:
                lines += ["", "[MITM]",
                          "hostname = %APPEND% " + ", ".join(mitm_hosts)]
            continue
        members = [a for a in apps if a["sections"].get(section)]
        if not members:
            continue
        lines += ["", f"[{section}]"]
        group = None
        for a in members:
            if a["group"] != group:
                if group is not None:
                    lines.append("")
                group = a["group"]
                lines.append(f"# ======= {group} ======= #")
            lines.append(f"# {a['label']}")
            for line in a["sections"][section]:
                lines.append(transform(a, section, line))

    content = "\n".join(lines) + "\n"

    # 核对：占位符与参数一一对应
    defined = {arg.partition(":")[0] for arg in merged_args}
    used = set(re.findall(r"\{\{\{([^}]+)\}\}\}", content))
    if defined != used:
        print(f"::error::参数与占位符对不上，未定义 {used - defined}，"
              f"未使用 {defined - used}")
        return 1

    # 内容没变就不动文件，#!date 也不刷
    if os.path.exists(TARGET):
        old = open(TARGET, encoding="utf-8").read()
        old_norm = re.sub(r"^#!date = .*$", date_placeholder, old,
                          flags=re.M)
        if old_norm == content:
            print(f"Blockads 无变化（{len(apps)} 个应用，"
                  f"MITM 域名 {len(mitm_hosts)} 个）")
            write_outputs(False, len(apps), len(mitm_hosts))
            return 0

    beijing = timezone(timedelta(hours=8))
    date = datetime.now(beijing).strftime("%Y-%m-%d %H:%M:%S")
    content = content.replace(date_placeholder, f"#!date = {date}")
    with open(TARGET, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Blockads 已重新合并：{len(apps)} 个应用，"
          f"MITM 域名 {len(mitm_hosts)} 个，#!date = {date}")
    write_outputs(True, len(apps), len(mitm_hosts))
    return 0


def write_outputs(changed, app_count, mitm_count):
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"changed={str(changed).lower()}\n")
            f.write(f"app_count={app_count}\n")
            f.write(f"mitm_count={mitm_count}\n")


if __name__ == "__main__":
    sys.exit(main())
