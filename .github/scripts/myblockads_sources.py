#!/usr/bin/env python3
# MyBlockads 来源清单共享解析：Surge / Loon 合并脚本共用一份
# .github/myblockads-sources.conf，第四栏「代理软件」决定每个软件进哪些平台。
# 新增代理软件只在这里的注册表登记，再加该平台的合并脚本；
# 清单里已有的空白 / all / -平台名 标记不用逐行改。

import re
from pathlib import Path

# 已实现平台注册表：清单第四栏只能写这里登记过的名字，写错中止合并
PLATFORMS = ("surge", "loon")


class MergeError(Exception):
    pass


def parse_platforms(mark, lineno):
    # 第四栏 -> 该软件要进的平台集合
    # 空白 / all：全部已实现平台；skip：只登记不合并；
    # surge,loon 这类逗号列表：只进列出的；-loon：除 Loon 外都进
    mark = mark.strip().lower()
    if mark in ("", "all"):
        return frozenset(PLATFORMS)
    if mark == "skip":
        return frozenset()
    tokens = [t.strip() for t in mark.split(",")]
    if any(not t for t in tokens):
        raise MergeError(f"myblockads-sources.conf 第 {lineno} 行代理软件栏有空项：{mark}")
    if any(t in ("all", "skip") for t in tokens):
        raise MergeError(
            f"myblockads-sources.conf 第 {lineno} 行 all / skip 不能和平台名混写：{mark}"
        )
    names = [t[1:] if t.startswith("-") else t for t in tokens]
    unknown = [n for n in names if n not in PLATFORMS]
    if unknown:
        raise MergeError(
            f"myblockads-sources.conf 第 {lineno} 行未知代理软件：{', '.join(unknown)}"
            f"（已登记：{', '.join(PLATFORMS)}）"
        )
    if len(set(names)) != len(names):
        raise MergeError(f"myblockads-sources.conf 第 {lineno} 行代理软件重复：{mark}")
    excluded = [t.startswith("-") for t in tokens]
    if any(excluded) and not all(excluded):
        raise MergeError(
            f"myblockads-sources.conf 第 {lineno} 行不能混写平台名和 -平台名：{mark}"
        )
    if all(excluded):
        selected = frozenset(PLATFORMS) - frozenset(names)
        if not selected:
            raise MergeError(
                f"myblockads-sources.conf 第 {lineno} 行把全部平台都排除了，"
                f"只登记不合并请写 skip：{mark}"
            )
        return selected
    return frozenset(names)


def load_sources(repo, platform):
    # 读清单，只返回选中 platform 的软件 [(软件名, 排序键, 来源), ...]
    # 排序、重名、平台名对全部行校验；来源文件只在被本平台选中时才校验存在，
    # 单平台软件的来源缺失不卡住其他平台合并
    if platform not in PLATFORMS:
        raise MergeError(f"未登记的代理软件：{platform}（已登记：{', '.join(PLATFORMS)}）")
    repo = Path(repo)
    conf = repo / ".github/myblockads-sources.conf"
    apps = []
    seen_apps = set()
    seen_keys = set()
    keys = []
    for lineno, raw in enumerate(
        conf.read_text(encoding="utf-8-sig").splitlines(), start=1
    ):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = [f.strip() for f in line.split("|")]
        if len(fields) not in (3, 4, 5) or not all(fields[:3]):
            raise MergeError(f"{conf.name} 第 {lineno} 行格式不对：{raw}")
        app, key, source = fields[:3]
        platforms = parse_platforms(fields[3] if len(fields) >= 4 else "", lineno)
        # 第五栏可选：Loon 原生插件来源（自写软件两边都有原版时写，
        # Loon 合并直接用它，不经 Script-Hub 转换 Surge 模块）
        loon_source = fields[4] if len(fields) == 5 else ""
        if len(fields) == 5 and not loon_source:
            raise MergeError(f"{conf.name} 第 {lineno} 行 Loon 来源是空的：{raw}")
        if loon_source and "loon" not in platforms:
            raise MergeError(
                f"{conf.name} 第 {lineno} 行写了 Loon 来源但代理软件栏没选 loon：{raw}"
            )
        if not re.fullmatch(r"[A-Za-z0-9]+", key):
            raise MergeError(f"{conf.name} 第 {lineno} 行排序键不对：{key}")
        if app in seen_apps or key.lower() in seen_keys:
            raise MergeError(f"{conf.name} 第 {lineno} 行软件名或排序键重复：{app}")
        for src in (source, loon_source):
            if src and not src.startswith("https://"):
                path = Path(src)
                if path.is_absolute() or ".." in path.parts:
                    raise MergeError(f"{conf.name} 第 {lineno} 行来源路径不对：{src}")
        if platform == "surge" and platform in platforms \
                and not source.startswith("https://") \
                and not (repo / source).is_file():
            raise MergeError(f"{app} 的来源文件不存在：{source}")
        if platform == "loon" and loon_source \
                and not loon_source.startswith("https://") \
                and not (repo / loon_source).is_file():
            raise MergeError(f"{app} 的 Loon 来源文件不存在：{loon_source}")
        seen_apps.add(app)
        seen_keys.add(key.lower())
        keys.append(key.lower())
        if platform in platforms:
            apps.append((app, key, loon_source if platform == "loon" and loon_source else source))
    if keys != sorted(keys):
        raise MergeError(f"{conf.name} 没按拼音排序键排好，中止")
    if not apps:
        raise MergeError(f"{conf.name} 没有要合并进 {platform} 的来源，中止")
    return apps
