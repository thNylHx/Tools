#!/usr/bin/env python3
# 按 .github/myblockads-sources.conf 拉取各软件模块，合并成 Surge/Module/MyBlockads.sgmodule
# 排序只认软件名拼音；脚本名统一为软件名，参数加软件名前缀，MITM 域名合并去重排序。
# 任一来源取不到或结构变了就中止、保留旧模块；内容无变化时不改文件（含 #!date）。

import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CONF = REPO / ".github/myblockads-sources.conf"
TARGET = REPO / "Surge/Module/MyBlockads.sgmodule"
DATE_PLACEHOLDER = "#!date = __DATE__"

# 勿合并：两域名京东金融 App 自身在用，拦截会让基金页打不开。
EXCLUDED_LINES = {
    "DOMAIN-SUFFIX,jdjr.jd.com,REJECT,extended-matching",
    "DOMAIN-SUFFIX,jr.jd.com,REJECT,extended-matching",
}

SECTION_ORDER = [
    "Rule",
    "Header Rewrite",
    "Host",
    "URL Rewrite",
    "Body Rewrite",
    "Map Local",
    "Script",
    "MITM",
]

# 参数加软件名前缀防重名，脚本侧参数键不变。
ARG_PREFIX = {
    "大众点评": "大众点评_",
    "IT之家": "IT之家_",
    "京东": "京东_",
    "拼多多": "拼多多_",
    "淘宝": "淘宝_",
    "腾讯视频": "腾讯视频_",
    "微博": "微博_",
}

TAOBAO_ARG_DESC = {
    "hide_home_icon_bar": "首页隐藏金刚区图标栏（新人特惠 / 淘宝秒杀 / 领淘金币 / 阿里拍卖）",
    "tab_hide_shangou": "隐藏首页顶栏“闪购”频道",
    "tab_hide_guobu": "隐藏首页顶栏“国补”频道",
    "tab_hide_double12": "隐藏首页顶栏“双12 / 大促”频道",
    "tab_hide_fliggy": "隐藏首页顶栏“飞猪”频道",
    "tab_hide_chuanda": "隐藏首页顶栏“穿搭”频道",
    "tab_hide_jujia": "隐藏首页顶栏“居家”频道",
    "tab_hide_meishi": "隐藏首页顶栏“美食”频道",
    "tab_hide_shuma": "隐藏首页顶栏“数码”频道",
    "tab_hide_xinpin": "隐藏首页顶栏“新品”频道",
    "tab_hide_yundong": "隐藏首页顶栏“运动”频道",
    "tab_hide_meizhuang": "隐藏首页顶栏“美妆”频道",
    "tab_hide_huwai": "隐藏首页顶栏“户外”频道",
    "tab_hide_muying": "隐藏首页顶栏“母婴”频道",
    "tab_hide_qiche": "隐藏首页顶栏“汽车”频道",
    "tab_hide_yuanchandi": "隐藏首页顶栏“原产地”频道",
    "mine_hide_coupon_card": "“我的淘宝”隐藏“领券中心”卡片",
}


class MergeError(Exception):
    pass


def load_sources():
    apps = []
    seen_apps = set()
    seen_keys = set()
    keys = []
    for lineno, raw in enumerate(
        CONF.read_text(encoding="utf-8").splitlines(), start=1
    ):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = [f.strip() for f in line.split("|")]
        if len(fields) not in (3, 4) or not all(fields[:3]):
            raise MergeError(f"{CONF.name} 第 {lineno} 行格式不对：{raw}")
        app, key, source = fields[:3]
        mark = fields[3] if len(fields) == 4 else ""
        if mark not in ("", "skip"):
            raise MergeError(f"{CONF.name} 第 {lineno} 行未知标记：{mark}")
        if not re.fullmatch(r"[A-Za-z0-9]+", key):
            raise MergeError(f"{CONF.name} 第 {lineno} 行排序键不对：{key}")
        if app in seen_apps or key.lower() in seen_keys:
            raise MergeError(f"{CONF.name} 第 {lineno} 行软件名或排序键重复：{app}")
        if not source.startswith("https://"):
            path = Path(source)
            if path.is_absolute() or ".." in path.parts:
                raise MergeError(f"{CONF.name} 第 {lineno} 行来源路径不对：{source}")
            if mark != "skip" and not (REPO / path).is_file():
                raise MergeError(f"{app} 的来源文件不存在：{source}")
        seen_apps.add(app)
        seen_keys.add(key.lower())
        keys.append(key.lower())
        if mark != "skip":
            apps.append((app, key, source))
    if keys != sorted(keys):
        raise MergeError(f"{CONF.name} 没按拼音排序键排好，中止")
    if not apps:
        raise MergeError(f"{CONF.name} 没有要合并的来源，中止")
    return apps


def fetch(app, source):
    if not source.startswith("https://"):
        return (REPO / source).read_bytes()
    last_error = None
    for attempt in range(3):
        try:
            request = urllib.request.Request(
                source, headers={"User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read()
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
    raise MergeError(f"{app} 来源拉取失败（{source}）：{last_error}")


def parse(app, data):
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise MergeError(f"{app} 来源不是 UTF-8 文本：{exc}") from exc
    meta = {}
    sections = {}
    current = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if line.startswith("#!"):
            body = line[2:]
            if "=" in body:
                name, value = body.split("=", 1)
                meta[name.strip()] = value.strip()
            continue
        match = re.match(r"^\[(.+)\]\s*$", line)
        if match:
            current = match.group(1).strip()
            sections.setdefault(current, [])
            continue
        if current is not None:
            sections[current].append(line)
    for lines in sections.values():
        while lines and not lines[0].strip():
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()
    unknown = set(sections) - set(SECTION_ORDER)
    if unknown:
        raise MergeError(f"{app} 有未知段 {sorted(unknown)}，合并会丢弃，中止")
    if "arguments" in meta and app not in ARG_PREFIX:
        raise MergeError(f"{app} 新增了模块参数，ARG_PREFIX 里没有它的前缀，中止")
    if not any(has_active(lines) for lines in sections.values()):
        raise MergeError(f"{app} 来源没有可用段落，中止")
    return meta, sections


def has_active(lines):
    return any(line.strip() and not line.lstrip().startswith("#") for line in lines)


def build_arguments(apps, parsed):
    arguments = []
    desc_parts = []
    for app, _key, _source in apps:
        meta, _sections = parsed[app]
        if "arguments" not in meta:
            continue
        prefix = ARG_PREFIX[app]
        pairs = []
        for item in meta["arguments"].split(","):
            item = item.strip()
            if not item:
                continue
            name, _, default = item.partition(":")
            pairs.append((name.strip(), default.strip()))
            arguments.append((prefix + name.strip(), default.strip()))
        desc = meta.get("arguments-desc", "").strip()
        if app == "淘宝":
            # 淘宝 desc 逐参数展开。
            lines = []
            for name, _default in pairs:
                meaning = TAOBAO_ARG_DESC.get(name, name)
                lines.append(
                    f"{prefix}{name}: {meaning}\\ntrue=隐藏（默认），false=保留"
                )
            desc_parts.append("\\n\\n".join(lines))
        elif app == "腾讯视频":
            desc = desc.replace("tabbar＝", f"{prefix}tabbar＝").replace(
                "参数名只能用英文，这是 Surge 的规定，值照样写中文。",
                "值照样写中文。",
            )
            desc_parts.append(desc)
        elif app in ("大众点评", "IT之家", "京东", "拼多多", "微博"):
            # desc 里行首的参数名加前缀。
            for name, _default in pairs:
                desc = re.sub(
                    r"(?<![\w\u4e00-\u9fff])" + re.escape(name) + r"(?=[：:])",
                    prefix + name,
                    desc,
                )
                desc = desc.replace("\\n" + name + "：", "\\n" + prefix + name + "：")
                desc = desc.replace("\\n" + name + ": ", "\\n" + prefix + name + ": ")
                if desc.startswith(name + ": "):
                    desc = prefix + desc
            desc_parts.append(desc)
        else:
            desc_parts.append(desc)
    return arguments, desc_parts


def transform(app, section, lines):
    prefix = ARG_PREFIX.get(app, "")
    out = []
    for line in lines:
        # 12306 上游注释掉的 Body Rewrite 在下方恢复，先跳过。
        if app == "12306" and section == "Rule" and (
            "Body Rewrite" in line or "http-response-jq" in line
        ):
            continue
        if section == "URL Rewrite" and line.rstrip().endswith(" _ reject"):
            line = line.rstrip()[: -len(" _ reject")] + " - reject"
        if prefix:
            line = re.sub(
                r"\{\{\{(.+?)\}\}\}",
                lambda m: "{{{" + prefix + m.group(1) + "}}}",
                line,
            )
        # 脚本名统一改成软件名。
        if (
            section == "Script"
            and line.strip()
            and not line.lstrip().startswith("#")
            and " = " in line
        ):
            line = app + " = " + line.split(" = ", 1)[1]
        if app == "淘宝" and section == "Script":
            # 参数值改接模块参数，开关才生效。
            for name in TAOBAO_ARG_DESC:
                line = line.replace(
                    f"{name}=true", name + "={{{" + prefix + name + "}}}"
                )
        out.append(line)
    while out and not out[-1].strip():
        out.pop()
    return out


# 恢复 12306 上游注释掉的 Body Rewrite，斜杠转义同仓库现有写法。
BODY_REWRITE_12306 = [
    r"""http-response-jq (?i)^https:\/\/ad\.12306\.cn\/ad\/ser\/getAdList\/?(?:\?.*)?$ '. as $original | try (if type == "object" then del(.materialsList, .advertParam) else . end) catch $original'"""
]


def build(apps, parsed):
    arguments, desc_parts = build_arguments(apps, parsed)
    header = [
        "#!name = Block Ads | 自用去广告模块",
        "#!desc = 自用去广告规则合集",
        "#!author = thNylHx RuCu6 Keywos fmz200 可莉🅥 QingRex Hey-sayiwanna 杏九",
        "#!category = Block Ads",
        "#!tag = 广告拦截模块",
        DATE_PLACEHOLDER,
        "#!arguments=" + ",".join(f"{name}:{default}" for name, default in arguments),
        "#!arguments-desc=" + "\\n\\n".join(desc_parts),
    ]

    stats = {}
    removed = []
    body = []
    pinyin = {app: key for app, key, _source in apps}
    for section in SECTION_ORDER:
        if section == "MITM":
            continue
        blocks = []
        seen = set()
        total = 0
        for app, _key, _source in apps:
            _meta, sections = parsed[app]
            if app == "12306" and section == "Body Rewrite":
                lines = BODY_REWRITE_12306
            else:
                if section not in sections:
                    continue
                lines = transform(app, section, sections[section])
            if not has_active(lines):
                continue
            kept = []
            for line in lines:
                stripped = line.strip()
                if stripped in EXCLUDED_LINES:
                    removed.append((section, app, f"EXCLUDED {stripped}"))
                    continue
                if stripped and not stripped.startswith("#"):
                    total += 1
                    if stripped in seen:
                        removed.append((section, app, stripped))
                        continue
                    seen.add(stripped)
                kept.append(line)
            while kept and not kept[-1].strip():
                kept.pop()
            if has_active(kept):
                blocks.append((app, kept))
        if not blocks:
            continue
        stats[section] = (total, len(seen))
        body.append(f"[{section}]")
        current_letter = None
        for app, kept in blocks:
            letter = pinyin[app][0].upper()
            if letter.isdigit():
                letter = "0"
            if letter != current_letter:
                if current_letter is not None:
                    body.append("")
                body.append(f"# ======= {letter} ======= #")
                current_letter = letter
            body.append(f"# {app}")
            body.extend(
                line
                for line in kept
                if line.strip() and not line.lstrip().startswith("#")
            )
        body.append("")

    hostnames = []
    seen_hosts = set()
    for app, _key, _source in apps:
        _meta, sections = parsed[app]
        for line in sections.get("MITM", []):
            if line.startswith("hostname"):
                if "%APPEND%" not in line:
                    raise MergeError(f"{app} MITM hostname 行无法解析：{line}")
                for host in line.split("%APPEND%", 1)[1].split(","):
                    host = host.strip()
                    if host and host.lower() not in seen_hosts:
                        seen_hosts.add(host.lower())
                        hostnames.append(host)
    hostnames.sort(key=lambda host: host.lstrip("*.").lower())
    stats["MITM hostnames"] = (len(hostnames), len(hostnames))
    body.append("[MITM]")
    body.append("hostname = %APPEND% " + ", ".join(hostnames))
    body.append("h2 = true")
    body.append("auto-quic-block = true")
    body.append("")

    text = "\n".join(header + [""] + body)
    if not text.endswith("\n"):
        text += "\n"

    defined = {name for name, _default in arguments}
    used = set(re.findall(r"\{\{\{([^}]+)\}\}\}", text))
    if defined != used:
        raise MergeError(
            f"参数与占位符对不上，未定义 {sorted(used - defined)}，"
            f"未使用 {sorted(defined - used)}，中止"
        )
    return text, stats, removed, len(arguments), len(hostnames)


def write_outputs(changed, app_count, mitm_count):
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"changed={str(changed).lower()}\n")
            handle.write(f"app_count={app_count}\n")
            handle.write(f"mitm_count={mitm_count}\n")


def main():
    try:
        apps = load_sources()
        parsed = {
            app: parse(app, fetch(app, source)) for app, _key, source in apps
        }
        text, stats, removed, argument_count, mitm_count = build(apps, parsed)
    except MergeError as exc:
        print(f"::error::{exc}")
        return 1

    # 内容没变就不动文件，#!date 也不刷。
    if TARGET.exists():
        old = TARGET.read_text(encoding="utf-8")
        old_norm = re.sub(r"^#!date = .*$", DATE_PLACEHOLDER, old, flags=re.MULTILINE)
        if old_norm == text:
            print(f"MyBlockads 无变化（{len(apps)} 个软件，MITM 域名 {mitm_count} 个）")
            write_outputs(False, len(apps), mitm_count)
            return 0
        # 成品骤降多半是上游坏了，保留旧模块。
        if len(text) < len(old) * 0.6:
            print("::error::合并结果比旧模块小 40% 以上，保留旧模块，中止")
            return 1

    beijing = timezone(timedelta(hours=8))
    date = datetime.now(beijing).strftime("%Y-%m-%d %H:%M:%S")
    TARGET.write_text(text.replace(DATE_PLACEHOLDER, f"#!date = {date}"), encoding="utf-8")
    print(f"MyBlockads 已重新合并：{len(apps)} 个软件，参数 {argument_count} 个，#!date = {date}")
    for section, (total, unique) in stats.items():
        print(f"[{section}] lines={total} unique={unique}")
    print(f"removed_duplicates_or_excluded={len(removed)}")
    for section, app, line in removed:
        print(f"  [{section}] {app}: {line[:160]}")
    write_outputs(True, len(apps), mitm_count)
    return 0


if __name__ == "__main__":
    sys.exit(main())
