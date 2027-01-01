#!/usr/bin/env python3
# 从四个模块目录的 [Rule] 段提取去广告规则，生成 Ruleset/Surge/Block/BlockAds.list
# 来源：Surge/ikelee（只要 *_ads.sgmodule）、Surge/xingjiu29、Surge/Hey-sayiwanna、
# Surge/zhiaon（后三者按 #!name 含去广告/净化/Pure/AdBlock 过滤）。
# 只收 REJECT 规则：剥策略后缀，DIRECT 放行规则不进规则集，SCRIPT/参数占位符跳过。
# 按应用名拼音分组，全局去重（同一规则只留首个应用下）。
# 内容无变化时不改文件（含更新时间），避免无意义提交。
# 依赖：pypinyin（pip install pypinyin==0.55.0）

import os
import re
import sys
import tempfile
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from pypinyin import lazy_pinyin

TARGET = Path("Ruleset/Surge/Block/BlockAds.list")

# ikelee 排除名单与 merge-blockads.py 一致：删过的不要加回来
IKELEE_EXCLUDED = {
    "Bilibili_ads.sgmodule",       # 哔哩哔哩
    "BiliComic_ads.sgmodule",      # 哔哩哔哩漫画
    "YouTube_ads.sgmodule",        # YouTube
    "EasyBike_ads.sgmodule",       # 哈罗
    "Tencent_Video_ads.sgmodule",  # 腾讯视频
    "TubeMax_ads.sgmodule",        # TubeMax
}

# (目录, 文件名过滤)；ikelee 只取 *_ads，其余按模块名过滤
SOURCES = [
    ("Surge/ikelee", lambda name, mod_name: name.endswith("_ads.sgmodule")),
    ("Surge/xingjiu29", None),
    ("Surge/Hey-sayiwanna", lambda name, mod_name: "Pure" in name or "AdBlock" in name),
    ("Surge/zhiaon", None),
]

# 规则排除名单：误杀/自用要放行的域名，删过的不要加回来
EXCLUDED_RULES = {
    "DOMAIN-SUFFIX,jdjr.jd.com",  # 京东金融
    "DOMAIN-SUFFIX,jr.jd.com",    # 京东金融
}

AD_NAME_RE = re.compile(r"去广告|净化|广告拦截|pure|adblock", re.I)
ALLOWED_TYPES = {
    "DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "DOMAIN-WILDCARD",
    "IP-CIDR", "IP-CIDR6", "IP-ASN", "URL-REGEX", "USER-AGENT",
    "AND", "OR", "NOT", "PROCESS-NAME", "GEOIP", "DEST-PORT",
}
# 策略后缀：,REJECT / ,DIRECT 及后续选项（extended-matching 等）
POLICY_RE = re.compile(
    r",(REJECT|DIRECT|REJECT-DROP|REJECT-NO-DROP|REJECT-TINYGIF)"
    r"(,(extended-matching|pre-matching|no-resolve))*$",
    re.I,
)


def app_name(mod_name, filename):
    name = mod_name.strip().rstrip("！!")
    if name.startswith("Hey"):
        name = name[3:].strip()
    for suffix in ("去广告", "净化", "广告拦截", "Pure", "AdBlock", "adblock"):
        if name.lower().endswith(suffix.lower()):
            name = name[: -len(suffix)].strip()
            break
    return name or Path(filename).stem.replace("_ads", "")


def sort_key(name):
    parts = []
    for ch in name:
        if ch.isascii():
            parts.append(ch.lower())
        else:
            parts.extend(lazy_pinyin(ch))
    return "".join(parts)


def parse_module(path):
    mod_name = ""
    rules = []
    in_rule = False
    for line in path.read_text(errors="ignore").splitlines():
        s = line.strip()
        if s.startswith("#!name"):
            mod_name = s.split("=", 1)[1].strip() if "=" in s else ""
            continue
        m = re.match(r"^\[([^\]]+)\]", s)
        if m:
            in_rule = m.group(1).strip().lower() == "rule"
            continue
        if in_rule and s and not s.startswith("#"):
            rules.append(s)
    return mod_name, rules


def clean_rule(raw, stats):
    if "{{{" in raw:
        stats["placeholder"] += 1
        return None
    m = POLICY_RE.search(raw)
    if m:
        if m.group(1).upper() == "DIRECT":
            stats["direct"] += 1
            return None
        raw = raw[: m.start()]
    if raw.lower() in {r.lower() for r in EXCLUDED_RULES}:
        stats["excluded"] += 1
        return None
    rtype = raw.split(",", 1)[0].strip().upper()
    if rtype not in ALLOWED_TYPES:
        stats["unknown_type"] += 1
        return None
    if rtype in ("IP-CIDR", "IP-CIDR6", "IP-ASN") and not raw.lower().endswith(",no-resolve"):
        raw += ",no-resolve"
    return raw


def main():
    stats = {"direct": 0, "placeholder": 0, "unknown_type": 0, "dup": 0, "excluded": 0}
    apps = {}  # 应用名 -> [规则]
    used = []
    for src_dir, name_filter in SOURCES:
        count = 0
        for path in sorted(Path(src_dir).glob("*.sgmodule")):
            if src_dir == "Surge/ikelee" and path.name in IKELEE_EXCLUDED:
                continue
            mod_name, rules = parse_module(path)
            if name_filter is not None:
                if not name_filter(path.name, mod_name):
                    continue
            elif not AD_NAME_RE.search(mod_name):
                continue
            if not rules:
                continue
            count += 1
            app = app_name(mod_name, path.name)
            bucket = apps.setdefault(app, [])
            for raw in rules:
                cleaned = clean_rule(raw, stats)
                if cleaned:
                    bucket.append(cleaned)
        used.append(f"{src_dir} {count} 个模块")

    # 应用按拼音排序，规则全局去重只留首个应用
    seen = set()
    groups = OrderedDict()  # 分组字母 -> [(应用名, [规则])]
    total = 0
    for app in sorted(apps, key=sort_key):
        kept = []
        for rule in apps[app]:
            key = rule.lower()
            if key in seen:
                stats["dup"] += 1
                continue
            seen.add(key)
            kept.append(rule)
        if not kept:
            continue
        total += len(kept)
        first = sort_key(app)[:1].upper()
        group = first if first.isalpha() else "0"
        groups.setdefault(group, []).append((app, kept))

    if total == 0:
        print("::error::未提取到任何规则，中止", file=sys.stderr)
        return 1

    body_lines = []
    for group in sorted(groups, key=lambda g: (g != "0", g)):
        body_lines.append(f"# ======= {group} ======= #")
        for app, rules in groups[group]:
            body_lines.append(f"# {app}")
            body_lines.extend(rules)
            body_lines.append("")
    body = "\n".join(body_lines).rstrip() + "\n"

    # 正文未变沿用旧更新时间，避免每日空提交
    old_ts = None
    if TARGET.exists():
        old = TARGET.read_text(errors="ignore")
        m = re.search(r"^# 更新时间: (.+)$", old, re.M)
        old_body = old.split("\n\n", 1)[1] if "\n\n" in old else ""
        if m and old_body == body:
            old_ts = m.group(1).strip()
    ts = old_ts or datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S")
    header = (
        "# 规则名称: BlockAds\n"
        "# 仓库作者: thNylHx\n"
        "# 仓库地址: https://github.com/thNylHx/Tools\n"
        f"# 规则数量: {total}\n"
        f"# 更新时间: {ts}\n"
        "\n"
    )
    content = header + body
    if TARGET.exists() and TARGET.read_text(errors="ignore") == content:
        print(f"BlockAds 无变化：{total} 条")
        return 0
    fd, tmp = tempfile.mkstemp(dir=TARGET.parent, prefix=TARGET.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(content)
        os.chmod(tmp, 0o644)
        os.replace(tmp, TARGET)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    app_count = sum(len(v) for v in groups.values())
    print(f"来源：{'，'.join(used)}")
    print(f"BlockAds 已生成：{app_count} 个应用，{total} 条规则")
    print(f"跳过：DIRECT {stats['direct']}，占位符 {stats['placeholder']}，"
          f"未知类型 {stats['unknown_type']}，重复 {stats['dup']}，排除名单 {stats['excluded']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
