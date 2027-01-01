#!/usr/bin/env python3
# 把 Surge/ikelee 下文件名带 ads 的模块按固定格式合并成 Surge/Module/Blockads.sgmodule
# 格式依据：应用名取模块内 #!name 去「去广告」，按拼音/字母/数字排序分组，
# 脚本名统一为应用名，参数键名加应用名前缀，MITM 域名合并去重，
# 上游内部说明注释不带入，只留应用名与分组标题。
# 内容无变化时不改文件（含 #!date），避免无意义提交。
# 依赖：pypinyin（pip install pypinyin==0.55.0）

import glob
import os
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from pypinyin import lazy_pinyin

SOURCE_DIR = "Surge/ikelee"
TARGET = "Surge/Module/Blockads.sgmodule"

HEADER = [
    "#!name = Block Ads | 软件去广告合集模块",
    "#!desc = ikelee 去广告模块合并，完整作者见各源模块",
    "#!author = thNylHx 可莉🅥 RuCu6 Keywos Sliverkiss ZenmoFeiShi xream 等",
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


def atomic_write_bytes(dest, data):
    # 临时文件 + os.replace 原子落盘，写一半崩了也不毁旧文件
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=dest.parent, prefix=dest.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.chmod(tmp, dest.stat().st_mode & 0o777 if dest.exists() else 0o644)
        os.replace(tmp, dest)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def atomic_write_text(dest, text):
    atomic_write_bytes(dest, text.encode("utf-8"))


def parse_mitm_hosts(line):
    # hostname 行统一解析：%APPEND% 在域名前/中/后都认，剥行尾 # 注释；
    # 不是 hostname 行返回 None
    match = re.match(r"\s*hostname\s*=\s*(.*)$", line, re.IGNORECASE)
    if not match:
        return None
    value = match.group(1).split("#", 1)[0]
    value = re.sub(r"%APPEND%", ",", value, flags=re.IGNORECASE)
    return [host.strip() for host in value.split(",") if host.strip()]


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
    for raw in open(path, encoding="utf-8-sig", errors="replace"):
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
        m = re.match(r"^\[([^\]]+)\]\s*(?:#.*)?$", line)
        if m:
            current = m.group(1).strip()
            sections.setdefault(current, [])
            continue
        # 上游内部说明注释和注释掉的规则不带入
        if current and line.strip() and not line.lstrip().startswith("#"):
            sections[current].append(line)
    return app, arguments, arguments_desc, sections


# github.com/<owner>/<repo>/raw/... 会 302 跳转，Loon 下载插件资源不跟跳转会整包失败，
# 合并成品统一换成 raw.githubusercontent.com 直链（raw/refs/heads/ 一并去掉 refs/heads/）
GITHUB_RAW_RE = re.compile(
    r"https://github\.com/([^/\s\"')\]]+)/([^/\s\"')\]]+)/raw/(?:refs/heads/)?"
)


def normalize_github_raw_urls(text):
    return GITHUB_RAW_RE.sub(r"https://raw.githubusercontent.com/\1/\2/", text)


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

    # 应用数骤降多半是源目录坏了，保留旧成品不覆盖
    if len(apps) < 200:
        print(f"::error::只合并到 {len(apps)} 个应用（正常 242 个），中止")
        return 1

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
        if section == "Script" and not line.lstrip().startswith("#"):
            # 脚本名统一改成应用名，= 右边原样保留；注释行不动
            line = re.sub(r"^[^=]+?(?=\s*=)", a["app"], line, count=1)
        return line

    # MITM 域名按应用顺序合并去重
    mitm_hosts = []
    seen = set()
    for a in apps:
        for line in a["sections"].get("MITM", []):
            hosts = parse_mitm_hosts(line)
            if hosts is None:
                print(f"::error::{a['file']} MITM 行无法解析：{line}")
                return 1
            for host in hosts:
                if host.lower() not in seen:
                    seen.add(host.lower())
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

    content = normalize_github_raw_urls("\n".join(lines) + "\n")

    # 核对：参数不重名（同名应用带同名参数会重复定义），占位符一一对应
    defined_list = [arg.partition(":")[0] for arg in merged_args]
    dup = sorted({k for k in defined_list if defined_list.count(k) > 1})
    if dup:
        print(f"::error::参数重名 {dup}，中止")
        return 1
    defined = set(defined_list)
    used = set(re.findall(r"\{\{\{([^}]+)\}\}\}", content))
    if defined != used:
        print(f"::error::参数与占位符对不上，未定义 {used - defined}，"
              f"未使用 {defined - used}")
        return 1

    # 内容没变就不动文件，#!date 也不刷
    old = None
    if os.path.exists(TARGET):
        old = open(TARGET, encoding="utf-8-sig").read()
        old_norm = re.sub(r"^#!date = .*$", date_placeholder, old,
                          flags=re.M)
        if old_norm == content:
            print(f"Blockads 无变化（{len(apps)} 个应用，"
                  f"MITM 域名 {len(mitm_hosts)} 个）")
            write_outputs(False, len(apps), len(mitm_hosts))
            return 0
        # 成品骤降多半是上游坏了，保留旧模块
        if len(content) < len(old) * 0.6:
            print("::error::合并结果比旧模块小 40% 以上，保留旧模块，中止")
            return 1

    beijing = timezone(timedelta(hours=8))
    date = datetime.now(beijing).strftime("%Y-%m-%d %H:%M:%S")
    content = content.replace(date_placeholder, f"#!date = {date}")
    atomic_write_text(TARGET, content)
    print(f"Blockads 已重新合并：{len(apps)} 个应用，"
          f"MITM 域名 {len(mitm_hosts)} 个，#!date = {date}")
    app_changes = describe_app_changes(
        old, content, [a["label"] for a in apps])
    print("软件变更：\n" + app_changes)
    write_outputs(True, len(apps), len(mitm_hosts), app_changes)
    return 0


# 按软件拆合并成品，供通知里报新增/删除/更新的是哪个软件。
# 指纹含各段里该软件的行和它的参数（参数键名以「应用名_」开头）。
def app_fingerprints(text):
    headers = []
    section = None
    for line in text.splitlines():
        m = re.match(r"^\[([^\]]+)\]\s*(?:#.*)?$", line)
        if m:
            section = m.group(1).strip()
            continue
        if (section and section != "MITM" and line.startswith("# ")
                and not line.startswith("# =")):
            headers.append(line[2:].strip())
    # 同名应用的标签带源文件名，参数前缀仍是应用名
    label_of = {}
    for label in headers:
        label_of.setdefault(label.split("（")[0], label)
    owners = sorted(label_of.items(), key=lambda item: -len(item[0]))

    apps = {}
    section = None
    app = None
    for line in text.splitlines():
        if line.startswith("#!arguments="):
            for item in split_arguments(line[len("#!arguments="):]):
                name = item.split(":", 1)[0]
                for owner, label in owners:
                    if name.startswith(owner + "_"):
                        apps.setdefault(label, []).append(("arguments", item))
                        break
            continue
        m = re.match(r"^\[([^\]]+)\]\s*(?:#.*)?$", line)
        if m:
            section = m.group(1).strip()
            app = None
            continue
        if section is None or section == "MITM":
            continue
        if line.startswith("# ="):
            continue
        if line.startswith("# "):
            app = line[2:].strip()
            apps.setdefault(app, [])
            continue
        if app is not None and line.strip():
            apps[app].append((section, line))
    return apps


def describe_app_changes(old_text, new_text, app_order):
    if old_text is None:
        return f"➕ 首次生成：{len(app_order)} 个应用"
    old_apps = app_fingerprints(old_text)
    new_apps = app_fingerprints(new_text)
    added = [a for a in app_order if a in new_apps and a not in old_apps]
    updated = [a for a in app_order
               if a in new_apps and a in old_apps
               and new_apps[a] != old_apps[a]]
    removed = [a for a in old_apps if a not in new_apps]
    lines = []
    if added:
        lines.append("➕ 新增：" + "、".join(added))
    if updated:
        lines.append("🔄更新：" + "、".join(updated))
    if removed:
        lines.append("🗑️删除：" + "、".join(removed))
    return "\n".join(lines) if lines else "- 无应用增删改（仅 MITM 域名或日期变化）"


def write_outputs(changed, app_count, mitm_count, app_changes=""):
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"changed={str(changed).lower()}\n")
            f.write(f"app_count={app_count}\n")
            f.write(f"mitm_count={mitm_count}\n")
            f.write("app_changes<<__APP_CHANGES_EOF__\n")
            f.write(app_changes + "\n")
            f.write("__APP_CHANGES_EOF__\n")


if __name__ == "__main__":
    sys.exit(main())
