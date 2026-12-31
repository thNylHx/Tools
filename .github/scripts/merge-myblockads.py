#!/usr/bin/env python3
# 按 .github/myblockads-sources.conf 拉取各软件模块，合并成 Surge/Module/MyBlockads.sgmodule
# 排序只认软件名拼音；脚本名统一为软件名，参数加软件名前缀，MITM 域名合并去重排序。
# 任一来源取不到或结构变了就中止、保留旧模块；内容无变化时不改文件（含 #!date）。

import http.client
import os
import re
import sys
import tempfile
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
# 后 8 条为重复规则：淘宝/天猫 acs 三域名的 AND 版两边都排除，
# 靠淘宝段 QUIC/TCP IP 段与脚本处理；tanx 被腾讯视频段覆盖，
# 菜鸟 amdc 被高德段 pre-matching 版覆盖。
EXCLUDED_LINES = {
    "DOMAIN-SUFFIX,jdjr.jd.com,REJECT,extended-matching",
    "DOMAIN-SUFFIX,jr.jd.com,REJECT,extended-matching",
    "AND,((DOMAIN,acs.m.taobao.com),(DEST-PORT,443),(NOT,((PROTOCOL,HTTPS)))),REJECT",
    "AND,((DOMAIN,guide-acs.m.taobao.com),(DEST-PORT,443),(NOT,((PROTOCOL,HTTPS)))),REJECT",
    "AND,((DOMAIN,trade-acs.m.taobao.com),(DEST-PORT,443),(NOT,((PROTOCOL,HTTPS)))),REJECT",
    "AND,((DOMAIN,acs.m.taobao.com),(PROTOCOL,QUIC)),REJECT",
    "AND,((DOMAIN,guide-acs.m.taobao.com),(PROTOCOL,QUIC)),REJECT",
    "AND,((DOMAIN,trade-acs.m.taobao.com),(PROTOCOL,QUIC)),REJECT",
    "DOMAIN-SUFFIX,tanx.com,REJECT",
    "DOMAIN,amdc.m.taobao.com,REJECT-NO-DROP",
}

# 排除名单比较时去掉空格，规则写法带不带空格都认得出
EXCLUDED_LINES_NOSPACE = {re.sub(r"\s+", "", line) for line in EXCLUDED_LINES}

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
    "盒马": "盒马_",
    "京东": "京东_",
    "猫眼": "猫眼_",
    "美团外卖": "美团外卖_",
    "拼多多": "拼多多_",
    "瑞幸咖啡": "瑞幸咖啡_",
    "腾讯视频": "腾讯视频_",
    "淘宝": "淘宝_",
    "天猫": "天猫_",
    "微博": "微博_",
    "优酷视频": "优酷视频_",
    "知乎": "知乎_",
    "中国移动": "中国移动_",
}



class MergeError(Exception):
    pass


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
    apps = []
    seen_apps = set()
    seen_keys = set()
    keys = []
    for lineno, raw in enumerate(
        CONF.read_text(encoding="utf-8-sig").splitlines(), start=1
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
        except (urllib.error.URLError, TimeoutError, OSError,
                http.client.HTTPException) as exc:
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
        match = re.match(r"^\[([^\]]+)\]\s*(?:#.*)?$", line)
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


def build_arguments(apps, parsed):
    arguments = []
    desc_parts = []
    for app, _key, _source in apps:
        meta, _sections = parsed[app]
        if "arguments" not in meta:
            continue
        prefix = ARG_PREFIX[app]
        pairs = []
        for item in split_arguments(meta["arguments"]):
            item = item.strip()
            if not item:
                continue
            name, _, default = item.partition(":")
            pairs.append((name.strip(), default.strip()))
            arguments.append((prefix + name.strip(), default.strip()))
        desc = meta.get("arguments-desc", "").strip()
        if app == "腾讯视频":
            desc = desc.replace("tabbar＝", f"{prefix}tabbar＝").replace(
                "参数名只能用英文，这是 Surge 的规定，值照样写中文。",
                "值照样写中文。",
            )
            desc_parts.append(desc)
        elif app in ("知乎", "优酷视频", "淘宝"):
            desc_parts.append(f"{app}参数（{prefix} 开头）：{desc}")
        elif app in ("大众点评", "盒马", "IT之家", "京东", "猫眼", "美团外卖", "拼多多", "瑞幸咖啡", "天猫", "微博", "中国移动"):
            # desc 里行首的参数名加前缀。
            for name, _default in pairs:
                desc = re.sub(
                    r"(?<![\w\u4e00-\u9fff])" + re.escape(name) + r"(?=[：:])",
                    prefix + name,
                    desc,
                )
                desc = desc.replace("\\n" + name + "：", "\\n" + prefix + name + "：")
                desc = desc.replace("\\n" + name + ": ", "\\n" + prefix + name + ": ")
                desc = desc.replace("\\n" + name + ":", "\\n" + prefix + name + ":")
                if desc.startswith(name + ":"):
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
        out.append(line)
    while out and not out[-1].strip():
        out.pop()
    return out


# 恢复 12306 上游注释掉的 Body Rewrite，斜杠转义同仓库现有写法。
BODY_REWRITE_12306 = [
    r"""http-response-jq (?i)^https:\/\/ad\.12306\.cn\/ad\/ser\/getAdList\/?(?:\?.*)?$ '. as $original | try (if type == "object" then del(.materialsList, .advertParam) else . end) catch $original'"""
]


# github.com/<owner>/<repo>/raw/... 会 302 跳转，Loon 下载插件资源不跟跳转会整包失败，
# 合并成品统一换成 raw.githubusercontent.com 直链（raw/refs/heads/ 一并去掉 refs/heads/）
GITHUB_RAW_RE = re.compile(
    r"https://github\.com/([^/\s\"')\]]+)/([^/\s\"')\]]+)/raw/(?:refs/heads/)?"
)


def normalize_github_raw_urls(text):
    return GITHUB_RAW_RE.sub(r"https://raw.githubusercontent.com/\1/\2/", text)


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
                if re.sub(r"\s+", "", stripped) in EXCLUDED_LINES_NOSPACE:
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
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            hosts = parse_mitm_hosts(line)
            if hosts is not None:
                for host in hosts:
                    if host.lower() not in seen_hosts:
                        seen_hosts.add(host.lower())
                        hostnames.append(host)
            elif re.match(r"\s*(h2|auto-quic-block)\s*=", line,
                          re.IGNORECASE):
                # 成品统一写 h2 = true / auto-quic-block = true，源里的跳过
                continue
            else:
                raise MergeError(f"{app} MITM 行无法解析：{line}")
    hostnames.sort(key=lambda host: host.lstrip("*.").lower())
    stats["MITM hostnames"] = (len(hostnames), len(hostnames))
    body.append("[MITM]")
    if hostnames:
        body.append("hostname = %APPEND% " + ", ".join(hostnames))
    body.append("h2 = true")
    body.append("auto-quic-block = true")
    body.append("")

    text = "\n".join(header + [""] + body)
    if not text.endswith("\n"):
        text += "\n"

    defined_list = [name for name, _default in arguments]
    dup = sorted({n for n in defined_list if defined_list.count(n) > 1})
    if dup:
        raise MergeError(f"参数重名 {dup}，中止")
    defined = set(defined_list)
    used = set(re.findall(r"\{\{\{([^}]+)\}\}\}", text))
    if defined != used:
        raise MergeError(
            f"参数与占位符对不上，未定义 {sorted(used - defined)}，"
            f"未使用 {sorted(defined - used)}，中止"
        )
    return normalize_github_raw_urls(text), stats, removed, len(arguments), len(hostnames)


# 按软件拆合并成品，供通知里报新增/删除/更新的是哪个软件。
# 指纹含各段里该软件的行和它的参数（参数按 ARG_PREFIX 前缀认领）。
def app_fingerprints(text):
    apps = {}
    section = None
    app = None
    prefixes = sorted(ARG_PREFIX.items(), key=lambda item: -len(item[1]))
    for line in text.splitlines():
        if line.startswith("#!arguments="):
            for item in split_arguments(line[len("#!arguments="):]):
                name = item.split(":", 1)[0]
                for owner, prefix in prefixes:
                    if name.startswith(prefix):
                        apps.setdefault(owner, []).append(("arguments", item))
                        break
            continue
        match = re.match(r"^\[([^\]]+)\]\s*(?:#.*)?$", line)
        if match:
            section = match.group(1).strip()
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
    return "\n".join(lines) if lines else "- 无软件增删改（仅 MITM 域名或日期变化）"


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
        parsed = {
            app: parse(app, fetch(app, source)) for app, _key, source in apps
        }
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
            print(f"MyBlockads 无变化（{len(apps)} 个软件，MITM 域名 {mitm_count} 个）")
            write_outputs(False, len(apps), mitm_count)
            return 0
        # 成品骤降多半是上游坏了，保留旧模块。
        if len(text) < len(old) * 0.6:
            print("::error::合并结果比旧模块小 40% 以上，保留旧模块，中止")
            return 1

    beijing = timezone(timedelta(hours=8))
    date = datetime.now(beijing).strftime("%Y-%m-%d %H:%M:%S")
    atomic_write_text(TARGET, text.replace(DATE_PLACEHOLDER, f"#!date = {date}"))
    print(f"MyBlockads 已重新合并：{len(apps)} 个软件，参数 {argument_count} 个，#!date = {date}")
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
