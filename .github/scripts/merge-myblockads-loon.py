#!/usr/bin/env python3
# 按 .github/myblockads-sources.conf 合并 Loon 版 My 合集，写 Loon/Plugin/MyBlockads.plugin
# 与 Surge 版 MyBlockads 同一份来源清单，清单第四栏区分代理软件，只合并标了 loon 的软件；
# 每个软件取它对应的 Loon 插件：
# ikelee/xingjiu29/Hey-sayiwanna 用原生插件，zhiaon 用转换好的插件，
# 清单里的外链 Surge 模块经 Script-Hub beta 转成 Loon 插件再合并。
# 参数统一加软件名前缀防重名，引用处（argument={}、${}、{{{}}}）同步改名；
# MitM 域名合并去重排序。任一来源取不到或结构变了就中止、保留旧插件；
# 内容无变化时不改文件（含 #!date）。
# 用法：先起 Script-Hub beta 服务，再运行 merge-myblockads-loon.py

import os
import re
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, unquote

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from myblockads_sources import MergeError  # noqa: E402
from myblockads_sources import load_sources as _load_platform_sources  # noqa: E402
TARGET = REPO / "Loon/Plugin/MyBlockads.plugin"
SCRIPT_HUB_URL = os.environ.get("SCRIPT_HUB_URL", "http://127.0.0.1:9101")
DATE_PLACEHOLDER = "#!date = __DATE__"

# 与 Surge 版 merge-myblockads.py 同一份排除名单（比较时去掉空格，
# Loon 插件规则写法带不带空格都有）。京东两域名金融 App 自身在用；
# 淘宝/天猫 acs 三域名 AND 版与菜鸟 amdc、腾讯 tanx 为重复规则。
EXCLUDED_LINES = {
    "DOMAIN-SUFFIX,jdjr.jd.com,REJECT,extended-matching",
    "DOMAIN-SUFFIX,jr.jd.com,REJECT,extended-matching",
    "DOMAIN-SUFFIX,jdjr.jd.com,REJECT",
    "DOMAIN-SUFFIX,jr.jd.com,REJECT",
    "AND,((DOMAIN,acs.m.taobao.com),(DEST-PORT,443),(NOT,((PROTOCOL,HTTPS)))),REJECT",
    "AND,((DOMAIN,guide-acs.m.taobao.com),(DEST-PORT,443),(NOT,((PROTOCOL,HTTPS)))),REJECT",
    "AND,((DOMAIN,trade-acs.m.taobao.com),(DEST-PORT,443),(NOT,((PROTOCOL,HTTPS)))),REJECT",
    "AND,((DOMAIN,acs.m.taobao.com),(PROTOCOL,QUIC)),REJECT",
    "AND,((DOMAIN,guide-acs.m.taobao.com),(PROTOCOL,QUIC)),REJECT",
    "AND,((DOMAIN,trade-acs.m.taobao.com),(PROTOCOL,QUIC)),REJECT",
    "DOMAIN-SUFFIX,tanx.com,REJECT",
    "DOMAIN,amdc.m.taobao.com,REJECT-NO-DROP",
}

SECTION_ORDER = ["Argument", "Rule", "Rewrite", "Script", "Host", "MitM"]
SECTION_ALIASES = {"mitm": "MitM", "argument": "Argument", "rule": "Rule",
                   "rewrite": "Rewrite", "script": "Script", "host": "Host"}
ARG_DEF_RE = re.compile(r"^(\w+)\s*=\s*(?:switch|input|select)\b")

# 上游转换后参数 tag/desc 只剩英文参数名（zhiaon YouTube），合并时换成中文说明；
# 参数名本身不改，脚本引用不受影响。desc 里不能有英文逗号，会被当字段分隔
ARG_LABELS = {
    ("YouTube", "background_playback"): (
        "后台播放", "尝试保留后台播放，切换 App 或锁屏后继续播放音频"),
    ("YouTube", "playback_region"): (
        "播放地区", "调整播放请求中的客户端地区字段，original 保持当前地区"),
    ("YouTube", "translation_enabled"): (
        "字幕翻译", "改写已有字幕轨道的目标语言，视频没有字幕时不生成"),
    ("YouTube", "translation_target"): (
        "字幕目标语言", "字幕翻译的目标语言，如 zh-CN、en-US"),
    ("YouTube", "hide_home_shorts"): (
        "隐藏首页 Shorts", "尝试移除首页的 Shorts 栏"),
    ("YouTube", "log_enabled"): (
        "记录日志", "记录请求日志用于排查问题，日常建议关闭"),
    ("YouTube", "log_level"): (
        "日志级别", "日志详细程度：info / debug / warn / error"),
    ("YouTube", "capture_budget"): (
        "日志容量上限", "日志记录的容量上限，单位 MB"),
}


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


def load_sources():
    # 清单第四栏区分代理软件，只取标了 loon（或 all / 空白 / -其他平台）的软件
    return _load_platform_sources(REPO, "loon")


def conf_plugin_map(conf_name):
    # 来源清单「Surge 模块名 | 上游插件地址」-> 模块名到插件文件名的映射
    mapping = {}
    conf = REPO / ".github" / conf_name
    for raw in conf.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        module, url = [p.strip() for p in line.split("|")]
        name = unquote(url.rsplit("/", 1)[-1])
        if not name.lower().endswith((".plugin", ".lpx")):
            name += ".plugin"
        mapping[module] = name
    return mapping


IKELEE_PLUGINS = conf_plugin_map("ikelee-sources.conf")
XINGJIU_PLUGINS = conf_plugin_map("xingjiu29-sources.conf")


def loon_source(app, source):
    # Surge 来源路径 -> 对应 Loon 插件的仓库内路径；外链返回 None，走转换
    if source.startswith("https://"):
        return None
    parts = Path(source).parts
    if len(parts) != 3 or parts[0] != "Surge":
        raise MergeError(f"{app} 来源路径认不出对应的 Loon 插件：{source}")
    _surge, origin, module = parts
    if origin == "ikelee":
        name = IKELEE_PLUGINS.get(module)
        if not name:
            raise MergeError(f"{app} 在 ikelee-sources.conf 里找不到 {module}")
        return REPO / "Loon/ikelee" / name
    if origin == "xingjiu29":
        name = XINGJIU_PLUGINS.get(module)
        if not name:
            raise MergeError(f"{app} 在 xingjiu29-sources.conf 里找不到 {module}")
        return REPO / "Loon/xingjiu29" / name
    if origin in ("Hey-sayiwanna", "zhiaon"):
        return REPO / "Loon" / origin / (Path(module).stem + ".plugin")
    raise MergeError(f"{app} 来源路径认不出对应的 Loon 插件：{source}")


def fetch(app, source):
    local = loon_source(app, source)
    if local is not None:
        if not local.is_file():
            raise MergeError(f"{app} 的 Loon 插件不存在：{local.relative_to(REPO)}")
        return local.read_bytes()
    # 外链 Surge 模块经 Script-Hub beta 转 Loon 插件
    hub_url = (
        f"{SCRIPT_HUB_URL}/file/_start_/{source}/_end_/{quote(app + '.plugin')}"
        "?type=surge-module&target=loon-plugin"
    )
    last_error = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(hub_url, timeout=90) as response:
                return response.read()
        except Exception as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
    raise MergeError(f"{app} 外链模块转换失败（{source}）：{last_error}")


def parse(app, data):
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise MergeError(f"{app} 来源不是 UTF-8 文本：{exc}") from exc
    sections = {}
    current = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if line.startswith("#!"):
            continue
        match = re.match(r"^\[([^\]]+)\]\s*(?:#.*)?$", line)
        if match:
            name = match.group(1).strip()
            current = SECTION_ALIASES.get(name.lower(), name)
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
    if not any(has_active(lines) for lines in sections.values()):
        raise MergeError(f"{app} 来源没有可用段落，中止")
    return sections


def has_active(lines):
    return any(line.strip() and not line.lstrip().startswith("#") for line in lines)


def argument_names(app, sections):
    names = []
    for line in sections.get("Argument", []):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = ARG_DEF_RE.match(line.strip())
        if not match:
            raise MergeError(f"{app} 参数行认不出：{line}")
        names.append(match.group(1))
    if len(names) != len(set(names)):
        raise MergeError(f"{app} 参数重名，中止")
    return names


def rename_references(line, app, names):
    # 参数引用三种写法：argument={a,b}、argument=[{a},{b}]、${a}、{{{a}}}
    if not names:
        return line
    prefix = app + "_"
    name_set = set(names)

    def brace_list(match):
        items = [item.strip() for item in match.group(2).split(",")]
        return match.group(1) + "{" + ",".join(
            prefix + item if item in name_set else item for item in items
        ) + "}"

    line = re.sub(r"(argument\s*=\s*)\{([^}]*)\}", brace_list, line)
    line = re.sub(
        r"\{\{\{\s*(\w+)\s*\}\}\}",
        lambda m: "{{{" + prefix + m.group(1) + "}}}"
        if m.group(1) in name_set else m.group(0),
        line,
    )
    line = re.sub(
        r"\$\{\s*(\w+)\s*\}",
        lambda m: "${" + prefix + m.group(1) + "}"
        if m.group(1) in name_set else m.group(0),
        line,
    )
    def brace_array(match):
        inner = re.sub(
            r"\{\s*(\w+)\s*\}",
            lambda m: "{" + prefix + m.group(1) + "}"
            if m.group(1) in name_set else m.group(0),
            match.group(2),
        )
        return match.group(1) + "[" + inner + "]"

    line = re.sub(r"(argument\s*=\s*)\[([^\]]*)\]", brace_array, line)
    return line


def used_arguments(sections):
    used = set()
    for section, lines in sections.items():
        if section == "Argument":
            continue
        for line in lines:
            for group in re.findall(r"argument\s*=\s*\{([^}]*)\}", line):
                used.update(
                    item.strip() for item in group.split(",") if item.strip()
                )
            used.update(re.findall(r"\{\{\{\s*(\w+)\s*\}\}\}", line))
            used.update(re.findall(r"\$\{\s*(\w+)\s*\}", line))
            for group in re.findall(r"argument\s*=\s*\[([^\]]*)\]", line):
                used.update(re.findall(r"\{\s*(\w+)\s*\}", group))
    return used


def transform(app, section, lines, names):
    out = []
    for line in lines:
        if section == "Argument":
            match = ARG_DEF_RE.match(line.strip())
            if match:
                line = re.sub(
                    r"^(\s*)" + re.escape(match.group(1)) + r"\b",
                    r"\g<1>" + app + "_" + match.group(1),
                    line,
                    count=1,
                )
                label = ARG_LABELS.get((app, match.group(1)))
                if label:
                    tag, desc = label
                    line = re.sub(r"tag\s*=\s*[^,]*", f"tag={tag}", line, count=1)
                    line = re.sub(r"desc\s*=.*$", f"desc={desc}", line, count=1)
                # 显示名加软件名前缀，各软件的参数混在一个列表里能分清是谁的
                line = re.sub(
                    r"(tag\s*=\s*)(?!" + re.escape(app) + r")",
                    r"\g<1>" + app + "-",
                    line,
                    count=1,
                )
        else:
            line = rename_references(line, app, names)
        out.append(line)
    while out and not out[-1].strip():
        out.pop()
    return out


# github.com/<owner>/<repo>/raw/... 会 302 跳转，Loon 下载插件资源不跟跳转会整包失败，
# 合并成品统一换成 raw.githubusercontent.com 直链（raw/refs/heads/ 一并去掉 refs/heads/）
GITHUB_RAW_RE = re.compile(
    r"https://github\.com/([^/\s\"')\]]+)/([^/\s\"')\]]+)/raw/(?:refs/heads/)?"
)


def normalize_github_raw_urls(text):
    return GITHUB_RAW_RE.sub(r"https://raw.githubusercontent.com/\1/\2/", text)


def build(apps, parsed):
    header = [
        "#!name = Block Ads | 自用去广告插件",
        "#!desc = 自用去广告规则合集",
        "#!author = thNylHx 可莉🅥 杏九 Hey-sayiwanna zhiaon RuCu6 Sliverkiss SummerSun",
        "#!tag = 广告拦截插件",
        DATE_PLACEHOLDER,
    ]

    stats = {}
    removed = []
    body = []
    pinyin = {app: key for app, key, _source in apps}
    argument_count = 0
    for section in SECTION_ORDER:
        if section == "MitM":
            continue
        blocks = []
        seen = set()
        total = 0
        for app, _key, _source in apps:
            sections, names = parsed[app]
            if section not in sections:
                continue
            lines = transform(app, section, sections[section], names)
            if not has_active(lines):
                continue
            kept = []
            for line in lines:
                stripped = line.strip()
                # 规则行去空格后比较，写法带不带空格都认得出重复和排除项
                key = stripped.replace(" ", "") if section == "Rule" else stripped
                if key in EXCLUDED_LINES:
                    removed.append((section, app, f"EXCLUDED {stripped}"))
                    continue
                if stripped and not stripped.startswith("#"):
                    total += 1
                    if key in seen:
                        removed.append((section, app, stripped))
                        continue
                    seen.add(key)
                kept.append(line)
            while kept and not kept[-1].strip():
                kept.pop()
            if has_active(kept):
                blocks.append((app, kept))
                if section == "Argument":
                    argument_count += len(names)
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
        sections, _names = parsed[app]
        for line in sections.get("MitM", []):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            hosts = parse_mitm_hosts(line)
            if hosts is None:
                raise MergeError(f"{app} MitM 行无法解析：{line}")
            for host in hosts:
                if host.lower() not in seen_hosts:
                    seen_hosts.add(host.lower())
                    hostnames.append(host)
    hostnames.sort(key=lambda host: host.lstrip("*.").lower())
    stats["MitM hostnames"] = (len(hostnames), len(hostnames))
    if hostnames:
        body.append("[MitM]")
        body.append("hostname = " + ", ".join(hostnames))
        body.append("")

    text = normalize_github_raw_urls("\n".join(header + [""] + body))
    if not text.endswith("\n"):
        text += "\n"

    # 成品核对：参数不重名（去重会吞掉重复定义行，按来源名单先查），
    # 定义与引用一一对应（url 是内置变量）
    defined_list = [f"{app}_{name}" for app, _k, _s in apps
                    for name in parsed[app][1]]
    dup = sorted({n for n in defined_list if defined_list.count(n) > 1})
    if dup:
        raise MergeError(f"参数重名 {dup}，中止")
    final_sections = {}
    current = None
    for line in text.splitlines():
        header_match = re.match(r"^\[([^\]]+)\]\s*(?:#.*)?$", line)
        if header_match:
            current = header_match.group(1).strip()
            final_sections.setdefault(current, [])
            continue
        if current is not None:
            final_sections[current].append(line)
    defined = set()
    for line in final_sections.get("Argument", []):
        match = ARG_DEF_RE.match(line.strip())
        if match:
            defined.add(match.group(1))
    used = used_arguments(final_sections) - {"url"}
    if defined != used:
        raise MergeError(
            f"参数与引用对不上，未定义 {sorted(used - defined)}，"
            f"未使用 {sorted(defined - used)}，中止"
        )
    return text, stats, removed, argument_count, len(hostnames)


# 按软件拆合并成品，供通知里报新增/删除/更新的是哪个软件。
# 指纹含各段里该软件的行（Argument 段也按 # 软件名 注释认领）。
def app_fingerprints(text):
    apps = {}
    section = None
    app = None
    for line in text.splitlines():
        match = re.match(r"^\[([^\]]+)\]\s*(?:#.*)?$", line)
        if match:
            section = match.group(1).strip()
            app = None
            continue
        if section is None or section == "MitM":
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
        return f"➕ 首次生成：{len(app_order)} 个软件"
    old_apps = app_fingerprints(old_text)
    new_apps = app_fingerprints(new_text)
    added = [app for app in app_order if app in new_apps and app not in old_apps]
    updated = [
        app
        for app in app_order
        if app in new_apps
        and app in old_apps
        and new_apps[app] != old_apps[app]
    ]
    removed = [app for app in old_apps if app not in new_apps]
    lines = []
    if added:
        lines.append("➕ 新增：" + "、".join(added))
    if updated:
        lines.append("🔄更新：" + "、".join(updated))
    if removed:
        lines.append("🗑️删除：" + "、".join(removed))
    return "\n".join(lines) if lines else "- 无软件增删改（仅 MitM 域名或日期变化）"


def write_outputs(changed, app_count, mitm_count, app_changes=""):
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"changed={str(changed).lower()}\n")
            handle.write(f"app_count={app_count}\n")
            handle.write(f"mitm_count={mitm_count}\n")
            handle.write("app_changes<<__APP_CHANGES_EOF__\n")
            handle.write(app_changes + "\n")
            handle.write("__APP_CHANGES_EOF__\n")


def main():
    try:
        apps = load_sources()
        parsed = {}
        for app, _key, source in apps:
            sections = parse(app, fetch(app, source))
            names = argument_names(app, sections)
            used = used_arguments(sections)
            undefined = sorted(used - set(names) - {"url"})
            if undefined:
                raise MergeError(f"{app} 引用了未定义参数 {undefined}，中止")
            parsed[app] = (sections, names)
        text, stats, removed, argument_count, mitm_count = build(apps, parsed)
    except MergeError as exc:
        print(f"::error::{exc}")
        return 1

    # 内容没变就不动文件，#!date 也不刷。
    old = None
    if TARGET.exists():
        old = TARGET.read_text(encoding="utf-8")
        old_norm = re.sub(r"^#!date = .*$", DATE_PLACEHOLDER, old, flags=re.MULTILINE)
        if old_norm == text:
            print(f"Loon MyBlockads 无变化（{len(apps)} 个软件，MITM 域名 {mitm_count} 个）")
            write_outputs(False, len(apps), mitm_count)
            return 0
        # 成品骤降多半是上游坏了，保留旧插件。
        if len(text) < len(old) * 0.6:
            print("::error::合并结果比旧插件小 40% 以上，保留旧插件，中止")
            return 1

    beijing = timezone(timedelta(hours=8))
    date = datetime.now(beijing).strftime("%Y-%m-%d %H:%M:%S")
    atomic_write_text(TARGET, text.replace(DATE_PLACEHOLDER, f"#!date = {date}"))
    print(f"Loon MyBlockads 已重新合并：{len(apps)} 个软件，参数 {argument_count} 个，#!date = {date}")
    for section, (total, unique) in stats.items():
        print(f"[{section}] lines={total} unique={unique}")
    print(f"removed_duplicates_or_excluded={len(removed)}")
    for section, app, line in removed:
        print(f"  [{section}] {app}: {line[:160]}")
    app_changes = describe_app_changes(old, text, [app for app, _k, _s in apps])
    print("软件变更：\n" + app_changes)
    write_outputs(True, len(apps), mitm_count, app_changes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
